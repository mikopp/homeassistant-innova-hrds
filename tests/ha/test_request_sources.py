"""The ``sources`` attribute of *Dehumidify request active* (issue 99)."""

from __future__ import annotations

import pytest

from tests.sim import registers as R

from .conftest import add_entry, allow_operation

DEU_CONTACT = 1 << 4
INT_CONTACT = 1 << 6
# What the unit reports for an input whose HA06 or HA07 is 0 (T49).
DEU_UNUSED = 2 << 4
INT_UNUSED = 2 << 6


def _sources(s):
    return s.state("binary_sensor", "dehumidify_request").attributes["sources"]


def _set_contacts(s, bits: int) -> None:
    s.device.set_input(R.REMOTE_CONTACT, 1 | bits)


def _running(s) -> None:
    s.device.set_holding(R.PH02_ONOFF_BMS, 1)
    s.device.set_holding(R.PH27_INT_BMS, 1)
    s.device.set_holding(R.PH28_DEU_BMS, 1)
    s.device.set_holding(R.BMS_ON, 1)
    s.device.set_holding(R.PH01_ONOFF_DISPLAY, 0)


@pytest.mark.parametrize(
    ("modbus", "contacts", "expected"),
    [
        (0, 0, []),
        (1, 0, ["modbus"]),
        (0, DEU_CONTACT, ["digital_input"]),
        (1, DEU_CONTACT, ["modbus", "digital_input"]),
        (1, DEU_UNUSED | INT_UNUSED, ["modbus"]),
    ],
)
async def test_modbus_and_contact(setup, clock, modbus, contacts, expected):
    s = setup
    _running(s)
    s.device.set_holding(R.DEU_REQUEST, modbus)
    _set_contacts(s, contacts)
    await clock.poll()
    assert _sources(s) == expected


@pytest.mark.parametrize("source", ["modbus", "modbus_unused_inputs", "contact"])
async def test_summer_integration_request(setup, clock, source):
    s = setup
    _running(s)
    s.device.set_holding(R.PU05_DEHUM_IN_COOLING, 1)
    if source == "contact":
        _set_contacts(s, INT_CONTACT)
    else:
        s.device.set_holding(R.INT_REQUEST, 1)
    if source == "modbus_unused_inputs":
        _set_contacts(s, DEU_UNUSED | INT_UNUSED)
    await clock.poll()
    assert _sources(s) == ["integration_request"]


async def test_unknown_when_the_contacts_were_not_read(setup, clock):
    s = setup
    _running(s)
    s.device.set_holding(R.DEU_REQUEST, 1)
    # 3 was never seen on a unit, so it is no reading.
    _set_contacts(s, 3 << 4)
    await clock.poll()
    assert _sources(s) is None


async def test_unexplained_without_a_probe_is_unknown(setup, clock):
    s = setup
    _running(s)
    s.device.force_input(R.DEHUM_REQUEST, 1)
    await clock.poll()
    assert _sources(s) is None


@pytest.mark.parametrize("sim_options", [{"overlays": ("display_cnu2",)}])
@pytest.mark.parametrize("entry_options", [{"has_display": True}])
async def test_automatic_with_a_display(setup, clock):
    s = setup
    _running(s)
    s.device.set_room_humidity(90)
    await clock.poll()
    assert _sources(s) == ["automatic"]
    s.device.set_holding(R.DEU_REQUEST, 1)
    await clock.poll()
    assert _sources(s) == ["modbus"]


@pytest.mark.parametrize(
    ("address", "value"),
    [
        (R.HB04_SEASON, R.SEASON_WINTER),
        (R.PU05_DEHUM_IN_COOLING, 0),
        (R.PG02_INTEGRATION, 0),
    ],
    ids=["winter", "pu05_off", "pg02_off"],
)
async def test_integration_request_does_not_count(setup, clock, address, value):
    s = setup
    _running(s)
    s.device.set_holding(address, value)
    s.device.set_holding(R.INT_REQUEST, 1)
    s.device.set_holding(R.DEU_REQUEST, 1)
    await clock.poll()
    assert _sources(s) == ["modbus"]


async def test_a_disabled_modbus_request_explains_nothing(setup, clock):
    s = setup
    _running(s)
    s.device.set_holding(R.PH28_DEU_BMS, 0)
    s.device.set_holding(R.DEU_REQUEST, 1)
    s.device.force_input(R.DEHUM_REQUEST, 1)
    await clock.poll()
    assert _sources(s) is None


async def test_unknown_while_a_modbus_write_is_pending(setup, clock):
    s = setup
    await allow_operation(s)
    await s.service("switch", "turn_on", "unit_on_off")
    await clock.settle()
    s.device.force_input(R.DEHUM_REQUEST, 1)
    s.device.lag_reads = {R.DEU_REQUEST: 1000}
    await s.service("switch", "turn_on", "dehumidify")
    await clock.settle()
    assert _sources(s) is None


async def test_unknown_when_the_integration_contact_is_no_reading(setup, clock):
    s = setup
    _running(s)
    s.device.set_holding(R.DEU_REQUEST, 1)
    # The Modbus INT alone would count: the contact still was not read.
    s.device.set_holding(R.INT_REQUEST, 1)
    _set_contacts(s, 3 << 6)
    await clock.poll()
    assert _sources(s) is None


@pytest.mark.parametrize(("coupled", "expected"), [(1, ["automatic"]), (0, None)])
async def test_temperature_probe_alone(hass, sim, clock, coupled, expected):
    sim.device.set_holding(R.HA02_AI2, 45)
    sim.device.set_holding(R.PU05_DEHUM_IN_COOLING, coupled)
    sim.device.set_input(R.ROOM_TEMP, 225)
    s = await add_entry(hass, sim)
    _running(s)
    s.device.force_input(R.DEHUM_REQUEST, 1)
    await clock.poll()
    assert _sources(s) == expected
    await hass.config_entries.async_unload(s.entry.entry_id)
