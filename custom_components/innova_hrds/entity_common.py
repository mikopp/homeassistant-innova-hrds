"""Shared entity base and platform setup helpers."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Type, TypeVar

from homeassistant.const import CONF_NAME
from homeassistant.core import State, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.restore_state import ExtraStoredData, RestoreEntity

from .const import (
    ATTR_MANUFACTURER,
    DEFAULT_NAME,
    DOMAIN,
    ENTITIES_DICT,
    ENTITY_HINTS,
    INSTALLER_DEVICE_EXTRA_KEYS,
    INSTALLER_DEVICE_SUFFIX,
    INSTALLER_KEYS,
    SETUP_DEVICE_SUFFIX,
    SETUP_KEYS,
)

_LOGGER = logging.getLogger(__name__)

T = TypeVar("T", bound=Entity)


class HubBackedEntity(Entity):
    """Base entity: holds the hub reference, device info and update hook."""

    entity_description: Any
    _attr_has_entity_name = True
    # Push-only: the hub drives updates, so HA must not also poll each entity.
    _attr_should_poll = False

    def __init__(self, platform_name: str, hub, device_info: dict, description: Any):
        self._platform_name = platform_name
        self._hub = hub
        self._attr_device_info = device_info
        self.entity_description = description

        entry_id = platform_name
        for dom, ident in _identifiers(device_info):
            if dom == DOMAIN:
                # The child devices only change where the entity is listed;
                # its unique id stays keyed on the config entry.
                entry_id = ident.removesuffix(SETUP_DEVICE_SUFFIX).removesuffix(
                    INSTALLER_DEVICE_SUFFIX
                )
                break
        self._attr_unique_id = f"{entry_id}-{description.key}"

    @property
    def available(self) -> bool:
        """Unavailable when the last poll failed or the key was never decoded.

        Home Assistant templates gate on `has_value()`, so an entity that keeps
        reporting its last good reading after the device has gone away is worse
        than one that reports nothing.
        """
        if not self._hub.last_update_success:
            return False
        key = self.entity_description.key
        # Not every entity is backed by a register. Composite entities (climate,
        # fan) aggregate several, and computed sensors are derived after the
        # poll - gating those on a register key would make climate and fan
        # permanently unavailable. They track the poll's health only.
        if key not in ENTITIES_DICT:
            return True
        return key in self._hub.data

    async def async_added_to_hass(self) -> None:
        self._hub.async_add_my_modbus_sensor(self._on_hub_update)
        # Setup primes the cache before creating entities: show that read-back
        # now instead of `unknown` until the first scheduled poll.
        if self._hub.last_update_success:
            self._on_hub_update()

    async def async_will_remove_from_hass(self) -> None:
        self._hub.async_remove_my_modbus_sensor(self._on_hub_update)

    @callback
    def _on_hub_update(self) -> None:
        try:
            self._apply_hub_payload(self._hub.data.get(self.entity_description.key))
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug(
                "apply payload failed for %s: %r", self.entity_description.key, exc
            )
        self.async_write_ha_state()

    def _apply_hub_payload(self, payload: Any) -> None:
        """Map the hub payload onto entity attributes (override in subclasses)."""


class HintedEntity(HubBackedEntity):
    """An entity with its description as `hint` attribute, in the user's language."""

    # The text never changes, so the recorder need not store it with every state.
    _unrecorded_attributes = frozenset({"hint"})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        hint = ENTITY_HINTS.get(self.entity_description.key)
        if hint is None:
            return None
        german = self.hass is not None and self.hass.config.language.startswith("de")
        return {"hint": hint[1] if german else hint[0]}


class _OwnedData(ExtraStoredData):
    """What is stored with a state: its owner (unique id) and maybe the value."""

    def __init__(self, unique_id: str | None, value: Any) -> None:
        self.unique_id = unique_id
        self.value = value

    def as_dict(self) -> dict[str, Any]:
        return {"unique_id": self.unique_id, "value": self.value}


class OwnedRestoreEntity(HubBackedEntity, RestoreEntity):
    """An entity the integration holds itself, restored only with its own state.

    Home Assistant keys restored state by entity id, and a re-added entry gets
    the same entity id as the one it replaces. The stored state therefore
    carries the unique id (which contains the config entry id), and a state
    left behind by another entry is not restored. A state stored without an
    owner is not restored either.
    """

    async def async_get_own_last_state(self) -> tuple[State, dict[str, Any]] | None:
        """The last state and its stored data, if this very entity stored them."""
        last = await self.async_get_last_state()
        extra = await self.async_get_last_extra_data()
        if last is None or extra is None:
            return None
        data = extra.as_dict()
        if data.get("unique_id") != self.unique_id:
            return None
        return last, data

    @property
    def _stored_value(self) -> Any:
        """A value to store beside the state (which can be `unavailable`)."""
        return None

    @property
    def extra_restore_state_data(self) -> ExtraStoredData:
        return _OwnedData(self.unique_id, self._stored_value)


def _identifiers(device_info) -> set:
    """The identifiers of a device info, whatever its type.

    ``DeviceInfo`` is a TypedDict up to Home Assistant 2026.11 and a dataclass
    from 2026.12, where reading it like a dict is deprecated.
    """
    if isinstance(device_info, dict):
        return device_info.get("identifiers") or set()
    return getattr(device_info, "identifiers", None) or set()


def device_registry_kwargs(
    entry, hub, main_device_id: str | None = None
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Return (main, setup, installer) device fields as plain keyword dicts.

    ``main_device_id`` is the registry id of the main device; the two child
    devices link to it with ``via_device_id`` (``via_device`` is deprecated and
    goes away in Home Assistant 2027.8). Leave it out only to build the main
    device itself, before there is an id.

    The dicts go straight to ``DeviceRegistry.async_get_or_create`` and into
    ``DeviceInfo(**fields)``, so no code reads or changes a ``DeviceInfo``
    like a dict (deprecated since Home Assistant 2026.12).

    The device page then separates: the operational surface and post-setup
    configuration on the main device; everything the user must check once
    after connecting on the "setup" child; and the full installer menu, not
    needed for setup or day-to-day use, on the "installer" child.
    """
    identity = hub.identity
    name = entry.data.get(CONF_NAME, DEFAULT_NAME)
    main: dict[str, Any] = {
        "identifiers": {(DOMAIN, entry.entry_id)},
        "name": name,
        "manufacturer": ATTR_MANUFACTURER,
        "model": "HRDS+",
        # The controller's own identification, as read by the identity check.
        "model_id": identity.product_code,
        "sw_version": identity.revision,
    }
    setup: dict[str, Any] = {
        "identifiers": {(DOMAIN, entry.entry_id + SETUP_DEVICE_SUFFIX)},
        "name": f"{name} setup",
        "manufacturer": ATTR_MANUFACTURER,
        "model": "Setup and installer configuration",
    }
    installer: dict[str, Any] = {
        "identifiers": {(DOMAIN, entry.entry_id + INSTALLER_DEVICE_SUFFIX)},
        "name": f"{name} installer",
        "manufacturer": ATTR_MANUFACTURER,
        "model": "Installer menu parameters",
    }
    if main_device_id is not None:
        setup["via_device_id"] = main_device_id
        installer["via_device_id"] = main_device_id
    return main, setup, installer


def build_device_infos(
    entry, hub, main_device_id: str | None = None
) -> tuple[DeviceInfo, DeviceInfo, DeviceInfo]:
    """Return (main, setup, installer) device infos for a config entry."""
    main, setup, installer = device_registry_kwargs(entry, hub, main_device_id)
    return DeviceInfo(**main), DeviceInfo(**setup), DeviceInfo(**installer)


def get_hub_and_device_info(hass, entry) -> tuple:
    """Return (hub_name, hub, {main, setup, installer} device infos)."""
    hub_name = entry.options.get(CONF_NAME, entry.data[CONF_NAME])
    hub = entry.runtime_data
    # The main device is registered in async_setup_entry before the platforms.
    main = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    return hub_name, hub, build_device_infos(entry, hub, main.id if main else None)


def device_info_for(key: str, devices: tuple) -> DeviceInfo:
    """Pick the device an entity key is listed on."""
    main, setup, installer = devices
    if key in SETUP_KEYS:
        return setup
    if key in INSTALLER_KEYS or key in INSTALLER_DEVICE_EXTRA_KEYS:
        return installer
    return main


async def setup_platform_from_types(
    hass,
    entry,
    async_add_entities,
    types_dict: Dict[str, Any],
    entity_cls: Type[T],
) -> bool:
    """Instantiate one entity per entry in types_dict."""
    hub_name, hub, devices = get_hub_and_device_info(hass, entry)
    entities: List[T] = [
        entity_cls(hub_name, hub, device_info_for(desc.key, devices), desc)
        for desc in types_dict.values()
        # Setpoints the unit ignores (no room probe) are not created at all.
        if desc.key not in hub.hidden_keys
    ]
    async_add_entities(entities)
    return True
