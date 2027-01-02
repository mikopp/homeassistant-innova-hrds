"""What the unit is doing and what asks it to, judged from the read-back."""

from __future__ import annotations

from typing import Optional, Tuple

from .const import (
    C_ALARM_HIGH_WATER_TEMP,
    C_ALARM_LOW_WATER_TEMP,
    C_COMPRESSOR_STATUS,
    C_DEHUM_REQUEST,
    C_DEHUMIDIFY,
    C_FORCE_DEHUM_IN_COOLING,
    C_HUMIDITY_PROBE_OK,
    C_INTEGRATION_AVAILABLE,
    C_INTEGRATION_REQUEST,
    C_MODE_STATUS,
    C_OPERATING_MODE,
    C_ROOM_HUMIDITY,
    C_ROOM_TEMPERATURE,
    C_TEMP_PROBE_OK,
    C_UNIT_ON_OFF,
    C_UNIT_STATUS,
    C_WATER_TEMPERATURE,
    C_WATER_VALVE_PUMP,
    C_WINTER_DEHUM,
    C_WINTER_SETPOINT,
    DI1_SHIFT_DEHUMIDIFY,
    DI1_SHIFT_INTEGRATION,
)
from .hub_const import MODBUS_ENABLE_FOR
from .installer_params import installer_key


class StateMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    @property
    def season(self) -> Optional[str]:
        """The season the unit reports (1583): summer, winter, auto or None."""
        return self.data.get(C_OPERATING_MODE)

    @property
    def active_season(self) -> Optional[str]:
        """The season the unit runs in now: summer, winter or None.

        1583 reads ``auto`` while the unit switches season itself (PC05); the
        mode status (1110: summer_manual, winter_auto, ...) says which one is
        in force.
        """
        mode = self.data.get(C_MODE_STATUS)
        if isinstance(mode, str):
            for season in ("summer", "winter"):
                if mode.startswith(season):
                    return season
        season = self.season
        return season if season in ("summer", "winter") else None

    def modbus_enabled(self, key: str) -> bool:
        """Does the unit act on this Modbus request (its PH02/PH27/PH28 enable)?

        Unknown (not read yet) counts as enabled.
        """
        return self.data.get(MODBUS_ENABLE_FOR[key]) != "off"

    def request_active(self, key: str) -> bool:
        """A Modbus request (on/off, DEU, INT) that is on and that the unit uses."""
        return self.data.get(key) == "on" and self.modbus_enabled(key)

    @property
    def unit_running(self) -> bool:
        """The unit is on, or Home Assistant has just switched it on."""
        return self.data.get(C_UNIT_STATUS) == "on" or self.request_active(
            C_UNIT_ON_OFF
        )

    @property
    def int_effect(self) -> Optional[str]:
        """What the integration (INT) request makes the unit do: cool, heat or None.

        INT cools in summer and heats in winter on a unit with the integration
        function (PG02). The unit does not know ``allow_winter_heating``: that
        option only governs the requests Home Assistant sends, so a winter INT
        set elsewhere (display, a season change under a latched Cool) heats all
        the same. Whether it really warms the air is ``is_heating``. On brine a
        winter INT only circulates cold brine (handbook 3.8.7: no heating). None
        while INT is off or cannot act; the unit then at most dehumidifies.
        """
        if (
            not self.request_active(C_INTEGRATION_REQUEST)
            or self.data.get(C_INTEGRATION_AVAILABLE) == "off"
        ):
            return None
        season = self.active_season
        if season == "summer":
            return "cool"
        if season == "winter" and not self.is_brine:
            return "heat"
        return None

    @property
    def auto_heating_band(self) -> Tuple[Optional[float], Optional[float]]:
        """(starts below, stops above) for the unit's own winter heating, in °C.

        Its room logic raises INT when the room falls below SEtH - PF12 and
        drops it above SEtH + PF12 (handbook 6.1.2). None where not read.
        """
        setpoint = self.data.get(C_WINTER_SETPOINT)
        if setpoint is None:
            return None, None
        band = self.data.get(installer_key("PF12")) or 0.0
        return setpoint - band, setpoint + band

    @property
    def can_heat_on_its_own(self) -> bool:
        """Whether the unit's room logic can raise a winter INT by itself.

        It needs a room temperature it regulates on (display or allocated
        probe, healthy) and the integration function (PG02). The integration
        option ``allow_winter_heating`` does not enter: the unit knows nothing
        of it. Judged for winter, whatever the season now.
        """
        return self._auto_sources("winter")[1]

    @property
    def auto_heating_active(self) -> bool:
        """Whether the unit, on and in winter, is set to heat by itself now."""
        return (
            self.active_season == "winter"
            and self.data.get(C_UNIT_STATUS) == "on"
            and self.can_heat_on_its_own
        )

    def _own_heating_request(self) -> bool:
        """Whether the unit's own winter INT may be standing now.

        The INT request is not readable (only DEU is, 1121): judged from the
        room temperature against the band, counting the hysteresis as on.
        """
        if not self.auto_heating_active or self.is_brine:
            return False
        room = self.data.get(C_ROOM_TEMPERATURE)
        _starts, stops = self.auto_heating_band
        return room is not None and stops is not None and room < stops

    @property
    def is_heating(self) -> bool:
        """Whether the unit heats now, judged from what it does.

        The unit has no heat source of its own: winter INT opens the water
        valve, runs the pump and fan, and keeps the compressor off (handbook
        2.6.2, 6.4). Only warm water warms the air, so this needs an INT (a
        latched one, or the unit's own from the room temperature), the valve /
        pump output on, no AL04, and water at or above PC08 (the unit's own
        minimum for winter integration; only judged while water circulates).
        """
        d = self.data
        if self.int_effect != "heat" and not self._own_heating_request():
            return False
        if d.get(C_WATER_VALVE_PUMP) != "on" or d.get(C_COMPRESSOR_STATUS) == "on":
            return False
        if d.get(C_ALARM_LOW_WATER_TEMP) == "on":
            return False
        water = d.get(C_WATER_TEMPERATURE)
        min_water = d.get(installer_key("PC08"))
        return water is None or min_water is None or water >= min_water

    @property
    def is_cooling(self) -> bool:
        """Whether the unit cools now: a summer INT it acts on, compressor on.

        AL03 (water above PC07) disables active cooling. The condenser valve
        (K4, 1124) is not used: a real unit reads it ON in standby, against the
        handbook, so its meaning is unverified.
        """
        d = self.data
        return (
            self.int_effect == "cool"
            and d.get(C_COMPRESSOR_STATUS) == "on"
            and d.get(C_ALARM_HIGH_WATER_TEMP) != "on"
        )

    def _auto_sources(self, season: Optional[str] = None) -> Tuple[bool, bool]:
        """(humidity, temperature): what the unit can request on its own.

        ``season`` judges another season than the one in force (e.g. before a
        season change).

        The unit ORs its request sources (handbook 6.1): the room probes
        (humidity above PU01 + PU07 -> DEU; temperature past SEtC/SEtH -> INT),
        the DEU/INT digital inputs and Modbus. Without a healthy room reading
        there is no automatic request, and a unit that is merely on does
        nothing.
        """
        d = self.data
        summer = (season or self.active_season) == "summer"
        humidity = (
            self.show_humidity_target
            and d.get(C_ROOM_HUMIDITY) is not None
            and d.get(C_HUMIDITY_PROBE_OK) != "off"
            # PU02: no dehumidifying in winter unless enabled (factory: off).
            and (summer or d.get(C_WINTER_DEHUM) != "disabled")
        )
        temperature = (
            self.show_temperature_target
            and d.get(C_ROOM_TEMPERATURE) is not None
            and d.get(C_TEMP_PROBE_OK) != "off"
            # In winter the unit heats by itself (SEtH), whatever the
            # integration's allow_winter_heating says.
            and d.get(C_INTEGRATION_AVAILABLE) == "on"
        )
        return bool(humidity), bool(temperature)

    @property
    def auto_capable(self) -> bool:
        """Whether the unit can raise a request on its own."""
        return any(self._auto_sources())

    def _contact_closed(self, shift: int) -> Optional[bool]:
        """A 2-bit digital input of 257: 1 closed, 0 open, 2 not allocated (T49)."""
        if self._packed_di1 is None:
            return None
        return {0: False, 1: True, 2: False}.get((self._packed_di1 >> shift) & 0b11)

    def _modbus_request_seen(self, key: str) -> Optional[bool]:
        """Whether the unit reports a Modbus request it uses; None if not read."""
        enable = MODBUS_ENABLE_FOR[key]
        with self._pending_lock:
            # A pending value is the command, not the read-back (ADR-0024).
            if key in self._pending or enable in self._pending:
                return None
        if self.data.get(key) is None or self.data.get(enable) is None:
            return None
        return self.request_active(key)

    def _integration_raises_dehumidify(self) -> Optional[bool]:
        """Whether a readable INT request raises DEU too (summer, PU05)."""
        season = self.active_season
        coupling = self.data.get(C_FORCE_DEHUM_IN_COOLING)
        function = self.data.get(C_INTEGRATION_AVAILABLE)
        if season is None or coupling is None or function is None:
            return None
        if season != "summer" or coupling == "off" or function == "off":
            return False
        modbus = self._modbus_request_seen(C_INTEGRATION_REQUEST)
        contact = self._contact_closed(DI1_SHIFT_INTEGRATION)
        if modbus is None or contact is None:
            return None
        return modbus or contact

    @property
    def dehumidify_request_sources(self) -> Optional[list[str]]:
        """Where the effective DEU request (1121) comes from; None if unknown.

        ``automatic`` (display or room probe) is not read: it is what is left
        when nothing readable explains the request and the unit can raise one.
        """
        effective = self.data.get(C_DEHUM_REQUEST)
        if effective != "on":
            return None if effective is None else []
        seen = {
            "modbus": self._modbus_request_seen(C_DEHUMIDIFY),
            "digital_input": self._contact_closed(DI1_SHIFT_DEHUMIDIFY),
            "integration_request": self._integration_raises_dehumidify(),
        }
        if None in seen.values():
            return None
        if sources := [name for name, active in seen.items() if active]:
            return sources
        humidity, temperature = self._auto_sources()
        # The room temperature raises INT, which raises DEU in summer (PU05).
        via_integration = (
            temperature
            and self.active_season == "summer"
            and self.data.get(C_FORCE_DEHUM_IN_COOLING) == "on"
        )
        return ["automatic"] if humidity or via_integration else None
