"""What may be written: enables, season, brine guard, operation gate."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Optional, Tuple

from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import (
    C_BRINE_GUARD,
    C_DEHUM_REQUEST,
    C_DEHUMIDIFY,
    C_ENABLE_ONOFF_BMS,
    C_INTEGRATION_AVAILABLE,
    C_INTEGRATION_REQUEST,
    C_SEASON,
    C_UNIT_ON_OFF,
    C_UNIT_STATUS,
)
from .hub_const import (
    BMS_ENABLE_KEYS,
    BRINE_GUARD_MAX_AGE_HOURS,
    MODBUS_DISABLED_MESSAGES,
    MODBUS_ENABLE_FOR,
    OFF_BY_OTHER_SOURCE,
    OPERATIONAL_KEYS,
)


class GuardsMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    def _read_brine_sensor(
        self,
    ) -> Tuple[Optional[str], Optional[float], Optional[datetime]]:
        """(reason the guard blocks or None, temperature in degC, last report)."""
        state = self._hass.states.get(self.brine_entity)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return "unavailable", None, None
        # last_reported moves on every report, also when the value is unchanged;
        # last_updated would call a steady sensor stale.
        reported = state.last_reported
        try:
            value = float(state.state)
        except ValueError:
            return "not_a_number", None, reported
        if not math.isfinite(value):
            # "nan" parses as a float, and no comparison below would block it.
            return "not_a_number", None, reported
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit and unit != UnitOfTemperature.CELSIUS:
            try:
                value = TemperatureConverter.convert(
                    value, unit, UnitOfTemperature.CELSIUS
                )
            except (HomeAssistantError, KeyError, ValueError):
                return "not_a_temperature", None, reported
        if dt_util.utcnow() - reported > timedelta(hours=BRINE_GUARD_MAX_AGE_HOURS):
            return "stale", value, reported
        if value < self.brine_min_temperature:
            return "too_cold", value, reported
        return None, value, reported

    @callback
    def update_brine_guard(self) -> None:
        """Re-judge the brine guard from the configured sensor (event loop)."""
        if not self.brine_entity:
            self.brine_guard_ok = None
            self.brine_guard_reason = None
            return
        reason, value, reported = self._read_brine_sensor()
        self.brine_guard_ok = reason is None
        self.brine_guard_reason = reason
        self.brine_temperature = value
        self.brine_last_reported = reported
        # Problem indicator: on = the guard blocks requests.
        self.data[C_BRINE_GUARD] = "off" if self.brine_guard_ok else "on"

    @callback
    def async_brine_state_changed(self, _event: Event) -> None:
        self.update_brine_guard()
        self._compute_derived()
        for cb in self._sensors:
            cb()

    def _brine_guard_message(self) -> str:
        if self.brine_guard_reason == "too_cold":
            why = (
                f"reads {self.brine_temperature:.1f} degC, below the safe "
                f"{self.brine_min_temperature:.1f} degC"
            )
        else:
            why = {
                "unavailable": "is unavailable",
                "not_a_number": "does not report a number",
                "not_a_temperature": "does not report a temperature",
                "stale": f"has not reported for over {BRINE_GUARD_MAX_AGE_HOURS} h",
            }.get(self.brine_guard_reason, "blocks requests")
        return f"Brine temperature guard: {self.brine_entity} {why}."

    def _check_request_allowed(self, entity_key: str, raw: int) -> None:
        """Refuse requests that would heat, or freeze a brine coil.

        The integration (INT) request cools in summer but HEATS in winter, and
        dehumidifying in winter on a brine circuit risks freezing the coil.
        Raises ServiceValidationError; switching things off always passes.
        """
        winter = self.active_season != "summer"
        d = self.data
        requests_on = self.request_active(C_DEHUMIDIFY) or self.request_active(
            C_INTEGRATION_REQUEST
        )
        # Switching the unit on starts it when a request is latched or when its
        # own room-probe logic can raise one.
        starts = bool(raw) and (
            entity_key in (C_DEHUMIDIFY, C_INTEGRATION_REQUEST)
            or (entity_key == C_UNIT_ON_OFF and (requests_on or self.auto_capable))
        )
        if self.brine_entity:
            # Judge the sensor as of now, not as of the last poll.
            self.update_brine_guard()
        if starts and self.brine_entity and not self.brine_guard_ok:
            # A configured guard is checked in every season.
            raise ServiceValidationError(self._brine_guard_message())
        # On brine, winter dehumidifying needs a passing guard: the unit only
        # dehumidifies with brine flowing, and cold brine freezes the register.
        brine_winter_ok = self.brine_guard_ok is True
        if (
            entity_key == C_INTEGRATION_REQUEST
            and raw
            and d.get(C_INTEGRATION_AVAILABLE) == "off"
        ):
            raise ServiceValidationError(
                "The unit has no integration function (PG02 = 0); it ignores an "
                "integration request."
            )
        if entity_key == C_INTEGRATION_REQUEST and raw and winter:
            if self.is_brine:
                raise ServiceValidationError(
                    "The unit is not in summer season, where an integration "
                    "request heats - impossible on a brine circuit."
                )
            if not self.allow_winter_heating:
                raise ServiceValidationError(
                    "The unit is not in summer season, where an integration "
                    "request heats. Enable 'Allow winter heating' in the "
                    "integration options to permit it."
                )
        if (
            entity_key == C_DEHUMIDIFY
            and raw
            and winter
            and self.is_brine
            and not brine_winter_ok
        ):
            raise ServiceValidationError(
                "Dehumidifying in winter on a brine circuit needs a brine "
                "temperature guard (the water register can freeze). Configure "
                "one in the integration options."
            )
        # The unit would dehumidify in winter on brine without a passing
        # guard, by its own room-probe logic or on a request from another
        # source (a digital input: 1121 on while neither of our requests is):
        # refuse switching it on in winter, and switching a running unit to
        # winter.
        foreign_dehum = d.get(C_DEHUM_REQUEST) == "on" and not requests_on
        unguarded_winter_dehum = (
            self.is_brine
            and not brine_winter_ok
            and (self._auto_sources("winter")[0] or foreign_dehum)
        )
        if entity_key == C_UNIT_ON_OFF and raw and winter and unguarded_winter_dehum:
            raise ServiceValidationError(
                "The unit would dehumidify in winter on its own (room probe or "
                "a digital-input request); on a brine circuit that needs a "
                "brine temperature guard (the water register can freeze). "
                "Configure one in the integration options, or set winter "
                "dehumidification (PU02) to disabled."
            )
        if entity_key == C_SEASON and raw == 3:  # 3 = winter
            if self.unit_running and unguarded_winter_dehum:
                raise ServiceValidationError(
                    "The unit would dehumidify in winter on its own (room probe "
                    "or a digital-input request); on a brine circuit that needs "
                    "a brine temperature guard (the water register can freeze). "
                    "Switch the unit off first, configure a guard, or set winter "
                    "dehumidification (PU02) to disabled."
                )
            if (
                self.request_active(C_INTEGRATION_REQUEST)
                and not self.allow_winter_heating
            ):
                raise ServiceValidationError(
                    "An integration request is active and would turn into "
                    "heating in winter. Turn it off first."
                )
            if (
                self.request_active(C_DEHUMIDIFY)
                and self.is_brine
                and not brine_winter_ok
            ):
                raise ServiceValidationError(
                    "A dehumidify request is active; on a brine circuit it must "
                    "not run in winter without a brine temperature guard. Turn "
                    "it off first."
                )

    @callback
    def set_operation_allowed(self, allowed: bool) -> None:
        """Open or close the operational-request gate and refresh the check."""
        self.operation_allowed = allowed
        self._compute_derived()
        for cb in self._sensors:
            cb()

    def check_write_allowed(self, entity_key: str, raw: int) -> None:
        """Raise ServiceValidationError if writing ``raw`` would be refused.

        The Modbus enables, the request guards and the operation gate, without
        writing; lets a multi-write change refuse before its first write.
        """
        if entity_key in MODBUS_ENABLE_FOR and not self.modbus_enabled(entity_key):
            raise ServiceValidationError(MODBUS_DISABLED_MESSAGES[entity_key])
        if raw and entity_key in BMS_ENABLE_KEYS:
            # Enabling makes the unit act on the request register as it is:
            # a latched request starts now, so it must pass as a start.
            request = next(k for k, v in MODBUS_ENABLE_FOR.items() if v == entity_key)
            if self.data.get(request) == "on":
                try:
                    self._check_operation(request, 1)
                except ServiceValidationError as err:
                    name = {
                        C_UNIT_ON_OFF: "Unit on/off request",
                        C_DEHUMIDIFY: "Dehumidify request",
                        C_INTEGRATION_REQUEST: "Integration request",
                    }[request]
                    raise ServiceValidationError(
                        f"'{name}' is still on in the unit and would start as "
                        f"soon as this is enabled: {err}"
                    ) from err
            return
        if entity_key == C_ENABLE_ONOFF_BMS and self._only_modbus_holds_off():
            # The unit obeys the request (1105) only while its enable PH02 is
            # on, so turning the enable off starts the unit: check it as a
            # start (#169).
            try:
                self._check_operation(C_UNIT_ON_OFF, 1)
            except ServiceValidationError as err:
                raise ServiceValidationError(
                    "Only the 'Unit on/off request' (off) keeps the unit off. Without "
                    "'Enable on/off via Modbus (PH02)' the unit ignores that "
                    "request, so this would switch the unit on: "
                    f"{err}"
                ) from err
            return
        self._check_operation(entity_key, raw)

    def _only_modbus_holds_off(self) -> bool:
        """Is the Modbus OFF in force, with no other source holding the unit off?

        Judged by the request, not by the status alone: right after an OFF the
        status still reads on for a while. Unknown counts as no other source.
        """
        return (
            self.modbus_enabled(C_UNIT_ON_OFF)
            and self.data.get(C_UNIT_ON_OFF) == "off"
            and self.data.get(C_UNIT_STATUS) not in OFF_BY_OTHER_SOURCE
        )

    def _check_operation(self, entity_key: str, raw: int) -> None:
        """The request guards and the operation gate."""
        self._check_request_allowed(entity_key, raw)
        if entity_key in OPERATIONAL_KEYS and raw != 0 and not self.operation_allowed:
            raise ServiceValidationError(
                "Operational requests are not allowed yet. Review the setup "
                "entities, then turn on 'Allow operational requests'."
            )
