"""The evaporator setpoint (PU11) written with a request (ADR-0045)."""

from __future__ import annotations

import asyncio

import pytest

from tests.sim import registers as R

from .conftest import Setup, allow_operation, set_hvac_mode

REQUEST_REGISTERS = (R.PU11_EVAPORATOR_SETPOINT, R.DEU_REQUEST, R.INT_REQUEST)


@pytest.fixture
async def s(setup: Setup) -> Setup:
    """Full control and the PU11 switch on, with an empty write log."""
    await allow_operation(setup)
    await setup.service("switch", "turn_on", "evaporator_setpoint_per_request")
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
