"""Reading the unit: the poll, the block plan, decoding."""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional, Tuple

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pymodbus.client import ModbusTcpClient

from .const import (
    C_DT_INT16,
    C_INSTALLER_LAST_READ,
    C_REG_TYPE_INPUT_REGISTERS,
    C_REMOTE_CONTACT_CLOSED,
    ENTITIES_DICT,
    INSTALLER_KEYS,
    INSTALLER_LOGIC_KEYS,
    get_entity_bitmask,
    get_entity_factor,
    get_entity_reg,
    get_entity_select,
    get_entity_switch,
    get_entity_type,
    is_entity_select,
    is_entity_switch,
)
from .hub_const import C_MAX_BLOCK, C_MAX_GAP, is_probe_sentinel

_LOGGER = logging.getLogger(__name__)

# A single-register read slower than this does not prove the link is fine
# (the client timeout is 3 s; a healthy gateway answers in well under 1 s).
C_PROBE_MAX_SECONDS = 1.5


def _build_blocks(
    addresses: List[int],
    foreign: frozenset[int] = frozenset(),
    max_block: int = C_MAX_BLOCK,
) -> List[Tuple[int, int]]:
    """Group sorted addresses into (start, count) blocks for block reads.

    Adjacent addresses (gap <= C_MAX_GAP) are merged; each block is capped at
    ``max_block`` registers (C_MAX_BLOCK unless the hub learned a lower limit).

    ``foreign`` holds the addresses a block is never allowed to span: those of
    the *other* function code (reading e.g. holding register 1105 with FC 04
    can return ILLEGAL DATA ADDRESS, which would fail the whole block) and
    those of keys not being read now (the poll leaves the installer menu out).
    """
    addresses = sorted({a for a in addresses if a is not None})
    if not addresses:
        return []
    blocks: List[Tuple[int, int]] = []
    start = prev = addresses[0]
    for addr in addresses[1:]:
        fits = addr - prev <= C_MAX_GAP and addr - start + 1 <= max_block
        spans_foreign = any(a in foreign for a in range(prev + 1, addr))
        if fits and not spans_foreign:
            prev = addr
        else:
            blocks.append((start, prev - start + 1))
            start = prev = addr
    blocks.append((start, prev - start + 1))
    return blocks


class PollingMixin:
    """Part of ``HrdsModbusHub`` (hub.py), which sets the attributes."""

    @property
    def installer_keys_to_read(self) -> frozenset[str]:
        """Installer registers read at setup and on refresh."""
        return INSTALLER_KEYS if self.installer_enabled else INSTALLER_LOGIC_KEYS

    async def async_refresh_modbus_data(self, _now=None) -> None:
        if not self._sensors:
            return
        # Before the read cycle, so the water check it computes is current
        # (also catches a sensor that went silent: no event marks it stale).
        self.update_brine_guard()
        await self._hass.async_add_executor_job(self._do_read_cycle)
        # Notify on failure too - that is what moves entities to `unavailable`.
        for cb in self._sensors:
            cb()

    def _do_read_cycle(self) -> bool:
        with self._lock:
            if not self._client.connect():
                _LOGGER.warning("Modbus connect to HRDS+ failed")
                self._poll_failed()
                return False
            try:
                raw = self._read_keys_locked(self._poll_keys)
                if raw is not None:
                    self._decode_all(*raw, self._poll_keys)
                    # Judged on this cycle's read-back, so a setting is only
                    # written when the unit really lost it; then read again so
                    # the entities and the setup check show the result now.
                    if self._sync_required_settings_locked():
                        raw = self._read_keys_locked(self._poll_keys)
                        if raw is not None:
                            self._decode_all(*raw, self._poll_keys)
            finally:
                self._client.close()

        if raw is None:
            self._poll_failed()
            return False
        self._poll_time = time.monotonic()
        self._compute_derived()
        self.last_update_success = True
        return True

    def _poll_failed(self) -> None:
        """Nothing is known since the last poll: the evaporator check starts over."""
        self.last_update_success = False
        self._poll_time = None
        self._evaporator_run_since = None
        self._evaporator_warm_since = None

    def _do_read_keys(self, keys: frozenset[str]) -> bool:
        """Read just these entity keys (installer menu, a write read-back)."""
        with self._lock:
            if not self._client.connect():
                _LOGGER.warning("Modbus connect to HRDS+ failed")
                return False
            try:
                raw = self._read_keys_locked(keys)
            finally:
                self._client.close()
        if raw is None:
            return False
        self._decode_all(*raw, keys)
        return True

    def _do_read_installer(self) -> bool:
        if not self._do_read_keys(self.installer_keys_to_read):
            _LOGGER.warning("Reading the installer parameters failed")
            return False
        if self.installer_enabled:
            self.data[C_INSTALLER_LAST_READ] = dt_util.utcnow()
        self._compute_derived()
        return True

    async def async_refresh_installer(self) -> None:
        """Read the installer parameters now (the refresh button)."""
        ok = await self._hass.async_add_executor_job(self._do_read_installer)
        for cb in self._sensors:
            cb()
        if not ok:
            raise HomeAssistantError("Reading the installer parameters failed")

    def _read_keys_locked(
        self, keys: frozenset[str]
    ) -> Optional[Tuple[Dict[int, int], Dict[int, int]]]:
        """(input, holding) {address: raw} for these keys, or None on a link failure."""
        wanted: Dict[str, set[int]] = {"input": set(), "holding": set()}
        for key in keys:
            props = ENTITIES_DICT[key]
            fc = (
                "input"
                if get_entity_type(props) == C_REG_TYPE_INPUT_REGISTERS
                else "holding"
            )
            wanted[fc].add(get_entity_reg(props)[0])
        raw_input = self._read_blocks("input", wanted["input"])
        if raw_input is None:
            return None
        raw_holding = self._read_blocks("holding", wanted["holding"])
        if raw_holding is None:
            return None
        return raw_input, raw_holding

    def _read(self, fc: str, address: int, count: int):
        """One block read: the reply, or None if the link failed.

        A Modbus exception reply is a real answer and is returned as is. No
        answer, or one that does not have ``count`` registers, means the link
        failed; the connection is then dropped, because pymodbus would hand a
        late answer still on the socket to the *next* request and every
        following block would decode another block's registers.
        """
        try:
            if fc == "input":
                resp = self._client.read_input_registers(
                    address=address, count=count, device_id=self._hostid
                )
            else:
                resp = self._client.read_holding_registers(
                    address=address, count=count, device_id=self._hostid
                )
        except Exception as exc:  # noqa: BLE001 - any failure is a link failure
            _LOGGER.debug("Read of %s %s+%s raised: %r", fc, address, count, exc)
            resp = None
        if resp is not None and (
            resp.isError() or len(getattr(resp, "registers", None) or ()) == count
        ):
            return resp
        self._client.close()
        return None

    def _read_blocks(self, fc: str, addresses: set[int]) -> Optional[Dict[int, int]]:
        """Read these addresses of a register type into an {address: raw} map."""
        # A block never spans an address that is not being read now: one of
        # the other function code, or one of another group (the regular poll
        # must not touch the installer menu, nor the installer read the rest).
        foreign = (
            self._all_addrs["holding" if fc == "input" else "input"]
            | self._all_addrs[fc]
        ) - addresses
        values: Dict[int, int] = {}
        blocks = _build_blocks(list(addresses), foreign, self._max_block)
        index = 0
        while index < len(blocks):
            start, count = blocks[index]
            index += 1
            resp = self._read(fc, start, count)
            if resp is None and self._shrink_blocks(fc, start, count):
                # Carry on from this block with the smaller blocks.
                remaining = [a for a in addresses if a >= start]
                blocks = _build_blocks(remaining, foreign, self._max_block)
                index = 0
                continue
            if resp is None:
                _LOGGER.warning(
                    "No valid reply to Modbus block read (%s @ %s+%s)",
                    fc,
                    start,
                    count,
                )
                return None
            if resp.isError():
                _LOGGER.warning(
                    "Modbus block read rejected (%s @ %s+%s); retrying individually",
                    fc,
                    start,
                    count,
                )
                if not self._read_block_individually(values, start, count, fc):
                    return None
                continue
            for offset, reg in enumerate(resp.registers):
                values[start + offset] = reg
        return values

    def _shrink_blocks(self, fc: str, start: int, count: int) -> bool:
        """After a block got no reply: was it the size? If so, plan smaller.

        Some RS-485 gateways (or the unit) silently drop requests above some
        register count. A single register answering at the same address tells
        that apart from a dead link; then the cap is halved for every block and
        kept, so the timeout is paid once, not on every poll.

        The probe must answer promptly: on a slow link pymodbus' own retry
        accepts the late answer to its first attempt, which would make a slow
        gateway look like a size limit and shrink the blocks to nothing.
        """
        if count <= 1 or not self._client.connect():
            return False
        started = time.monotonic()
        if self._read(fc, start, 1) is None:
            return False  # the link is down, not the request too large
        if time.monotonic() - started > C_PROBE_MAX_SECONDS:
            self._client.close()  # a late answer may still be on its way
            return False
        self._max_block = max(1, min(self._max_block, count) // 2)
        _LOGGER.warning(
            "No reply to a %s-register Modbus read (%s @ %s) but a single register "
            "answers; reading at most %s registers per request from now on",
            count,
            fc,
            start,
            self._max_block,
        )
        return True

    def _read_block_individually(
        self, values: Dict[int, int], start: int, count: int, fc: str
    ) -> bool:
        """Re-read a rejected block one register at a time.

        Drops only the addresses the device rejects, so a single bad address
        cannot take out every entity in the integration. Returns False if the
        link fails or the whole range is rejected.
        """
        any_ok = False
        for addr in range(start, start + count):
            resp = self._read(fc, addr, 1)
            if resp is None:
                return False
            if resp.isError():
                continue
            values[addr] = resp.registers[0]
            any_ok = True
        if not any_ok:
            _LOGGER.error(
                "Modbus read failed for every register in %s block %s", fc, start
            )
        return any_ok

    def _decode_all(
        self,
        raw_input: Dict[int, int],
        raw_holding: Dict[int, int],
        keys: frozenset[str],
    ) -> None:
        for key in keys:
            props = ENTITIES_DICT[key]
            reg, dt = get_entity_reg(props)
            source = (
                raw_input
                if get_entity_type(props) == C_REG_TYPE_INPUT_REGISTERS
                else raw_holding
            )
            if key == C_REMOTE_CONTACT_CLOSED:
                self._packed_di1 = source.get(reg)
            if reg not in source:
                # The device stopped answering for this one address (the block
                # fell back to per-register reads). Drop the old reading so the
                # entity goes unavailable instead of showing it forever.
                self.data.pop(key, None)
                continue
            raw = ModbusTcpClient.convert_from_registers(
                registers=[source[reg]], data_type=dt
            )
            if is_entity_switch(props):
                bitmask = get_entity_bitmask(props)
                if bitmask is not None:
                    # Bit-field register: extract the specific bit.
                    bit_val = bool((raw >> bitmask) & 1)
                    if props.get("BITMASK_INVERT", False):
                        bit_val = not bit_val
                    self.data[key] = "on" if bit_val else "off"
                else:
                    off_v = (get_entity_switch(props) or {}).get("off", 0)
                    self.data[key] = "off" if raw == off_v else "on"
            elif is_entity_select(props):
                # An unmapped raw value decodes to None. Emitting "unknown_<raw>"
                # would not be in the entity's `options` and HA raises on write.
                decoded = (get_entity_select(props) or {}).get(raw)
                if decoded is None:
                    _LOGGER.warning(
                        "Register %s (%s) returned unmapped value %s", reg, key, raw
                    )
                self.data[key] = decoded
            elif dt == C_DT_INT16 and is_probe_sentinel(source[reg]):
                # An unwired/failed analog input: not a reading. Keep the key so
                # the entity is available but has no value (unknown), rather
                # than reporting about -3276 degC.
                self.data[key] = None
            else:
                self.data[key] = float(raw) * get_entity_factor(props)
        self._apply_pending(keys)
