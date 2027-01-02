"""hej.luft HRDS+ dehumidifier — Modbus TCP integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    C_AI2_ALLOCATION,
    C_AI3_ALLOCATION,
    C_BRINE_GUARD,
    C_ENABLE_INT_BMS,
    C_FAN_ENTITY,
    C_FAN_MANUAL,
    C_INTEGRATION_AVAILABLE,
    C_INTEGRATION_REQUEST,
    C_SUMMER_SETPOINT_MAX,
    C_SUMMER_SETPOINT_MIN,
    C_WINTER_SETPOINT_MAX,
    C_WINTER_SETPOINT_MIN,
    CONF_AIRFLOW_MAX,
    CONF_ALLOW_WINTER_HEATING,
    CONF_BRINE_MIN_TEMPERATURE,
    CONF_BRINE_TEMPERATURE_ENTITY,
    CONF_HAS_DISPLAY,
    CONF_HOSTID,
    CONF_INSTALLER_DEVICE,
    CONF_MODEL,
    CONF_WATER_CIRCUIT,
    DEFAULT_ALLOW_WINTER_HEATING,
    DEFAULT_BRINE_MIN_TEMPERATURE,
    DEFAULT_HAS_DISPLAY,
    DEFAULT_HOSTID,
    DEFAULT_INSTALLER_DEVICE,
    DEFAULT_MODEL,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_WATER_CIRCUIT,
    DOMAIN,
    INSTALLER_DEVICE_SUFFIX,
    INSTALLER_KEYS,
    MODEL_SPECS,
)
from .entity_common import device_registry_kwargs
from .hub import HrdsModbusHub
from .identity import CannotConnect, WrongDevice, verify_device
from .installer_params import INSTALLER_PREFIX, installer_key

_LOGGER = logging.getLogger(__name__)

# The numbers are set up first and alone: they restore the evaporator settings,
# which must be in force before a request can be raised.
FIRST_PLATFORMS = [Platform.NUMBER]
PLATFORMS = [
    *FIRST_PLATFORMS,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.CLIMATE,
    Platform.BUTTON,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the integration from a config entry."""
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    name = entry.data.get(CONF_NAME)
    host = entry.options.get(CONF_HOST, entry.data.get(CONF_HOST))
    port = entry.options.get(CONF_PORT, entry.data.get(CONF_PORT, DEFAULT_PORT))
    scan_interval = entry.options.get(
        CONF_SCAN_INTERVAL, entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    )
    try:
        scan_interval = max(int(scan_interval), 5)
    except (TypeError, ValueError):
        scan_interval = DEFAULT_SCAN_INTERVAL
    hostid = entry.options.get(CONF_HOSTID, entry.data.get(CONF_HOSTID, DEFAULT_HOSTID))
    try:
        hostid = int(hostid)
    except (TypeError, ValueError):
        hostid = DEFAULT_HOSTID

    model = entry.options.get(CONF_MODEL, entry.data.get(CONF_MODEL, DEFAULT_MODEL))
    spec = MODEL_SPECS.get(model, MODEL_SPECS[DEFAULT_MODEL])
    try:
        airflow_max = float(
            entry.options.get(
                CONF_AIRFLOW_MAX, entry.data.get(CONF_AIRFLOW_MAX, spec["max"])
            )
        )
    except (TypeError, ValueError):
        airflow_max = spec["max"]

    has_display = bool(
        entry.options.get(
            CONF_HAS_DISPLAY, entry.data.get(CONF_HAS_DISPLAY, DEFAULT_HAS_DISPLAY)
        )
    )

    allow_winter_heating = bool(
        entry.options.get(
            CONF_ALLOW_WINTER_HEATING,
            entry.data.get(CONF_ALLOW_WINTER_HEATING, DEFAULT_ALLOW_WINTER_HEATING),
        )
    )
    water_circuit = entry.options.get(
        CONF_WATER_CIRCUIT, entry.data.get(CONF_WATER_CIRCUIT, DEFAULT_WATER_CIRCUIT)
    )
    # Once options exist they are authoritative: clearing the entity in the
    # options form must not fall back to the one given at initial setup.
    brine_source = entry.options if entry.options else entry.data
    brine_entity = brine_source.get(CONF_BRINE_TEMPERATURE_ENTITY) or None
    try:
        brine_min = float(
            brine_source.get(CONF_BRINE_MIN_TEMPERATURE, DEFAULT_BRINE_MIN_TEMPERATURE)
        )
    except (TypeError, ValueError):
        brine_min = DEFAULT_BRINE_MIN_TEMPERATURE
    installer_enabled = bool(
        entry.options.get(
            CONF_INSTALLER_DEVICE,
            entry.data.get(CONF_INSTALLER_DEVICE, DEFAULT_INSTALLER_DEVICE),
        )
    )

    # Refuse to write configuration registers into something that is not an
    # HRDS+ (wrong IP, wrong slave id behind a shared gateway).
    try:
        identity = await hass.async_add_executor_job(verify_device, host, port, hostid)
    except CannotConnect as exc:
        raise ConfigEntryNotReady(
            f"Cannot reach HRDS+ at {host}:{port}: {exc}"
        ) from exc
    except WrongDevice as exc:
        raise ConfigEntryError(
            f"{host}:{port} (unit id {hostid}) is not an HRDS+: {exc}"
        ) from exc

    hub = HrdsModbusHub(
        hass,
        name,
        host,
        port,
        scan_interval,
        hostid,
        airflow_max,
        has_display,
        identity,
        allow_winter_heating,
        water_circuit,
        brine_entity,
        brine_min,
        installer_enabled,
    )

    # Prime the cache before creating entities so they do not sit at `unknown`
    # for a whole scan interval, and so an unreachable device is reported as
    # such instead of setting up permanently-stale entities.
    if not await hass.async_add_executor_job(hub._do_read_cycle):
        raise ConfigEntryNotReady(f"Cannot reach HRDS+ Modbus gateway at {host}:{port}")
    # Installer parameters once per load (the water-check limits only, unless
    # the installer device is on). A failure here only leaves them unknown.
    await hass.async_add_executor_job(hub._do_read_installer)

    # runtime_data is keyed by the config entry, so two entries sharing a name
    # can no longer clobber each other's hub the way hass.data[DOMAIN][name] did.
    entry.runtime_data = hub
    hub.update_brine_guard()
    if brine_entity:
        # Re-judge the guard as soon as the source sensor reports, not only on
        # the next poll.
        entry.async_on_unload(
            async_track_state_change_event(
                hass, [brine_entity], hub.async_brine_state_changed
            )
        )
    # Decided from the primed read-back; changing HA02/HA03 needs a reload.
    hub.update_hidden_keys()

    # Register the devices up front, parent first: the setup and installer
    # devices point at the main one via `via_device_id`, which needs its id.
    registry = dr.async_get(hass)
    main_info, _, _ = device_registry_kwargs(entry, hub)
    main_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id, **main_info
    )
    _, setup_info, installer_info = device_registry_kwargs(entry, hub, main_device.id)
    registry.async_get_or_create(config_entry_id=entry.entry_id, **setup_info)
    if installer_enabled:
        registry.async_get_or_create(config_entry_id=entry.entry_id, **installer_info)
    elif installer_device := registry.async_get_device_by_identifier(
        (DOMAIN, entry.entry_id + INSTALLER_DEVICE_SUFFIX), entry.entry_id
    ):
        # Turned off in the options: the device goes, and its entities with it.
        registry.async_remove_device(installer_device.id)

    _migrate_setup_entities(hass, entry)
    _migrate_renamed_keys(hass, entry, hub.hidden_keys)

    # Same unique id on another platform: HA02/HA03 were numbers up to 0.9.1
    # and are selects now, PM20 was a number up to 0.9.4 and is a sensor now,
    # PE27/PE28 were numbers up to 0.9.7 and are sensors now.
    # Drop the orphaned number entities.
    ent_registry = er.async_get(hass)
    for key in (
        C_AI2_ALLOCATION,
        C_AI3_ALLOCATION,
        C_FAN_MANUAL,
        installer_key("PE27"),
        installer_key("PE28"),
    ):
        if old_id := ent_registry.async_get_entity_id(
            Platform.NUMBER, DOMAIN, f"{entry.entry_id}-{key}"
        ):
            ent_registry.async_remove(old_id)
    # Entities of registers the HRDS+ does not use (ADR-0042): sensors, a
    # switch and the installer parameters that lost their row.
    for platform, key in (
        (Platform.SENSOR, "air_quality"),
        (Platform.SENSOR, "supply_temperature"),
        (Platform.SENSOR, "exhaust_temperature"),
        (Platform.SENSOR, "outdoor_temperature"),
        (Platform.SWITCH, "enable_free_cooling"),
        # PG01: in use, but with one possible value on the HRDS+.
        (Platform.SENSOR, "machine_type"),
        # HC04 and HD01: on the installer device now, as text.
        (Platform.SENSOR, "fan_output_allocation"),
        (Platform.SENSOR, "damper_relay_allocation"),
    ):
        if old_id := ent_registry.async_get_entity_id(
            platform, DOMAIN, f"{entry.entry_id}-{key}"
        ):
            ent_registry.async_remove(old_id)
    for old in er.async_entries_for_config_entry(ent_registry, entry.entry_id):
        key = old.unique_id.removeprefix(f"{entry.entry_id}-")
        if key.startswith(INSTALLER_PREFIX) and key not in INSTALLER_KEYS:
            ent_registry.async_remove(old.entity_id)
    # The sensor was cleared in the options: the guard goes with it (ADR-0014).
    if not brine_entity and (
        old_id := ent_registry.async_get_entity_id(
            Platform.BINARY_SENSOR, DOMAIN, f"{entry.entry_id}-{C_BRINE_GUARD}"
        )
    ):
        ent_registry.async_remove(old_id)
    # The fan entity up to 0.9.4: Modbus can neither switch the fan nor set its
    # speed, so it is shown by sensors now (ADR-0034).
    if old_id := ent_registry.async_get_entity_id(
        Platform.FAN, DOMAIN, f"{entry.entry_id}-{C_FAN_ENTITY}"
    ):
        ent_registry.async_remove(old_id)

    await hass.config_entries.async_forward_entry_setups(entry, FIRST_PLATFORMS)
    await hass.config_entries.async_forward_entry_setups(
        entry, [p for p in PLATFORMS if p not in FIRST_PLATFORMS]
    )
    return True


def _migrate_setup_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Carry the renamed PH27 switch over and drop the PG02 switch.

    PH27 was `enable_cooling_bms` but is the INT request's enable, so the key
    follows the register. The entity id stays as the user has it. PG02 is a
    hardware capability, shown by `integration_available`; its switch
    duplicated that register and is gone.
    """
    registry = er.async_get(hass)
    prefix = entry.entry_id + "-"
    old_uid = prefix + "enable_cooling_bms"
    if entity_id := registry.async_get_entity_id("switch", DOMAIN, old_uid):
        registry.async_update_entity(entity_id, new_unique_id=prefix + C_ENABLE_INT_BMS)
    if entity_id := registry.async_get_entity_id(
        "switch", DOMAIN, prefix + "enable_integration"
    ):
        registry.async_remove(entity_id)


# Keys renamed after a release: (platform, old key, new key). Register 1139 is
# the integration (INT) request, which cools in summer and heats in winter, and
# PG02 says whether the unit has INT; both used to be keyed "active cooling".
RENAMED_KEYS = (
    (Platform.SWITCH, "active_cooling", C_INTEGRATION_REQUEST),
    (Platform.BINARY_SENSOR, "active_cooling_available", C_INTEGRATION_AVAILABLE),
    # Installer parameters up to 0.10.1
    (Platform.NUMBER, "inst_ph07", C_SUMMER_SETPOINT_MIN),
    (Platform.NUMBER, "inst_ph08", C_SUMMER_SETPOINT_MAX),
    (Platform.NUMBER, "inst_ph09", C_WINTER_SETPOINT_MIN),
    (Platform.NUMBER, "inst_ph10", C_WINTER_SETPOINT_MAX),
)


def _migrate_renamed_keys(
    hass: HomeAssistant, entry: ConfigEntry, hidden: frozenset[str]
) -> None:
    """Move entities of a renamed key to the new unique id, history included.

    An entity id that still carries the old key (e.g.
    `switch.hrds_active_cooling_modbus`) follows the new one, unless that id is
    taken; any other entity id stays as it is. A key not shown on this unit is
    left alone, so no entity without a value stays behind.
    """
    registry = er.async_get(hass)
    prefix = entry.entry_id + "-"
    for platform, old, new in RENAMED_KEYS:
        if new in hidden:
            continue
        entity_id = registry.async_get_entity_id(platform, DOMAIN, prefix + old)
        if entity_id is None or registry.async_get_entity_id(
            platform, DOMAIN, prefix + new
        ):
            continue
        changes: dict[str, Any] = {"new_unique_id": prefix + new}
        object_id = entity_id.split(".", 1)[1]
        new_entity_id = f"{platform}.{object_id.replace(old, new)}"
        if old in object_id and not registry.async_is_registered(new_entity_id):
            changes["new_entity_id"] = new_entity_id
        registry.async_update_entity(entity_id, **changes)
        _LOGGER.info(
            "Renamed %s to %s (key %s is now %s)",
            entity_id,
            changes.get("new_entity_id", entity_id),
            old,
            new,
        )


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hub = getattr(entry, "runtime_data", None)
        if hub is not None:
            await hass.async_add_executor_job(hub.shutdown)
    return unload_ok
