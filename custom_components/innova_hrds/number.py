"""Number platform (read-write numeric holding registers and integration settings)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.number import NumberEntity

from .const import NUMBER_TYPES, SETTING_NUMBER_TYPES, MyNumberEntityDescription
from .entity_common import (
    HintedEntity,
    HubBackedEntity,
    OwnedRestoreEntity,
    setup_platform_from_types,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    await setup_platform_from_types(
        hass=hass,
        entry=entry,
        async_add_entities=async_add_entities,
        types_dict=SETTING_NUMBER_TYPES,
        entity_cls=HrdsSettingNumber,
    )
    return await setup_platform_from_types(
        hass=hass,
        entry=entry,
        async_add_entities=async_add_entities,
        types_dict=NUMBER_TYPES,
        entity_cls=HrdsNumber,
    )


class HrdsNumber(HubBackedEntity, NumberEntity):
    """A read-write numeric register."""

    entity_description: MyNumberEntityDescription

    def _apply_hub_payload(self, payload: Any) -> None:
        self._attr_native_value = payload

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        await self._hub.setter_function_callback(self, value)


class HrdsSettingNumber(HintedEntity, OwnedRestoreEntity, NumberEntity):
    """A value the integration holds itself, as a hub attribute named like its key.

    Writes no register. Home Assistant refuses a value set outside the range. A
    restored value outside it is kept and shown as it is, so that whoever uses
    it sees that it is wrong, falls back to the default and warns (ADR-0045).
    """

    entity_description: MyNumberEntityDescription

    async def async_added_to_hass(self) -> None:
        own = await self.async_get_own_last_state()
        if own is not None and isinstance(value := own[1].get("value"), int | float):
            self._set(float(value))
        await super().async_added_to_hass()

    @property
    def native_value(self) -> float:
        return getattr(self._hub, self.entity_description.key)

    @property
    def _stored_value(self) -> float:
        return self.native_value

    def _set(self, value: float) -> None:
        setattr(self._hub, self.entity_description.key, value)

    async def async_set_native_value(self, value: float) -> None:
        self._set(value)
        self.async_write_ha_state()
