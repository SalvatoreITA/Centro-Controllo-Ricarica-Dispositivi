"""Coordinator del Centro Controllo Ricarica Dispositivi.

Sulla falsariga di Batterie / Elettrodomestici / Light Pir: un coordinator per
ogni dispositivo tiene tutta la logica (livello batteria -> avvio/stop ricarica
-> tempi -> statistiche) e PERSISTE su Store sia le impostazioni regolabili a
runtime sia statistiche e timestamp, così tutto sopravvive ai riavvii.
Le entità sono CoordinatorEntity che leggono da qui e scrivono tramite i setter.

Le notifiche non stanno qui: il coordinator lancia l'evento
`centro_controllo_ricarica_evento` con già dentro titolo, messaggi, canali
abilitati e fascia oraria, e un unico blueprint le smista su push/Google/Alexa.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_OFF
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util, slugify

from .const import (
    CONF_BATTERY,
    CONF_NAME,
    CONF_SWITCH,
    DEFAULT_SETTINGS,
    DOMAIN,
    EVENT_RICARICA,
    EVENT_TYPE_COMPLETED,
    EVENT_TYPE_LOW,
    KEY_AUTO,
    KEY_END,
    KEY_NOTIFY_ALEXA,
    KEY_NOTIFY_GOOGLE,
    KEY_NOTIFY_PUSH,
    KEY_START,
    KEY_START_LEVEL,
    KEY_STOP_LEVEL,
    STATUS_BATTERY,
    STATUS_CHARGING,
    STATUS_UNAVAILABLE,
    STOP_DELAY_SECONDS,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)

DEFAULT_STATS: dict[str, Any] = {
    "oggi": 0,
    "ieri": 0,
    "mese": 0,
    "anno": 0,
    "totale": 0,
    "giorno": None,  # "YYYY-MM-DD" a cui si riferisce "oggi"
    "mese_rif": None,  # "YYYY-MM"
    "anno_rif": None,  # "YYYY"
    "data_reset": None,  # ISO
    "inizio_carica": None,  # ISO
    "inizio_batteria": None,  # ISO
    "durata_ultima": None,  # secondi
    "ultimo_stato": None,  # True = in carica, False = a batteria
}


def format_duration(seconds: float | None) -> str | None:
    """Formatta come il pkg originale: '1d 2h 3m' / '2h 3m' / '3 min'."""
    if seconds is None:
        return None
    total_min = max(0, int(seconds // 60))
    days, rem = divmod(total_min, 1440)
    hours, minutes = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h {minutes}m"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes} min"


def _parse_time(value: str) -> time:
    return time.fromisoformat(value)


class RicaricaCoordinator(DataUpdateCoordinator[None]):
    """Logica e stato di UN dispositivo in ricarica."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_{entry.entry_id}"
        )
        self.entry = entry
        self.entry_id = entry.entry_id
        self._store: Store = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.stats: dict[str, Any] = dict(DEFAULT_STATS)

        self._charging: bool | None = None  # None = switch non disponibile
        self._start_latched = False
        self._stop_latched = False
        self._stop_timer: CALLBACK_TYPE | None = None
        self._unsubs: list[CALLBACK_TYPE] = []

    # ------------------------------------------------------------------ config
    @property
    def device_name(self) -> str:
        return self.entry.data[CONF_NAME]

    @property
    def slug(self) -> str:
        return slugify(self.device_name)

    def _conf(self, key: str) -> Any:
        return self.entry.options.get(key, self.entry.data.get(key))

    @property
    def battery_entity(self) -> str:
        return self._conf(CONF_BATTERY)

    @property
    def switch_entity(self) -> str:
        return self._conf(CONF_SWITCH)

    # ------------------------------------------------------------------ setup
    async def async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        self.settings.update(stored.get("settings", {}))
        self.stats.update(stored.get("stats", {}))
        if self.stats["data_reset"] is None:
            self.stats["data_reset"] = dt_util.now().isoformat()

        self._rollover(dt_util.now())

        # Stato iniziale dello switch (gestisce cambi avvenuti a HA spento)
        self._charging = self._read_switch()
        last = self.stats.get("ultimo_stato")
        if self._charging is not None and last is not None and self._charging != last:
            self._apply_transition(last, self._charging, count=False)
        elif self._charging is not None and last is None:
            key = "inizio_carica" if self._charging else "inizio_batteria"
            self.stats[key] = self.stats[key] or dt_util.now().isoformat()
        if self._charging is not None:
            self.stats["ultimo_stato"] = self._charging

        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [self.battery_entity], self._on_battery_change
            )
        )
        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [self.switch_entity], self._on_switch_change
            )
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._on_midnight, hour=0, minute=0, second=0
            )
        )
        # Aggiorna ogni minuto i sensori di durata
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._on_tick, timedelta(minutes=1)
            )
        )
        self._save()
        self._evaluate()

    async def async_shutdown(self) -> None:
        self._cancel_stop_timer()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self._data_to_save())
        await super().async_shutdown()

    async def _async_update_data(self) -> None:
        return None

    # ------------------------------------------------------------- persistenza
    def _data_to_save(self) -> dict[str, Any]:
        return {"settings": self.settings, "stats": self.stats}

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(self._data_to_save, 1)

    @callback
    def _publish(self) -> None:
        self._save()
        self.async_update_listeners()

    async def async_set_setting(self, key: str, value: Any) -> None:
        # avvio max 99 e stop min 2: devono sempre restare diverse
        if key == KEY_START_LEVEL:
            value = min(99, int(value))
        elif key == KEY_STOP_LEVEL:
            value = max(2, int(value))
        self.settings[key] = value
        # soglie coerenti: avvio sempre sotto lo stop
        if key == KEY_START_LEVEL and value >= self.settings[KEY_STOP_LEVEL]:
            self.settings[KEY_STOP_LEVEL] = min(100, int(value) + 1)
        if key == KEY_STOP_LEVEL and value <= self.settings[KEY_START_LEVEL]:
            self.settings[KEY_START_LEVEL] = max(1, int(value) - 1)
        self._publish()
        self._evaluate()

    # ------------------------------------------------------------ letture HA
    def _read_switch(self) -> bool | None:
        state = self.hass.states.get(self.switch_entity)
        if state is None or state.state not in (STATE_ON, STATE_OFF):
            return None
        return state.state == STATE_ON

    @property
    def battery_level(self) -> float | None:
        state = self.hass.states.get(self.battery_entity)
        if state is None:
            return None
        try:
            return float(state.state)
        except (TypeError, ValueError):
            return None

    @property
    def charging(self) -> bool | None:
        return self._charging

    @property
    def status(self) -> str:
        if self._charging is None:
            return STATUS_UNAVAILABLE
        return STATUS_CHARGING if self._charging else STATUS_BATTERY

    def _since(self, key: str) -> float | None:
        iso = self.stats.get(key)
        if not iso:
            return None
        start = dt_util.parse_datetime(iso)
        if start is None:
            return None
        return (dt_util.now() - start).total_seconds()

    @property
    def seconds_charging(self) -> float | None:
        return self._since("inizio_carica") if self._charging else None

    @property
    def seconds_on_battery(self) -> float | None:
        return self._since("inizio_batteria") if self._charging is False else None

    @property
    def in_time_window(self) -> bool:
        now = dt_util.now().time()
        start = _parse_time(self.settings[KEY_START])
        end = _parse_time(self.settings[KEY_END])
        if start == end:
            return True
        if start < end:
            return start <= now < end
        return now >= start or now < end  # fascia a cavallo della mezzanotte

    # ------------------------------------------------------------ listener
    @callback
    def _on_battery_change(self, event: Event[EventStateChangedData]) -> None:
        self.async_update_listeners()
        self._evaluate()

    @callback
    def _on_switch_change(self, event: Event[EventStateChangedData]) -> None:
        new = self._read_switch()
        if new is None:
            self._charging = None
            self._cancel_stop_timer()
            self._publish()
            return
        last = self.stats.get("ultimo_stato")
        if last is not None and new != last:
            self._apply_transition(last, new, count=True)
        elif last is None:
            key = "inizio_carica" if new else "inizio_batteria"
            self.stats[key] = dt_util.now().isoformat()
        self._charging = new
        self.stats["ultimo_stato"] = new
        if not new:
            self._cancel_stop_timer()
        self._publish()
        self._evaluate()

    @callback
    def _on_tick(self, _now: datetime) -> None:
        self.async_update_listeners()

    @callback
    def _on_midnight(self, now: datetime) -> None:
        self._rollover(now)
        self._publish()

    # ------------------------------------------------------------ logica
    @callback
    def _apply_transition(self, old: bool, new: bool, count: bool) -> None:
        now_iso = dt_util.now().isoformat()
        if new and not old:  # a batteria -> in carica
            self.stats["inizio_carica"] = now_iso
            if count:
                self._rollover(dt_util.now())
                for key in ("oggi", "mese", "anno", "totale"):
                    self.stats[key] += 1
        elif old and not new:  # in carica -> a batteria
            dur = self._since("inizio_carica")
            if dur is not None:
                self.stats["durata_ultima"] = int(dur)
            self.stats["inizio_batteria"] = now_iso

    @callback
    def _rollover(self, now: datetime) -> None:
        today = now.date()
        day = today.isoformat()
        stored_day = self.stats.get("giorno")
        if stored_day != day:
            yesterday = (today - timedelta(days=1)).isoformat()
            self.stats["ieri"] = self.stats["oggi"] if stored_day == yesterday else 0
            self.stats["oggi"] = 0
            self.stats["giorno"] = day
        month = today.strftime("%Y-%m")
        if self.stats.get("mese_rif") != month:
            self.stats["mese"] = 0
            self.stats["mese_rif"] = month
        year = today.strftime("%Y")
        if self.stats.get("anno_rif") != year:
            self.stats["anno"] = 0
            self.stats["anno_rif"] = year

    @callback
    def _evaluate(self) -> None:
        """Avvio/stop automatici, a fronte (come i trigger template del pkg)."""
        level = self.battery_level
        auto = bool(self.settings[KEY_AUTO])
        ok = auto and level is not None

        cond_stop = ok and self._charging is True and level >= self.settings[KEY_STOP_LEVEL]
        cond_start = ok and self._charging is False and level <= self.settings[KEY_START_LEVEL]

        if cond_stop and not self._stop_latched and self._stop_timer is None:
            self._stop_timer = async_call_later(
                self.hass, STOP_DELAY_SECONDS, self._async_do_stop
            )
        if not cond_stop:
            self._cancel_stop_timer()
        if cond_start and not self._start_latched:
            self.hass.async_create_task(self._async_do_start())

        self._stop_latched = cond_stop
        self._start_latched = cond_start

    @callback
    def _cancel_stop_timer(self) -> None:
        if self._stop_timer is not None:
            self._stop_timer()
            self._stop_timer = None

    async def _async_do_stop(self, _now: datetime) -> None:
        self._stop_timer = None
        if not self.settings[KEY_AUTO] or self._charging is not True:
            return
        duration = self._since("inizio_carica")
        await self.async_turn_switch(False)
        self._fire(EVENT_TYPE_COMPLETED, duration)

    async def _async_do_start(self) -> None:
        await self.async_turn_switch(True)
        self._fire(EVENT_TYPE_LOW, None)

    async def async_turn_switch(self, on: bool) -> None:
        await self.hass.services.async_call(
            "homeassistant",
            "turn_on" if on else "turn_off",
            {"entity_id": self.switch_entity},
            blocking=True,
        )

    # ------------------------------------------------------------ notifiche
    @callback
    def _fire(self, kind: str, duration: float | None) -> None:
        name = self.device_name
        level = self.battery_level
        level_txt = f"{level:.0f}%" if level is not None else "?"
        if kind == EVENT_TYPE_COMPLETED:
            dur = format_duration(duration) or "-"
            title = "🔋 Ricarica Completata 🔋"
            message = f"Ricarica batteria {name} eseguita in ⌛️ {dur}"
            tts = f"Ricarica {name} eseguita."
        else:
            dur = None
            title = "🔌 Batteria Scarica 🔌"
            message = f"{name} con batteria scarica ({level_txt}). Ricarica automatica in corso! 🔌"
            tts = f"{name} con batteria scarica. Ricarica automatica in corso"

        self.hass.bus.async_fire(
            EVENT_RICARICA,
            {
                "entry_id": self.entry_id,
                "dispositivo": name,
                "slug": self.slug,
                "tipo": kind,
                "livello": level,
                "durata": dur,
                "durata_secondi": int(duration) if duration is not None else None,
                "titolo": title,
                "messaggio": message,
                "messaggio_vocale": tts,
                "notifica_push": bool(self.settings[KEY_NOTIFY_PUSH]),
                "notifica_google": bool(self.settings[KEY_NOTIFY_GOOGLE]),
                "notifica_alexa": bool(self.settings[KEY_NOTIFY_ALEXA]),
                "in_fascia": self.in_time_window,
            },
        )

    # ------------------------------------------------------------ reset
    async def async_reset_stats(self) -> None:
        for key in ("oggi", "ieri", "mese", "anno", "totale"):
            self.stats[key] = 0
        self.stats["durata_ultima"] = None
        self.stats["data_reset"] = dt_util.now().isoformat()
        self._publish()

    async def async_remove_store(self) -> None:
        await self._store.async_remove()
