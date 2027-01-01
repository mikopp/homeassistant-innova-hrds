"""Switch platform (read-write 0/1 holding registers and integration settings)."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON

from .const import (
    BINARY_TYPES,
    OPERATION_TYPES,
    SETTING_SWITCH_TYPES,
    MyBinaryEntityDescription,
)
from .entity_common import (
    HintedEntity,
    OwnedRestoreEntity,
    setup_platform_from_types,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    for types_dict, entity_cls in (
        # Before the gate: in force when it opens.
        (SETTING_SWITCH_TYPES, HrdsSettingSwitch),
        (OPERATION_TYPES, HrdsOperationSwitch),
    ):
        await setup_platform_from_types(
            hass=hass,
            entry=entry,
            async_add_entities=async_add_entities,
            types_dict=types_dict,
            entity_cls=entity_cls,
        )
    return await setup_platform_from_types(
        hass=hass,
        entry=entry,
        async_add_entities=async_add_entities,
        types_dict=BINARY_TYPES,
        entity_cls=HrdsSwitch,
    )


class HrdsSwitch(HintedEntity, SwitchEntity):
    """A read-write 0/1 register exposed as a switch."""

    entity_description: MyBinaryEntityDescription

    def _apply_hub_payload(self, payload: Any) -> None:
        if isinstance(payload, str):
            self._attr_is_on = payload.strip().lower() not in {
                "off",
                "0",
                "false",
                "no",
            }
        elif payload is not None:
            self._attr_is_on = bool(payload)

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        await self._hub.setter_function_callback(self, True)

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        await self._hub.setter_function_callback(self, False)


class HrdsOperationSwitch(OwnedRestoreEntity, SwitchEntity):
    """Integration-level gate: allow dehumidify, cooling and fan requests.

    Not backed by a register. Off by default so a freshly connected unit is never
    started before the user has reviewed the setup entities; the last choice is
    restored across restarts, only from this entity's own state (a new entry
    starts closed). A state stored without an owner (written before that check
    existed) is not restored, so the gate is closed once after the update.
    """

    entity_description: MyBinaryEntityDescription
    _attr_is_on = False

    async def async_added_to_hass(self) -> None:
        # Restore before the base class publishes the hub state, so the gate
        # never flickers off on startup.
        own = await self.async_get_own_last_state()
        if own is not None:
            self._attr_is_on = own[0].state == STATE_ON
        self._hub.operation_allowed = self._attr_is_on
        await super().async_added_to_hass()

    def _apply_hub_payload(self, payload: Any) -> None:
        self._attr_is_on = self._hub.operation_allowed

    async def async_turn_on(self, **kwargs) -> None:
        self._hub.set_operation_allowed(True)

    async def async_turn_off(self, **kwargs) -> None:
        self._hub.set_operation_allowed(False)


class HrdsSettingSwitch(HintedEntity, OwnedRestoreEntity, SwitchEntity):
    """A choice the integration holds itself, as a hub attribute named like its key.

    Writes no register. Off by default.
    """

    entity_description: MyBinaryEntityDescription

    async def async_added_to_hass(self) -> None:
        own = await self.async_get_own_last_state()
        if own is not None:
            self._set(own[1].get("value") is True)
        await super().async_added_to_hass()

    @property
    def is_on(self) -> bool:
        return getattr(self._hub, self.entity_description.key)

    @property
    def _stored_value(self) -> bool:
        return self.is_on

    def _set(self, value: bool) -> None:
        setattr(self._hub, self.entity_description.key, value)

    async def async_turn_on(self, **kwargs) -> None:
        self._set(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._set(False)
        self.async_write_ha_state()
