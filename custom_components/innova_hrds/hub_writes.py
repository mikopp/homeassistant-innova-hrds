"""Every write to the unit, and the commands it has not confirmed yet."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later
from pymodbus.client import ModbusTcpClient

from .const import (
    C_DEHUMIDIFY,
    C_EVAPORATOR_COOLING,
    C_EVAPORATOR_DEHUMIDIFY,
    C_FORCE_DEHUM_IN_COOLING,
    C_INTEGRATION_AVAILABLE,
    C_INTEGRATION_REQUEST,
    EVAPORATOR_SETPOINT_RANGES,
    INSTALLER_KEYS,
    get_entity_factor,
    get_entity_props,
    get_entity_reg,
    get_entity_select,
    is_entity_readonly,
    is_entity_select,
    is_entity_switch,
)
from .hub_const import (
    HEADLESS_SETTINGS,
    PENDING_KEYS,
    PENDING_RECHECK_SECONDS,
    REQUIRED_SETTING_MAX_WRITES,
)
from .installer_params import installer_key

_LOGGER = logging.getLogger(__name__)


class WritesMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    @callback
    def async_schedule_refresh(self, delay: float = 1.5) -> None:
        """Debounced refresh after a write.

        Gives the unit a moment to mirror the command into its status registers
        and coalesces the several writes of one HVAC mode change into a single
        poll instead of one full cycle per register.
        """
        if self._pending_refresh is not None:
            self._pending_refresh()

        async def _run(_now) -> None:
            self._pending_refresh = None
            await self.async_refresh_modbus_data()

        self._pending_refresh = async_call_later(self._hass, delay, _run)

    def _cancel_verify(self) -> None:
        for cancel in self._verify_handles:
            cancel()
        self._verify_handles = []
        with self._pending_lock:
            self._pending.clear()

    @callback
    def async_schedule_verify(self) -> None:
        """Re-read the pending request registers, and give up after the last."""
        for cancel in self._verify_handles:
            cancel()
        self._verify_handles = []
        last = len(PENDING_RECHECK_SECONDS) - 1
        for i, delay in enumerate(PENDING_RECHECK_SECONDS):

            async def _run(_now, final: bool = i == last) -> None:
                await self._async_verify_pending(final)

            self._verify_handles.append(async_call_later(self._hass, delay, _run))

    async def _async_verify_pending(self, final: bool) -> None:
        with self._pending_lock:
            keys = frozenset(self._pending)
        if not keys:
            return
        # Only the pending registers: a full cycle is ~30 reads on the gateway.
        await self._hass.async_add_executor_job(self._do_read_keys, keys)
        if final:
            self._expire_pending(keys)
        self._compute_derived()
        for cb in self._sensors:
            cb()

    def _apply_pending(self, keys: frozenset[str]) -> None:
        """Keep the commanded value until the unit's read-back agrees with it.

        Called with the registers just decoded into ``self.data``.
        """
        with self._pending_lock:
            for key in keys & self._pending.keys():
                wanted, since, _ = self._pending[key]
                actual = self.data.get(key)
                if actual == wanted:
                    del self._pending[key]
                    _LOGGER.debug(
                        "HRDS+ confirmed %s=%s after %.1f s",
                        key,
                        wanted,
                        time.monotonic() - since,
                    )
                else:
                    self._pending[key] = (wanted, since, actual)
                    self.data[key] = wanted

    def _expire_pending(self, keys: frozenset[str]) -> None:
        """The last re-read is done: what the unit reports stands."""
        with self._pending_lock:
            for key in keys & self._pending.keys():
                wanted, _since, actual = self._pending.pop(key)
                _LOGGER.warning(
                    "HRDS+ did not confirm %s=%s within %s s; showing the unit's "
                    "value (%s)",
                    key,
                    wanted,
                    PENDING_RECHECK_SECONDS[-1],
                    actual,
                )
                if actual is None and key not in INSTALLER_KEYS:
                    self.data.pop(key, None)
                else:
                    self.data[key] = actual

    def _required_settings(self) -> list[tuple[str, str, int]]:
        """(entity key, decoded value, raw value) the unit must hold for us.

        Only the headless settings: the Modbus enables are the user's
        (MODBUS_ENABLE_FOR), never written by the integration on its own.
        """
        if self._has_display:
            return []
        return [
            (key, decoded, raw) for key, (decoded, raw) in HEADLESS_SETTINGS.items()
        ]

    def _sync_required_settings_locked(self) -> bool:
        """Keep PH01/HA00 at 0 on a unit without a display.

        Driven by the polled read-back rather than a one-shot flag, so a setting
        changed elsewhere (at a display, by a factory reset) is repaired. The
        unit keeps both across a power cycle (UNIT_BEHAVIOUR.md 4.5), so in
        steady state nothing is written: only when the read-back differs (the
        parameters are in EEPROM, ADR-0023). A register that was not read is
        left alone, and a setting the unit does not keep is given up after
        REQUIRED_SETTING_MAX_WRITES polls.
        Returns True if anything was written.

        Note this deliberately overrides the matching switch/select: without a
        display, PH01 must be 0 (else the unit stays OFF-by-display) and HA00
        must be 0 (else it waits for room T/H from a display that is not there).
        """
        written = False
        for key, expected, raw in self._required_settings():
            if key not in self.data:
                continue  # not read this cycle: no reason to write
            if self.data[key] == expected:
                self._required_writes.pop(key, None)
                continue
            attempts = self._required_writes.get(key, 0)
            if attempts >= REQUIRED_SETTING_MAX_WRITES:
                continue
            self._required_writes[key] = attempts + 1
            if attempts + 1 == REQUIRED_SETTING_MAX_WRITES:
                _LOGGER.error(
                    "The unit did not keep required setting %s after %s writes; "
                    "not writing it again until it reads back as %s or the "
                    "integration is reloaded",
                    key,
                    REQUIRED_SETTING_MAX_WRITES,
                    expected,
                )
            reg, _dt = get_entity_reg(get_entity_props(key))
            written = True
            try:
                resp = self._client.write_register(
                    address=reg, value=raw, device_id=self._hostid
                )
            except Exception as exc:  # noqa: BLE001 - retried next cycle
                _LOGGER.warning("Could not set required setting %s: %r", key, exc)
                continue
            if resp is not None and resp.isError():
                _LOGGER.warning(
                    "Device rejected required setting %s (register %s): %s",
                    key,
                    reg,
                    resp,
                )
            else:
                _LOGGER.info(
                    "Set required setting %s (register %s) to %s", key, reg, raw
                )
        return written

    def _evaporator_setpoint_for(self, entity_key: str, raw: int) -> Optional[float]:
        """The PU11 (°C) this request needs, or None to leave PU11 alone (ADR-0045).

        Judged on the requests as they are once this one is on. PU11 only
        matters while the compressor runs: not for INT alone in winter, nor in
        summer when INT does not raise DEU (PU05 off).
        """
        if (
            not self.evaporator_setpoint_per_request
            or not raw
            or entity_key not in (C_DEHUMIDIFY, C_INTEGRATION_REQUEST)
        ):
            return None
        dehumidify = entity_key == C_DEHUMIDIFY or self.request_active(C_DEHUMIDIFY)
        integration = entity_key == C_INTEGRATION_REQUEST or (
            self.request_active(C_INTEGRATION_REQUEST)
            and self.data.get(C_INTEGRATION_AVAILABLE) != "off"
        )
        cooling = integration and self.active_season == "summer"
        if not dehumidify and not (
            cooling and self.data.get(C_FORCE_DEHUM_IN_COOLING) != "off"
        ):
            return None
        setting = C_EVAPORATOR_COOLING if cooling else C_EVAPORATOR_DEHUMIDIFY
        value = getattr(self, setting)
        allowed = EVAPORATOR_SETPOINT_RANGES[setting]
        if allowed.low <= value <= allowed.high:  # False for NaN too
            return value
        _LOGGER.warning(
            "%s is %s, outside %s to %s °C; using the default %s °C",
            setting,
            value,
            allowed.low,
            allowed.high,
            allowed.default,
        )
        return allowed.default

    async def _prepare_evaporator(self, entity_key: str, raw: int) -> None:
        """Set PU11 to what this request needs; a failure never stops the request."""
        setpoint = self._evaporator_setpoint_for(entity_key, raw)
        if setpoint is None:
            return
        pu11 = installer_key("PU11")
        with self._pending_lock:
            pending = self._pending.get(pu11)
        if pending is not None and round(pending[0], 1) == round(setpoint, 1):
            return  # written a moment ago, not read back yet
        try:
            await self.write_entity_value(pu11, setpoint, must_read=True)
        except Exception as err:  # noqa: BLE001 - the request matters more
            # What PU11 holds now is not certain: unknown rather than stale.
            with self._pending_lock:
                self._pending.pop(pu11, None)
            self.data[pu11] = None
            _LOGGER.warning(
                "Could not set the evaporator setpoint (PU11) to %s °C; "
                "sending %s anyway: %s",
                setpoint,
                entity_key,
                err,
            )
        # That took a moment (many seconds on a bad link): judge the guards again.
        self.check_write_allowed(entity_key, raw)

    async def write_entity_value(
        self, entity_key: str, value: Any, must_read: bool = False
    ) -> None:
        """Encode and write a single entity's value, then refresh.

        With ``must_read`` (PU11 with a request), a register that cannot be read
        is not written, and the value is pending until the unit reads it back.
        """
        if entity_key in (C_DEHUMIDIFY, C_INTEGRATION_REQUEST):
            async with self._request_lock:
                await self._write_entity_value(entity_key, value, must_read)
        else:
            await self._write_entity_value(entity_key, value, must_read)

    async def _write_entity_value(
        self, entity_key: str, value: Any, must_read: bool
    ) -> None:
        props = get_entity_props(entity_key)
        if is_entity_readonly(props):
            raise ServiceValidationError(f"Register {entity_key} is read-only")
        reg, dt = get_entity_reg(props)

        if is_entity_switch(props):
            raw = self._encode_switch(value)
        elif is_entity_select(props):
            raw = self._encode_select(props, value)
        else:
            faktor = get_entity_factor(props)
            raw = round(float(value) / faktor) if faktor else round(float(value))

        self.check_write_allowed(entity_key, raw)
        await self._prepare_evaporator(entity_key, raw)

        words = ModbusTcpClient.convert_to_registers(value=int(raw), data_type=dt)
        # A pending request's register may still lag behind the last command,
        # so its read-back cannot tell whether this write is needed.
        with self._pending_lock:
            if entity_key in INSTALLER_KEYS and not must_read:
                # Set by the user: no longer waiting for what a request wrote.
                self._pending.pop(entity_key, None)
            compare = entity_key not in self._pending
            if must_read:
                # Before the write, so that a cancelled call is verified as well.
                # Scaled like a read-back, which it is compared with.
                wanted = raw * (get_entity_factor(props) or 1)
                previous = self.data.get(entity_key)
                self._pending[entity_key] = (wanted, time.monotonic(), previous)
                self.data[entity_key] = wanted
        if must_read:
            self.async_schedule_verify()
        ok = await self._hass.async_add_executor_job(
            self._write_registers, reg, words, compare, must_read
        )
        if not ok:
            message = f"Modbus write to {entity_key} (register {reg}) failed."
            if entity_key not in INSTALLER_KEYS:
                message += (
                    " If this persists, check that the PH02/PH27/PH28 enables are set."
                )
            raise HomeAssistantError(message)
        if entity_key in INSTALLER_KEYS:
            # Not in the regular poll: read back just this one register.
            await self._hass.async_add_executor_job(
                self._do_read_keys, frozenset({entity_key})
            )
            self._compute_derived()
            for cb in self._sensors:
                cb()
            return
        if entity_key in PENDING_KEYS:
            # Show the command now; the unit may take a while to mirror it.
            wanted = "on" if raw else "off"
            with self._pending_lock:
                self._pending[entity_key] = (
                    wanted,
                    time.monotonic(),
                    self.data.get(entity_key),
                )
            self.data[entity_key] = wanted
            self._compute_derived()
            for cb in self._sensors:
                cb()
            self.async_schedule_verify()
        # Debounced: the unit needs a moment to mirror a command into its status
        # registers, and one HVAC mode change issues several writes.
        self.async_schedule_refresh()

    async def setter_function_callback(self, entity, value) -> None:
        await self.write_entity_value(entity.entity_description.key, value)

    @staticmethod
    def _encode_switch(value: Any) -> int:
        if isinstance(value, str):
            return 0 if value.strip().lower() in {"off", "0", "false", "no"} else 1
        return 1 if bool(value) else 0

    @staticmethod
    def _encode_select(props: Dict[str, Any], value: Any) -> int:
        values = get_entity_select(props) or {}
        inv = {str(v): k for k, v in values.items()}
        if isinstance(value, str) and value in inv:
            return int(inv[value])
        return int(value)

    def _write_registers(
        self, base_reg: int, words, compare: bool = True, must_read: bool = False
    ) -> bool:
        """Write one or more registers. Returns True only if every write took.

        With ``compare``, the registers are read first and nothing is written
        if they already hold ``words``: the unit's parameters live in EEPROM,
        and a service called again with the same value (an automation, a
        repeated mode change) must not wear it. If that read fails they are
        written all the same, unless ``must_read``.
        """
        words = [int(word) & 0xFFFF for word in words]
        with self._lock:
            if not self._client.connect():
                _LOGGER.warning("Modbus connect failed during write")
                return False
            try:
                if compare:
                    resp = self._read("holding", base_reg, len(words))
                    if resp is not None and not resp.isError():
                        if list(resp.registers) == words:
                            _LOGGER.debug(
                                "Register %s already holds %s; not written",
                                base_reg,
                                words,
                            )
                            return True
                    elif must_read:
                        _LOGGER.debug("Register %s not readable; not written", base_reg)
                        return False
                    elif resp is None and not self._client.connect():
                        _LOGGER.warning("Modbus connect failed during write")
                        return False
                for offset, word in enumerate(words):
                    try:
                        resp = self._client.write_register(
                            address=base_reg + offset,
                            value=word,
                            device_id=self._hostid,
                        )
                    except Exception as exc:  # noqa: BLE001 - reported to caller
                        _LOGGER.error(
                            "Write to register %s raised: %r", base_reg + offset, exc
                        )
                        return False
                    if resp is not None and resp.isError():
                        _LOGGER.error(
                            "Write to register %s failed: %s", base_reg + offset, resp
                        )
                        return False
            finally:
                self._client.close()
        return True
