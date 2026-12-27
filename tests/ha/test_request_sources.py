"""The ``sources`` attribute of *Dehumidify request active* (issue 99)."""

from __future__ import annotations

import pytest

from tests.sim import registers as R

DEU_CONTACT = 1 << 4
INT_CONTACT = 1 << 6


def _sources(s):
    return s.state("binary_sensor", "dehumidify_request_active").attributes["sources"]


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
    ],
)
async def test_modbus_and_contact(setup, clock, modbus, contacts, expected):
    s = setup
    _running(s)
    s.device.set_holding(R.DEU_REQUEST, modbus)
    _set_contacts(s, contacts)
    await clock.poll()
    assert _sources(s) == expected


@pytest.mark.parametrize("source", ["modbus", "contact"])
async def test_summer_integration_request(setup, clock, source):
    s = setup
    _running(s)
    s.device.set_holding(R.PU05_DEHUM_IN_COOLING, 1)
    if source == "modbus":
        s.device.set_holding(R.INT_REQUEST, 1)
    else:
        _set_contacts(s, INT_CONTACT)
    await clock.poll()
    assert _sources(s) == ["integration_request"]


async def test_unknown_when_the_contacts_were_not_read(setup, clock):
    s = setup
    _running(s)
    s.device.set_holding(R.DEU_REQUEST, 1)
    # 2 and 3 in a contact field are undocumented: not a reading.
    _set_contacts(s, 2 << 4)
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
