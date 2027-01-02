"""The installer device: opt-in, and its registers stay out of the poll."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.const import STATE_UNKNOWN
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.innova_hrds.const import (
    DOMAIN,
    ENTITIES_DICT,
    INSTALLER_DEVICE_SUFFIX,
    INSTALLER_KEYS,
    INSTALLER_LOGIC_KEYS,
)
from tests.register_doc import load_registers
from tests.sim import registers as R

from .conftest import Setup, add_entry, allow_operation, set_hvac_mode

INSTALLER_ADDRS = {ENTITIES_DICT[k]["REG"] for k in INSTALLER_KEYS}
LOGIC_ADDRS = {ENTITIES_DICT[k]["REG"] for k in INSTALLER_LOGIC_KEYS}
PA03 = 1719  # hours alarm signal, a plain writable installer number


def holding_addresses_read(s: Setup) -> set[int]:
    """Every holding address any request since the last clear has covered."""
    return {
        a
        for kind, start, count in s.sim.read_log
        if kind == "holding"
        for a in range(start, start + count)
    }


def installer_device(s: Setup):
    return dr.async_get(s.hass).async_get_device_by_identifier(
        (DOMAIN, s.entry.entry_id + INSTALLER_DEVICE_SUFFIX), s.entry.entry_id
    )


async def set_installer_option(s: Setup, on: bool) -> None:
    hass = s.hass
    result = await hass.config_entries.options.async_init(s.entry.entry_id)
    schema = {str(k): k for k in result["data_schema"].schema}
    data = {
        key: marker.default() if callable(marker.default) else marker.default
        for key, marker in schema.items()
        if hasattr(marker, "default") and callable(marker.default)
    }
    data["installer_device"] = on
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_off_by_default_and_not_offered_at_first_install(hass, sim):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert "installer_device" not in {str(k) for k in result["data_schema"].schema}

    s = await add_entry(hass, sim)
    assert installer_device(s) is None
    registry = er.async_get(hass)
    keys = {
        e.unique_id.removeprefix(f"{s.entry.entry_id}-")
        for e in er.async_entries_for_config_entry(registry, s.entry.entry_id)
    }
    assert not keys & (INSTALLER_KEYS | {"refresh_installer", "installer_last_read"})
    # Only the water-check limits were read, once, at setup.
    assert holding_addresses_read(s) & INSTALLER_ADDRS == LOGIC_ADDRS


async def test_regular_poll_never_reads_installer_registers(hass, sim, clock):
    s = await add_entry(hass, sim, installer_device=True)
    s.sim.read_log.clear()
    await clock.poll()
    await clock.poll()
    read = holding_addresses_read(s)
    assert R.DEU_REQUEST in read, "the poll ran"
    assert not read & INSTALLER_ADDRS
    # The same by the register page, so a row missing from the integration's own
    # list shows too: no setting of the alarm (PA), compressor (PE) or output
    # (HC, HD) groups.
    page = {
        row.address
        for row in load_registers()
        if (row.code or "")[:2].upper() in ("PA", "PE", "HC", "HD")
        and "W" in row.access
    }
    assert len(page) > 50
    assert not read & page


async def test_values_come_from_setup_and_the_refresh_button(hass, sim, clock):
    s = await add_entry(hass, sim, installer_device=True)
    assert installer_device(s) is not None
    # Read once at setup (that is also what turning the option on does).
    assert float(s.state("number", "inst_pa03").state) == s.device.holding[PA03]
    assert s.state("sensor", "installer_last_read").state != STATE_UNKNOWN
    first = dt_util.parse_datetime(s.state("sensor", "installer_last_read").state)
    await asyncio.sleep(1)  # the state has whole seconds

    s.device.set_holding(PA03, 2)  # changed on the unit
    await clock.poll()
    assert float(s.state("number", "inst_pa03").state) != 2, "not polled"

    await s.service("button", "press", "refresh_installer")
    assert float(s.state("number", "inst_pa03").state) == 2
    again = dt_util.parse_datetime(s.state("sensor", "installer_last_read").state)
    assert again > first


async def test_write_reads_back_only_that_register(hass, sim, clock):
    s = await add_entry(hass, sim, installer_device=True)
    s.sim.read_log.clear()
    await s.service("number", "set_value", "inst_pa03", value=1)
    assert s.device.holding[PA03] == 1
    assert float(s.state("number", "inst_pa03").state) == 1
    assert holding_addresses_read(s) == {PA03}


async def test_pu11_is_limited_to_the_vendor_range(hass, sim, clock):
    """The vendor's advice: keep the evaporator setpoint between 5 and 12 °C."""
    s = await add_entry(hass, sim, installer_device=True)
    assert s.state("number", "inst_pu11").attributes["min"] == 5
    assert s.state("number", "inst_pu11").attributes["max"] == 12
    for value in (4, 13):
        with pytest.raises(ServiceValidationError):
            await s.service("number", "set_value", "inst_pu11", value=value)
    await s.service("number", "set_value", "inst_pu11", value=11)
    assert s.device.holding[1873] == 110


@pytest.mark.parametrize(
    ("key", "address", "scale", "low", "high", "refused", "accepted"),
    [
        # The vendor's range up to the design limit; 50, 55, 62 and 68 % are
        # the values units ship with.
        *(
            (key, address, 100, 46, 69.5, (0, 45.9, 69.6, 100), (50, 55, 62, 68))
            for key, address in (("inst_pe07", 1669), ("inst_pe22", 1871))
        ),
        # The vendor's range for the lower limit; 20 % is the shipped value.
        *(
            (key, address, 100, 20, 40, (0, 13, 19.9, 40.1, 100), (30,))
            for key, address in (("inst_pe06", 1668), ("inst_pe21", 1851))
        ),
    ],
)
async def test_compressor_speed_is_limited_to_the_vendor_range(
    hass, sim, clock, key, address, scale, low, high, refused, accepted
):
    s = await add_entry(hass, sim, installer_device=True)
    assert s.state("number", key).attributes["min"] == low
    assert s.state("number", key).attributes["max"] == high
    before = s.device.holding[address]
    for value in refused:
        with pytest.raises(ServiceValidationError):
            await s.service("number", "set_value", key, value=value)
    assert s.device.holding[address] == before
    for value in (low, *accepted, high):
        await s.service("number", "set_value", key, value=value)
        assert s.device.holding[address] == round(value * scale)
        assert float(s.state("number", key).state) == pytest.approx(value)


@pytest.mark.parametrize(
    ("key", "address", "raw", "shown"),
    [
        ("inst_pe07", 1669, 10000, 100),
        ("inst_pe22", 1871, 2000, 20),
        ("inst_pe06", 1668, 1300, 13),
        ("inst_pe21", 1851, 5000, 50),
    ],
)
async def test_compressor_value_outside_the_range_is_shown_as_read(
    hass, sim, clock, key, address, raw, shown
):
    """The limits bound what can be set, not what the unit reports."""
    s = await add_entry(hass, sim, installer_device=True)
    s.device.set_holding(address, raw)
    await s.service("button", "press", "refresh_installer")
    assert float(s.state("number", key).state) == shown
    assert s.device.holding[address] == raw, "nothing corrects it"


@pytest.mark.parametrize(
    ("key", "address", "rps"), [("inst_pe27", 1882, 115), ("inst_pe28", 1883, 52)]
)
async def test_fixed_compressor_speeds_are_read_only(
    hass, sim, clock, key, address, rps
):
    """Fixed values of the compressor: shown, and no number is left to set them."""
    s = await add_entry(hass, sim, installer_device=True)
    s.device.set_holding(address, rps)
    await s.service("button", "press", "refresh_installer")
    assert float(s.state("sensor", key).state) == rps

    # A number entity left from 0.9.7 is dropped at the next setup.
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "number",
        DOMAIN,
        f"{s.entry.entry_id}-{key}",
        config_entry=s.entry,
    )
    await hass.config_entries.async_reload(s.entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(old.entity_id) is None
    assert s.entity_id("number", key) is None
    assert s.entity_id("sensor", key) is not None


@pytest.mark.parametrize(
    ("value", "word"), [(5, 500), (-5, 0x10000 - 500), (10, 1000), (0.11, 11)]
)
async def test_fan_potentiometer_offset_is_in_hundredths(
    hass, sim, clock, entity_registry_enabled_by_default, value, word
):
    """PM88 counts 0.01 %: a unit took raw 11 and limits it to 1000 (#130)."""
    s = await add_entry(hass, sim, installer_device=True)
    await s.service("number", "set_value", "inst_pm88", value=value)
    assert s.device.holding[1624] == word
    assert float(s.state("number", "inst_pm88").state) == pytest.approx(value)


async def test_reset_types_offer_only_automatic_and_manual(hass, sim):
    """0 = automatic, 1 = manual; up to 0.10.1 they also accepted 2 (#134)."""
    s = await add_entry(hass, sim, installer_device=True)
    for code, address in (("pa49", 1765), ("pa51", 1767), ("pa53", 1769)):
        key = f"inst_{code}"
        assert s.state("number", key).attributes["max"] == 1, code
        before = s.device.holding[address]
        with pytest.raises(ServiceValidationError):
            await s.service("number", "set_value", key, value=2)
        assert s.device.holding[address] == before


async def test_allocations_are_shown_as_text(hass, sim):
    """HA to HD hold the code of a function (HB 5.3), which says nothing to a user."""
    s = await add_entry(hass, sim, installer_device=True)
    for key, address, raw, shown in (
        ("inst_ha01", 1804, 58, "fan_potentiometer_0_10_v"),
        ("inst_ha05", 1808, 47, "water_temperature"),
        ("inst_hb01", 1822, 27, "high_pressure_nc"),
        ("inst_hc03", 1831, 0, "disabled"),
        ("inst_hc04", 1832, 1, "0_10_v_supply_fan"),
        ("inst_hd01", 1838, 10, "recirculation_damper_no"),
        ("inst_hd04", 1841, 13, "water_condensation_valve_nc"),
    ):
        s.device.set_holding(address, raw)
        await s.service("button", "press", "refresh_installer")
        assert s.state("sensor", key).state == shown, key
        assert s.entity_id("number", key) is None, key


async def test_pe32_counts_minutes(hass, sim):
    """The handbook gives PE32 in minutes, its neighbours PE30/PE31 in seconds."""
    s = await add_entry(hass, sim, installer_device=True)
    state = s.state("number", "inst_pe32")
    assert state.attributes["unit_of_measurement"] == "min"
    assert float(state.state) == s.device.holding[1887]
    await s.service("number", "set_value", "inst_pe32", value=120)
    assert s.device.holding[1887] == 120


async def test_turning_the_option_on_and_off(hass, sim):
    s = await add_entry(hass, sim)
    assert installer_device(s) is None

    s.sim.read_log.clear()
    await set_installer_option(s, True)
    assert installer_device(s) is not None
    # Turning it on reads the installer menu straight away.
    assert INSTALLER_ADDRS <= holding_addresses_read(s)
    assert s.state("number", "inst_pa03").state != STATE_UNKNOWN
    assert s.state("sensor", "installer_last_read").state != STATE_UNKNOWN

    await set_installer_option(s, False)
    assert installer_device(s) is None
    assert s.entity_id("number", "inst_pa03") is None
    assert s.entity_id("button", "refresh_installer") is None


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_failed_refresh_raises(setup, clock):
    s = setup
    await s.sim.stop()
    with pytest.raises(Exception, match="installer parameters"):
        await s.service("button", "press", "refresh_installer")
    await s.sim.start()


async def test_greyed_out_rows_that_stay_are_disabled_by_default(hass, sim):
    """The vendor greys them out; a used function still depends on them (ADR-0042)."""
    s = await add_entry(hass, sim, installer_device=True)
    registry = er.async_get(hass)
    for code in ("pc06", "pc09", "pc10", "pf08", "pf13", "pf23", "pa04"):
        found = [
            entry
            for entry in er.async_entries_for_config_entry(registry, s.entry.entry_id)
            if entry.unique_id.endswith(f"-inst_{code}")
        ]
        assert [e.disabled_by for e in found] == [
            er.RegistryEntryDisabler.INTEGRATION
        ], code


async def test_entities_of_unused_parameters_are_removed(hass, sim):
    """Rows the HRDS+ does not use existed as entities in earlier releases."""
    s = await add_entry(hass, sim, installer_device=True)
    registry = er.async_get(hass)
    old = [
        registry.async_get_or_create(
            platform, DOMAIN, f"{s.entry.entry_id}-{key}", config_entry=s.entry
        ).entity_id
        for platform, key in (
            ("number", "inst_pr05"),
            ("switch", "inst_pu04"),
            ("sensor", "air_quality"),
            ("sensor", "supply_temperature"),
            ("number", "inst_pm84"),
            ("sensor", "exhaust_temperature"),
            ("number", "inst_pm83"),
            ("sensor", "outdoor_temperature"),
            ("number", "inst_pm81"),
            ("switch", "enable_free_cooling"),
            ("sensor", "machine_type"),
            ("sensor", "fan_output_allocation"),
            ("sensor", "damper_relay_allocation"),
            # Moved to the main device, but not shown without a probe.
            ("number", "inst_ph07"),
        )
    ]
    kept = s.entity_id("number", "inst_pa03")
    await hass.config_entries.async_reload(s.entry.entry_id)
    await hass.async_block_till_done()
    assert [registry.async_get(entity_id) for entity_id in old] == [None] * 14
    assert s.entity_id("number", "summer_setpoint_min") is None
    assert registry.async_get(kept) is not None


async def test_water_check_uses_pc07_without_the_installer_device(hass, sim, clock):
    """The limit is the unit's own PC07, not the factory's 30 °C."""
    sim.device.set_holding(R.PC07_MAX_WATER, 250)
    s = await add_entry(hass, sim)
    assert installer_device(s) is None
    await allow_operation(s)
    s.device.set_water_temperature(25.1)
    await clock.poll()
    # Standing water reads the plant room: not judged.
    assert s.state("sensor", "water_check").state == "ok"
    await set_hvac_mode(s, clock, "dry")
    assert s.state("sensor", "water_check").attributes["issues"] == ["water_too_warm"]
    s.device.set_water_temperature(25.0)
    await clock.poll()
    assert s.state("sensor", "water_check").state == "ok"
