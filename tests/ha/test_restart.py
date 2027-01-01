"""The restart contract, as far as the integration's own code decides it.

"Restart" here is unloading the config entry and setting it up again: new hub,
new entities, same registries. That proves what the code does on a fresh start
given the state of the unit. That the state really comes back from disk after
a real Home Assistant boot is tests/e2e/test_restart.py. See tests/CLAUDE.md
for the contract these tests check:

1. what the user configured is still in force (options, gate, registry edits)
2. nothing the unit is doing is disturbed
3. the unit not being reachable at boot does not matter
4. a unit that lost its settings gets them back
5. derived state comes back identical
"""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import (
    mock_restore_cache_with_extra_data,
)

from custom_components.innova_hrds.const import DOMAIN
from tests.sim import registers as R

from .conftest import CLIMATE, Clock, Setup, add_entry, allow_operation, set_hvac_mode

REQUIRED_SETTINGS = {
    R.PH01_ONOFF_DISPLAY,
    R.HA00_PROBE_SOURCE,
}


def restore_gate(hass: HomeAssistant, entity_id: str, state: str, owner: str) -> None:
    """Put the gate's last state in place, as stored by the entity ``owner``.

    The gate stores its own unique id next to the state; ``owner`` is that id.
    """
    mock_restore_cache_with_extra_data(
        hass, [(State(entity_id, state), {"unique_id": owner})]
    )


def gate_id(s: Setup) -> str:
    return f"{s.entry.entry_id}-operation_allowed"


async def restart(
    hass: HomeAssistant, s: Setup, restore: dict[str, str] | None = None
) -> None:
    """Unload and set up the entry again.

    ``restore`` is the gate's last state as Home Assistant would hand it back
    from its last-state storage ({entity_id: state}); it has to be put in place
    between unload and setup, like a real restart does.
    """
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    await hass.async_block_till_done()
    for entity_id, state in (restore or {}).items():
        restore_gate(hass, entity_id, state, gate_id(s))
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()


def entity_states(hass: HomeAssistant, s: Setup) -> dict[str, str]:
    registry = er.async_get(hass)
    return {
        entry.unique_id: hass.states.get(entry.entity_id).state
        for entry in er.async_entries_for_config_entry(registry, s.entry.entry_id)
        if hass.states.get(entry.entity_id) is not None
        # A timestamp of the read itself: new on every start, by design.
        and not entry.unique_id.endswith("-installer_last_read")
    }


# ---- 2. nothing the unit is doing is disturbed ------------------------------
async def test_restart_leaves_a_running_unit_alone(hass, setup, clock):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    s.device.clear_write_log()

    await restart(hass, s)

    # The unit still holds every required setting: nothing at all is written.
    assert s.device.write_log == []
    assert s.device.input[R.UNIT_STATUS] == 5
    assert s.device.input[R.COMPRESSOR_STATUS] == 4
    climate = s.state("climate", CLIMATE)
    assert climate.state == "dry"
    assert climate.attributes["hvac_action"] == "drying"


async def test_restart_keeps_season_and_fan_band(hass, setup, clock):
    s = setup
    await allow_operation(s)
    await s.service("select", "select_option", "season", option="winter")
    await s.service("number", "set_value", "fan_min_speed_dehumidify", value=55)
    await clock.settle()
    season, fan = s.device.holding[R.HB04_SEASON], s.device.holding[R.PF28_FAN_MIN_DEU]

    await restart(hass, s)

    assert s.device.holding[R.HB04_SEASON] == season == R.SEASON_WINTER
    assert s.device.holding[R.PF28_FAN_MIN_DEU] == fan == 5500
    assert s.state("select", "season").state == "winter"


# ---- 4. a unit power cycle loses nothing ----------------------------------------
async def test_restart_together_with_a_unit_power_cycle(hass, setup, clock):
    s = setup
    await allow_operation(s)
    await hass.config_entries.async_unload(s.entry.entry_id)
    await hass.async_block_till_done()
    s.device.power_cycle()
    s.device.clear_write_log()

    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()

    # The unit kept every setting: nothing to write, control works at once.
    assert s.device.write_log == []
    assert s.state("switch", "enable_onoff_bms").state == "on"
    assert s.state("sensor", "unit_status").state == "off_by_bms"
    await set_hvac_mode(s, clock, "dry")
    assert s.state("climate", CLIMATE).attributes["hvac_action"] == "drying"


# ---- 3. the unit not being reachable at boot does not matter -----------------
async def test_boot_before_the_unit_is_reachable(hass, setup, clock):
    s = setup
    await hass.config_entries.async_unload(s.entry.entry_id)
    await hass.async_block_till_done()
    await s.sim.stop()

    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()
    assert s.entry.state is ConfigEntryState.SETUP_RETRY

    await s.sim.start()
    await clock.advance(120)  # past HA's retry back-off, no human involved

    assert s.entry.state is ConfigEntryState.LOADED
    assert s.state("sensor", "unit_status").state == "off_by_bms"
    assert s.state("climate", CLIMATE).state == "off"


# ---- 1. what the user configured is still in force ---------------------------
async def test_gate_defaults_off_and_is_restored(hass, sim):
    sim.device.holding[R.PH28_DEU_BMS] = 1
    s = await add_entry(hass, sim)
    entity_id = s.entity_id("switch", "operation_allowed")
    await assert_gate_closed(s)
    assert await hass.config_entries.async_unload(s.entry.entry_id)

    restore_gate(hass, entity_id, "on", gate_id(s))
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()
    assert s.state("switch", "operation_allowed").state == "on"
    await s.service("switch", "turn_on", "dehumidify")
    assert sim.device.holding[R.DEU_REQUEST] == 1
    await s.service("switch", "turn_off", "dehumidify")

    assert await hass.config_entries.async_unload(s.entry.entry_id)
    restore_gate(hass, entity_id, "off", gate_id(s))
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()
    await assert_gate_closed(s)
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_gate_of_another_entry_is_not_restored(hass, sim):
    """A re-added entry gets the same entity id as the one it replaces.

    Home Assistant would hand it the old entry's "on"; a new entry must start
    closed, or it could start a unit nobody has reviewed yet.
    """
    sim.device.holding[R.PH28_DEU_BMS] = 1
    s = await add_entry(hass, sim)
    entity_id = s.entity_id("switch", "operation_allowed")
    old_owner = gate_id(s)
    assert await hass.config_entries.async_remove(s.entry.entry_id) == {
        "require_restart": False
    }
    await hass.async_block_till_done()

    # What Home Assistant still holds under that entity id: the removed
    # entry's "on".
    restore_gate(hass, entity_id, "on", old_owner)
    s = await add_entry(hass, sim)
    assert s.entity_id("switch", "operation_allowed") == entity_id
    assert gate_id(s) != old_owner
    await assert_gate_closed(s)
    await hass.config_entries.async_unload(s.entry.entry_id)


async def assert_gate_closed(s: Setup) -> None:
    """The gate shows off, and a request is refused although its enable is on."""
    assert s.device.holding[R.PH28_DEU_BMS] == 1
    assert s.state("switch", "operation_allowed").state == "off"
    with pytest.raises(ServiceValidationError, match="operational requests"):
        await s.service("switch", "turn_on", "dehumidify")
    assert s.device.holding[R.DEU_REQUEST] == 0


async def test_gate_stored_before_it_had_an_owner_is_closed(hass, sim):
    """Updating from a version that stored no owner closes the gate once."""
    sim.device.holding[R.PH28_DEU_BMS] = 1
    s = await add_entry(hass, sim)
    entity_id = s.entity_id("switch", "operation_allowed")
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    mock_restore_cache_with_extra_data(hass, [(State(entity_id, "on"), {})])
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()
    await assert_gate_closed(s)
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_restored_gate_allows_requests_straight_away(hass, sim, clock):
    sim.device.holding[R.PH02_ONOFF_BMS] = 1  # set up earlier, kept by the unit
    s = await add_entry(hass, sim)
    entity_id = s.entity_id("switch", "operation_allowed")
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    restore_gate(hass, entity_id, "on", gate_id(s))
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()

    await set_hvac_mode(s, clock, "dry")  # no allow_operation() needed

    assert s.state("climate", CLIMATE).attributes["hvac_action"] == "drying"
    await hass.config_entries.async_unload(s.entry.entry_id)


# ---- the evaporator settings (ADR-0045) ------------------------------------
PER_REQUEST = ("switch", "evaporator_setpoint_per_request")
DEHUMIDIFY_AT = ("number", "evaporator_setpoint_dehumidify")
COOL_AT = ("number", "evaporator_setpoint_cooling")


def assert_evaporator_settings(
    s: Setup, on: bool, dehumidify: float, cooling: float
) -> None:
    """What the three entities show is what the hub holds."""
    hub = s.entry.runtime_data
    assert s.state(*PER_REQUEST).state == ("on" if on else "off")
    assert float(s.state(*DEHUMIDIFY_AT).state) == dehumidify
    assert float(s.state(*COOL_AT).state) == cooling
    assert hub.evaporator_setpoint_per_request is on
    assert hub.evaporator_setpoint_dehumidify == dehumidify
    assert hub.evaporator_setpoint_cooling == cooling


def stored_settings(s: Setup, owner_entry: str, values: tuple) -> list:
    """The three last states, as stored by the entities of entry ``owner_entry``.

    The state itself can be ``unavailable`` (unit offline at shutdown).
    """
    return [
        (
            State(s.entity_id(*entity), "unavailable"),
            {"unique_id": f"{owner_entry}-{entity[1]}", "value": value},
        )
        for entity, value in zip(
            (PER_REQUEST, DEHUMIDIFY_AT, COOL_AT), values, strict=True
        )
    ]


@pytest.mark.parametrize(
    ("values", "own", "expected"),
    [
        ((True, 7.5, 9.0), True, (True, 7.5, 9.0)),
        # Left behind by an earlier entry under the same entity ids.
        ((True, 7.5, 9.0), False, (False, 6.0, 11.0)),
        # Outside the range: kept as stored, for the check before a write.
        ((False, 20.0, 2.0), True, (False, 20.0, 2.0)),
    ],
)
async def test_evaporator_settings_are_restored_only_from_their_own_state(
    hass, sim, values, own, expected
):
    s = await add_entry(hass, sim)
    assert_evaporator_settings(s, False, 6.0, 11.0)  # the defaults
    stored = stored_settings(s, s.entry.entry_id if own else "another", values)
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    mock_restore_cache_with_extra_data(hass, stored)
    s.device.clear_write_log()
    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()

    assert_evaporator_settings(s, *expected)
    assert s.device.write_log == []
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_evaporator_settings_write_nothing_and_keep_their_range(
    hass, setup, clock
):
    setup.device.clear_write_log()
    await setup.service("switch", "turn_on", PER_REQUEST[1])
    await setup.service("number", "set_value", DEHUMIDIFY_AT[1], value=5.0)
    await setup.service("number", "set_value", COOL_AT[1], value=12.0)
    for key, value in (
        (DEHUMIDIFY_AT[1], 4.9),
        (DEHUMIDIFY_AT[1], 10.1),
        (COOL_AT[1], 7.9),
        (COOL_AT[1], 12.1),
    ):
        with pytest.raises(ServiceValidationError):
            await setup.service("number", "set_value", key, value=value)
    await clock.poll()

    assert_evaporator_settings(setup, True, 5.0, 12.0)
    assert setup.device.write_log == []


BRINE = "sensor.brine"


@pytest.mark.parametrize(
    ("data", "options", "guard", "heat"),
    [
        # Options replace the answers given in the config flow as a whole ...
        (
            {"water_circuit": "heating_cooling"},
            {"water_circuit": "brine", "brine_temperature_entity": BRINE},
            True,
            False,
        ),
        # ... so a brine sensor cleared in the options form stays cleared.
        (
            {"water_circuit": "brine", "brine_temperature_entity": BRINE},
            {"water_circuit": "brine"},
            False,
            False,
        ),
        (
            {"water_circuit": "heating_cooling"},
            {"water_circuit": "heating_cooling", "allow_winter_heating": True},
            False,
            True,
        ),
    ],
    ids=["brine-set-in-options", "brine-cleared-in-options", "winter-heating"],
)
async def test_options_are_authoritative_after_restart(
    hass, sim, clock, data, options, guard, heat
):
    hass.states.async_set(BRINE, "5.0", {"unit_of_measurement": "°C"})
    s = await add_entry(hass, sim, **data)
    hass.config_entries.async_update_entry(s.entry, options=options)
    await hass.async_block_till_done()  # the update listener reloads the entry

    await restart(hass, s)
    await allow_operation(s)

    # Without a sensor the guard is not provided: no entity, or one left over in
    # the registry from before, which has no value.
    entity_id = s.entity_id("binary_sensor", "brine_temperature_guard")
    state = hass.states.get(entity_id) if entity_id else None
    assert (state is not None and state.state in ("on", "off")) is guard
    if guard:  # brine at 5 degC: no start
        with pytest.raises(ServiceValidationError, match="Brine temperature guard"):
            await s.service("switch", "turn_on", "dehumidify")
        assert s.device.holding[R.DEU_REQUEST] == 0
    else:
        await s.service("switch", "turn_on", "dehumidify")
        assert s.device.holding[R.DEU_REQUEST] == 1
        await s.service("switch", "turn_off", "dehumidify")
    await clock.settle()
    await s.service("select", "select_option", "season", option="winter")
    await clock.settle()
    modes = s.state("climate", CLIMATE).attributes["hvac_modes"]
    assert ("heat" in modes) is heat
    await hass.config_entries.async_unload(s.entry.entry_id)


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_user_registry_changes_are_kept(hass, setup, clock):
    s = setup
    registry = er.async_get(hass)
    renamed = s.entity_id("sensor", "unit_status")
    registry.async_update_entity(renamed, name="Unit state (mine)")
    disabled = next(
        entry
        for entry in er.async_entries_for_config_entry(registry, s.entry.entry_id)
        if entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    )
    assert hass.states.get(disabled.entity_id) is None
    registry.async_update_entity(disabled.entity_id, disabled_by=None)
    await clock.advance(60)  # HA reloads the entry after an entity is enabled
    assert hass.states.get(disabled.entity_id) is not None
    ids_before = {
        e.entity_id for e in registry.entities.values() if e.platform == DOMAIN
    }

    await restart(hass, s)

    assert registry.async_get(renamed).name == "Unit state (mine)"
    assert registry.async_get(disabled.entity_id).disabled_by is None
    assert hass.states.get(disabled.entity_id) is not None
    assert {
        e.entity_id for e in registry.entities.values() if e.platform == DOMAIN
    } == (ids_before)


async def test_renamed_setup_switches_are_migrated(hass, setup):
    """0.9.x registered PH27 as ``enable_cooling_bms`` and PG02 as a switch."""
    s = setup
    registry = er.async_get(hass)
    prefix = f"{s.entry.entry_id}-"
    assert s.entity_id("switch", "enable_integration") is None
    ph27 = s.entity_id("switch", "enable_integration_bms")
    registry.async_update_entity(ph27, new_unique_id=prefix + "enable_cooling_bms")
    registry.async_get_or_create(
        "switch", DOMAIN, prefix + "enable_integration", config_entry=s.entry
    )

    await restart(hass, s)

    # Same entity (and entity id) under the new key; the PG02 switch is gone.
    assert s.entity_id("switch", "enable_integration_bms") == ph27
    assert s.entity_id("switch", "enable_cooling_bms") is None
    assert s.entity_id("switch", "enable_integration") is None


async def test_active_cooling_keys_become_integration(hass, setup):
    """Up to 0.9.1 register 1139 and PG02 were keyed ``active_cooling``."""
    s = setup
    registry = er.async_get(hass)
    prefix = f"{s.entry.entry_id}-"
    switch = s.entity_id("switch", "integration_request")
    pg02 = s.entity_id("binary_sensor", "integration_available")
    assert await hass.config_entries.async_unload(s.entry.entry_id)
    await hass.async_block_till_done()
    # The registry of an older install: the switch's id still says "active
    # cooling" (its name was "Active cooling (Modbus)"); the binary sensor's
    # id does not.
    registry.async_update_entity(
        switch,
        new_unique_id=prefix + "active_cooling",
        new_entity_id="switch.hrds_active_cooling_modbus",
    )
    registry.async_update_entity(
        pg02, new_unique_id=prefix + "active_cooling_available"
    )

    await hass.config_entries.async_setup(s.entry.entry_id)
    await hass.async_block_till_done()

    assert s.entity_id("switch", "active_cooling") is None
    assert s.entity_id("binary_sensor", "active_cooling_available") is None
    assert (
        s.entity_id("switch", "integration_request")
        == "switch.hrds_integration_request_modbus"
    )
    assert s.entity_id("binary_sensor", "integration_available") == pg02
    assert s.state("switch", "integration_request").state == "off"


# ---- 5. derived state comes back identical -----------------------------------
@pytest.mark.parametrize(
    ("sim_options", "entry_options"),
    [
        ({}, {"installer_device": True}),
        (
            {"overlays": ("display_with_probes",)},
            {"has_display": True, "installer_device": True},
        ),
    ],
    ids=["headless", "display"],
)
async def test_every_entity_comes_back_identical(hass, setup, clock):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    await clock.poll()
    before = entity_states(hass, s)
    issues_before = s.state("sensor", "setup_check").attributes["issues"]
    modes_before = s.state("climate", CLIMATE).attributes["hvac_modes"]
    assert len(before) > 100

    # The gate is restored from the last state like Home Assistant does it.
    gate = s.entity_id("switch", "operation_allowed")
    await restart(hass, s, restore={gate: "on"})
    await Clock(hass).poll()

    assert entity_states(hass, s) == before
    assert s.state("sensor", "setup_check").attributes["issues"] == issues_before
    assert s.state("climate", CLIMATE).attributes["hvac_modes"] == modes_before
