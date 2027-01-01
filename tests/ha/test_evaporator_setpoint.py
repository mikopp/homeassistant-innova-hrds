"""The evaporator setpoint (PU11) written with a request (ADR-0045)."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.exceptions import ServiceValidationError

from tests.sim import registers as R

from .conftest import Setup, allow_operation, set_hvac_mode

REQUEST_REGISTERS = (R.PU11_EVAPORATOR_SETPOINT, R.DEU_REQUEST, R.INT_REQUEST)
PU11, DEU, INT = REQUEST_REGISTERS
SWITCH = "evaporator_setpoint_per_request"


@pytest.fixture
async def s(setup: Setup) -> Setup:
    """Full control and the PU11 switch on, with an empty write log."""
    await allow_operation(setup)
    await setup.service("switch", "turn_on", SWITCH)
    setup.device.clear_write_log()
    return setup


def request_writes(s: Setup) -> list[tuple[int, int]]:
    """(address, value) of the PU11, DEU and INT writes received, then forgotten."""
    log = [
        (w.address, w.value)
        for w in s.device.write_log
        if w.address in REQUEST_REGISTERS
    ]
    s.device.clear_write_log()
    return log


async def test_pu11_is_written_before_the_request_and_only_on_a_change(s, clock):
    pu11, deu, integration = REQUEST_REGISTERS
    # As delivered PU11 is 6.0 °C already.
    await set_hvac_mode(s, clock, "dry")
    assert request_writes(s) == [(deu, 1)]
    await set_hvac_mode(s, clock, "cool")
    assert request_writes(s) == [(pu11, 110), (integration, 1)]
    # Read back, also with the installer device off.
    assert s.entry.runtime_data.data["inst_pu11"] == 11.0
    await set_hvac_mode(s, clock, "off")
    assert request_writes(s) == [(integration, 0), (deu, 0)]
    await set_hvac_mode(s, clock, "dry")
    assert request_writes(s) == [(pu11, 60), (deu, 1)]


@pytest.mark.parametrize("entry_options", [{"allow_winter_heating": True}])
async def test_heat_after_dry_leaves_pu11_alone(s, clock):
    await s.service("select", "select_option", "season", option="winter")
    await clock.settle()
    await set_hvac_mode(s, clock, "dry")
    s.device.set_holding(R.PU11_EVAPORATOR_SETPOINT, 110)
    s.device.clear_write_log()
    await set_hvac_mode(s, clock, "heat")
    assert request_writes(s) == [(R.DEU_REQUEST, 0), (R.INT_REQUEST, 1)]


@pytest.mark.parametrize("fault", ["illegal_addresses", "reject_writes"])
async def test_a_pu11_failure_does_not_stop_the_request(s, clock, caplog, fault):
    getattr(s.sim, fault).add(R.PU11_EVAPORATOR_SETPOINT)
    await s.service("switch", "turn_on", "integration_request")
    assert request_writes(s) == [(R.INT_REQUEST, 1)]
    assert s.device.holding[R.PU11_EVAPORATOR_SETPOINT] == 60
    assert caplog.text.count("Could not set the evaporator setpoint") == 1
    assert "inst_pu11" not in s.entry.runtime_data.data
    await clock.settle()


@pytest.mark.parametrize("first", ["dehumidify", "integration_request"])
async def test_two_requests_at_once_end_at_the_cooling_setpoint(s, clock, first):
    keys = sorted(("dehumidify", "integration_request"), key=lambda k: k != first)
    await asyncio.gather(*(s.service("switch", "turn_on", key) for key in keys))
    assert s.device.holding[R.PU11_EVAPORATOR_SETPOINT] == 110
    await clock.settle()


async def request_on(s, key: str) -> None:
    await s.service("switch", "turn_on", key)


async def unit_has(s, clock, address: int, raw: int) -> None:
    """Changed on the unit, then seen by a poll."""
    s.device.set_holding(address, raw)
    await clock.poll()
    s.device.clear_write_log()


async def test_dehumidify_setting_is_written_once(s, clock):
    await unit_has(s, clock, PU11, 110)
    await request_on(s, "dehumidify")
    assert request_writes(s) == [(PU11, 60), (DEU, 1)]
    await request_on(s, "dehumidify")
    await clock.settle()
    await request_on(s, "dehumidify")
    assert s.device.writes_to(PU11) == []
    await clock.settle()


async def test_dehumidify_added_to_cooling_writes_no_pu11(s, clock):
    await request_on(s, "integration_request")
    assert request_writes(s) == [(PU11, 110), (INT, 1)]
    await request_on(s, "dehumidify")
    assert request_writes(s) == [(DEU, 1)]
    await request_on(s, "integration_request")
    await request_on(s, "dehumidify")
    assert s.device.writes_to(PU11) == []
    await clock.settle()


async def test_cool_dry_cool_writes_once_each(s, clock):
    await set_hvac_mode(s, clock, "cool")
    assert request_writes(s) == [(PU11, 110), (INT, 1), (DEU, 1)]
    await set_hvac_mode(s, clock, "dry")
    assert request_writes(s) == [(INT, 0), (PU11, 60)]
    await set_hvac_mode(s, clock, "cool")
    assert request_writes(s) == [(PU11, 110), (INT, 1)]


@pytest.mark.parametrize("entry_options", [{"allow_winter_heating": True}])
@pytest.mark.parametrize("season", ["winter", "unknown"])
async def test_heating_alone_needs_no_pu11_but_dehumidifying_does(s, clock, season):
    """An unknown season counts as not summer."""
    if season == "winter":
        await s.service("select", "select_option", "season", option="winter")
        await clock.settle()
    else:
        # Values outside the enums: neither register names a season.
        s.device.force_input(R.MODE_STATUS, 99)
        s.device.force_input(R.SEASON_READBACK, 99)
    await unit_has(s, clock, PU11, 110)
    assert s.entry.runtime_data.active_season == (
        "winter" if season == "winter" else None
    )
    await request_on(s, "integration_request")
    assert request_writes(s) == [(INT, 1)]
    await request_on(s, "dehumidify")
    assert request_writes(s) == [(PU11, 60), (DEU, 1)]
    await clock.settle()


async def test_without_forced_dehumidifying_int_alone_leaves_pu11(s, clock):
    await unit_has(s, clock, R.PU05_DEHUM_IN_COOLING, 0)
    await request_on(s, "integration_request")
    assert request_writes(s) == [(INT, 1)]
    await request_on(s, "dehumidify")
    assert request_writes(s) == [(PU11, 110), (DEU, 1)]
    await clock.settle()


async def test_unknown_pu05_counts_as_on(s, clock):
    s.sim.illegal_addresses.add(R.PU05_DEHUM_IN_COOLING)
    await clock.poll()
    assert s.entry.runtime_data.data.get("force_dehumidify_in_cooling") is None
    await request_on(s, "integration_request")
    assert request_writes(s) == [(PU11, 110), (INT, 1)]
    await clock.settle()


@pytest.mark.parametrize("off", [R.PH27_INT_BMS, R.PG02_INTEGRATION])
async def test_a_latched_int_the_unit_ignores_does_not_count(s, clock, off):
    s.device.set_holding(INT, 1)
    await unit_has(s, clock, off, 0)
    await unit_has(s, clock, PU11, 110)
    await request_on(s, "dehumidify")
    assert request_writes(s) == [(PU11, 60), (DEU, 1)]
    await clock.settle()


async def test_nothing_but_a_request_writes_pu11(s, clock):
    """PU11 is never set back: 7.7 °C matches no setting, so a write would show."""
    await set_hvac_mode(s, clock, "cool")
    await unit_has(s, clock, PU11, 77)
    for key in ("integration_request", "dehumidify"):
        await s.service("switch", "turn_off", key)
    await s.service("switch", "turn_off", SWITCH)
    await s.service("switch", "turn_on", SWITCH)
    assert request_writes(s) == [(INT, 0), (DEU, 0)]
    await set_hvac_mode(s, clock, "cool")
    await unit_has(s, clock, PU11, 77)
    await s.hass.config_entries.async_reload(s.entry.entry_id)
    await s.hass.async_block_till_done()
    await clock.poll()
    assert s.state("switch", SWITCH).state == "on"
    await set_hvac_mode(s, clock, "off")
    assert request_writes(s) == [(INT, 0), (DEU, 0)]
    assert s.device.holding[PU11] == 77


@pytest.mark.parametrize("pu11", [40, 60, 250])
async def test_switch_off_never_writes_and_refuses_nothing(s, clock, pu11):
    await s.service("switch", "turn_off", SWITCH)
    await unit_has(s, clock, PU11, pu11)
    await set_hvac_mode(s, clock, "cool")
    await set_hvac_mode(s, clock, "dry")
    assert request_writes(s) == [(INT, 1), (DEU, 1), (INT, 0)]
    assert s.device.holding[PU11] == pu11


async def test_the_live_register_decides_not_the_last_read(s, clock):
    # Already at the cooling setting on the unit: nothing to write.
    s.device.set_holding(PU11, 110)
    await request_on(s, "integration_request")
    assert request_writes(s) == [(INT, 1)]
    await s.service("switch", "turn_off", "integration_request")
    await request_on(s, "dehumidify")
    await request_on(s, "integration_request")
    assert s.entry.runtime_data.data["inst_pu11"] == 11.0
    s.device.clear_write_log()
    # Set back on the unit, unseen by Home Assistant: written again.
    s.device.set_holding(PU11, 60)
    await request_on(s, "integration_request")
    assert request_writes(s) == [(PU11, 110), (INT, 1)]
    await clock.settle()


@pytest.mark.parametrize("entry_options", [{"allow_winter_heating": False}])
@pytest.mark.parametrize("guard", ["gate", "season"])
async def test_a_refused_request_writes_no_pu11(s, clock, guard):
    if guard == "gate":
        await s.service("switch", "turn_off", "operation_allowed")
        keys = ("dehumidify", "integration_request")
    else:
        await s.service("select", "select_option", "season", option="winter")
        await clock.settle()
        keys = ("integration_request",)
    # Differs from every setting, so a write would show.
    await unit_has(s, clock, PU11, 77)
    for key in keys:
        with pytest.raises(ServiceValidationError):
            await request_on(s, key)
    if guard == "gate":
        with pytest.raises(ServiceValidationError):
            await set_hvac_mode(s, clock, "cool")
    assert request_writes(s) == []


async def test_gate_closing_during_the_pu11_write_stops_the_request(
    s, clock, monkeypatch
):
    hub = s.entry.runtime_data
    write = hub._write_registers

    def write_then_close(base_reg, *args):
        ok = write(base_reg, *args)
        if base_reg == PU11:
            hub.operation_allowed = False
        return ok

    monkeypatch.setattr(hub, "_write_registers", write_then_close)
    with pytest.raises(ServiceValidationError):
        await request_on(s, "integration_request")
    assert request_writes(s) == [(PU11, 110)]
    await clock.settle()


@pytest.mark.parametrize(
    ("setting", "stored", "request_key", "written"),
    [
        ("evaporator_setpoint_cooling", 20.0, "integration_request", 110),
        ("evaporator_setpoint_cooling", 7.9, "integration_request", 110),
        ("evaporator_setpoint_dehumidify", 2.0, "dehumidify", 60),
        ("evaporator_setpoint_dehumidify", float("nan"), "dehumidify", 60),
    ],
)
async def test_a_stored_setting_outside_the_range_is_not_written(
    s, clock, caplog, setting, stored, request_key, written
):
    request = DEU if request_key == "dehumidify" else INT
    await unit_has(s, clock, PU11, 77)
    setattr(s.entry.runtime_data, setting, stored)
    await request_on(s, request_key)
    assert request_writes(s) == [(PU11, written), (request, 1)]
    assert "using the default" in caplog.text
    await clock.settle()
