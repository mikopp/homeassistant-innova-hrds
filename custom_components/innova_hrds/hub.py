"""The hub: one object per unit, between Modbus and the entities."""

from __future__ import annotations

import asyncio
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from pymodbus.client import ModbusTcpClient

from .const import (
    C_REG_TYPE_HOLDING_REGISTERS,
    C_REG_TYPE_INPUT_REGISTERS,
    DEFAULT_ALLOW_WINTER_HEATING,
    DEFAULT_BRINE_MIN_TEMPERATURE,
    DEFAULT_HAS_DISPLAY,
    DEFAULT_INSTALLER_DEVICE,
    DEFAULT_WATER_CIRCUIT,
    ENTITIES_DICT,
    EVAPORATOR_COOLING_RANGE,
    EVAPORATOR_DEHUMIDIFY_RANGE,
    INSTALLER_KEYS,
    WATER_CIRCUIT_BRINE,
    get_entity_reg,
    get_entity_type,
)
from .hub_checks import ChecksMixin
from .hub_const import C_MAX_BLOCK
from .hub_guards import GuardsMixin
from .hub_polling import PollingMixin
from .hub_readings import ReadingsMixin
from .hub_state import StateMixin
from .hub_writes import WritesMixin
from .identity import DeviceIdentity


class HrdsModbusHub(
    PollingMixin,
    WritesMixin,
    GuardsMixin,
    StateMixin,
    ReadingsMixin,
    ChecksMixin,
):
    """Thread-safe pymodbus wrapper that polls the configured registers.

    One class in several modules, each with the part one set of decisions is
    about; every attribute they share is set here.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        name: str,
        host: str,
        port: int,
        scan_interval: int,
        hostid: int,
        airflow_max: float,
        has_display: bool = DEFAULT_HAS_DISPLAY,
        identity: Optional[DeviceIdentity] = None,
        allow_winter_heating: bool = DEFAULT_ALLOW_WINTER_HEATING,
        water_circuit: str = DEFAULT_WATER_CIRCUIT,
        brine_entity: Optional[str] = None,
        brine_min_temperature: float = DEFAULT_BRINE_MIN_TEMPERATURE,
        installer_enabled: bool = DEFAULT_INSTALLER_DEVICE,
    ) -> None:
        self._hass = hass
        self._name = name
        self._has_display = has_display
        self.water_circuit = water_circuit
        # A brine circuit cannot heat (handbook 3.8.7), whatever the option says.
        self.allow_winter_heating = (
            allow_winter_heating and water_circuit != WATER_CIRCUIT_BRINE
        )
        # Optional brine temperature guard (a Home Assistant sensor entity).
        # brine_guard_ok is None while no guard is configured.
        self.brine_entity = brine_entity or None
        self.brine_min_temperature = brine_min_temperature
        self.brine_guard_ok: Optional[bool] = None
        self.brine_guard_reason: Optional[str] = None
        self.brine_temperature: Optional[float] = None
        self.brine_last_reported: Optional[datetime] = None
        self.identity = identity or DeviceIdentity()
        self._client = ModbusTcpClient(host=host, port=port, timeout=3, retries=3)
        self._lock = threading.Lock()
        self._hostid = hostid
        self._scan_interval = timedelta(seconds=scan_interval)
        self._unsub: Optional[Any] = None
        self._sensors: list = []
        self._airflow_max = airflow_max
        self._pending_refresh: Optional[Any] = None
        # A request written but not yet read back: key -> (commanded value,
        # when it was written, what the unit last read). See PENDING_KEYS; PU11
        # too when a request writes it.
        self._pending: Dict[str, Tuple[str, float, Any]] = {}
        self._pending_lock = threading.Lock()
        # One DEU or INT write at a time: each judges PU11 on the other's state.
        self._request_lock = asyncio.Lock()
        self._verify_handles: List[Any] = []
        # Required setting -> writes in a row the unit has not kept yet.
        self._required_writes: Dict[str, int] = {}
        # False until a full read cycle succeeds; entities key their
        # availability off this so a dead gateway is visible in HA.
        self.last_update_success = False
        self.data: Dict[str, Any] = {}
        # Gate for requests that make the unit act. Off until the user has gone
        # through the setup checks and turned the switch on; restored by the
        # switch entity across restarts.
        self.operation_allowed = False
        # Whether a request sets the evaporator setpoint (PU11), and to what in
        # degC (ADR-0045); off and the defaults until the setup device's
        # entities restore them. A restored number can be outside its range
        # (EVAPORATOR_SETPOINT_RANGES): check before a write.
        self.evaporator_setpoint_per_request: bool = False
        self.evaporator_setpoint_dehumidify: float = EVAPORATOR_DEHUMIDIFY_RANGE.default
        self.evaporator_setpoint_cooling: float = EVAPORATOR_COOLING_RANGE.default
        self.setup_issues: list[str] = []
        self.water_issues: list[str] = []
        # Packed_logicDI1 (257) as last read, for the DEU and INT contacts.
        self._packed_di1: Optional[int] = None
        # Evaporator check: when the last poll succeeded (None after a failed
        # one), and since which poll the compressor has been dehumidifying and
        # the evaporator has been too warm without a break. And the setpoint
        # (PU11) as last seen, and since when.
        self._poll_time: Optional[float] = None
        self._evaporator_run_since: Optional[float] = None
        self._evaporator_warm_since: Optional[float] = None
        self._evaporator_setpoint: Optional[float] = None
        self._evaporator_setpoint_since: float = 0.0
        # Setpoint entities not created because nothing makes them act.
        self.hidden_keys: frozenset[str] = frozenset()
        # R variant (recirculation fan); decided in update_hidden_keys.
        self.has_fan = True
        self.show_temperature_target = True
        self.show_humidity_target = True
        # An input carries the fan tachometer, so 1117 can count; decided in
        # update_hidden_keys from the input allocations read at setup.
        self.has_tachometer = True

        # The installer menu is opt-in, and never part of the regular poll:
        # it is read at setup and on its refresh button only.
        self.installer_enabled = installer_enabled
        self._poll_keys = frozenset(ENTITIES_DICT) - INSTALLER_KEYS
        # Every address of each function code; a block of one must not span an
        # address of the other.
        self._all_addrs = {
            fc: frozenset(
                get_entity_reg(p)[0]
                for p in ENTITIES_DICT.values()
                if get_entity_type(p) == rt
            )
            for fc, rt in (
                ("input", C_REG_TYPE_INPUT_REGISTERS),
                ("holding", C_REG_TYPE_HOLDING_REGISTERS),
            )
        }
        # Lowered (for the hub's lifetime) when the link does not answer a
        # block of this size but does answer a single register.
        self._max_block = C_MAX_BLOCK

    @property
    def name(self) -> str:
        return self._name

    @callback
    def async_add_my_modbus_sensor(self, update_callback) -> None:
        if not self._sensors:
            self._unsub = async_track_time_interval(
                self._hass, self.async_refresh_modbus_data, self._scan_interval
            )
        self._sensors.append(update_callback)

    @callback
    def async_remove_my_modbus_sensor(self, update_callback) -> None:
        if update_callback in self._sensors:
            self._sensors.remove(update_callback)
        if not self._sensors and self._unsub:
            self._unsub()
            self._unsub = None
            # A write just before unload leaves its debounced refresh pending.
            if self._pending_refresh is not None:
                self._pending_refresh()
                self._pending_refresh = None
            self._cancel_verify()
            # Hand the socket close to an executor: it acquires the same lock a
            # poll in flight may hold, which would stall the event loop.
            self._hass.async_add_executor_job(self.close)

    @property
    def is_brine(self) -> bool:
        return self.water_circuit == WATER_CIRCUIT_BRINE

    @property
    def has_display(self) -> bool:
        return self._has_display

    def close(self) -> None:
        with self._lock:
            self._client.close()

    def shutdown(self) -> None:
        """Close the socket during unload (runs in an executor, not the loop)."""
        self.close()
