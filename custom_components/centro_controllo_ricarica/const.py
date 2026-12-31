"""Costanti per l'integrazione Centro Controllo Ricarica Dispositivi (DomHouse.it)."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "centro_controllo_ricarica"
VERSION = "2.0.0"
MANUFACTURER = "DomHouse.it"
MODEL = "Centro Controllo Ricarica Dispositivi"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

# Prefisso entity_id: es. sensor.ricarica_tablet_batteria
ENTITY_PREFIX = "ricarica"

# Evento lanciato verso il blueprint delle notifiche
EVENT_RICARICA = f"{DOMAIN}_evento"
EVENT_TYPE_COMPLETED = "ricarica_completata"
EVENT_TYPE_LOW = "batteria_scarica"

# Servizio di reset statistiche
SERVICE_RESET = "reset_statistiche"

# ---- Chiavi di configurazione (config entry data/options) ----
CONF_NAME = "nome"
CONF_BATTERY = "sensore_batteria"
CONF_SWITCH = "switch_ricarica"

# ---- Storage ----
STORAGE_VERSION = 1

# ---- Impostazioni regolabili a runtime (persistenti) ----
KEY_AUTO = "ricarica_automatica"
KEY_START_LEVEL = "soglia_avvio"
KEY_STOP_LEVEL = "soglia_stop"
KEY_NOTIFY_PUSH = "notifica_push"
KEY_NOTIFY_GOOGLE = "notifica_google"
KEY_NOTIFY_ALEXA = "notifica_alexa"
KEY_START = "orario_inizio_notifiche"
KEY_END = "orario_fine_notifiche"

DEFAULT_SETTINGS: dict = {
    KEY_AUTO: True,
    KEY_START_LEVEL: 20,
    KEY_STOP_LEVEL: 80,
    KEY_NOTIFY_PUSH: True,
    KEY_NOTIFY_GOOGLE: False,
    KEY_NOTIFY_ALEXA: False,
    KEY_START: "09:00:00",
    KEY_END: "21:00:00",
}

LEVEL_MIN, LEVEL_MAX = 1, 100

# Ritardo prima di staccare la corrente a carica completata (come nel pkg)
STOP_DELAY_SECONDS = 5

# ---- Chiavi entità di sola lettura ----
KEY_BATTERY = "batteria"
KEY_STATUS = "stato"
KEY_CHARGING = "in_carica"
KEY_CHARGE_SWITCH = "ricarica"
KEY_TIME_CHARGING = "tempo_in_carica"
KEY_TIME_BATTERY = "tempo_a_batteria"
KEY_LAST_DURATION = "durata_ultima_ricarica"
KEY_CYCLES_TODAY = "ricariche_oggi"
KEY_CYCLES_YESTERDAY = "ricariche_ieri"
KEY_CYCLES_MONTH = "ricariche_mese"
KEY_CYCLES_YEAR = "ricariche_anno"
KEY_CYCLES_TOTAL = "ricariche_totali"
KEY_RESET_DATE = "data_reset"
KEY_RESET_BUTTON = "reset_statistiche"

# ---- Stati del sensore "Stato" ----
STATUS_CHARGING = "in_carica"
STATUS_BATTERY = "a_batteria"
STATUS_UNAVAILABLE = "non_disponibile"
STATUS_OPTIONS = [STATUS_CHARGING, STATUS_BATTERY, STATUS_UNAVAILABLE]
