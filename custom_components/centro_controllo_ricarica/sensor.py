"""Sensori: batteria, stato, tempi e statistiche ricariche."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    KEY_AUTO,
    KEY_BATTERY,
    KEY_CYCLES_MONTH,
    KEY_CYCLES_TODAY,
    KEY_CYCLES_TOTAL,
    KEY_CYCLES_YEAR,
    KEY_CYCLES_YESTERDAY,
    KEY_LAST_DURATION,
    KEY_RESET_DATE,
    KEY_START_LEVEL,
    KEY_STATUS,
    KEY_STOP_LEVEL,
    KEY_TIME_BATTERY,
    KEY_TIME_CHARGING,
    STATUS_OPTIONS,
)
from .coordinator import format_duration
from .entity import RicaricaEntity

# chiave entità -> (chiave statistica, icona, state_class)
_CYCLES = {
    KEY_CYCLES_TODAY: ("oggi", "mdi:battery-charging-high", SensorStateClass.TOTAL_INCREASING),
    KEY_CYCLES_YESTERDAY: ("ieri", "mdi:calendar-arrow-left", None),
    KEY_CYCLES_MONTH: ("mese", "mdi:calendar-month", SensorStateClass.TOTAL_INCREASING),
    KEY_CYCLES_YEAR: ("anno", "mdi:calendar", SensorStateClass.TOTAL_INCREASING),
    KEY_CYCLES_TOTAL: ("totale", "mdi:counter", SensorStateClass.TOTAL_INCREASING),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [
        BatterySensor(c),
        StatusSensor(c),
        DurationSensor(c, KEY_TIME_CHARGING, "mdi:timer-outline"),
        DurationSensor(c, KEY_TIME_BATTERY, "mdi:timer-sand"),
        DurationSensor(c, KEY_LAST_DURATION, "mdi:history"),
        ResetDateSensor(c),
    ]
    entities += [CyclesSensor(c, key, *spec) for key, spec in _CYCLES.items()]
    async_add_entities(entities)


class BatterySensor(RicaricaEntity, SensorEntity):
    """Livello batteria + riepilogo completo negli attributi (per la card)."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_BATTERY, "sensor")

    @property
    def native_value(self) -> float | None:
        return self.coordinator.battery_level

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        s = c.stats
        return {
            "dispositivo": c.device_name,
            "sensore_batteria": c.battery_entity,
            "switch_ricarica": c.switch_entity,
            "stato": c.status,
            "ricarica_automatica": c.settings[KEY_AUTO],
            "soglia_avvio": c.settings[KEY_START_LEVEL],
            "soglia_stop": c.settings[KEY_STOP_LEVEL],
            "tempo_in_carica": format_duration(c.seconds_charging) if c.charging else "A batteria",
            "tempo_a_batteria": format_duration(c.seconds_on_battery) if c.charging is False else "In ricarica",
            "durata_ultima_ricarica": format_duration(s["durata_ultima"]),
            "ricarica_oggi": s["oggi"],
            "ricarica_ieri": s["ieri"],
            "ricarica_mese": s["mese"],
            "ricarica_anno": s["anno"],
            "ricariche_totali": s["totale"],
            "data_reset": s["data_reset"],
        }


class StatusSensor(RicaricaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUS_OPTIONS
    _attr_icon = "mdi:power-plug-battery"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_STATUS, "sensor")

    @property
    def native_value(self) -> str:
        return self.coordinator.status


class DurationSensor(RicaricaEntity, SensorEntity):
    """Tempo in carica / a batteria / durata ultima ricarica (minuti)."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, key: str, icon: str) -> None:
        super().__init__(coordinator, key, "sensor")
        self._attr_icon = icon

    def _seconds(self) -> float | None:
        c = self.coordinator
        if self._key == KEY_TIME_CHARGING:
            return c.seconds_charging if c.charging else 0
        if self._key == KEY_TIME_BATTERY:
            return c.seconds_on_battery if c.charging is False else 0
        return c.stats["durata_ultima"]

    @property
    def native_value(self) -> int | None:
        sec = self._seconds()
        return None if sec is None else int(sec // 60)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"formattato": format_duration(self._seconds())}


class CyclesSensor(RicaricaEntity, SensorEntity):
    _attr_native_unit_of_measurement = "ricariche"

    def __init__(self, coordinator, key: str, stat: str, icon: str, state_class) -> None:
        super().__init__(coordinator, key, "sensor")
        self._stat = stat
        self._attr_icon = icon
        self._attr_state_class = state_class

    @property
    def native_value(self) -> int:
        return int(self.coordinator.stats[self._stat])


class ResetDateSensor(RicaricaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:calendar-refresh"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, KEY_RESET_DATE, "sensor")

    @property
    def native_value(self) -> datetime | None:
        iso = self.coordinator.stats["data_reset"]
        return dt_util.parse_datetime(iso) if iso else None
