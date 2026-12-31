"""Number: soglie di avvio e stop ricarica."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_START_LEVEL, KEY_STOP_LEVEL, LEVEL_MAX, LEVEL_MIN
from .entity import RicaricaEntity

_ICONS = {KEY_START_LEVEL: "mdi:battery-10", KEY_STOP_LEVEL: "mdi:battery"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(LevelNumber(c, key) for key in _ICONS)


class LevelNumber(RicaricaEntity, NumberEntity):
    _attr_native_min_value = LEVEL_MIN
    _attr_native_max_value = LEVEL_MAX
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key, "number")
        self._attr_icon = _ICONS[key]
        if key == KEY_START_LEVEL:
            self._attr_native_max_value = LEVEL_MAX - 1
        else:
            self._attr_native_min_value = LEVEL_MIN + 1

    @property
    def native_value(self) -> float:
        return float(self.coordinator.settings[self._key])

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_setting(self._key, int(value))
