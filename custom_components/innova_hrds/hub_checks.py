"""The setup check and the water check."""

from __future__ import annotations

import time

from .const import (
    C_AI2_ALLOCATION,
    C_AI3_ALLOCATION,
    C_ALARM_ANTIFREEZE,
    C_ALARM_HIGH_WATER_TEMP,
    C_ALARM_LOW_WATER_TEMP,
    C_COMPRESSOR_STATUS,
    C_DEHUM_REQUEST,
    C_EVAPORATOR_TEMPERATURE,
    C_INTEGRATION_AVAILABLE,
    C_INTEGRATION_REQUEST,
    C_ROOM_HUMIDITY,
    C_ROOM_TEMPERATURE,
    C_SUMMER_SETPOINT,
    C_TEMPERATURE_UNIT,
    C_TIME_PROGRAMS,
    C_UNIT_STATUS,
    C_WATER_TEMPERATURE,
    C_WATER_VALVE_PUMP,
    C_WINTER_DEHUM,
    C_WINTER_SETPOINT,
    EVAPORATOR_DEHUMIDIFY_RANGE,
)
from .hub_const import (
    AUTO_HEATING_NEGLIGIBLE_BELOW,
    EVAPORATOR_CHECK_MAX,
    EVAPORATOR_CHECK_RUN_SECONDS,
    EVAPORATOR_CHECK_WARM_SECONDS,
    ROOM_HUMIDITY_PROBE_CODES,
    ROOM_TEMP_PROBE_CODES,
)
from .installer_params import installer_key


class ChecksMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    def _compute_setup_issues(self) -> list[str]:
        """Slugs of things the user should look at before operating the unit.

        Derived from the polled read-back only, so it reflects the unit's real
        state rather than what we last tried to write.
        """
        d = self.data
        issues: list[str] = []
        if any(d.get(k) != want for k, want, _raw in self._required_settings()):
            issues.append("headless_settings_pending")

        status = d.get(C_UNIT_STATUS)
        if status == "off_by_di":
            issues.append("unit_off_by_digital_input")
        elif status == "off_by_scheduler":
            issues.append("unit_off_by_scheduler")
        elif status == "off_by_rtc":
            issues.append("unit_off_by_clock")
        elif status == "off_by_display":
            if self._has_display:
                issues.append("unit_off_by_display")
            elif "headless_settings_pending" not in issues:
                # PH01 is already 0, yet the unit keeps its stored display OFF
                # until the first Modbus ON (seen on a real unit).
                issues.append("unit_waiting_for_first_on")

        # An allocated analog input that reads the unwired sentinel is a probe
        # the unit waits for but cannot get.
        if (
            d.get(C_AI2_ALLOCATION) in ROOM_TEMP_PROBE_CODES
            and d.get(C_ROOM_TEMPERATURE) is None
        ):
            issues.append("room_temperature_probe_missing")
        if (
            d.get(C_AI3_ALLOCATION) in ROOM_HUMIDITY_PROBE_CODES
            and d.get(C_ROOM_HUMIDITY) is None
        ):
            issues.append("room_humidity_probe_missing")
        # Read but decoded to None: a code outside the documented probe codes.
        if any(k in d and d[k] is None for k in (C_AI2_ALLOCATION, C_AI3_ALLOCATION)):
            issues.append("probe_input_unrecognised")

        if d.get(C_TIME_PROGRAMS) in ("on", 1, 1.0):
            issues.append("time_programs_enabled")
        if d.get(C_TEMPERATURE_UNIT) == "fahrenheit":
            issues.append("temperature_unit_fahrenheit")
        # Relay K5 drives the external valve and, with it, the pump output. If
        # it is not configured the unit cannot start the circulation pump.
        if d.get(C_WATER_VALVE_PUMP) == "disabled":
            issues.append("water_pump_output_not_configured")
        # With a brine temperature guard, winter dehumidifying is a deliberate
        # choice (the guard refuses it on cold brine); without one it is not.
        if (
            self.is_brine
            and not self.brine_entity
            and d.get(C_WINTER_DEHUM) not in (None, "disabled")
        ):
            issues.append("winter_dehumidify_on_brine")
        # The unit's own winter heating (room temperature below SEtH - PF12)
        # does not ask the integration: say so, unless its band is too low to
        # matter. On brine it only pumps cold brine through the register.
        starts, _stops = self.auto_heating_band
        if self.can_heat_on_its_own and (
            starts is None or starts >= AUTO_HEATING_NEGLIGIBLE_BELOW
        ):
            if self.is_brine:
                issues.append("unit_heats_on_its_own_on_brine")
            elif not self.allow_winter_heating:
                issues.append("unit_heats_on_its_own")
        if self.allow_winter_heating and d.get(C_INTEGRATION_AVAILABLE) == "off":
            issues.append("winter_heating_without_integration")
        return issues

    def _integration_may_run(self) -> bool:
        """Whether an integration (INT) request is, or may be, active.

        The unit's own INT is not readable: it may stand while the room
        temperature is on the requesting side of the band, hysteresis included
        (handbook 6.1.2). Anything unknown counts as active.
        """
        d = self.data
        if self.modbus_enabled(C_INTEGRATION_REQUEST) and (
            d.get(C_INTEGRATION_REQUEST) != "off"
        ):
            return True
        if not self._auto_sources()[1]:
            return False
        room = d[C_ROOM_TEMPERATURE]
        band = d.get(installer_key("PF12")) or 0.0
        if self.active_season == "summer":
            setpoint = d.get(C_SUMMER_SETPOINT)
            return setpoint is None or room >= setpoint - band
        setpoint = d.get(C_WINTER_SETPOINT)
        return setpoint is None or room <= setpoint + band

    def _evaporator_above_target(self) -> bool:
        """Whether the evaporator stays too warm while dehumidifying.

        The handbook's commissioning check (8.2): after 10 minutes of compressor
        operation while dehumidifying it should settle at 5 to 7 °C. The time
        runs from the first poll that sees the compressor on, dehumidifying
        only, at a setpoint meant for dehumidifying; any poll that does not, or
        cannot tell, starts it over. A new setpoint gets the ten minutes too.
        The setpoint and its dead band (PU12) can raise the limit.
        """
        d = self.data
        now = self._poll_time
        evaporator = d.get(C_EVAPORATOR_TEMPERATURE)
        setpoint = d.get(installer_key("PU11"))
        band = d.get(installer_key("PU12"))
        if setpoint != self._evaporator_setpoint:
            self._evaporator_setpoint = setpoint
            self._evaporator_setpoint_since = time.monotonic()
        allowed = EVAPORATOR_DEHUMIDIFY_RANGE
        if (
            now is None
            or evaporator is None
            or setpoint is None
            or band is None
            # One decimal, like the registers: no float noise at the limit.
            or not allowed.low <= round(setpoint, 1) <= allowed.high
            or d.get(C_COMPRESSOR_STATUS) != "on"
            or d.get(C_DEHUM_REQUEST) != "on"
            or self._integration_may_run()
        ):
            self._evaporator_run_since = None
            self._evaporator_warm_since = None
            return False
        if self._evaporator_run_since is None:
            self._evaporator_run_since = now
        limit = max(EVAPORATOR_CHECK_MAX, round(setpoint + band, 1))
        if round(evaporator, 1) <= limit:
            self._evaporator_warm_since = None
            return False
        if self._evaporator_warm_since is None:
            self._evaporator_warm_since = now
        since = max(self._evaporator_run_since, self._evaporator_setpoint_since)
        return (
            now - since >= EVAPORATOR_CHECK_RUN_SECONDS
            and now - self._evaporator_warm_since >= EVAPORATOR_CHECK_WARM_SECONDS
        )

    def _compute_water_issues(self) -> list[str]:
        """Water-circuit diagnostics. Read-only: the unit runs valve and pump.

        Temperature limits are only judged while the unit circulates water,
        since a standing circuit just reads the plant-room temperature.
        """
        d = self.data
        issues: list[str] = []
        pump = d.get(C_WATER_VALVE_PUMP)
        if d.get(C_COMPRESSOR_STATUS) == "on" and pump == "off":
            issues.append("pump_off_while_compressor_runs")
        water = d.get(C_WATER_TEMPERATURE)
        # PC07 and PU08 are summer limits (handbook 6.3, 7.4): heating water is
        # warmer than PC07 by design.
        if pump == "on" and water is not None and self.active_season == "summer":
            max_water = d.get(installer_key("PC07"))
            if max_water is not None and water > max_water:
                issues.append("water_too_warm")
            cold_only = d.get(installer_key("PU08"))
            if cold_only is not None and water < cold_only:
                issues.append("water_below_compressor_limit")
        if self._evaporator_above_target():
            issues.append("evaporator_above_target")
        if d.get(C_ALARM_HIGH_WATER_TEMP) == "on":
            issues.append("high_water_temperature_alarm")
        if d.get(C_ALARM_LOW_WATER_TEMP) == "on":
            issues.append("low_water_temperature_alarm")
        if d.get(C_ALARM_ANTIFREEZE) == "on":
            issues.append("antifreeze_alarm")
        if (
            self.is_brine
            and self.active_season == "winter"
            and d.get(C_UNIT_STATUS) == "on"
        ):
            # Anti-stagnation pulses run the pump and send cold air puffs.
            issues.append("brine_unit_on_in_winter")
        if self.brine_guard_ok is False:
            issues.append("brine_guard_blocking")
        return issues
