"""Switch: ricarica (comanda la presa), ricarica automatica, canali notifica."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    KEY_AUTO,
    KEY_CHARGE_SWITCH,
    KEY_NOTIFY_ALEXA,
    KEY_NOTIFY_GOOGLE,
    KEY_NOTIFY_PUSH,
)
from .entity import RicaricaEntity

_SETTING_ICONS = {
    KEY_AUTO: "mdi:battery-sync",
    KEY_NOTIFY_PUSH: "mdi:cellphone-message",
    KEY_NOTIFY_GOOGLE: "mdi:google-assistant",
    KEY_NOTIFY_ALEXA: "mdi:account-voice",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = [ChargeSwitch(c)]
    entities += [SettingSwitch(c, key) for key in _SETTING_ICONS]
    async_add_entities(entities)


class ChargeSwitch(RicaricaEntity, SwitchEntity):
    """Comando manuale della ricarica: specchio della presa configurata."""

    _attr_icon = "mdi:flash"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_CHARGE_SWITCH, "switch")

    @property
    def available(self) -> bool:
        return self.coordinator.charging is not None

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.charging)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_turn_switch(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_turn_switch(False)


class SettingSwitch(RicaricaEntity, SwitchEntity):
    """Impostazioni on/off persistenti."""

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "switch")
        self._attr_icon = _SETTING_ICONS[key]

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.settings[self._key])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_setting(self._key, False)
