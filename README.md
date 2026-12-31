# 🔌 Centro Controllo Ricarica Dispositivi

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![version](https://img.shields.io/badge/version-v2.0.0-blue.svg)](https://github.com/SalvatoreITA/Centro-Controllo-Ricarica-Dispositivi/releases)
[![license](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![maintainer](https://img.shields.io/badge/maintainer-Salvatore_Lentini_--_DomHouse.it-green.svg)](https://www.domhouse.it)

## 📖 Descrizione

Custom component per Home Assistant che **ricarica da solo** tablet, telefoni e altri dispositivi a batteria: accende la presa quando la batteria è scarica e la spegne quando arriva alla percentuale che vuoi tu. È perfetto per il **tablet a muro**, che così non resta sempre sotto carica.

Bastano il sensore batteria del dispositivo e una presa smart, e si configura tutto dall'interfaccia.

**Indice:** [Caratteristiche](#caratteristiche) · [Requisiti](#requisiti) · [Installazione](#installazione) · [Configurazione](#configurazione) · [Entità](#entita) · [Come funziona](#funziona) · [Notifiche](#notifiche) · [Card](#card) · [Dal package YAML](#package) · [Problemi comuni](#problemi)

<a id="caratteristiche"></a>

## ✨ Caratteristiche

- **Più dispositivi**: aggiungi l'integrazione una volta per ogni dispositivo (tablet, telefono, robot, monopattino...).
- **Ricarica automatica** con soglia di avvio e di stop.
- **Comando manuale** della presa.
- **Tempo in carica**, **tempo a batteria** e **durata dell'ultima ricarica**.
- **Statistiche**: ricariche di oggi, ieri, mese, anno e totali, con azzeramento.
- **Notifiche** push, Google e Alexa con un solo blueprint.
- **Fascia oraria** per gli annunci vocali, anche a cavallo della mezzanotte.
- **Tutto salvato**: soglie, orari e statistiche sopravvivono ai riavvii.

<a id="requisiti"></a>

## 📋 Requisiti

- Home Assistant **2024.11** o successivo.
- Un **sensore batteria** del dispositivo (da 0 a 100), per esempio quello dell'app Home Assistant.
- Una **presa smart** (`switch`) a cui è collegato il caricatore. Vanno bene anche `input_boolean` e `light`.
- *(Facoltativi, per le notifiche)*: l'app Home Assistant per il push, un motore TTS per Google, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) per Alexa.

<a id="installazione"></a>

## 📦 Installazione

### Opzione A — HACS (consigliata)

1. In HACS apri il menu **⋮ → Repository personalizzati**.
2. Incolla `https://github.com/SalvatoreITA/Centro-Controllo-Ricarica-Dispositivi`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca **Centro Controllo Ricarica Dispositivi**, installalo e **riavvia** Home Assistant.

### Opzione B — Manuale

1. Copia la cartella `custom_components/centro_controllo_ricarica/` dentro `config/custom_components/`.
2. **Riavvia** Home Assistant.

<a id="configurazione"></a>

## ⚙️ Configurazione

Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **Centro Controllo Ricarica Dispositivi**.

| Campo | Obbligatorio | Descrizione |
| ----- | ----- | ----- |
| **Nome dispositivo** | Sì | Es. `Tablet`: diventa parte degli entity_id. |
| **Sensore batteria (%)** | Sì | Il sensore con la percentuale di batteria. |
| **Switch / presa per la ricarica** | Sì | La presa a cui è collegato il caricatore. |

Per cambiare sensore o presa in un secondo momento usa **Configura**.

> ⚠️ La ricarica automatica è **attiva da subito** (20% → 80%). Se vuoi prima regolare le soglie, spegni *Ricarica automatica*.

<a id="entita"></a>

## 📊 Entità create

Esempio con nome `Tablet`:

| Entità | Cosa indica |
| ----- | ----- |
| `sensor.ricarica_tablet_batteria` | Livello batteria, con il riepilogo completo negli attributi. |
| `sensor.ricarica_tablet_stato` | `In carica` / `A batteria` / `Non disponibile`. |
| `binary_sensor.ricarica_tablet_in_carica` | Acceso quando la presa è accesa. |
| `sensor.ricarica_tablet_tempo_in_carica` | Da quanti minuti è in carica. |
| `sensor.ricarica_tablet_tempo_a_batteria` | Da quanti minuti va a batteria. |
| `sensor.ricarica_tablet_durata_ultima_ricarica` | Durata dell'ultima ricarica. |
| `sensor.ricarica_tablet_ricariche_oggi` / `_ieri` / `_mese` / `_anno` / `_totali` | Numero di ricariche. |
| `sensor.ricarica_tablet_data_reset` | Data dell'ultimo azzeramento. |

**Comandi e impostazioni:**

| Entità | Cosa fa |
| ----- | ----- |
| `switch.ricarica_tablet_ricarica` | Accende e spegne la presa a mano. |
| `switch.ricarica_tablet_ricarica_automatica` | Attiva la gestione automatica (di base è attiva). |
| `number.ricarica_tablet_soglia_avvio` | La ricarica parte a questa percentuale (di base 20). |
| `number.ricarica_tablet_soglia_stop` | La ricarica si ferma a questa percentuale (di base 80). |
| `switch.ricarica_tablet_notifica_push` / `_notifica_google` / `_notifica_alexa` | Canali di notifica (di base è attivo solo il push). |
| `time.ricarica_tablet_orario_inizio_notifiche` / `_orario_fine_notifiche` | Fascia oraria degli annunci vocali (di base 09:00 - 21:00). |
| `button.ricarica_tablet_reset_statistiche` | Azzera le statistiche. |

C'è anche l'azione `centro_controllo_ricarica.reset_statistiche`, che azzera un dispositivo oppure tutti.

<a id="funziona"></a>

## 🔋 Come funziona

1. La batteria scende alla **soglia di avvio**: la presa si accende e parte l'avviso *Batteria Scarica*.
2. La batteria arriva alla **soglia di stop**: dopo 5 secondi la presa si spegne e parte l'avviso *Ricarica Completata*, con il tempo impiegato.
3. Ogni accensione della presa, automatica o manuale, conta come una ricarica.

La soglia di avvio resta sempre sotto quella di stop: se le incroci, l'altra si sposta da sola.

> ℹ️ Con la ricarica automatica attiva comandano le soglie: se accendi la presa sopra lo stop si rispegne, se la spegni sotto l'avvio si riaccende. Per fare di testa tua spegni *Ricarica automatica*.

<a id="notifiche"></a>

## 🔔 Notifiche (blueprint)

[![Importa blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSalvatoreITA%2FCentro-Controllo-Ricarica-Dispositivi%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdomhouse%2Fcentro_controllo_ricarica_notifiche.yaml)

Importa il blueprint e crea **una sola automazione**, che vale per tutti i dispositivi:

- **Dispositivi in ricarica** *(facoltativo)*: limita gli avvisi ad alcuni dispositivi.
- **Dispositivi notifica push**: scegli dalla tendina i telefoni con l'app Home Assistant.
- **Altri servizi notifica push** *(facoltativo)*: per gruppi notify, Telegram e simili.
- **Google**: media player e motore TTS.
- **Alexa**: media player di Alexa Media Player.

| Avviso | Push | Voce |
| ----- | ----- | ----- |
| Batteria scarica | *Tablet con batteria scarica (20%). Ricarica automatica in corso! 🔌* | *Tablet con batteria scarica. Ricarica automatica in corso* |
| Ricarica completata | *Ricarica batteria Tablet eseguita in ⌛️ 1h 20m* | *Ricarica Tablet eseguita.* |

Il push arriva sempre, Google e Alexa parlano solo nella fascia oraria.

Per le tue automazioni puoi ascoltare l'evento `centro_controllo_ricarica_evento`: trovi `dispositivo`, `tipo` (`batteria_scarica` o `ricarica_completata`), `livello`, `durata`, `titolo`, `messaggio`, `messaggio_vocale` e `in_fascia`.

<a id="card"></a>

## 🎨 Card Lovelace dedicata

Per vedere tutto in plancia c'è la **[DomHouse Ricarica Card](https://github.com/SalvatoreITA/domhouse-ricarica-card)**: scegli il dispositivo e trova da sola tutte le entità. Si installa da HACS come repository personalizzato di tipo **Dashboard**.

[![Anteprima della DomHouse Ricarica Card](https://raw.githubusercontent.com/SalvatoreITA/domhouse-ricarica-card/main/images/preview.png)](https://github.com/SalvatoreITA/domhouse-ricarica-card)

<a id="package"></a>

## 🔁 Passaggio dal package YAML

Se usi il package **Centro Controllo Ricarica Dispositivi** di DomHouse.it, rimuovi il file da `packages/`, riavvia, installa l'integrazione con lo stesso sensore e la stessa presa e importa il blueprint. Le statistiche ripartono da zero.

<a id="problemi"></a>

## 🔧 Problemi comuni

- **La ricarica non parte**: controlla che *Ricarica automatica* sia accesa e che il sensore batteria si aggiorni. L'app Home Assistant invia la batteria solo se il sensore è attivo nelle sue impostazioni.
- **Lo stato è "Non disponibile"**: la presa non risponde a Home Assistant.
- **La presa si spegne appena la accendo**: la batteria è già sopra la soglia di stop. Spegni *Ricarica automatica*.
- **Google e Alexa non parlano**: accendi lo switch del canale e controlla la fascia oraria.
- **Il push non arriva**: se hai rinominato il telefono in Home Assistant, il nome del servizio può essere diverso. Scrivilo a mano in *Altri servizi notifica push*.

## ☕ Supporta il Progetto

Ogni piccolo supporto fa un'enorme differenza: mi aiuta a mantenere vivo l'entusiasmo e mi stimola a creare e condividere nuove soluzioni per la community. Grazie di cuore per il tuo aiuto! 🚀

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/salvatore_dh)

## 📄 Licenza

Distribuito con licenza [MIT](LICENSE).

## ❤️ Crediti
Sviluppato da [Salvatore Lentini - DomHouse.it](https://www.domhouse.it)
