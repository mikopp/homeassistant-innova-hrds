"""Black-box scenarios of PU11 per request, written from the plan, not the code.

Only entities, services and the simulated unit are used: no hub attribute is
read or set, nothing of the integration is patched (except its clock, for the
ten minutes of the water check). The rules are ADR-0045.
"""

from __future__ import annotations

import asyncio
import logging
import time
from types import SimpleNamespace

import pytest
from homeassistant.core import State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import mock_restore_cache_with_extra_data

from tests.sim import HrdsDevice, HrdsSimServer
from tests.sim import registers as R

from .conftest import add_entry, allow_operation, set_hvac_mode

PU11, DEU, INT = R.PU11_EVAPORATOR_SETPOINT, R.DEU_REQUEST, R.INT_REQUEST
SWITCH = "evaporator_setpoint_per_request"
DRY_AT = "evaporator_setpoint_dehumidify"
COOL_AT = "evaporator_setpoint_cooling"
WINTER = [{"allow_winter_heating": True}]


def log(s) -> list[tuple[int, int]]:
    """PU11, DEU and INT writes in order, then forgotten."""
    out = [(w.address, w.value) for w in s.device.write_log]
    s.device.clear_write_log()
    return [w for w in out if w[0] in (PU11, DEU, INT)]


async def on(s, key):
    await s.service("switch", "turn_on", key)


async def off(s, key):
    await s.service("switch", "turn_off", key)


async def number(s, key, value):
    await s.service("number", "set_value", key, value=value)


async def prepare(s, clock):
    """Full control, unit switched on, feature on, log empty."""
    await allow_operation(s)
    await on(s, "unit_on_off")
    await on(s, SWITCH)
    await clock.settle()
    assert s.device.input[R.UNIT_STATUS] == 5
    s.device.clear_write_log()


@pytest.fixture
async def s(setup, clock):
    await prepare(setup, clock)
    return setup


def on_unit(s, address, raw):
    s.device.set_holding(address, raw)


async def winter(s, clock):
    await s.service("select", "select_option", "season", option="winter")
    await clock.settle()
    assert s.device.input[R.SEASON_READBACK] == 1
    s.device.clear_write_log()


def warnings(caplog) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.levelno == logging.WARNING and "innova_hrds" in r.name
    ]


# --- the value -----------------------------------------------------------------
@pytest.mark.parametrize(
    ("setting", "value", "key", "request_reg"),
    [
        (COOL_AT, 8.0, "integration_request", INT),
        (COOL_AT, 8.7, "integration_request", INT),
        (COOL_AT, 12.0, "integration_request", INT),
        (DRY_AT, 5.0, "dehumidify", DEU),
        (DRY_AT, 8.7, "dehumidify", DEU),
        (DRY_AT, 10.0, "dehumidify", DEU),
    ],
)
async def test_user_setting_reaches_the_unit(
    s, clock, caplog, setting, value, key, request_reg
):
    """Both ends of each range are valid: written as set, no warning."""
    on_unit(s, PU11, 77)
    await number(s, setting, value)
    assert log(s) == []
    caplog.clear()
    await on(s, key)
    assert log(s) == [(PU11, round(value * 10)), (request_reg, 1)]
    await clock.advance(30)  # past the last re-read: confirmed, no warning
    assert warnings(caplog) == []
    assert s.device.input[R.COMPRESSOR_STATUS] == 4
    await on(s, key)
    await clock.settle()
    assert [w for w in log(s) if w[0] == PU11] == []


async def test_changed_setting_waits_for_the_next_request(s, clock):
    await set_hvac_mode(s, clock, "cool")
    assert log(s)[0] == (PU11, 110)
    await number(s, COOL_AT, 9.0)
    await number(s, DRY_AT, 7.0)
    await clock.poll()
    assert log(s) == []
    await on(s, "integration_request")
    assert log(s)[0] == (PU11, 90)
    await clock.settle()


# --- which request -------------------------------------------------------------
@pytest.mark.parametrize("entry_options", WINTER)
async def test_int_added_to_dehumidifying_in_winter(s, clock):
    await winter(s, clock)
    await on(s, "dehumidify")
    log(s)
    on_unit(s, PU11, 110)
    await on(s, "integration_request")
    assert log(s) == [(PU11, 60), (INT, 1)]
    await clock.settle()


@pytest.mark.parametrize("entry_options", WINTER)
async def test_heat_dry_heat_in_winter(s, clock):
    await winter(s, clock)
    on_unit(s, PU11, 110)
    await set_hvac_mode(s, clock, "heat")
    assert log(s) == [(INT, 1)]
    await set_hvac_mode(s, clock, "dry")
    assert log(s) == [(INT, 0), (PU11, 60), (DEU, 1)]
    on_unit(s, PU11, 77)
    await set_hvac_mode(s, clock, "heat")
    assert log(s) == [(DEU, 0), (INT, 1)]
    await set_hvac_mode(s, clock, "off")
    assert log(s) == [(INT, 0)]


async def test_pu05_off_dehumidify_first_then_int(s, clock):
    on_unit(s, R.PU05_DEHUM_IN_COOLING, 0)
    on_unit(s, PU11, 110)
    await clock.poll()
    await on(s, "dehumidify")
    assert log(s) == [(PU11, 60), (DEU, 1)]
    await on(s, "integration_request")
    assert log(s) == [(PU11, 110), (INT, 1)]
    await clock.settle()


async def test_cool_refused_without_the_compressor_writes_no_pu11(s, clock):
    """PH28 and PU05 off: Cool is refused (#150), PU11 included."""
    await off(s, "enable_dehumidify_bms")
    on_unit(s, R.PU05_DEHUM_IN_COOLING, 0)
    on_unit(s, PU11, 77)
    await clock.settle()
    log(s)
    with pytest.raises(ServiceValidationError, match="PH28"):
        await set_hvac_mode(s, clock, "cool")
    assert log(s) == []


async def test_pu05_off_cool_mode_writes_pu11_once(s, clock):
    """Whatever Cool raises: one PU11 write at most, before the compressor."""
    on_unit(s, R.PU05_DEHUM_IN_COOLING, 0)
    await clock.poll()
    await set_hvac_mode(s, clock, "cool")
    writes = log(s)
    if (DEU, 1) in writes:
        assert writes == [(INT, 1), (PU11, 110), (DEU, 1)]
    else:
        assert writes == [(INT, 1)]


@pytest.mark.parametrize("first", ["dehumidify", "integration_request"])
async def test_two_requests_at_once_write_pu11_once(s, clock, first):
    on_unit(s, PU11, 110)
    keys = sorted(("dehumidify", "integration_request"), key=lambda k: k != first)
    await asyncio.gather(*(on(s, k) for k in keys))
    assert s.device.holding[PU11] == 110
    # DEU alone for a moment may legitimately need 6.0 first.
    assert len([w for w in log(s) if w[0] == PU11]) in (0, 2)
    await clock.settle()


# --- nothing else ---------------------------------------------------------------
# --- refused --------------------------------------------------------------------
@pytest.mark.parametrize(
    ("enable", "key"),
    [
        ("enable_dehumidify_bms", "dehumidify"),
        ("enable_integration_bms", "integration_request"),
    ],
)
async def test_missing_enable_refuses_before_pu11(s, clock, enable, key):
    await off(s, enable)
    await clock.settle()
    on_unit(s, PU11, 77)
    log(s)
    with pytest.raises(ServiceValidationError):
        await on(s, key)
    assert log(s) == []


@pytest.mark.parametrize("entry_options", [{"allow_winter_heating": False}])
async def test_winter_int_refused_beside_dehumidify(s, clock):
    """With DEU on, an accepted INT would write PU11, so a write would show."""
    await winter(s, clock)
    await on(s, "dehumidify")
    on_unit(s, PU11, 77)
    await clock.settle()
    log(s)
    with pytest.raises(ServiceValidationError):
        await on(s, "integration_request")
    assert log(s) == []


@pytest.mark.parametrize(
    "entry_options",
    [{"water_circuit": "brine", "brine_temperature_entity": "sensor.brine"}],
)
@pytest.mark.parametrize("how", ["switch", "climate"])
async def test_brine_guard_refuses_before_pu11(hass, setup, clock, how):
    hass.states.async_set("sensor.brine", "6.5", {"unit_of_measurement": "°C"})
    await allow_operation(setup)
    await on(setup, SWITCH)
    await clock.settle()
    on_unit(setup, PU11, 77)
    log(setup)
    with pytest.raises(ServiceValidationError):
        if how == "switch":
            await on(setup, "integration_request")
        else:
            await set_hvac_mode(setup, clock, "cool")
    assert log(setup) == []


# --- failures ---------------------------------------------------------------------
@pytest.mark.parametrize("fault", ["illegal_addresses", "reject_writes"])
@pytest.mark.parametrize("mode", ["dry", "cool"])
async def test_failure_in_a_climate_mode(s, clock, caplog, fault, mode):
    on_unit(s, PU11, 77)
    getattr(s.sim, fault).add(PU11)
    await set_hvac_mode(s, clock, mode)
    writes = log(s)
    assert (DEU if mode == "dry" else INT, 1) in writes
    assert PU11 not in [a for a, _ in writes]
    assert s.device.holding[PU11] == 77
    assert warnings(caplog)
    assert s.state("climate", "hrds_climate").state == mode


class HookedServer(HrdsSimServer):
    """Runs ``hook(is_write)`` when a request for PU11 alone arrives.

    True from the hook: the request is never answered.
    """

    hook = None

    async def _action(self, fc, start, address, count, registers, values):
        if self.hook and address == PU11:
            if await self.hook(values is not None):
                await self._stall(60)
                return 4
        return await super()._action(fc, start, address, count, registers, values)


@pytest.fixture
async def hooked(hass, clock):
    server = HookedServer(HrdsDevice())
    await server.start()
    s = await add_entry(hass, server)
    await prepare(s, clock)
    yield s
    server.hook = None
    await hass.config_entries.async_unload(s.entry.entry_id)
    await hass.async_block_till_done()
    await server.stop()


async def test_no_answer_to_the_read(hooked, clock, caplog):
    s = hooked
    on_unit(s, PU11, 77)
    seen = []

    async def silent(is_write):
        seen.append(is_write)
        return True

    s.sim.hook = silent
    await on(s, "integration_request")
    assert log(s) == [(INT, 1)]
    assert seen and not any(seen), "read only, never written"
    assert warnings(caplog)
    s.sim.hook = None
    await clock.settle()


@pytest.mark.parametrize("key", ["dehumidify", "integration_request"])
async def test_gate_closed_by_the_user_during_the_pu11_write(hooked, clock, key):
    s = hooked
    on_unit(s, PU11, 77)
    closed = []

    async def close_gate(is_write):
        if is_write and not closed:
            closed.append(True)
            await asyncio.wait_for(off(s, "operation_allowed"), 2)
        return False

    s.sim.hook = close_gate
    with pytest.raises(HomeAssistantError):
        await on(s, key)
    assert closed
    assert log(s) == [(PU11, 60 if key == "dehumidify" else 110)]
    await clock.settle()


# --- stored values ----------------------------------------------------------------
@pytest.mark.parametrize("own", [True, False])
async def test_stored_outside_the_range_then_a_request(hass, sim, clock, caplog, own):
    """The whole user path: restored from storage, then requested."""
    s = await add_entry(hass, sim)
    await prepare(s, clock)
    owner = s.entry.entry_id if own else "another"
    stored = [
        (
            State(s.entity_id(domain, key), str(value)),
            {"unique_id": f"{owner}-{key}", "value": value},
        )
        for domain, key, value in (
            ("switch", SWITCH, True),
            ("number", DRY_AT, 2.0),
            ("number", COOL_AT, 20.0),
        )
    ]
    gate = f"{s.entry.entry_id}-operation_allowed"
    stored.append(
        (State(s.entity_id("switch", "operation_allowed"), "on"), {"unique_id": gate})
    )
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    mock_restore_cache_with_extra_data(hass, stored)
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()
    on_unit(s, PU11, 77)
    log(s)
    caplog.clear()
    await on(s, "dehumidify")
    await on(s, "integration_request")
    if own:
        assert log(s) == [(PU11, 60), (DEU, 1), (PU11, 110), (INT, 1)]
        assert len(warnings(caplog)) >= 2
    else:
        assert log(s) == [(DEU, 1), (INT, 1)]
    await clock.settle()
    await hass.config_entries.async_unload(s.entry.entry_id)


# --- read-back and water check ------------------------------------------------------
@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_installer_number_shows_the_written_value(s, clock):
    assert float(s.state("number", "inst_pu11").state) == 6.0
    await set_hvac_mode(s, clock, "cool")
    assert float(s.state("number", "inst_pu11").state) == 11.0
    # By hand, then the next request overwrites it.
    await number(s, "inst_pu11", 9)
    log(s)
    await on(s, "integration_request")
    assert log(s)[0] == (PU11, 110)
    await clock.settle()


@pytest.fixture
def minutes(clock, monkeypatch):
    monkeypatch.setattr(
        "custom_components.innova_hrds.time",
        SimpleNamespace(
            monotonic=lambda: time.monotonic() + clock.offset.total_seconds()
        ),
    )

    async def _run(n):
        for _ in range(n):
            await clock.advance(60)

    return _run


def warm(s) -> bool:
    issues = s.state("sensor", "water_check").attributes.get("issues", [])
    return "evaporator_above_target" in issues


def evaporator(s, celsius):
    s.device.set_input(R.EVAPORATOR_TEMP, round(celsius * 10))


@pytest.mark.parametrize(
    ("pu11", "celsius", "expected"),
    [
        (49, 12.0, False),  # below the range: not judged
        (50, 6.9, False),
        (50, 7.1, True),  # 5.0 + 1.5 is below 7.0
        (80, 9.4, False),
        (80, 9.6, True),
        (100, 11.4, False),
        (100, 11.6, True),
    ],
)
async def test_limit_follows_pu11(hass, sim, clock, minutes, pu11, celsius, expected):
    """The unit's PU12 is 1.5 °C."""
    assert sim.device.holding[R.PU12_EVAPORATOR_BAND] == 15
    sim.device.set_holding(PU11, pu11)
    s = await add_entry(hass, sim)
    await allow_operation(s)
    evaporator(s, celsius)
    await set_hvac_mode(s, clock, "dry")
    await minutes(13)
    assert warm(s) is expected
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_a_request_that_changes_pu11_restarts_the_ten_minutes(s, clock, minutes):
    evaporator(s, 12.0)
    await set_hvac_mode(s, clock, "dry")
    await minutes(13)
    assert warm(s)
    await number(s, DRY_AT, 9.0)
    assert warm(s), "nothing written yet"
    log(s)
    await on(s, "dehumidify")
    assert log(s)[0] == (PU11, 90)
    await minutes(9)
    assert not warm(s)
    await minutes(3)
    assert warm(s)


# --- a unit that shows a request late (tests/ha/test_write_lag.py) -----------------
@pytest.mark.parametrize("reads", [1, 3, 8])
async def test_lagging_requests_still_write_pu11_once_per_change(s, clock, reads):
    """The need follows from the requests made, not from a late read-back."""
    s.device.lag_reads = {INT: reads, DEU: reads}
    await set_hvac_mode(s, clock, "cool")
    assert log(s) == [(PU11, 110), (INT, 1), (DEU, 1)]
    await set_hvac_mode(s, clock, "dry")
    assert [w for w in log(s) if w[0] == PU11] == [(PU11, 60)]
    await set_hvac_mode(s, clock, "cool")
    assert [w for w in log(s) if w[0] == PU11] == [(PU11, 110)]
    await clock.poll()


@pytest.mark.parametrize("reads", [1, 3, 4])  # the re-reads end after 25 s
async def test_late_pu11_is_written_once(s, clock, reads):
    """A written value reads back late on a real unit (T8, T11, T31, T39)."""
    await number(s, COOL_AT, 8.7)
    s.device.lag_reads = {PU11: reads}
    await set_hvac_mode(s, clock, "cool")
    assert [w for w in log(s) if w[0] == PU11] == [(PU11, 87)]
    await clock.poll()


@pytest.mark.parametrize("reads", [1, 3, 4])
async def test_late_pu11_does_not_fool_the_water_check(s, clock, minutes, reads):
    """PU11 went to 11 °C: an evaporator at 11 °C is right, not too warm."""
    s.device.lag_reads = {PU11: reads}
    evaporator(s, 11.0)
    await on(s, "integration_request")
    assert log(s)[0] == (PU11, 110)
    await clock.settle()
    await off(s, "integration_request")
    s.device.set_holding(DEU, 1)  # a dehumidify request not from Home Assistant
    await minutes(15)
    assert s.device.input[R.COMPRESSOR_STATUS] == 4
    assert not warm(s)


async def test_int_on_a_unit_without_cooling_does_not_count(s, clock):
    """PG02 off: an INT raised now does nothing, so DEU keeps its setting."""
    await on(s, "dehumidify")
    on_unit(s, R.PG02_INTEGRATION, 0)
    await clock.poll()
    log(s)
    try:
        await on(s, "integration_request")
    except HomeAssistantError:
        pass
    assert (PU11, 110) not in log(s)
    await clock.settle()


async def test_late_pu11_still_follows_the_next_request(s, clock):
    """Dry right after Cool: the old 6.0 °C still read back must not decide."""
    s.device.lag_reads = {PU11: 4}
    await on(s, "integration_request")
    await off(s, "integration_request")
    await on(s, "dehumidify")
    assert [w for w in log(s) if w[0] == PU11] == [(PU11, 110), (PU11, 60)]
    await clock.advance(30)
    assert s.device.holding[PU11] == 60


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_a_pu11_the_unit_does_not_keep_is_reported(s, clock, caplog):
    s.device.lag_reads = {PU11: 1000}
    await on(s, "integration_request")
    assert float(s.state("number", "inst_pu11").state) == 11.0
    await clock.advance(30)
    assert float(s.state("number", "inst_pu11").state) == 6.0
    assert any("did not confirm inst_pu11" in w for w in warnings(caplog))


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_after_a_failure_pu11_can_be_set_by_hand(s, clock):
    s.sim.reject_writes.add(PU11)
    await on(s, "integration_request")
    assert s.state("number", "inst_pu11").state == "unknown"
    s.sim.reject_writes.clear()
    await number(s, "inst_pu11", 9)
    assert s.device.holding[PU11] == 90
    assert float(s.state("number", "inst_pu11").state) == 9.0
    await clock.settle()


# --- several things at once -----------------------------------------------------
async def test_script_stopped_during_the_pu11_write(hooked, clock, minutes):
    """The write still reaches the unit: 11 °C must not be judged as 6 °C."""
    s = hooked
    evaporator(s, 11.0)
    await set_hvac_mode(s, clock, "dry")
    writing = asyncio.Event()

    async def slow(is_write):
        if is_write:
            writing.set()
            await asyncio.sleep(0.3)
        return False

    s.sim.hook = slow
    target = {"entity_id": s.entity_id("switch", "integration_request")}
    sequence = [{"action": "switch.turn_on", "target": target}]
    assert await async_setup_component(
        s.hass, "script", {"script": {"cool": {"sequence": sequence}}}
    )
    await s.hass.services.async_call("script", "turn_on", {"entity_id": "script.cool"})
    await asyncio.wait_for(writing.wait(), 5)
    await s.hass.services.async_call(
        "script", "turn_off", {"entity_id": "script.cool"}, blocking=True
    )
    await asyncio.sleep(0.5)
    assert s.device.holding[PU11] == 110
    assert s.device.holding[INT] == 0
    await minutes(15)
    assert not warm(s)


async def test_automation_on_reload_finds_the_settings_restored(s, clock):
    await number(s, DRY_AT, 8.5)
    target = {"entity_id": s.entity_id("switch", "dehumidify")}
    automation = {
        "triggers": [{"trigger": "state", **target, "from": "unavailable"}],
        "actions": [{"action": "switch.turn_on", "target": target}],
    }
    assert await async_setup_component(s.hass, "automation", {"automation": automation})
    await s.hass.async_block_till_done()
    log(s)
    await s.hass.config_entries.async_reload(s.entry.entry_id)
    await s.hass.async_block_till_done()
    assert log(s) == [(PU11, 85), (DEU, 1)]
    await clock.settle()


@pytest.mark.parametrize("entry_options", WINTER)
@pytest.mark.parametrize(
    ("first", "then", "requests"),
    [
        ("heat", "off", (0, 0)),
        ("heat", "fan_only", (0, 0)),
        ("heat", "dry", (1, 0)),
        ("dry", "heat", (0, 1)),
        ("cool", "off", (0, 0)),
        ("cool", "dry", (1, 0)),
        ("dry", "cool", (1, 1)),
    ],
)
async def test_the_later_of_two_overlapping_modes_wins(s, clock, first, then, requests):
    if "heat" in (first, then):
        await winter(s, clock)
    climate = s.entity_id("climate", "hrds_climate")
    await asyncio.gather(
        *(
            s.hass.services.async_call(
                "climate",
                "set_hvac_mode",
                {"entity_id": climate, "hvac_mode": mode},
                blocking=True,
            )
            for mode in (first, then)
        )
    )
    assert (s.device.holding[DEU], s.device.holding[INT]) == requests
    await clock.settle()
