"""Readings no register gives, and those this unit cannot give."""

from __future__ import annotations

from .const import (
    C_AI2_ALLOCATION,
    C_AI3_ALLOCATION,
    C_AUTO_HEATING,
    C_BRINE_GUARD,
    C_FIRMWARE,
    C_HUMIDITY_PROBE_OK,
    C_INTEGRATION_AVAILABLE,
    C_MAX_TOTAL_AIRFLOW,
    C_RECIRCULATION_ACTIVE,
    C_RECIRCULATION_DAMPER,
    C_SETUP_CHECK,
    C_SUPPLY_FAN_AIRFLOW,
    C_SUPPLY_FAN_MAX_AIRFLOW,
    C_SUPPLY_FAN_OUTPUT,
    C_SUPPLY_FAN_RPM,
    C_SUPPLY_FAN_RUNNING,
    C_SUPPLY_FAN_STATUS,
    C_TEMP_PROBE_OK,
    C_WATER_CHECK,
    FAN_KEYS,
    FAN_RUNNING_STATUSES,
    INSTALLER_DEVICE_EXTRA_KEYS,
    INSTALLER_KEYS,
    TACHOMETER_ALLOCATION_KEYS,
    TACHOMETER_INPUT_SLUGS,
)
from .hub_const import (
    HUMIDITY_TARGET_KEYS,
    ROOM_HUMIDITY_PROBE_CODES,
    ROOM_TEMP_PROBE_CODES,
    TEMPERATURE_TARGET_KEYS,
)


class ReadingsMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    def update_hidden_keys(self) -> None:
        """Hide setpoints the unit cannot act on.

        Without a display the unit only regulates on its setpoints when a room
        probe is wired and allocated (handbook 6.7; Modbus manual: "Die
        Soll-Werte sind nur wirksam, wenn das Display vorhanden ist oder externe
        Sensoren angeschlossen sind"). Otherwise Home Assistant decides when to
        request, and an editable target would only mislead.
        """
        d = self.data
        self.show_temperature_target = self._has_display or (
            d.get(C_AI2_ALLOCATION) in ROOM_TEMP_PROBE_CODES
        )
        self.show_humidity_target = self._has_display or (
            d.get(C_AI3_ALLOCATION) in ROOM_HUMIDITY_PROBE_CODES
        )
        hidden: set[str] = set()
        if not self.show_temperature_target:
            hidden |= TEMPERATURE_TARGET_KEYS
        if not self.show_humidity_target:
            hidden |= HUMIDITY_TARGET_KEYS
        if not self.brine_entity:
            hidden.add(C_BRINE_GUARD)
        # A non-R unit has no fan of its own: its damper output is disabled.
        self.has_fan = d.get(C_RECIRCULATION_DAMPER) != "disabled"
        if not self.has_fan:
            hidden |= FAN_KEYS
        if not self.show_temperature_target or (
            d.get(C_INTEGRATION_AVAILABLE) == "off"
        ):
            # No room temperature to regulate on, or no INT: it never heats.
            hidden.add(C_AUTO_HEATING)
        if not self.installer_enabled:
            # The logic limits (INSTALLER_LOGIC_KEYS) are still read, but not
            # shown.
            hidden |= INSTALLER_KEYS | INSTALLER_DEVICE_EXTRA_KEYS
        self.hidden_keys = frozenset(hidden)
        # An allocation not read counts as a possible tachometer: the speed is
        # then shown as the unit reports it.
        self.has_tachometer = any(
            d.get(key) is None or d[key] in TACHOMETER_INPUT_SLUGS
            for key in TACHOMETER_ALLOCATION_KEYS
        )
        # The primed read-back is published when the entities are added.
        self._blank_unfed_readings()

    def _blank_unfed_readings(self) -> None:
        """Unknown, not a value, for readings nothing on this unit feeds.

        Without a tachometer input the speed register reads 0 with the fan
        running (UNIT_BEHAVIOUR.md §6.1); without a display or allocated room
        probe AL28/AL34 cannot fire, so "probe OK" would claim a probe that is
        not there.
        """
        if not self.has_tachometer:
            self.data[C_SUPPLY_FAN_RPM] = None
        if not self.show_temperature_target:
            self.data[C_TEMP_PROBE_OK] = None
        if not self.show_humidity_target:
            self.data[C_HUMIDITY_PROBE_OK] = None

    def _compute_derived(self) -> None:
        """Write computed values: setup check, recirculation and airflow (m³/h)."""
        self._blank_unfed_readings()
        # Recirculation is the damper open with the fan running; Wait ON (damper
        # open, fan not yet started) and Wait OFF (run-on, damper already
        # closed, T19) are not.
        damper = self.data.get(C_RECIRCULATION_DAMPER)
        fan = self.data.get(C_SUPPLY_FAN_STATUS)
        self.data[C_RECIRCULATION_ACTIVE] = (
            None
            if damper is None or fan is None
            else "on"
            if damper == "on" and fan == "on"
            else "off"
        )
        # The status is the unit's own word on whether the fan turns (ADR-0028).
        running = None if fan is None else fan in FAN_RUNNING_STATUSES
        self.data[C_SUPPLY_FAN_RUNNING] = (
            None if running is None else "on" if running else "off"
        )
        self.setup_issues = self._compute_setup_issues()
        self.data[C_SETUP_CHECK] = "attention" if self.setup_issues else "ok"
        self.water_issues = self._compute_water_issues()
        self.data[C_WATER_CHECK] = "attention" if self.water_issues else "ok"
        self.data[C_AUTO_HEATING] = "on" if self.auto_heating_active else "off"
        # Unknown, not an empty string, when FC 43 carries no revision.
        self.data[C_FIRMWARE] = self.identity.revision or None
        self.data[C_MAX_TOTAL_AIRFLOW] = self._airflow_max
        self.data[C_SUPPLY_FAN_MAX_AIRFLOW] = self._airflow_max
        out = self.data.get(C_SUPPLY_FAN_OUTPUT)
        if out is None or running is None:
            self.data[C_SUPPLY_FAN_AIRFLOW] = None
            return
        # "Fan is not moving air" is the device's own judgement, not a
        # percentage threshold of ours. The per-mode minimum speed lives in
        # PF28/PF27/PF07 and is exposed as writable numbers; duplicating it as
        # a config option here would shadow the registers and silently report
        # 0 m3/h while the fan was actually running below that figure.
        if not running:
            self.data[C_SUPPLY_FAN_AIRFLOW] = 0.0
            return
        self.data[C_SUPPLY_FAN_AIRFLOW] = min(
            self._airflow_max, out / 100.0 * self._airflow_max
        )
