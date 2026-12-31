"""Binary sensor: dispositivo in carica."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, KEY_CHARGING
from .entity import RicaricaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([ChargingSensor(hass.data[DOMAIN][entry.entry_id])])


class ChargingSensor(RicaricaEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_CHARGING, "binary_sensor")

    @property
    def available(self) -> bool:
        return self.coordinator.charging is not None

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.charging)
