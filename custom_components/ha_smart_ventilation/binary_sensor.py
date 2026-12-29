"""Binary Sensor Plattform: 'Lüften empfohlen' pro Raum."""
from __future__ import annotations

import asyncio
import logging
import math
from urllib.parse import quote
from collections import deque
from datetime import datetime, timedelta

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.components.climate import ClimateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import (
    AddEntitiesCallback,
    async_get_current_platform,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_call_later,
    async_track_time_interval,
)
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .learning import (
    BACKFILL_STEP_MINUTES,
    KEEP_DAYS,
    HeatingRates,
    UsageProfile,
    backfill_days,
    format_windows,
    preheat_minutes,
)
from .const import (
    CO2_WARM_OUTDOOR_OVERRIDE_FACTOR,
    CONF_AC_ENTITY,
    CONF_CO2_ENTITY,
    CONF_CO2_THRESHOLD_CLOSE,
    CONF_CO2_THRESHOLD_OPEN,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_DEHUMIDIFIER_EXTREME_HUMIDITY,
    CONF_DEHUMIDIFIER_TANK_FULL_ENTITY,
    CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
    CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
    CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
    CONF_DEVICE_MAX_RUNTIME_MINUTES,
    CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
    CONF_DISABLE_CLOSE_RECOMMENDATION,
    CONF_FROST_DEBOUNCE_MINUTES,
    CONF_FROST_PROTECTION_TEMP,
    CONF_HEATING_COMFORT_START_WEEKDAY,
    CONF_HEATING_COMFORT_START_WEEKEND,
    CONF_HEATING_STANDBY_START_WEEKDAY,
    CONF_HEATING_STANDBY_START_WEEKEND,
    CONF_HEATING_COMFORT_TEMP,
    CONF_HEATING_SYSTEM,
    DEFAULT_HEATING_SYSTEM,
    HEATING_PRESET_KEYWORDS,
    HEATING_PRESET_KNX_FALLBACK,
    HEATING_SYSTEM_PRESET,
    CONF_HEATING_ENTITY,
    CONF_HEATING_NIGHT_START_WEEKDAY,
    CONF_HEATING_NIGHT_START_WEEKEND,
    CONF_HEATING_NIGHT_TEMP,
    CONF_HEATING_FREE_DAY_ENABLED,
    CONF_HEATING_FREE_DAY_ENTITY,
    CONF_HEATING_WORKDAY_ENTITY,
    CONF_HEATING_WORKDAY_FREE_STATE,
    DEFAULT_HEATING_WORKDAY_FREE_STATE,
    CONF_HEATING_FREE_DAY_STATE,
    CONF_HEATING_PRESENCE_ENTITIES,
    CONF_HEATING_PRESET_BUILDING_PROTECTION,
    CONF_HEATING_PRESET_COMFORT,
    CONF_HEATING_PRESET_NIGHT,
    CONF_HEATING_PRESET_STANDBY,
    CONF_HEATING_SCHEDULE_ENABLED,
    CONF_HEATING_TRIGGER_ENTITY,
    CONF_HEATING_AUTO_LIGHT,
    HEATING_AUTO_LIGHT_ROOM_TYPES,
    HEATING_AUTO_LIGHT_ON_DELAY_MINUTES,
    HEATING_AUTO_LIGHT_HOLD_MINUTES,
    HEATING_AUTO_LIGHT_ON_DELAY_MINUTES_FLOOR,
    HEATING_AUTO_LIGHT_HOLD_MINUTES_FLOOR,
    CONF_HEATING_AUTO_LIGHT,
    HEATING_AUTO_LIGHT_ROOM_TYPES,
    HEATING_AUTO_LIGHT_ON_DELAY_MINUTES,
    HEATING_AUTO_LIGHT_HOLD_MINUTES,
    HEATING_AUTO_LIGHT_ON_DELAY_MINUTES_FLOOR,
    HEATING_AUTO_LIGHT_HOLD_MINUTES_FLOOR,
    CONF_HEATING_TRIGGER_REQUIRE_ALL,
    CONF_USAGE_ENTITIES,
    CONF_ROOM_TYPE,
    CONF_ROOM_TYPE_PROFILES,
    room_type_value,
    CONF_USAGE_LEARNING_ENABLED,
    CONF_USAGE_THRESHOLD_PERCENT,
    CONF_USAGE_MIN_DAYS,
    DEFAULT_USAGE_LEARNING_ENABLED,
    DEFAULT_USAGE_THRESHOLD_PERCENT,
    DEFAULT_USAGE_MIN_DAYS,
    CONF_HEATING_TRIGGER_PROFILE,
    CONF_HEATING_TRIGGER_ON_DELAY_MINUTES,
    CONF_HEATING_TRIGGER_HOLD_MINUTES,
    CONF_HEATING_TYPE,
    CONF_HEATING_PREHEAT_AUTO,
    CONF_HEATING_PREHEAT_MINUTES,
    DEFAULT_HEATING_PREHEAT_AUTO,
    DEFAULT_HEATING_PREHEAT_MINUTES,
    HEATING_PLAN_MIN_SEGMENT_MINUTES,
    PRESET_DEVIATION_THRESHOLD,
    PRESET_REFERENCE_SETTLE_SECONDS,
    HEATING_COMMAND_ATTRIBUTION_SECONDS,
    HEATING_FLOOR_NIGHT_LEAD_MINUTES,
    HEATING_PREHEAT_AUTO_MAX_MINUTES,
    HEATING_SWITCH_LOG_SIZE,
    DEFAULT_HEATING_TRIGGER_PROFILE,
    DEFAULT_HEATING_TRIGGER_ON_DELAY_MINUTES,
    DEFAULT_HEATING_TRIGGER_HOLD_MINUTES,
    CONF_HEATING_STANDBY_TEMP,
    CONF_HEATING_THRESHOLD_TEMP,
    CONF_HEATING_USE_PRESET_MODE,
    CONF_HEATING_IGNORE_WINDOW,
    CONF_HEATING_WINDOW_ENTITY,
    CONF_HEATING_USE_TEMP_SOURCE,
    CONF_HEAT_PROTECTION_TEMP,
    CONF_NO_WINDOW,
    CONF_HUMIDITY_ENTITY,
    CONF_HUMIDITY_PRIORITY_OVER_DURATION,
    CONF_HUMIDITY_THRESHOLD_CLOSE,
    CONF_HUMIDITY_THRESHOLD_OPEN,
    CONF_MAX_OPEN_DURATION_WINTER,
    CONF_MIN_SURPLUS_POWER,
    CONF_MOBILE_ENABLED,
    CONF_MOBILE_NOTIFY_ENTITY,
    CONF_MOBILE_TARGETS,
    CONF_MSG_CLOSE_CO2,
    CONF_MSG_CLOSE_DEFAULT,
    CONF_MSG_CLOSE_DURATION,
    CONF_MSG_CLOSE_FROST,
    CONF_MSG_CLOSE_HEAT,
    CONF_MSG_CLOSE_HUMIDITY,
    CONF_MSG_CLOSE_OUTDOOR_WARMER,
    CONF_MSG_CLOSE_OUTDOOR_WETTER,
    CONF_MSG_DEVICE_WINDOW_CONFLICT,
    CONF_MSG_OPEN_CO2,
    CONF_MSG_OPEN_HUMIDITY,
    CONF_MSG_OPEN_TEMP,
    CONF_MSG_REMINDER,
    CONF_MSG_SHOWER_LONG,
    CONF_MSG_TANK_FULL,
    CONF_OUTDOOR_HUMIDITY_ENTITY,
    CONF_OUTDOOR_TEMP_ENTITY,
    CONF_PERSISTENT_ENABLED,
    CONF_POWER_ENTITY,
    CONF_POWER_GRACE_PERIOD,
    CONF_PRESENCE_ENTITY,
    CONF_REMINDER_INTERVAL,
    CONF_ROOM_NAME,
    CONF_SHOWER_DETECTION_ENABLED,
    CONF_SHOWER_MAX_DURATION,
    CONF_SHOWER_RISE_THRESHOLD,
    CONF_SHOWER_TEMPERATURE_ENTITY,
    CONF_SHUTTER_ENTITY,
    CONF_SONOS_ENTITY,
    CONF_SUMMER_MODE_FORECAST_ATTRIBUTE,
    CONF_SUMMER_MODE_FORECAST_ENTITY,
    CONF_SUMMER_MODE_SWITCH_ENTITY,
    CONF_SUMMER_MODE_THRESHOLD_TEMP,
    CONF_TEMP_ATTRIBUTE,
    CONF_TEMP_MARGIN,
    CONF_TEMP_SOURCE_ENTITY,
    CONF_TEMP_THRESHOLD_CLOSE,
    CONF_TEMP_THRESHOLD_OPEN,
    CONF_TTS_ENTITY,
    CONF_TTS_LIGHT_ENTITY,
    CONF_TTS_PLAYBACK_MODE,
    CONF_TTS_QUIET_END,
    CONF_TTS_QUIET_HOURS_ENABLED,
    CONF_TTS_QUIET_START,
    CONF_TTS_VOLUME,
    CONF_WINDOW_ENTITY,
    CONF_WINTER_OUTDOOR_THRESHOLD,
    DEFAULT_CO2_THRESHOLD_CLOSE,
    DEFAULT_CO2_THRESHOLD_OPEN,
    DEFAULT_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
    DEFAULT_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
    DEFAULT_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
    DEFAULT_DEHUMIDIFIER_EXTREME_HUMIDITY,
    DEFAULT_DEVICE_MAX_RUNTIME_MINUTES,
    DEFAULT_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
    DEFAULT_FROST_DEBOUNCE_MINUTES,
    DEFAULT_FROST_PROTECTION_TEMP,
    DEFAULT_HEATING_COMFORT_TEMP,
    DEFAULT_HEATING_NIGHT_TEMP,
    DEFAULT_HEATING_STANDBY_TEMP,
    DEFAULT_HEATING_THRESHOLD_TEMP,
    DEFAULT_HEATING_FREE_DAY_ENABLED,
    DEFAULT_HEATING_FREE_DAY_STATE,
    DEFAULT_HEATING_USE_PRESET_MODE,
    DEFAULT_HEAT_PROTECTION_TEMP,
    DEFAULT_HUMIDITY_PRIORITY_OVER_DURATION,
    DEFAULT_HUMIDITY_THRESHOLD_CLOSE,
    DEFAULT_HUMIDITY_THRESHOLD_OPEN,
    DEFAULT_MAX_OPEN_DURATION_WINTER,
    DEFAULT_MIN_SURPLUS_POWER,
    DEFAULT_MSG_CLOSE_CO2,
    DEFAULT_MSG_CLOSE_DEFAULT,
    DEFAULT_MSG_CLOSE_DURATION,
    DEFAULT_MSG_CLOSE_FROST,
    DEFAULT_MSG_CLOSE_HEAT,
    DEFAULT_MSG_CLOSE_HUMIDITY,
    DEFAULT_MSG_CLOSE_OUTDOOR_WARMER,
    DEFAULT_MSG_CLOSE_OUTDOOR_WETTER,
    DEFAULT_MSG_DEVICE_WINDOW_CONFLICT,
    DEFAULT_TTS_MSG_DEVICE_WINDOW_CONFLICT,
    DEFAULT_TTS_MSG_CLOSE_CO2,
    DEFAULT_TTS_MSG_CLOSE_DEFAULT,
    DEFAULT_TTS_MSG_CLOSE_DURATION,
    DEFAULT_TTS_MSG_CLOSE_FROST,
    DEFAULT_TTS_MSG_CLOSE_HEAT,
    DEFAULT_TTS_MSG_CLOSE_HUMIDITY,
    DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WARMER,
    DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WETTER,
    DEFAULT_TTS_MSG_OPEN_CO2,
    DEFAULT_TTS_MSG_OPEN_HUMIDITY,
    DEFAULT_TTS_MSG_OPEN_TEMP,
    DEFAULT_TTS_MSG_REMINDER,
    DEFAULT_TTS_MSG_TANK_FULL,
    TTS_PRONUNCIATION,
    DEFAULT_MSG_OPEN_CO2,
    DEFAULT_MSG_OPEN_HUMIDITY,
    DEFAULT_MSG_OPEN_TEMP,
    DEFAULT_MSG_REMINDER,
    DEFAULT_MSG_SHOWER_LONG,
    DEFAULT_MSG_TANK_FULL,
    DEFAULT_POWER_GRACE_PERIOD,
    DEFAULT_REMINDER_INTERVAL,
    DEFAULT_SHOWER_DETECTION_ENABLED,
    DEFAULT_SHOWER_MAX_DURATION,
    DEFAULT_SHOWER_RISE_THRESHOLD,
    DEFAULT_SUMMER_MODE_THRESHOLD_TEMP,
    DEFAULT_TEMP_ATTRIBUTE,
    DEFAULT_TEMP_MARGIN,
    DEFAULT_TEMP_THRESHOLD_CLOSE,
    DEFAULT_TEMP_THRESHOLD_OPEN,
    DEFAULT_TTS_PLAYBACK_MODE,
    DEFAULT_TTS_QUIET_END,
    DEFAULT_TTS_QUIET_HOURS_ENABLED,
    DEFAULT_TTS_QUIET_START,
    DEFAULT_TTS_VOLUME,
    DEFAULT_WINTER_OUTDOOR_THRESHOLD,
    DOMAIN,
    HEATING_MANUAL_OVERRIDE_MAX_HOURS,
    HEATING_PRESENCE_AWAY_DELAY_MINUTES,
    HEATING_PRESENCE_AWAY_DELAY_MINUTES_FLOOR,
    HEATING_TYPE_FLOOR,
    GLOBAL_ENTRY_ID_KEY,
    ROOM_STATUS_ACTION,
    ROOM_STATUS_HINT,
    ROOM_STATUS_KEY,
    ROOM_STATUS_OK,
    WINDOW_NO_NEED_GRACE_MINUTES,
    ROOM_STATUS_SIGNAL,
    SHOWER_END_HUMIDITY_DROP,
    SHOWER_END_NO_PEAK_MINUTES,
    SHOWER_END_TEMP_DROP,
    SHOWER_HUMIDITY_SATURATED,
    SHOWER_MAX_RISE_POINTS,
    SHOWER_PLATEAU_TOLERANCE,
    SHOWER_MAX_BACKDATE_MINUTES,
    SHOWER_MERGE_MIN_RUN_MINUTES,
    SHOWER_MERGE_MINUTES,
    SHOWER_MIN_HISTORY_MINUTES,
    SHOWER_MIN_RISE_POINTS,
    SHOWER_MIN_TEMP_RISE,
    SHOWER_RISE_HEADROOM_FACTOR,
    SHOWER_SATURATED_MAX_MINUTES,
    SHOWER_TEMP_RISE_RECENT_MINUTES,
    SHOWER_RISE_LOOKBACK_MINUTES,
    SHOWER_TICK_SECONDS,
    TTS_PLAYBACK_MODE_PAUSE,
    VERSION_KEY,
)

_LOGGER = logging.getLogger(__name__)

# Wie oft (während "Lüften empfohlen" aktiv ist) die Winter-Höchstdauer und
# eine mögliche Erinnerung erneut geprüft werden.
_TICK_INTERVAL = timedelta(minutes=5)
# Mindestabstand zwischen zwei Ansagen, die durch das Einschalten des Lichts
# ausgelöst werden (CONF_TTS_LIGHT_ENTITY) - verhindert Dauer-Ansagen bei
# schnellem mehrfachem Schalten.
_LIGHT_REPEAT_COOLDOWN = timedelta(minutes=5)

# Anzahl der Einträge im Attribut `push_verlauf` (neueste zuerst).
_PUSH_LOG_SIZE = 12
# Anzahl der Einträge im Attribut `dusche_verlauf` (neueste zuerst).
_SHOWER_LOG_SIZE = 6
# Rückblick/Obergrenze für die Verlaufsabfrage des Fensterkontakts (siehe
# _async_lookup_window_since): neueste Zustände der letzten 30 Tage.
_WINDOW_HISTORY_DAYS = 30
_WINDOW_HISTORY_LIMIT = 500


def _window_since_from_history(
    rows: list[tuple[str, "datetime"]], current: str
) -> "datetime | None":
    """Seit wann steht der Fensterkontakt ununterbrochen im Zustand `current`?

    `rows` sind (Zustand, last_changed)-Paare aus der Verlaufsdatenbank.
    Phasen mit "unavailable"/"unknown" (typisch bei jedem Neustart) werden
    übersprungen: Gesucht ist der erste on/off-Eintrag mit `current` nach
    dem letzten Eintrag mit dem Gegenteil. None, wenn es kein Gegenteil im
    Rückblick gibt oder `current` danach (noch) nicht eingetragen ist
    (die Datenbank schreibt mit einigen Sekunden Verzögerung)."""
    onoff = [(st, ts) for st, ts in sorted(rows, key=lambda r: r[1]) if st in ("on", "off")]
    last_other = None
    for idx, (st, _ts) in enumerate(onoff):
        if st != current:
            last_other = idx
    if last_other is None:
        return None
    for st, ts in onoff[last_other + 1 :]:
        if st == current:
            return ts
    return None

SERVICE_SEND_TEST_PUSH = "send_test_push"
SERVICE_RESET_USAGE_LEARNING = "reset_usage_learning"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Legt die binary_sensor Entität(en) für den konfigurierten Raum an -
    den Haupt-Sensor immer, den separaten "Dusche aktiv"-Sensor nur, falls
    die Duscherkennung für diesen Raum aktiviert ist."""
    room_sensor = SmartVentilationBinarySensor(hass, entry)
    entities: list[BinarySensorEntity] = [room_sensor]
    if entry.data.get(CONF_SHOWER_DETECTION_ENABLED, DEFAULT_SHOWER_DETECTION_ENABLED):
        shower_sensor = SmartVentilationShowerBinarySensor(entry, room_sensor)
        room_sensor.attach_shower_sensor(shower_sensor)
        entities.append(shower_sensor)
    async_add_entities(entities)

    # Entity-Dienst zum Debuggen der Push-Zustellung (siehe
    # SmartVentilationBinarySensor.async_send_test_push). Mehrfaches
    # Registrieren (je Raum-Eintrag) ist bei Entity-Diensten üblich.
    async_get_current_platform().async_register_entity_service(
        SERVICE_SEND_TEST_PUSH, {}, "async_send_test_push"
    )
    async_get_current_platform().async_register_entity_service(
        SERVICE_RESET_USAGE_LEARNING, {}, "async_reset_usage_learning"
    )


class SmartVentilationBinarySensor(BinarySensorEntity, RestoreEntity):
    """True = Lüften wird gerade empfohlen (Fenster sollte offen sein).

    Berücksichtigte Logik:
    - Luftfeuchtigkeit je Raum (unabhängig von Temperatur/Jahreszeit)
    - Öffnen, wenn drinnen zu warm UND draußen spürbar kühler ist
      (Toleranz-Marge gegen Flackern bei Werten nahe der Schwelle)
    - Schließen, sobald draußen wieder spürbar wärmer ist als drinnen
      (Sommer-Nachtkühlung: abends öffnen, morgens schließen) - außer es
      wird gerade noch aus Feuchtigkeitsgründen gelüftet
    - Frost-/Hitzeschutz: unterhalb bzw. oberhalb einer Außentemperatur-
      Grenze wird nie geöffnet, ein bereits offener Zustand wird sofort
      geschlossen - unabhängig vom eigentlichen Öffnen-Grund (Temperatur,
      Luftfeuchtigkeit oder CO2)
    - Winter-Höchstdauer: bei kalter Außentemperatur wird nach einer
      einstellbaren Zeit automatisch zum Schließen aufgefordert, um
      übermäßigen Wärmeverlust zu vermeiden
    - Optionale, wiederkehrende Erinnerung, falls die Empfehlung ignoriert wird
    """

    _attr_device_class = BinarySensorDeviceClass.OPENING
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._config = entry.data
        room = self._config[CONF_ROOM_NAME]

        self._attr_name = f"{room} Lüftungsempfehlung"
        self._attr_unique_id = f"{entry.entry_id}_lueften_empfohlen"
        self._attr_is_on = False

        # Optionaler, separater "Dusche aktiv"-Sensor (siehe async_setup_entry
        # unten) - nur gesetzt, falls die Duscherkennung für diesen Raum
        # aktiviert ist. Referenz wird nach dem Anlegen beider Entitäten via
        # attach_shower_sensor() gesetzt, damit _evaluate() dessen Zustand
        # bei jeder Neubewertung mit aktualisieren kann.
        self._shower_sensor: "SmartVentilationShowerBinarySensor | None" = None

        self._open_since = None
        self._last_notified_at = None
        # Kurzprotokoll der letzten Push-Versuche/-Entscheidungen (neueste
        # zuerst), als Attribut `push_verlauf` sichtbar - nicht über
        # Neustarts hinweg wiederhergestellt (reine Debug-Hilfe).
        self._push_log: deque[str] = deque(maxlen=_PUSH_LOG_SIZE)
        # Kurzprotokoll der letzten Duscherkennungen (Start/Ende, neueste
        # zuerst) als Attribut `dusche_verlauf` - Diagnose-Hilfe für
        # Fehlalarme, nicht über Neustarts hinweg wiederhergestellt.
        self._shower_log: deque[str] = deque(maxlen=_SHOWER_LOG_SIZE)
        self._shower_last_eval: tuple[float, float, float] | None = None
        # Zeitpunkt des Tiefpunkts, ab dem der zuletzt erkannte Anstieg läuft
        self._shower_rise_start = None
        # Zeitpunkt, seit dem diese Entität ihre Werte verfolgt (Start/Neuladen)
        # - im Protokoll als "nach Start" angegeben.
        self._started_at = dt_util.utcnow()
        self._last_reason: str | None = None
        # Welche Größen (temp/humidity/co2) die aktuell offene Empfehlung
        # ausgelöst haben. Nur diese halten sie in ihrer Totzone offen (siehe
        # *_still_needed in _evaluate). None = unbekannt (nach einem Neustart
        # ohne gespeicherten Wert): dann gilt der alte, breite Halt.
        self._open_reasons: set[str] | None = set()
        # Wird beim Herunterfahren gesetzt: dann nichts mehr bewerten oder
        # melden, weil andere Integrationen ihre Sensoren kurz als nicht
        # verfügbar melden und das sonst eine Schließen-Meldung auslöst.
        self._ha_stopping = False
        # Zeitpunkt des letzten ECHTEN Empfehlungswechsels - anders als
        # last_changed der Entität selbst (das Home Assistant bei jedem
        # Neustart auf den Neustart-Zeitpunkt zurücksetzt, siehe README)
        # über RestoreEntity erhalten, da nur beim tatsächlichen Wechsel
        # neu gesetzt (analog zu _open_since).
        self._last_state_change_at = None
        self._unsub_tick = None
        # Zeitpunkt, seit dem der Fensterkontakt im aktuellen Zustand steht
        # (`_window_since_state`): aus der Verlaufsdatenbank gelesen (übersteht
        # Neustarts, bei denen last_changed des Sensors zurückgesetzt wird)
        # bzw. bei einem echten Wechsel im Betrieb direkt übernommen. None,
        # falls unbekannt - die Karte nutzt dann ihren eigenen Rückfall.
        self._window_since: datetime | None = None
        self._window_since_state: str | None = None

        # Ob aktuell eine Push- bzw. persistente Web-Benachrichtigung
        # angezeigt wird, die noch nicht durch eine "clean notification"
        # aufgelöst wurde - siehe _maybe_clear_notifications().
        self._mobile_notification_active = False
        self._persistent_notification_active = False

        # Zuletzt bekannter Wassertank-Status (None = noch nicht initial
        # synchronisiert) sowie eigene "clean notification"-Tracker für die
        # Tank-Benachrichtigung (CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED)
        # - unabhängig von den obigen beiden, da eine eigene notification_id/
        # tag verwendet wird (siehe _tank_notification_id()).
        self._tank_full_state: bool | None = None
        # Zeitpunkt der letzten durch das Licht ausgelösten Ansage (nicht
        # wiederhergestellt: nach einem Neustart darf wieder angesagt werden).
        self._light_repeat_last_at: datetime | None = None
        self._tank_mobile_notification_active = False
        self._tank_persistent_notification_active = False

        # Analoges "clean notification"-Muster für die Fenster-Gerät-
        # Konflikt-Benachrichtigung
        # (CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED, siehe
        # _check_device_window_conflict()) -
        # eigene Tracker-Trios für Luftentfeuchter und Klimaanlage, da beide
        # Konflikte unabhängig voneinander auftreten/enden können. Bewusst
        # NICHT über RestoreEntity wiederhergestellt (wie bereits
        # _mobile_notification_active/_persistent_notification_active) -
        # bleibt die Situation über einen Neustart hinweg bestehen, kann die
        # Benachrichtigung danach einmalig erneut auftauchen, statt dafür
        # eine eigene Wiederherstellungs-Infrastruktur zu brauchen.
        self._dehumidifier_window_conflict_state = False
        self._dehumidifier_window_conflict_mobile_active = False
        self._dehumidifier_window_conflict_persistent_active = False
        self._ac_window_conflict_state = False
        self._ac_window_conflict_mobile_active = False
        self._ac_window_conflict_persistent_active = False

        # Zuletzt kommandierter Soll-Zustand der optionalen Geräte.
        # None = noch nicht initial synchronisiert.
        self._dehumidifier_state: bool | None = None
        self._ac_state: bool | None = None
        # "comfort"/"standby"/"night"/"building_protection" = zuletzt
        # gesetzter Sollwert bzw. Preset, None = noch nicht initial
        # synchronisiert - siehe _update_heating().
        self._heating_state: str | None = None
        # Manuelle Übersteuerung (siehe _resolve_heating_override()): True,
        # sobald das Gerät den zuletzt kommandierten Wert live bestätigt
        # hat (erst dann gilt eine spätere Abweichung als Handeingriff und
        # nicht als nie angekommener Befehl); Zeitpunkt und Regel-Zielmodus
        # ("Basis") der aktuellen Übersteuerung, None = keine aktiv.
        self._heating_confirmed = False
        self._heating_override_since: datetime | None = None
        self._heating_override_baseline: str | None = None
        # Dynamischer Auslöser (siehe _heating_trigger_engaged()): seit wann
        # er ununterbrochen aktiv ist, wann er zuletzt aktiv war, ob er
        # greift; nicht über Neustarts wiederhergestellt (die
        # Einschalt-Verzögerung beginnt danach neu).
        self._trigger_active_since: datetime | None = None
        self._trigger_last_active: datetime | None = None
        self._trigger_engaged = False
        self._trigger_timer = None
        self._auto_light_cache: tuple[datetime, str | None] | None = None

        # Rein informativer Ein-/Ausschalt-Grund für die Dashboard-Karte
        # (neue Geräte-Tabelle, siehe README) - live bei jeder Neubewertung
        # in _evaluate() gesetzt, keine Steuerungswirkung.
        self._dehumidifier_reason = ""
        self._ac_reason = ""
        self._heating_reason = ""
        # Protokoll der Modus-Wechsel (heizung_protokoll).
        self._switch_log: list = []
        self._switch_last_mode: str | None = None
        self._heating_command: tuple | None = None
        # Von der Integration gewollter Heizungs-Modus und seit wann er gilt
        # (nicht der Gerätezustand), sowie ein ggf. verhinderter Comfort.
        self._heating_mode_wanted: str | None = None
        self._heating_mode_since = None
        self._heating_prevented: str | None = None
        # Tatsächlich gemeldeter Heizmodus des heutigen Tages als Liste
        # [Startminute, Modus] (Modus "" = unbekannt), nur zur Anzeige im
        # Heizplan (Lektion 176); wird um Mitternacht zurückgesetzt.
        self._heating_log: list = []
        self._heating_log_day = None
        # Nutzungserkennung (learning.py): gelernte Nutzung je Tagestyp und
        # Stunde, lokal im Store dieses Eintrags gespeichert.
        self._usage = UsageProfile()
        self._usage_store: Store | None = None
        self._usage_note = ""
        # Vorheizen (Lektion 136): gelernte Aufheizrate, laufende Messung
        # eines Comfort-Laufs (Startzeit, Starttemperatur, Höchsttemperatur)
        # und ob der aktuelle Comfort-Zielmodus nur durch die Vorheizzeit
        # zustande kam.
        self._heat_rates = HeatingRates()
        self._heat_rates_store: Store | None = None
        self._heat_run: tuple | None = None
        self._heat_run_closed = False
        self._preheat_lead = 0
        self._preheat_info: dict | None = None
        self._heating_plan_cache: tuple | None = None
        self._comfort_setpoint_cache: float | None = None
        self._comfort_pending_target: float | None = None
        self._comfort_pending_since: datetime | None = None
        # Sollwert je Preset unmittelbar nach dem Wechsel (Vergleichswert für
        # "Sollwert angepasst", Lektion 215); nicht über Neustarts gespeichert.
        self._preset_setpoints: dict[str, float] = {}
        self._preset_ref_preset: str | None = None
        self._preset_ref_pending_since: datetime | None = None
        self._preset_ref_pending_target: float | None = None
        self._preheating = False
        # Vorheizen wird einmal gestartet und bleibt bis zum Beginn der Nutzung
        # bzw. des Zeitplan-Comforts bestehen (Lektion 193) - sonst schrumpft
        # die Vorheizzeit mit der steigenden Temperatur und schaltet zwischen
        # Comfort und Standby hin und her.
        self._preheat_until = None
        self._schedule_preheat_until = None
        # Lernsignal des aktuellen Handeingriffs ("used" = von Hand auf
        # Comfort, "unused" = bewusst abgesenkt, None = unbekannt/keiner).
        self._manual_usage_signal: str | None = None

        # Seit wann die Einspeiseleistung ununterbrochen zu niedrig ist,
        # während das jeweilige Gerät läuft (für die Abschalt-Verzögerung).
        self._dehumidifier_low_power_since = None
        self._ac_low_power_since = None

        # Höchstlaufzeit-Begrenzung (CONF_DEVICE_MAX_RUNTIME_MINUTES, siehe
        # _update_single_device()) - seit wann das jeweilige Gerät LIVE
        # ununterbrochen läuft (nicht über Neustarts hinweg wiederhergestellt,
        # analog zu den Leistungs-Trackern oben - nach einem Neustart beginnt
        # die Zählung neu), sowie bis wann eine nach einem Zwangs-Abschalten
        # erzwungene Ruhezeit gilt.
        self._dehumidifier_max_runtime_since = None
        self._dehumidifier_max_runtime_cooldown_until = None
        self._ac_max_runtime_since = None
        self._ac_max_runtime_cooldown_until = None

        # Seit wann frost_block ununterbrochen aktiv ist (für den Debounce,
        # siehe _evaluate()) - gilt gleichermaßen für einen tatsächlich
        # niedrigen Messwert UND einen fehlenden Außensensor.
        self._frost_block_since = None

        # Seit wann sind alle Heizungs-Personen ununterbrochen nicht "home"
        # (siehe _is_heating_presence_away(); nicht wiederhergestellt).
        self._presence_away_since = None

        # Rollierendes Zeitfenster (Zeitpunkt, Luftfeuchtigkeit) für die
        # Duscherkennung - siehe _update_shower_detection().
        self._humidity_samples: deque[tuple] = deque()
        self._showering = False
        # Ende-Erkennung der Dusche (siehe _shower_end_reason()): Temperatur-
        # Verlauf im selben Fenster, Höchstwerte seit Start, Ausgangstemperatur
        # und die schnellere Minuten-Bewertung während einer laufenden Dusche.
        self._temp_samples: deque[tuple] = deque()
        self._shower_peak_humidity: float | None = None
        self._shower_peak_humidity_at = None
        self._shower_peak_temp: float | None = None
        # Höchste Temperatur der laufenden Dusche und wann sie zuletzt stieg -
        # hält die Dusche bei gesättigter Luftfeuchtigkeit am Leben.
        self._shower_temp_max: float | None = None
        self._shower_temp_rise_at = None
        self._shower_baseline_temp: float | None = None
        self._unsub_shower_tick = None

        # Seit wann Luftentfeuchter/Klimaanlage/Heizung/Dusche ununterbrochen
        # aktiv sind (Dashboard-Karte, Spalte "Laufzeit") - Luftentfeuchter/
        # Klimaanlage/Heizung werden live in extra_state_attributes gepflegt
        # (dort wird ohnehin schon der Live-Zustand für die Anzeige gelesen,
        # siehe Lektion 19), Dusche in _evaluate() neben self._showering.
        self._dehumidifier_on_since = None
        self._ac_on_since = None
        self._heating_on_since = None
        self._shower_on_since = None
        # Ende der letzten Dusche und deren Start: beginnt bald danach wieder
        # eine, gilt sie als dieselbe (SHOWER_MERGE_MINUTES). Nicht über
        # Neustarts hinweg gespeichert.
        self._shower_ended_at = None
        self._shower_series_start = None
        self._shower_announced_before = False
        # True, sobald für die aktuell laufende Dusche schon die Duschdauer-
        # Ansage (CONF_SHOWER_MAX_DURATION) ausgelöst wurde - einmal pro Dusche,
        # wird beim Ende der Dusche zurückgesetzt. Nicht über Neustarts
        # persistiert; stattdessen wird bei einer wiederhergestellten
        # laufenden Dusche vorsorglich True gesetzt (keine Doppelansage).
        self._shower_long_announced = False

        # Dauer des letzten abgeschlossenen Laufs in Minuten (Dashboard-
        # Karte, Spalte "Laufzeit" - zeigt diese, solange das Gerät gerade
        # aus ist, statt nur "–") - beim jeweiligen Aus-Übergang neben
        # `_on_since` gepflegt, siehe extra_state_attributes()/_evaluate().
        self._dehumidifier_last_runtime_minutes = None
        self._ac_last_runtime_minutes = None
        # Startzeitpunkt des letzten (laufenden oder abgeschlossenen) Laufs.
        self._dehumidifier_last_start: datetime | None = None
        self._ac_last_start: datetime | None = None
        self._heating_last_runtime_minutes = None
        self._shower_last_runtime_minutes = None
        # Heizdauer des Ventils heute (hvac_action "heating", ersatzweise
        # command_value > 0): abgeschlossene Sekunden des Tages plus Beginn
        # des laufenden Heizabschnitts. Nur Anzeige (Raum-Dialog); der
        # Tageswert wird per RestoreEntity übernommen, ein laufender
        # Abschnitt nicht (Neustart-Lücke zählt nicht).
        self._valve_day = None
        self._valve_seconds = 0.0
        self._valve_since = None
        # Startzeitpunkt der zuletzt erkannten Dusche (bleibt nach dem Ende
        # stehen, anders als `_shower_on_since`) - Dashboard-Karte, Zeile
        # "Dusche" der Gerätetabelle.
        self._shower_last_start = None

    def attach_shower_sensor(
        self, shower_sensor: "SmartVentilationShowerBinarySensor"
    ) -> None:
        """Verknüpft den separaten 'Dusche aktiv'-Sensor mit diesem Raum -
        siehe async_setup_entry()."""
        self._shower_sensor = shower_sensor

    @property
    def icon(self) -> str:
        return "mdi:window-open-variant" if self._attr_is_on else "mdi:window-closed-variant"

    @property
    def showering(self) -> bool:
        """Aktueller Duscherkennungs-Zustand - vom separaten 'Dusche aktiv'-
        Sensor gelesen (siehe SmartVentilationShowerBinarySensor)."""
        return self._showering

    @staticmethod
    def _co2_blocked_by_warm_outdoor(
        co2: float,
        co2_open: float,
        outdoor_temp: float | None,
        temp_open: float,
    ) -> bool:
        """CO2 öffnet nicht, solange die Außenluft wärmer ist als die
        Temperatur-Obergrenze (Lüften würde den Raum aufheizen) - außer der
        CO2-Wert liegt deutlich über der Öffnen-Schwelle (Faktor
        CO2_WARM_OUTDOOR_OVERRIDE_FACTOR), dann hat die Luftqualität Vorrang.
        Ohne (verfügbaren) Außentemperaturwert kein Block: die Luftqualität
        soll nicht von einem Sensorausfall abhängen (siehe CLAUDE.md
        Lektion 67)."""
        return (
            outdoor_temp is not None
            and outdoor_temp > temp_open
            and co2 <= co2_open * CO2_WARM_OUTDOOR_OVERRIDE_FACTOR
        )

    def _live_reasons(
        self,
        indoor_temp: float | None,
        humidity: float | None,
        co2: float | None,
        outdoor_temp: float | None,
        outdoor_humidity: float | None,
    ) -> tuple[list[str], str]:
        """Für die Dashboard-Karte: welche der drei Öffnen-Gründe (Temperatur/
        Luftfeuchtigkeit/CO2) aktuell live zutreffen (mehrere gleichzeitig
        möglich, siehe CLAUDE.md Lektion 61) sowie ein einzelner, live
        berechneter Schließen-Grund (hier kann strukturell nur einer
        "gewinnen", siehe Lektion 30/61).

        Bewusst KEINE Wiederverwendung der should_open/should_close-Booleans
        aus _evaluate() - diese sind zusätzlich vom aktuellen Zustand
        (self._attr_is_on), Außenluft-Gates und Hysterese abhängig, hier
        geht es dagegen um einen zustandsunabhängigen "liegt der Messwert
        gerade außerhalb des Normalbereichs"-Vergleich, den die Karte für
        ihren Fenster-Mismatch-Abgleich unabhängig von der eigentlichen
        Empfehlung braucht. Die Außenluft-Gates der Öffnen-Gründe gelten
        dabei wie im Backend (siehe CLAUDE.md Lektion 67), damit die Karte
        keinen Auslöser zeigt, der die Empfehlung gar nicht auslöst."""
        temp_open = self._effective(CONF_TEMP_THRESHOLD_OPEN, DEFAULT_TEMP_THRESHOLD_OPEN)
        temp_close = self._effective(CONF_TEMP_THRESHOLD_CLOSE, DEFAULT_TEMP_THRESHOLD_CLOSE)
        # Live-Pendants zu outdoor_cooler_enough/outdoor_drier_enough
        # (siehe _evaluate()) - verhindern, dass "outdoor_warmer"/
        # "outdoor_wetter" direkt nach dem Öffnen aufblitzen, obwohl die
        # Außenluft nach demselben Live-Maßstab, der dort das Öffnen-Gate
        # bildet, noch vorteilhaft ist (siehe CLAUDE.md Lektion 65 - dieselbe
        # Übergangszonen-Inkonsistenz wie im Backend, hier für die Karte).
        margin = self._effective(CONF_TEMP_MARGIN, DEFAULT_TEMP_MARGIN)
        outdoor_cooler_enough_live = (
            outdoor_temp is not None
            and indoor_temp is not None
            and outdoor_temp <= indoor_temp - margin
        )
        outdoor_drier_enough_live = (
            outdoor_humidity is not None
            and humidity is not None
            and indoor_temp is not None
            and outdoor_temp is not None
            and self._absolute_humidity(outdoor_temp, outdoor_humidity)
            < self._absolute_humidity(indoor_temp, humidity)
        )

        # Öffnen-Gründe nur, wenn auch das Backend sie als Öffnen-Grund
        # wertet (Außenluft-Gates aus _evaluate(): ohne konfigurierten
        # Außensensor permissiv, sonst nur bei bestätigtem Vorteil) - sonst
        # zeigt die Karte einen Auslöser, der die Empfehlung gar nicht
        # auslöst (siehe CLAUDE.md Lektion 67).
        outdoor_temp_configured = bool(self._effective(CONF_OUTDOOR_TEMP_ENTITY, None))
        outdoor_humidity_configured = bool(
            self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None)
        )
        open_reasons: list[str] = []
        if (
            indoor_temp is not None
            and indoor_temp > temp_open
            and (not outdoor_temp_configured or outdoor_cooler_enough_live)
        ):
            open_reasons.append("temp")

        hum_open = hum_close = None
        if self._config.get(CONF_HUMIDITY_ENTITY):
            hum_open = self._effective(
                CONF_HUMIDITY_THRESHOLD_OPEN, DEFAULT_HUMIDITY_THRESHOLD_OPEN
            )
            hum_close = self._effective(
                CONF_HUMIDITY_THRESHOLD_CLOSE, DEFAULT_HUMIDITY_THRESHOLD_CLOSE
            )
            if (
                humidity is not None
                and humidity > hum_open
                and (not outdoor_humidity_configured or outdoor_drier_enough_live)
            ):
                open_reasons.append("humidity")

        co2_close = None
        if self._config.get(CONF_CO2_ENTITY):
            co2_open = self._effective(CONF_CO2_THRESHOLD_OPEN, DEFAULT_CO2_THRESHOLD_OPEN)
            co2_close = self._effective(CONF_CO2_THRESHOLD_CLOSE, DEFAULT_CO2_THRESHOLD_CLOSE)
            if (
                co2 is not None
                and co2 > co2_open
                and not self._co2_blocked_by_warm_outdoor(
                    co2, co2_open, outdoor_temp, temp_open
                )
            ):
                open_reasons.append("co2")

        frost_temp = self._effective(CONF_FROST_PROTECTION_TEMP, DEFAULT_FROST_PROTECTION_TEMP)
        heat_temp = self._effective(CONF_HEAT_PROTECTION_TEMP, DEFAULT_HEAT_PROTECTION_TEMP)
        frost_live = outdoor_temp is not None and outdoor_temp <= frost_temp
        heat_live = outdoor_temp is not None and outdoor_temp >= heat_temp
        no_close_rec = self._config.get(CONF_DISABLE_CLOSE_RECOMMENDATION, False)

        close_reason = ""
        if frost_live:
            close_reason = "frost"
        elif heat_live:
            close_reason = "heat"
        elif not no_close_rec:
            if hum_close is not None and humidity is not None and humidity < hum_close:
                close_reason = "humidity"
            elif co2_close is not None and co2 is not None and co2 < co2_close:
                close_reason = "co2"
            elif indoor_temp is not None and indoor_temp < temp_close:
                close_reason = "temp"
            elif (
                outdoor_temp is not None
                and outdoor_temp > temp_open
                and not outdoor_cooler_enough_live
            ):
                close_reason = "outdoor_warmer"
            elif (
                hum_open is not None
                and outdoor_humidity is not None
                and outdoor_temp is not None
                and indoor_temp is not None
                and self._absolute_humidity(outdoor_temp, outdoor_humidity)
                > self._absolute_humidity(indoor_temp, hum_open)
                and not outdoor_drier_enough_live
            ):
                close_reason = "outdoor_wetter"
            elif self._duration_reason_still_valid():
                close_reason = "duration"
            elif self._window_open_without_need(open_reasons, outdoor_temp):
                close_reason = "no_need"

        return open_reasons, close_reason

    def _window_open_minutes(self) -> float | None:
        """Wie lange das Fenster aktuell ununterbrochen offen ist (Minuten),
        aus `_window_since` (Verlaufsdatenbank/letzter Wechsel, Lektion 92).
        None, wenn das Fenster nicht offen ist oder der Zeitpunkt unbekannt
        ist."""
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        if not window_entity or self._window_since is None:
            return None
        state = self.hass.states.get(window_entity)
        if (
            state is None
            or state.state != "on"
            or self._window_since_state != "on"
        ):
            return None
        return max(
            (dt_util.utcnow() - self._window_since).total_seconds() / 60, 0.0
        )

    def _duration_reason_still_valid(self) -> bool:
        """Der zuletzt gespeicherte Schließen-Grund "Winter-Höchstdauer"
        (`_last_reason`) gilt nur für DAS Öffnen des Fensters, bei dem er
        entstand. Wurde das Fenster erst NACH dem Ende der Empfehlung neu
        geöffnet, ist er veraltet und darf nicht für das neue Öffnen
        angezeigt werden (CLAUDE.md Lektion 166)."""
        if self._last_reason != "duration":
            return False
        # Ist das Fenster inzwischen geschlossen, ist die Empfehlung erfüllt.
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        window_state = self.hass.states.get(window_entity) if window_entity else None
        if window_state is not None and window_state.state == "off":
            return False
        if (
            self._window_since is not None
            and self._window_since_state == "on"
            and self._last_state_change_at is not None
            and self._window_since > self._last_state_change_at
        ):
            return False
        return True

    def _window_open_without_need(
        self, open_reasons: list[str], outdoor_temp: float | None
    ) -> bool:
        """Fenster bestätigt offen, obwohl aktuell kein Öffnen-Grund besteht,
        bei Winter-Außentemperatur (gleiche Schwelle wie die Winter-
        Höchstdauer) und mit bekannter Öffnungszeit. Die Schonfrist
        (WINDOW_NO_NEED_GRACE_MINUTES) unterscheidet Hinweis und
        Handlungsbedarf, siehe _compute_room_status()."""
        if open_reasons or outdoor_temp is None:
            return False
        winter_threshold = self._effective(
            CONF_WINTER_OUTDOOR_THRESHOLD, DEFAULT_WINTER_OUTDOOR_THRESHOLD
        )
        if outdoor_temp > winter_threshold:
            return False
        return self._window_open_minutes() is not None

    def _compute_room_status(
        self,
        attrs: dict,
        open_reasons: list[str],
        close_reason: str,
    ) -> tuple[str, list[str]]:
        """Raumstatus (Ampel): "ok" (🟢), "hinweis" (🟠) oder "handlungsbedarf"
        (🔴) plus die Gründe, die die Farbe bestimmen.

        Die Logik stand bis 0.93.x in der Dashboard-Karte und ist unverändert
        hierher gewandert (CLAUDE.md Lektion 103): Karte und Sensor lesen nur
        noch das Ergebnis. Eingaben sind die bereits berechneten Attribute
        (`attrs`), die live berechneten Gründe sowie der Fensterkontakt.
        """
        is_on = bool(self._attr_is_on)
        trigger = (open_reasons[0] if open_reasons else "") if is_on else close_reason
        has_live_reason = trigger != ""
        # Schließen wegen CO2 ist unkritisch (CLAUDE.md Lektion 16/17); die
        # übrigen Komfort-Gründe gelten als "gelöst", sobald das Fenster
        # bereits passt (Lektion 30/32).
        co2_close_exception = (not is_on) and trigger == "co2"
        resolved = (not is_on) and trigger in (
            "humidity",
            "temp",
            "outdoor_warmer",
            "outdoor_wetter",
        )
        no_window = attrs.get("hat_fenster") is False

        reasons: list[str] = []
        if not has_live_reason or co2_close_exception or (no_window and resolved):
            status = ROOM_STATUS_OK
        elif no_window:
            status = ROOM_STATUS_HINT
            reasons.append("kein_fenster")
        else:
            status = ROOM_STATUS_ACTION
            reasons.append("keine_fensterinfo")

        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        window_state = self.hass.states.get(window_entity) if window_entity else None
        if (
            window_state is not None
            and not no_window
            and has_live_reason
            and not co2_close_exception
            and window_state.state in ("on", "off")
        ):
            is_match = is_on == (window_state.state == "on")
            reasons = []
            if is_match:
                status = ROOM_STATUS_OK if resolved else ROOM_STATUS_HINT
                if status == ROOM_STATUS_HINT:
                    reasons.append("wartet_auf_normalisierung")
            else:
                status = ROOM_STATUS_ACTION
                reasons.append("fenster_passt_nicht")
                # Offenes Fenster ohne Lüftungsbedarf: erst nach der
                # Schonfrist Handlungsbedarf, davor nur ein Hinweis.
                minutes = self._window_open_minutes()
                if (
                    trigger == "no_need"
                    and minutes is not None
                    and minutes < WINDOW_NO_NEED_GRACE_MINUTES
                ):
                    status = ROOM_STATUS_HINT
                    reasons = ["fenster_offen_kurz"]

        # Ein sonst grüner Raum wird orange, wenn ein Messwert fehlt oder ein
        # Luftentfeuchter/eine Klimaanlage läuft (rot bleibt rot, die Heizung
        # zählt nicht dazu).
        if status == ROOM_STATUS_OK:
            missing = (
                attrs.get("innentemperatur") is None
                or ("luftfeuchtigkeit" in attrs and attrs["luftfeuchtigkeit"] is None)
                or ("co2" in attrs and attrs["co2"] is None)
            )
            device_running = (
                attrs.get("luftentfeuchter_an") is True or attrs.get("klimaanlage_an") is True
            )
            if missing:
                status = ROOM_STATUS_HINT
                reasons.append("messwert_fehlt")
            if device_running:
                status = ROOM_STATUS_HINT
                reasons.append("geraet_laeuft")
        return status, reasons

    def _publish_room_status(
        self, status: str, reasons: list[str], open_reasons: list[str], close_reason: str
    ) -> None:
        """Legt den Raumstatus für den Sensor "‹Raum› Raumstatus" ab und meldet
        ihm per Dispatcher eine Änderung. Gesendet wird nur bei einer echten
        Änderung, damit das wiederholte Berechnen der Attribute keine
        unnötigen Zustandsschreibvorgänge auslöst."""
        triggers = list(open_reasons) if self._attr_is_on else (
            [close_reason] if close_reason else []
        )
        payload = {
            "status": status,
            "gruende": list(reasons),
            "ausloeser": triggers,
            "lueften_empfohlen": bool(self._attr_is_on),
        }
        cache = self.hass.data.setdefault(DOMAIN, {}).setdefault(ROOM_STATUS_KEY, {})
        entry_id = self._entry.entry_id
        if cache.get(entry_id) == payload:
            return
        cache[entry_id] = payload
        async_dispatcher_send(self.hass, ROOM_STATUS_SIGNAL.format(entry_id))

    @property
    def extra_state_attributes(self) -> dict:
        indoor_temp = self._get_indoor_temperature()
        humidity = self._get_float_state(self._config.get(CONF_HUMIDITY_ENTITY), decimals=0)
        co2 = self._get_float_state(self._config.get(CONF_CO2_ENTITY), decimals=0)
        outdoor_temp_entity = self._effective(CONF_OUTDOOR_TEMP_ENTITY, None)
        outdoor_temp = self._get_float_state(outdoor_temp_entity, decimals=1)
        outdoor_humidity = self._get_float_state(
            self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None), decimals=0
        )
        offene_gruende, schliessgrund_live = self._live_reasons(
            indoor_temp, humidity, co2, outdoor_temp, outdoor_humidity
        )

        attrs = {
            "raum": self._config[CONF_ROOM_NAME],
            "innentemperatur": indoor_temp,
            "schwelle_temperatur_oeffnen": self._effective(
                CONF_TEMP_THRESHOLD_OPEN, DEFAULT_TEMP_THRESHOLD_OPEN
            ),
            "schwelle_temperatur_schliessen": self._effective(
                CONF_TEMP_THRESHOLD_CLOSE, DEFAULT_TEMP_THRESHOLD_CLOSE
            ),
            # Für die Dashboard-Karte (siehe README) - ersetzt die bisherige,
            # in der Jinja-Vorlage selbst nachgebaute Live-Neuberechnung
            # dieser Gründe aus diversen Rohwert-/Schwellen-Attributen (siehe
            # CLAUDE.md, "Custom-Card"-Überlegung): temp/humidity/co2 können
            # gleichzeitig als Öffnen-Grund zutreffen (Lektion 61), auf der
            # Schließen-Seite gewinnt strukturell immer nur einer.
            "offene_gruende": offene_gruende,
            "schliessgrund_live": schliessgrund_live,
        }
        integration_version = self.hass.data.get(DOMAIN, {}).get(VERSION_KEY)
        if integration_version:
            # Nur für die Dashboard-Karte (Versionsanzeige) - identisch für
            # jeden Raum, da es sich um die Version der gesamten Integration
            # handelt, nicht um eine Raum-Eigenschaft.
            attrs["integration_version"] = integration_version
        if self._config.get(CONF_NO_WINDOW, False):
            # Nur gesetzt, wenn "kein Fenster" - Standardfall (Fenster
            # vorhanden) fügt bewusst nichts hinzu, um bestehende Dashboards
            # nicht zu verändern.
            attrs["hat_fenster"] = False
        if outdoor_temp is not None:
            attrs["aussentemperatur"] = outdoor_temp
        if self._config.get(CONF_HUMIDITY_ENTITY):
            attrs["luftfeuchtigkeit"] = humidity
            attrs["schwelle_feuchtigkeit_oeffnen"] = self._effective(
                CONF_HUMIDITY_THRESHOLD_OPEN, DEFAULT_HUMIDITY_THRESHOLD_OPEN
            )
            attrs["schwelle_feuchtigkeit_schliessen"] = self._effective(
                CONF_HUMIDITY_THRESHOLD_CLOSE, DEFAULT_HUMIDITY_THRESHOLD_CLOSE
            )
        if self._config.get(CONF_CO2_ENTITY):
            attrs["co2"] = co2
            attrs["schwelle_co2_oeffnen"] = self._effective(
                CONF_CO2_THRESHOLD_OPEN, DEFAULT_CO2_THRESHOLD_OPEN
            )
            attrs["schwelle_co2_schliessen"] = self._effective(
                CONF_CO2_THRESHOLD_CLOSE, DEFAULT_CO2_THRESHOLD_CLOSE
            )
        if self._config.get(CONF_SHOWER_DETECTION_ENABLED, DEFAULT_SHOWER_DETECTION_ENABLED):
            attrs["duschen_erkannt"] = self._showering
            if self._shower_on_since is not None:
                attrs["dusche_seit"] = self._shower_on_since.isoformat()
            if self._shower_last_start is not None:
                attrs["dusche_letzter_start"] = self._shower_last_start.isoformat()
            if self._shower_last_runtime_minutes is not None:
                attrs["dusche_letzte_laufzeit"] = self._shower_last_runtime_minutes
        if outdoor_humidity is not None:
            attrs["aussen_luftfeuchtigkeit"] = outdoor_humidity
        if humidity is not None and indoor_temp is not None:
            attrs["absolute_luftfeuchtigkeit"] = round(
                self._absolute_humidity(indoor_temp, humidity), 1
            )
        if outdoor_humidity is not None and outdoor_temp is not None:
            attrs["aussen_absolute_luftfeuchtigkeit"] = round(
                self._absolute_humidity(outdoor_temp, outdoor_humidity), 1
            )
        if humidity is not None and indoor_temp is not None:
            dew = self._dew_point(indoor_temp, humidity)
            if dew is not None:
                attrs["taupunkt"] = round(dew, 1)
        if outdoor_humidity is not None and outdoor_temp is not None:
            dew = self._dew_point(outdoor_temp, outdoor_humidity)
            if dew is not None:
                attrs["aussen_taupunkt"] = round(dew, 1)
        # Entity-IDs der angezeigten Werte/Geräte - die JS-Karte öffnet damit
        # per Klick die Detailansicht (more-info) der jeweiligen Entität.
        linked_entities = {
            "innentemperatur": self._config.get(CONF_TEMP_SOURCE_ENTITY),
            "luftfeuchtigkeit": self._config.get(CONF_HUMIDITY_ENTITY),
            "co2": self._config.get(CONF_CO2_ENTITY),
            "aussentemperatur": outdoor_temp_entity,
            "aussen_luftfeuchtigkeit": self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None),
            "fenster": self._config.get(CONF_WINDOW_ENTITY),
            "luftentfeuchter": self._config.get(CONF_DEHUMIDIFIER_ENTITY),
            "luftentfeuchter_tank": self._config.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY),
            "klimaanlage": self._config.get(CONF_AC_ENTITY),
            "rollladen": self._area_cover_entity_id(),
            "heizung": self._get_heating_entity_id(),
            "sommermodus": self._effective(CONF_SUMMER_MODE_SWITCH_ENTITY, None),
            "absolute_luftfeuchtigkeit": self._sensor_entity_id(
                self._entry.entry_id, "absolute_luftfeuchtigkeit"
            ),
            "aussen_absolute_luftfeuchtigkeit": self._sensor_entity_id(
                self.hass.data.get(DOMAIN, {}).get(GLOBAL_ENTRY_ID_KEY),
                "aussen_absolute_luftfeuchtigkeit",
            ),
            "taupunkt": self._sensor_entity_id(self._entry.entry_id, "taupunkt"),
            "raumstatus": self._sensor_entity_id(self._entry.entry_id, "raumstatus"),
            "aussen_taupunkt": self._sensor_entity_id(
                self.hass.data.get(DOMAIN, {}).get(GLOBAL_ENTRY_ID_KEY),
                "aussen_taupunkt",
            ),
            "dusche": (
                self._shower_sensor.entity_id if self._shower_sensor is not None else None
            ),
        }
        attrs["entitaeten"] = {k: v for k, v in linked_entities.items() if v}

        # Effektiv wirksame Benachrichtigungsmethoden - für Dashboards, die
        # anzeigen wollen, worüber ein Raum tatsächlich benachrichtigt.
        # Sprachausgabe ist aktiv, sobald der Raum mindestens einen
        # Lautsprecher ausgewählt hat - kein eigener Ja/Nein-Schalter mehr,
        # keine globale Einstellung.
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        if sonos_entities:
            attrs["sprachausgabe_aktiv"] = True
            attrs["sprachausgabe_lautsprecher"] = sonos_entities
        if self._effective(CONF_MOBILE_ENABLED, False):
            attrs["app_aktiv"] = True
            app_targets = [
                t.get(CONF_MOBILE_NOTIFY_ENTITY)
                for t in self._get_mobile_targets()
                if t.get(CONF_MOBILE_NOTIFY_ENTITY)
            ]
            if app_targets:
                attrs["app_ziele"] = app_targets
        if self._effective(CONF_PERSISTENT_ENABLED, False):
            attrs["persistent_aktiv"] = True
        if self._open_since is not None:
            attrs["empfehlung_aktiv_seit"] = self._open_since.isoformat()
        if self._last_state_change_at is not None:
            attrs["letzter_wechsel"] = self._last_state_change_at.isoformat()
        if self._attr_is_on and self._open_reasons:
            attrs["geoeffnet_wegen"] = sorted(self._open_reasons)
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        if window_entity and self._window_since is not None:
            window_state = self.hass.states.get(window_entity)
            if window_state is not None and window_state.state == self._window_since_state:
                attrs["fenster_seit"] = self._window_since.isoformat()
        if self._last_notified_at is not None:
            attrs["letzte_benachrichtigung"] = self._last_notified_at.isoformat()
        if self._push_log:
            attrs["push_verlauf"] = list(self._push_log)
        if self._shower_log:
            attrs["dusche_verlauf"] = list(self._shower_log)
        if self._last_reason is not None:
            attrs["letzter_grund"] = self._last_reason
        if self._config.get(
            CONF_DEHUMIDIFIER_ENTITY
        ) and not self._device_entity_missing(self._config[CONF_DEHUMIDIFIER_ENTITY]):
            dehumidifier_on = self._is_device_on(self._config[CONF_DEHUMIDIFIER_ENTITY])
            if dehumidifier_on:
                if self._dehumidifier_on_since is None:
                    self._dehumidifier_on_since = dt_util.utcnow()
                self._dehumidifier_last_start = self._dehumidifier_on_since
                attrs["luftentfeuchter_seit"] = self._dehumidifier_on_since.isoformat()
            else:
                if self._dehumidifier_on_since is not None:
                    self._dehumidifier_last_runtime_minutes = int(
                        (dt_util.utcnow() - self._dehumidifier_on_since).total_seconds()
                        / 60
                    )
                self._dehumidifier_on_since = None
            attrs["luftentfeuchter_an"] = dehumidifier_on
            if self._dehumidifier_last_start is not None:
                attrs["luftentfeuchter_letzter_start"] = (
                    self._dehumidifier_last_start.isoformat()
                )
            if self._dehumidifier_last_runtime_minutes is not None:
                attrs["luftentfeuchter_letzte_laufzeit"] = (
                    self._dehumidifier_last_runtime_minutes
                )
            attrs["luftentfeuchter_grund"] = self._dehumidifier_reason
        tank_full_entity = self._config.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY)
        if tank_full_entity:
            # Rein informativ für die Dashboard-Karte (Zusatz "(Fehler)" beim
            # Luftentfeuchter-Status) - live gelesen, kein RestoreEntity nötig,
            # da es sich um eine fremde, bereits selbst zustandsbehaftete
            # Entität handelt, keinen internen Zustand dieser Integration.
            tank_full_state = self.hass.states.get(tank_full_entity)
            attrs["luftentfeuchter_tank_fehler"] = (
                tank_full_state is not None and tank_full_state.state == "on"
            )
        if self._config.get(CONF_AC_ENTITY) and not self._device_entity_missing(
            self._config[CONF_AC_ENTITY]
        ):
            ac_on = self._is_device_on(self._config[CONF_AC_ENTITY])
            if ac_on:
                if self._ac_on_since is None:
                    self._ac_on_since = dt_util.utcnow()
                self._ac_last_start = self._ac_on_since
                attrs["klimaanlage_seit"] = self._ac_on_since.isoformat()
            else:
                if self._ac_on_since is not None:
                    self._ac_last_runtime_minutes = int(
                        (dt_util.utcnow() - self._ac_on_since).total_seconds() / 60
                    )
                self._ac_on_since = None
            attrs["klimaanlage_an"] = ac_on
            if self._ac_last_start is not None:
                attrs["klimaanlage_letzter_start"] = self._ac_last_start.isoformat()
            if self._ac_last_runtime_minutes is not None:
                attrs["klimaanlage_letzte_laufzeit"] = self._ac_last_runtime_minutes
            attrs["klimaanlage_grund"] = self._ac_reason
        heating_entity = self._get_heating_entity_id()
        if heating_entity and not self._device_entity_missing(heating_entity):
            # "heizung_modus" ist nicht wie bei Luftentfeuchter/Klimaanlage
            # ein einfaches Ein/Aus, sondern eine von vier Stufen (Comfort/
            # Standby/Nacht/Gebäudeschutz). Bei aktiver Preset-Steuerung
            # (siehe CONF_HEATING_USE_PRESET_MODE) wird dafür direkt der
            # live vom Gerät gemeldete preset_mode zurück auf unsere vier
            # Bezeichner gemappt - genauer als eine Temperatur-Näherung,
            # da z. B. ein vom Nutzer direkt am Thermostat gewählter,
            # unbekannter Preset ehrlich als "kein bekannter Modus" (None)
            # erkannt wird statt geraten zu werden. Ohne (wirksame)
            # Preset-Steuerung bleibt es bei der ursprünglichen Näherung
            # "welchem der drei Sollwerte (Comfort/Standby/Nacht) der
            # aktuell eingestellte Sollwert am nächsten liegt" (Lektion
            # 19/33/40) - Gebäudeschutz kennt dabei keinen eigenen
            # Zahlen-Sollwert, kommt in dieser Näherung also nie vor.
            # "heizung_an" bleibt als einfaches Ein/Aus für die
            # Geräte-Tabelle erhalten (an = Comfort, aus = jede andere
            # Stufe - alle "zurückgefahren").
            if self._heating_preset_mode_effective(heating_entity):
                heating_mode_active = self._get_heating_mode_from_live_preset(heating_entity)
                current_target = self._get_heating_target_temperature(heating_entity)
            else:
                comfort_temp = self._effective(CONF_HEATING_COMFORT_TEMP, DEFAULT_HEATING_COMFORT_TEMP)
                standby_temp = self._effective(CONF_HEATING_STANDBY_TEMP, DEFAULT_HEATING_STANDBY_TEMP)
                night_temp = self._effective(CONF_HEATING_NIGHT_TEMP, DEFAULT_HEATING_NIGHT_TEMP)
                current_target = self._get_heating_target_temperature(heating_entity)
                if current_target is None:
                    heating_mode_active = None
                else:
                    heating_mode_active = min(
                        ("comfort", comfort_temp),
                        ("standby", standby_temp),
                        ("night", night_temp),
                        key=lambda pair: abs(current_target - pair[1]),
                    )[0]
            if heating_mode_active == "comfort":
                if self._heating_on_since is None:
                    self._heating_on_since = dt_util.utcnow()
                attrs["heizung_seit"] = self._heating_on_since.isoformat()
            else:
                if self._heating_on_since is not None:
                    self._heating_last_runtime_minutes = int(
                        (dt_util.utcnow() - self._heating_on_since).total_seconds() / 60
                    )
                self._heating_on_since = None
            attrs["heizung_an"] = heating_mode_active == "comfort"
            if self._heating_last_runtime_minutes is not None:
                attrs["heizung_letzte_laufzeit"] = self._heating_last_runtime_minutes
            attrs["heizung_modus"] = heating_mode_active
            self._log_heating_actual(heating_mode_active)
            self._track_heating_switch(heating_entity, heating_mode_active)
            if self._track_heating_valve(heating_entity):
                attrs["heizung_heizdauer_heute"] = int(self._valve_seconds // 60)
                attrs["heizung_heizdauer_tag"] = self._valve_day.isoformat()
                if self._valve_since is not None:
                    attrs["heizung_heizt_seit"] = self._valve_since.isoformat()
            if self._heating_log:
                attrs["heizung_tagesverlauf"] = [list(e) for e in self._heating_log]
                attrs["heizung_tagesverlauf_tag"] = self._heating_log_day.isoformat()
            attrs["heizung_zieltemperatur"] = current_target
            ref_value, ref_deviates = self._update_preset_reference(
                self._get_heating_live_preset_mode(heating_entity), current_target
            )
            if ref_value is not None:
                attrs["heizung_preset_sollwert"] = ref_value
                attrs["heizung_sollwert_abweichend"] = ref_deviates
            if self._preset_setpoints:
                attrs["heizung_preset_sollwerte"] = {
                    k: round(v, 2) for k, v in self._preset_setpoints.items()
                }
            attrs["heizung_grund"] = self._heating_reason
            if self._switch_log:
                attrs["heizung_protokoll"] = [dict(e) for e in self._switch_log]
            attrs.update(self._usage_attributes())
            day_plan = self._heating_day_plan()
            if day_plan:
                attrs["heizung_tagesplan"] = day_plan
            if self._heating_mode_wanted is not None:
                attrs["heizung_soll_modus"] = self._heating_mode_wanted
                if self._heating_mode_since is not None:
                    attrs["heizung_modus_seit"] = self._heating_mode_since.isoformat()
            if self._heating_prevented:
                attrs["heizung_verhindert"] = self._heating_prevented
            heat_rate = self._heat_rates.median_rate()
            if heat_rate is not None:
                attrs["heizung_aufheizrate"] = round(heat_rate, 2)
            if self._heating_type() is not None:
                attrs["heizung_vorheizzeit"] = self._preheat_lead
                if self._preheat_info:
                    info = {
                        k: (round(v, 2) if isinstance(v, float) else v)
                        for k, v in self._preheat_info.items()
                        if v is not None
                    }
                    attrs["heizung_vorheizung"] = info
            if self._heating_override_since is not None:
                attrs["heizung_uebersteuert"] = True
                attrs["heizung_uebersteuerung_seit"] = (
                    self._heating_override_since.isoformat()
                )
                if self._heating_override_baseline:
                    attrs["heizung_uebersteuerung_basis"] = (
                        self._heating_override_baseline
                    )
        summer_mode_entity = self._effective(CONF_SUMMER_MODE_SWITCH_ENTITY, None)
        if summer_mode_entity and not self._device_entity_missing(summer_mode_entity):
            attrs["sommermodus_an"] = self._is_summer_mode_active()
        # Raumstatus (Ampel) - zuletzt, da er die Geräte-/Messwert-Attribute
        # oben auswertet.
        room_status, room_status_reasons = self._compute_room_status(
            attrs, offene_gruende, schliessgrund_live
        )
        attrs["raumstatus"] = room_status
        attrs["raumstatus_gruende"] = room_status_reasons
        self._publish_room_status(
            room_status, room_status_reasons, offene_gruende, schliessgrund_live
        )
        return attrs

    async def async_added_to_hass(self) -> None:
        """Beobachtet relevante Entitäten und stellt zunächst den Zustand
        von vor einem Neustart wieder her (RestoreEntity) - ohne das würde
        jede Neubewertung nach einem Neustart immer von "aus" ausgehen und
        bei aktuell noch gültigen Bedingungen fälschlich einen Zustands-
        wechsel (und damit eine Benachrichtigung) auslösen, obwohl sich
        nichts geändert hat.
        """
        await super().async_added_to_hass()

        @callback
        def _on_ha_stop(_event: Event) -> None:
            self._ha_stopping = True

        self.async_on_remove(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _on_ha_stop)
        )

        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._attr_is_on = last_state.state == "on"
            attrs = last_state.attributes
            if self._attr_is_on:
                restored = attrs.get("geoeffnet_wegen")
                self._open_reasons = (
                    set(restored) if isinstance(restored, list) else None
                )
            if "empfehlung_aktiv_seit" in attrs:
                self._open_since = dt_util.parse_datetime(
                    attrs["empfehlung_aktiv_seit"]
                )
            if "letzter_wechsel" in attrs:
                self._last_state_change_at = dt_util.parse_datetime(
                    attrs["letzter_wechsel"]
                )
            if "letzter_grund" in attrs and attrs["letzter_grund"] != "frost_unavailable":
                # "frost_unavailable" ist ein seit 0.35.0 entfernter Grund-Code
                # (siehe CLAUDE.md, Lektion 11) - ohne diesen Ausschluss würde
                # ein vor dem Update gespeicherter, seitdem nie neu berechneter
                # Wert (Raum bleibt durchgehend "aus", solange der Sensor
                # weiterhin fehlt, also ohne neuen Zustandswechsel) bei jedem
                # Neustart unverändert wiederhergestellt und weiterhin als
                # veralteter Auslöser angezeigt.
                self._last_reason = attrs["letzter_grund"]
            if "luftentfeuchter_tank_fehler" in attrs:
                # Verhindert eine erneute Tank-Benachrichtigung direkt nach
                # jedem Neustart, solange der Tank ununterbrochen voll
                # bleibt (siehe _check_tank_full()) - analog zur Wieder-
                # herstellung von _dehumidifier_state/_ac_state direkt
                # darunter.
                self._tank_full_state = bool(attrs["luftentfeuchter_tank_fehler"])
            if "luftentfeuchter_an" in attrs:
                self._dehumidifier_state = bool(attrs["luftentfeuchter_an"])
            if "klimaanlage_an" in attrs:
                self._ac_state = bool(attrs["klimaanlage_an"])
            if "heizung_modus" in attrs and attrs["heizung_modus"] in (
                "comfort",
                "standby",
                "night",
                "building_protection",
            ):
                self._heating_state = attrs["heizung_modus"]
            switches = attrs.get("heizung_protokoll")
            if isinstance(switches, list):
                self._switch_log = [dict(e) for e in switches if isinstance(e, dict)][
                    -HEATING_SWITCH_LOG_SIZE:
                ]
            if attrs.get("heizung_modus"):
                self._switch_last_mode = attrs["heizung_modus"]
            log = attrs.get("heizung_tagesverlauf")
            if (
                isinstance(log, list)
                and attrs.get("heizung_tagesverlauf_tag") == dt_util.now().date().isoformat()
            ):
                self._heating_log = [
                    [int(e[0]), str(e[1])]
                    for e in log
                    if isinstance(e, (list, tuple)) and len(e) == 2
                ]
                self._heating_log_day = dt_util.now().date()
            valve_minutes = attrs.get("heizung_heizdauer_heute")
            if (
                isinstance(valve_minutes, (int, float))
                and attrs.get("heizung_heizdauer_tag") == dt_util.now().date().isoformat()
            ):
                self._valve_day = dt_util.now().date()
                self._valve_seconds = max(0.0, float(valve_minutes) * 60)
            if attrs.get("heizung_soll_modus") in (
                "comfort",
                "standby",
                "night",
                "building_protection",
            ):
                self._heating_mode_wanted = attrs["heizung_soll_modus"]
                if attrs.get("heizung_modus_seit"):
                    self._heating_mode_since = dt_util.parse_datetime(
                        attrs["heizung_modus_seit"]
                    )
            known_refs = attrs.get("heizung_preset_sollwerte")
            if isinstance(known_refs, dict):
                for key, val in known_refs.items():
                    try:
                        self._preset_setpoints[str(key)] = float(val)
                    except (TypeError, ValueError):
                        continue
            if attrs.get("heizung_uebersteuerung_seit"):
                self._heating_override_since = dt_util.parse_datetime(
                    attrs["heizung_uebersteuerung_seit"]
                )
                self._heating_override_baseline = attrs.get(
                    "heizung_uebersteuerung_basis"
                )
            # Laufzeit-Zeitstempel wiederherstellen (sonst zeigt die
            # Dashboard-Karte nach jedem Neustart fälschlich "0 Min", obwohl
            # das Gerät schon länger läuft) - werden beim nächsten Lesen von
            # extra_state_attributes sofort korrigiert, falls das Gerät
            # zwischenzeitlich tatsächlich aus war (siehe dort).
            if "luftentfeuchter_seit" in attrs:
                self._dehumidifier_on_since = dt_util.parse_datetime(
                    attrs["luftentfeuchter_seit"]
                )
            if "klimaanlage_seit" in attrs:
                self._ac_on_since = dt_util.parse_datetime(attrs["klimaanlage_seit"])
            # Letzter Start: gespeicherter Wert, sonst (Update von einer
            # Version ohne dieses Attribut) der laufende Lauf.
            if attrs.get("luftentfeuchter_letzter_start"):
                self._dehumidifier_last_start = dt_util.parse_datetime(
                    attrs["luftentfeuchter_letzter_start"]
                )
            else:
                self._dehumidifier_last_start = self._dehumidifier_on_since
            if attrs.get("klimaanlage_letzter_start"):
                self._ac_last_start = dt_util.parse_datetime(
                    attrs["klimaanlage_letzter_start"]
                )
            else:
                self._ac_last_start = self._ac_on_since
            if "heizung_seit" in attrs:
                self._heating_on_since = dt_util.parse_datetime(attrs["heizung_seit"])
            if "dusche_seit" in attrs:
                self._shower_on_since = dt_util.parse_datetime(attrs["dusche_seit"])
                self._shower_long_announced = self._shower_on_since is not None
            if "dusche_letzter_start" in attrs:
                self._shower_last_start = dt_util.parse_datetime(
                    attrs["dusche_letzter_start"]
                )
            elif self._shower_on_since is not None:
                self._shower_last_start = self._shower_on_since
            # Letzte abgeschlossene Laufzeit wiederherstellen (sonst würde
            # die Dashboard-Karte nach jedem Neustart, bevor der nächste
            # Lauf beendet ist, wieder auf "–" zurückfallen).
            if "luftentfeuchter_letzte_laufzeit" in attrs:
                self._dehumidifier_last_runtime_minutes = attrs[
                    "luftentfeuchter_letzte_laufzeit"
                ]
            if "klimaanlage_letzte_laufzeit" in attrs:
                self._ac_last_runtime_minutes = attrs["klimaanlage_letzte_laufzeit"]
            if "heizung_letzte_laufzeit" in attrs:
                self._heating_last_runtime_minutes = attrs["heizung_letzte_laufzeit"]
            if "dusche_letzte_laufzeit" in attrs:
                self._shower_last_runtime_minutes = attrs["dusche_letzte_laufzeit"]

        tracked = [self._config[CONF_TEMP_SOURCE_ENTITY]]
        for key in (
            CONF_HUMIDITY_ENTITY,
            CONF_CO2_ENTITY,
            CONF_WINDOW_ENTITY,
            CONF_HEATING_WINDOW_ENTITY,
            CONF_POWER_ENTITY,
        ):
            value = self._config.get(key)
            if value:
                tracked.append(value)
        shower_temp_entity = self._config.get(CONF_SHOWER_TEMPERATURE_ENTITY)
        if shower_temp_entity and self._config.get(
            CONF_SHOWER_DETECTION_ENABLED, DEFAULT_SHOWER_DETECTION_ENABLED
        ):
            tracked.append(shower_temp_entity)

        if self._get_heating_entity_id():
            tracked.extend(self._trigger_entities())

        # Nutzungserkennung: Signale und Personen verfolgen (jede Änderung
        # löst eine Neubewertung und damit eine Beobachtung aus) und den
        # gespeicherten Verlauf laden; fehlt er, im Hintergrund aus dem
        # Recorder nachladen.
        usage_entities = self._usage_entities()
        if usage_entities:
            tracked.extend(usage_entities)
            tracked.extend(self._config.get(CONF_HEATING_PRESENCE_ENTITIES) or [])
        if self._usage_learning_available():
            self._usage_store = Store(
                self.hass, 1, f"{DOMAIN}_usage_{self._entry.entry_id}"
            )
            stored = await self._usage_store.async_load()
            self._usage = UsageProfile((stored or {}).get("days"))
            if usage_entities and self._usage.observed_days() < KEEP_DAYS // 2:
                self._entry.async_create_background_task(
                    self.hass,
                    self._async_backfill_usage(),
                    f"{DOMAIN}_usage_backfill_{self._entry.entry_id}",
                )

        # Gelernte Aufheizrate (nur mit gewählter Heizungsart): eigener
        # Store, unabhängig von der Nutzungserkennung.
        if self._heating_type() is not None:
            self._heat_rates_store = Store(
                self.hass, 1, f"{DOMAIN}_heatrate_{self._entry.entry_id}"
            )
            stored_rates = await self._heat_rates_store.async_load()
            self._heat_rates = HeatingRates((stored_rates or {}).get("rates"))

        # Außentemperatur/-luftfeuchtigkeit kommen ausschließlich aus "Smart
        # Climate Optionen" - direkt verfolgen, falls beim Hinzufügen
        # bereits gesetzt (siehe Hinweis in der README zur Reaktivität bei
        # reiner Startreihenfolge-Abhängigkeit).
        outdoor_entity = self._effective(CONF_OUTDOOR_TEMP_ENTITY, None)
        if outdoor_entity:
            tracked.append(outdoor_entity)
        outdoor_humidity_entity = self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None)
        if outdoor_humidity_entity:
            tracked.append(outdoor_humidity_entity)

        # Der Wassertank-Sensor wird - anders als Luftentfeuchter/Klimaanlage/
        # Heizung (siehe Lektion 19/31, bewusst nicht verfolgt, da nur live in
        # extra_state_attributes gelesen) - hier gezielt verfolgt, aber NUR
        # wenn die Tank-Benachrichtigung aktiviert ist: Für diesen neuen Zweck
        # (siehe _check_tank_full()) wird eine zeitnahe Reaktion auf das
        # Vollwerden gebraucht, nicht nur eine gelegentliche Aktualisierung
        # der Dashboard-Anzeige.
        if self._config.get(CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED):
            tank_full_entity = self._config.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY)
            if tank_full_entity:
                tracked.append(tank_full_entity)

        self.async_on_remove(
            async_track_state_change_event(self.hass, tracked, self._handle_state_change)
        )
        # Licht-Entität (nur mit Lautsprechern): Schaltet das Licht von "aus"
        # auf "an", werden offene Ansagen wiederholt (siehe
        # _repeat_announcements_on_light()).
        light_entity = self._config.get(CONF_TTS_LIGHT_ENTITY)
        if light_entity and self._as_list(self._config.get(CONF_SONOS_ENTITY)):
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [light_entity], self._handle_light_change
                )
            )
        # Geräte-Entitäten (Luftentfeuchter/Klimaanlage/Heizung, Tankstatus)
        # werden nur für die Anzeige verfolgt: Ändert sich ihr Zustand, wird
        # lediglich der Sensorzustand neu geschrieben (extra_state_attributes
        # liest sie live), die Lüftungslogik wird NICHT neu bewertet. Ohne das
        # zeigte die Karte ein ein-/ausgeschaltetes Gerät erst bei der nächsten
        # Neubewertung (bis zu 5 Minuten später), weil z. B. direkt nach dem
        # eigenen turn_on das Gerät noch "aus" meldet.
        device_entities = self._device_entities_to_track()
        if device_entities:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, device_entities, self._handle_device_state_change
                )
            )
        # Läuft dauerhaft (nicht nur während "Lüften empfohlen" aktiv ist):
        # wird auch für die Geräte-Steuerung benötigt, z. B. um nach
        # unzureichender Einspeiseleistung später erneut zu prüfen.
        self._unsub_tick = async_track_time_interval(
            self.hass, self._handle_tick, _TICK_INTERVAL
        )
        self.async_on_remove(self._stop_tick_timer)
        self.async_on_remove(self._stop_shower_tick)
        self.async_on_remove(self._stop_trigger_timer)
        await self._evaluate()

    def _device_entities_to_track(self) -> list[str]:
        """Entity-IDs der konfigurierten Geräte (Luftentfeuchter, Klimaanlage,
        Heizung) und des Tankstatus-Sensors - für die Live-Anzeige."""
        entities = [
            self._config.get(CONF_DEHUMIDIFIER_ENTITY),
            self._config.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY),
            self._config.get(CONF_AC_ENTITY),
            self._get_heating_entity_id(),
        ]
        return list(dict.fromkeys(e for e in entities if e))

    @callback
    def _handle_light_change(self, event: Event) -> None:
        """Licht von "aus" auf "an": offene Ansagen wiederholen. Ein Wechsel
        aus "unavailable"/"unknown" (z. B. Neustart) zählt bewusst nicht."""
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")
        if (
            old_state is not None
            and new_state is not None
            and old_state.state == "off"
            and new_state.state == "on"
        ):
            self.hass.async_create_task(self._repeat_announcements_on_light())

    def _pending_recommendation_message(self) -> str | None:
        """Sprachtext (siehe _speech_message()) der aktuell noch offenen
        Lüftungsempfehlung - oder None.

        Öffnen: Empfehlung aktiv und das Fenster ist (laut Kontakt) noch nicht
        offen (ohne Fensterkontakt zählt die Empfehlung selbst). Schließen:
        Empfehlung aus, das Fenster ist bestätigt offen und wurde schon vor
        dem Wechsel der Empfehlung geöffnet (sonst hat es die Person
        eigenständig geöffnet, es gibt nichts zu schließen). Bewusst still
        bleibende Gründe (CO2, fehlender Frost-Sensor) werden nicht wiederholt."""
        if self._attr_is_on:
            if not self._window_action_needed(True):
                return None
            return self._speech_message(True, self._last_reason)
        if self._last_reason in (None, "co2") or not self._is_window_confirmed_open():
            return None
        window_state = self.hass.states.get(self._config.get(CONF_WINDOW_ENTITY))
        if (
            window_state is None
            or self._last_state_change_at is None
            or window_state.last_changed > self._last_state_change_at
        ):
            return None
        return self._speech_message(False, self._last_reason)

    async def _repeat_announcements_on_light(self) -> None:
        """Sagt bei jedem Einschalten des Lichts (Mindestabstand
        _LIGHT_REPEAT_COOLDOWN) offene Dinge an: erst "Wassertank voll", dann die
        noch offene Lüftungsempfehlung - als EINE Ansage, damit sich zwei
        aufeinanderfolgende tts.speak-Aufrufe nicht gegenseitig abbrechen.
        Nachtruhe unterdrückt wie sonst."""
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        tts_entity = self._effective(CONF_TTS_ENTITY, None)
        if not sonos_entities or not tts_entity or self._is_tts_quiet_hours_active():
            return
        now = dt_util.utcnow()
        if (
            self._light_repeat_last_at is not None
            and now - self._light_repeat_last_at < _LIGHT_REPEAT_COOLDOWN
        ):
            return
        parts: list[str] = []
        if self._tank_full_state:
            parts.append(self._tank_speech_message())
        recommendation = self._pending_recommendation_message()
        if recommendation:
            parts.append(recommendation)
        if not parts:
            return
        self._light_repeat_last_at = now
        await self._play_tts(
            sonos_entities, tts_entity, " ".join(parts), "Licht an"
        )

    @callback
    def _handle_device_state_change(self, event: Event) -> None:
        """Zustand einer Geräte-Entität hat sich geändert: den eigenen
        Zustand neu schreiben, damit die Karte das Gerät sofort live zeigt.
        Ändern sich Preset oder Sollwert der Heizung, folgt zusätzlich eine
        Neubewertung - ein Handeingriff wird so sofort erkannt und nicht
        erst beim nächsten Takt (sonst ginge er bei einem Neustart in
        dieser Zeit verloren)."""
        self.async_write_ha_state()
        heating_entity = self._get_heating_entity_id()
        if not heating_entity or event.data.get("entity_id") != heating_entity:
            return
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")
        if old_state is None or new_state is None:
            return
        if any(
            old_state.attributes.get(key) != new_state.attributes.get(key)
            for key in ("preset_mode", "temperature")
        ):
            self.hass.async_create_task(self._evaluate())

    @callback
    def _handle_state_change(self, event: Event) -> None:
        # Echter Fensterwechsel im Betrieb (auch über "nicht verfügbar"
        # hinweg): last_changed des neuen Zustands ist dann der richtige
        # Zeitpunkt. Direkt nach dem Start (noch nichts bekannt) liest
        # _evaluate() stattdessen die Verlaufsdatenbank.
        new_state = event.data.get("new_state")
        if (
            new_state is not None
            and event.data.get("entity_id") == self._config.get(CONF_WINDOW_ENTITY)
            and new_state.state in ("on", "off")
            and self._window_since_state is not None
            and new_state.state != self._window_since_state
        ):
            self._window_since = new_state.last_changed
            self._window_since_state = new_state.state
        self.hass.async_create_task(self._evaluate())

    async def _async_lookup_window_since(
        self, entity_id: str, current: str
    ) -> datetime | None:
        """Liest aus der Verlaufsdatenbank, seit wann der Fensterkontakt im
        Zustand `current` steht (None, falls nicht ermittelbar - z. B. Recorder
        nicht geladen, Entität ausgeschlossen oder kein Wechsel im Rückblick)."""
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.history import (
                state_changes_during_period,
            )

            start = dt_util.utcnow() - timedelta(days=_WINDOW_HISTORY_DAYS)
            result = await get_instance(self.hass).async_add_executor_job(
                lambda: state_changes_during_period(
                    self.hass,
                    start,
                    entity_id=entity_id,
                    no_attributes=True,
                    descending=True,
                    limit=_WINDOW_HISTORY_LIMIT,
                    include_start_time_state=False,
                )
            )
            rows = [(st.state, st.last_changed) for st in result.get(entity_id, [])]
        except Exception:  # noqa: BLE001 - Verlauf ist nur eine Komfort-Anzeige
            _LOGGER.debug("Fensterverlauf für %s nicht lesbar", entity_id, exc_info=True)
            return None
        return _window_since_from_history(rows, current)

    async def _async_update_window_since(self) -> None:
        """Ermittelt einmal je Fensterzustand den Zeitpunkt aus dem Verlauf
        (beim Start); spätere Wechsel übernimmt _handle_state_change."""
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        if not window_entity:
            return
        state = self.hass.states.get(window_entity)
        if state is None or state.state not in ("on", "off"):
            return
        if self._window_since_state == state.state:
            return
        self._window_since_state = state.state
        self._window_since = None
        # Im Hintergrund, damit eine langsame Datenbank (z. B. direkt nach dem
        # Start) die erste Neubewertung nicht aufhält.
        self._entry.async_create_background_task(
            self.hass,
            self._async_resolve_window_since(window_entity, state.state),
            f"{DOMAIN}_window_since_{self._entry.entry_id}",
        )

    async def _async_resolve_window_since(self, entity_id: str, current: str) -> None:
        since = await self._async_lookup_window_since(entity_id, current)
        # Zwischenzeitlich echter Wechsel (siehe _handle_state_change)? Dann
        # ist der Wert veraltet und wird verworfen.
        if since is None or self._window_since_state != current:
            return
        self._window_since = since
        if self.hass is not None and self.entity_id:
            self.async_write_ha_state()

    def _stop_tick_timer(self) -> None:
        if self._unsub_tick is not None:
            self._unsub_tick()
            self._unsub_tick = None

    def _sync_shower_tick(self) -> None:
        """Startet/stoppt die Minuten-Bewertung während einer laufenden Dusche."""
        if self._showering and self._unsub_shower_tick is None:
            self._unsub_shower_tick = async_track_time_interval(
                self.hass, self._handle_tick, timedelta(seconds=SHOWER_TICK_SECONDS)
            )
        elif not self._showering and self._unsub_shower_tick is not None:
            self._unsub_shower_tick()
            self._unsub_shower_tick = None

    def _stop_shower_tick(self) -> None:
        if self._unsub_shower_tick is not None:
            self._unsub_shower_tick()
            self._unsub_shower_tick = None

    @callback
    def _handle_tick(self, now) -> None:
        self.hass.async_create_task(self._evaluate())

    def _sensor_entity_id(self, entry_id: str | None, suffix: str) -> str | None:
        """Entity-ID eines von dieser Integration angelegten Sensors (über die
        Entity-Registry, feste unique_id-Konvention) - None, falls es ihn nicht
        (mehr) gibt."""
        if not entry_id:
            return None
        return er.async_get(self.hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry_id}_{suffix}"
        )

    def _area_cover_entity_id(self) -> str | None:
        """Rollladen-Cover des Raums: ein `cover` im HA-Bereich des Raums
        (direkt an der Entität oder über das Gerät); bei mehreren das mit dem
        Label "Rollladen", sonst das erste. Nur für den Knopf im Popup - die
        Klimaanlagen-Sperre (CONF_SHUTTER_ENTITY) ist etwas anderes."""
        area_id = self._config.get("area_id")
        if not area_id:
            return None
        try:
            registry = er.async_get(self.hass)
            entries = list(er.async_entries_for_area(registry, area_id))
            # Entitäten ohne eigenen Bereich erben ihn vom Gerät.
            for device in dr.async_entries_for_area(dr.async_get(self.hass), area_id):
                entries.extend(
                    e
                    for e in er.async_entries_for_device(registry, device.id)
                    if e.area_id is None
                )
            covers = {
                e.entity_id: e
                for e in entries
                if e.domain == "cover" and not e.disabled_by
            }.values()
        except Exception:  # noqa: BLE001 - reine Anzeige, nie die Bewertung stören
            return None
        covers = list(covers)
        if not covers:
            return None
        labelled = [
            e
            for e in covers
            if any("rollladen" in str(label).lower() for label in (e.labels or ()))
        ]
        return sorted(labelled or covers, key=lambda e: e.entity_id)[0].entity_id

    def _global_config(self) -> dict:
        """Liefert die Daten der globalen Einstellungen (falls vorhanden)."""
        domain_data = self.hass.data.get(DOMAIN, {})
        global_entry_id = domain_data.get(GLOBAL_ENTRY_ID_KEY)
        if not global_entry_id:
            return {}
        return domain_data.get(global_entry_id) or {}

    def _effective(self, key: str, hardcoded_default):
        """Ermittelt den wirksamen Wert für ein überschreibbares Feld:
        1. Raum-Override (falls im Raum gesetzt), sonst
        2. für die vom Raumtyp vorbelegten Werte (ROOM_TYPE_KEYS: Lüftungs-
           schwellen, Heizungs-Temperaturen, Zeitplan-Startzeiten) der Wert
           des Raumtyps - ohne globale Ebene (seit 1.35.0), sonst
        3. globale Einstellung (falls vorhanden und gesetzt), sonst
        4. fest einprogrammierter Standardwert.
        """
        room_value = self._config.get(key)
        if room_value not in (None, ""):
            return room_value
        # Raumtyp (Lektion 132/183): vorbelegte Werte, Anpassungen stehen
        # im globalen Eintrag. Ersetzt für diese Schlüssel die globale Ebene.
        applies, type_value = room_type_value(
            self._global_config().get(CONF_ROOM_TYPE_PROFILES),
            self._config.get(CONF_ROOM_TYPE),
            key,
        )
        if applies:
            return type_value if type_value is not None else hardcoded_default
        global_value = self._global_config().get(key)
        if global_value not in (None, ""):
            return global_value
        return hardcoded_default

    def _effective_list(self, key: str) -> list:
        """Wie _effective(), aber für Listen: eine leere Liste zählt
        (anders als bei _effective()) als 'nicht gesetzt' und führt zum
        Fallback auf die globale Einstellung."""
        room_value = self._config.get(key)
        if room_value:
            return list(room_value)
        global_value = self._global_config().get(key)
        return list(global_value) if global_value else []

    @staticmethod
    def _absolute_humidity(temp_c: float, rh_percent: float) -> float:
        """Berechnet die absolute Luftfeuchtigkeit (g/m³) aus Temperatur (°C)
        und relativer Luftfeuchtigkeit (%) über die Magnus-Formel.

        Wird für den Außen-/Innenvergleich benötigt: relative Luftfeuchtigkeit
        allein ist irreführend, da kalte Luft bei hoher RH% trotzdem absolut
        sehr trocken sein kann (klassischer Winter-Lüften-Effekt) und warme
        Luft bei niedriger RH% absolut trotzdem mehr Wasser enthalten kann.
        """
        saturation_vapor_pressure = 6.112 * math.exp(
            (17.62 * temp_c) / (243.12 + temp_c)
        )
        vapor_pressure = (rh_percent / 100) * saturation_vapor_pressure
        return 216.7 * vapor_pressure / (273.15 + temp_c)

    @staticmethod
    def _dew_point(temp_c: float, rh_percent: float) -> float | None:
        """Taupunkt (°C) aus Temperatur (°C) und relativer Luftfeuchtigkeit (%)
        über die Magnus-Formel (dieselben Konstanten wie _absolute_humidity).
        None bei 0 % Luftfeuchtigkeit (Taupunkt nicht definiert)."""
        if rh_percent <= 0:
            return None
        gamma = math.log(rh_percent / 100) + (17.62 * temp_c) / (243.12 + temp_c)
        return 243.12 * gamma / (17.62 - gamma)

    def _update_shower_detection(self, humidity: float | None, now) -> bool:
        """Erkennt ein laufendes Duschen rein anhand des Anstiegs der
        Luftfeuchtigkeit über ein rollierendes Zeitfenster (siehe
        SHOWER_RISE_LOOKBACK_MINUTES) - kein zusätzlicher Sensor nötig.

        Lüften direkt während des Duschens bringt nichts (es entsteht
        weiter Dampf) - solange der Anstieg anhält, wird angenommen, dass
        noch geduscht wird. Sobald der Anstieg wieder unter die Schwelle
        fällt (Dusche vorbei, Luftfeuchtigkeit stabilisiert sich oder
        sinkt), gilt das Duschen als beendet.
        """
        if humidity is None:
            self._humidity_samples.clear()
            return False

        self._humidity_samples.append((now, humidity))
        cutoff = now - timedelta(minutes=SHOWER_RISE_LOOKBACK_MINUTES)
        while len(self._humidity_samples) > 1 and self._humidity_samples[0][0] < cutoff:
            self._humidity_samples.popleft()

        oldest_time, _oldest_value = self._humidity_samples[0]
        history_minutes = (now - oldest_time).total_seconds() / 60
        if history_minutes < SHOWER_MIN_HISTORY_MINUTES:
            # Noch nicht genug Historie, um einen Anstieg zu beurteilen
            # (z. B. direkt nach einem Start/Neuladen) - permissiv wie bei
            # "nicht konfiguriert" (siehe CLAUDE.md).
            return False

        # Bezugspunkt ist der Tiefpunkt im Fenster (der früheste, falls es
        # mehrere gleiche gibt), nicht der älteste Wert: sinkt die Feuchte
        # nach einer ersten Dusche noch, wäre der älteste Wert sonst ein
        # Hochpunkt und der Anstieg der nächsten Dusche käme zu klein heraus.
        low_time, low_value = min(
            self._humidity_samples, key=lambda sample: sample[1]
        )
        rise = humidity - low_value
        # Rate mindestens über die Mindest-Verlaufslänge gerechnet, damit ein
        # kurzer Ausschlag nicht wegen einer winzigen Zeitspanne auslöst.
        elapsed_minutes = max(
            (now - low_time).total_seconds() / 60, SHOWER_MIN_HISTORY_MINUTES
        )
        rise_rate = rise / elapsed_minutes
        self._shower_last_eval = (rise_rate, elapsed_minutes, low_value)
        # Je niedriger der Ausgangswert, desto größer muss der Anstieg sein
        # (20 -> 30 % kann Heizen/Lüften sein, 75 -> 90 % ist eine Dusche).
        required_rise = min(
            SHOWER_MAX_RISE_POINTS,
            max(
                SHOWER_MIN_RISE_POINTS,
                SHOWER_RISE_HEADROOM_FACTOR * (100.0 - low_value),
            ),
        )
        if rise < required_rise:
            # Zu kleiner Gesamtanstieg - normales Sensorrauschen/Schwankung,
            # auch wenn die Rate über kurze Zeit rechnerisch hoch wirkt.
            return False
        # Beginn = Ende der flachen Phase am Tiefpunkt, nicht der Tiefpunkt
        # selbst: lag die Feuchte lange flach (Lektion 221), würde sonst die
        # ganze flache Phase als Duschzeit zählen. Letzter Wert ab dem
        # Tiefpunkt, der noch höchstens SHOWER_PLATEAU_TOLERANCE darüber liegt;
        # höchstens SHOWER_MAX_BACKDATE_MINUTES vor der Erkennung.
        onset_time = low_time
        for t, v in self._humidity_samples:
            if t < low_time:
                continue
            if v > low_value + SHOWER_PLATEAU_TOLERANCE:
                break
            onset_time = t
        earliest = now - timedelta(minutes=SHOWER_MAX_BACKDATE_MINUTES)
        self._shower_rise_start = max(onset_time, earliest)
        threshold = self._effective(
            CONF_SHOWER_RISE_THRESHOLD, DEFAULT_SHOWER_RISE_THRESHOLD
        )
        return rise_rate >= threshold

    def _update_shower_state(
        self, humidity: float | None, temperature: float | None, now
    ) -> None:
        """Bewertet die Duscherkennung und pflegt Zustand, Start/Ende und
        Protokoll (aus _evaluate() ausgelagert)."""
        enabled = self._config.get(
            CONF_SHOWER_DETECTION_ENABLED, DEFAULT_SHOWER_DETECTION_ENABLED
        )
        end_reason = None
        if not enabled:
            detected = False
        else:
            cutoff = now - timedelta(minutes=SHOWER_RISE_LOOKBACK_MINUTES)
            if temperature is not None:
                self._temp_samples.append((now, temperature))
            while len(self._temp_samples) > 1 and self._temp_samples[0][0] < cutoff:
                self._temp_samples.popleft()
            detected = self._update_shower_detection(humidity, now)
            if self._shower_on_since is not None:
                self._track_shower_temp_rise(temperature, now)
                if not detected and self._shower_saturated_keep_alive(humidity, now):
                    detected = True
            if detected and self._shower_on_since is not None:
                end_reason = self._shower_end_reason(humidity, temperature, now)
                if end_reason:
                    detected = False
                    # Verlauf verwerfen, sonst enthielte das 10-Minuten-Fenster
                    # noch den Anstieg und die Dusche würde sofort wieder
                    # "erkannt" - ein neuer Start braucht einen neuen Anstieg.
                    self._humidity_samples.clear()
                    self._temp_samples.clear()
        self._showering = detected
        if self._showering:
            if self._shower_on_since is None:
                # Die Dusche zählt ab Beginn des Anstiegs, nicht erst ab der
                # Erkennung (bei gesättigtem Sensor kann sie Minuten später
                # erfolgen).
                rise_start = self._shower_rise_start
                start_ref = (
                    rise_start if rise_start is not None and rise_start <= now else now
                )
                previous_minutes = (
                    (self._shower_ended_at - self._shower_series_start).total_seconds()
                    / 60
                    if self._shower_ended_at is not None
                    and self._shower_series_start is not None
                    else 0.0
                )
                resumed = (
                    self._shower_ended_at is not None
                    and self._shower_series_start is not None
                    and now - self._shower_ended_at
                    <= timedelta(minutes=SHOWER_MERGE_MINUTES)
                    # Ein kurzer Lauf, der nie angesagt wurde (z. B. ein
                    # Ausschlag), gilt nicht als Teil der neuen Dusche.
                    and (
                        self._shower_announced_before
                        or previous_minutes >= SHOWER_MERGE_MIN_RUN_MINUTES
                    )
                )
                gap_minutes = (
                    (now - self._shower_ended_at).total_seconds() / 60
                    if resumed
                    else None
                )
                if resumed:
                    # Dieselbe Dusche nach kurzer Pause: die Pause zählt nicht
                    # als Duschzeit (Start um die bisherige Laufzeit vor den
                    # neuen Anstieg gelegt), die Ansage nicht doppelt.
                    self._shower_on_since = start_ref - timedelta(
                        minutes=previous_minutes
                    )
                    self._shower_long_announced = self._shower_announced_before
                else:
                    self._shower_on_since = start_ref
                    self._shower_last_start = self._shower_on_since
                self._shower_ended_at = None
                self._begin_shower_tracking(humidity, temperature, now)
                self._log_shower_start(humidity, gap_minutes)
        else:
            if self._shower_on_since is not None:
                self._shower_last_runtime_minutes = int(
                    (now - self._shower_on_since).total_seconds() / 60
                )
                self._log_shower_end(humidity, end_reason)
                self._shower_series_start = self._shower_on_since
                self._shower_ended_at = now
                self._shower_announced_before = self._shower_long_announced
            self._shower_on_since = None
            self._shower_long_announced = False
            self._shower_peak_humidity = None
            self._shower_peak_humidity_at = None
            self._shower_peak_temp = None
            self._shower_baseline_temp = None
            self._shower_temp_max = None
            self._shower_temp_rise_at = None

    def _track_shower_temp_rise(self, temperature: float | None, now) -> None:
        """Merkt sich, wann die Temperatur während der Dusche zuletzt auf
        einen neuen Höchstwert gestiegen ist."""
        if temperature is None:
            return
        if self._shower_temp_max is None or temperature > self._shower_temp_max + 1e-9:
            # Der allererste Wert ist nur der Ausgangswert, kein Anstieg.
            if self._shower_temp_max is not None:
                self._shower_temp_rise_at = now
            self._shower_temp_max = temperature

    def _shower_saturated_keep_alive(self, humidity: float | None, now) -> bool:
        """Hält eine laufende Dusche am Leben, obwohl die Anstiegs-Rate der
        Luftfeuchtigkeit nicht mehr reicht: Ein gesättigter Sensor (ab
        SHOWER_HUMIDITY_SATURATED) steigt nicht weiter, sobald der Startwert
        aus dem 10-Minuten-Fenster rutscht, ergibt sich eine Rate von 0. Solange
        die Temperatur noch steigt, läuft die Dusche aber offensichtlich weiter;
        das Ende kommt dann über das Temperatur-Kriterium. Höchstens
        SHOWER_SATURATED_MAX_MINUTES nach dem Start (Sicherheitsnetz)."""
        if (
            humidity is None
            or humidity < SHOWER_HUMIDITY_SATURATED
            or self._shower_on_since is None
            or self._shower_temp_rise_at is None
        ):
            return False
        if (now - self._shower_on_since).total_seconds() / 60 >= SHOWER_SATURATED_MAX_MINUTES:
            return False
        return (
            now - self._shower_temp_rise_at
        ).total_seconds() / 60 <= SHOWER_TEMP_RISE_RECENT_MINUTES

    def _begin_shower_tracking(
        self, humidity: float | None, temperature: float | None, now
    ) -> None:
        """Startwerte für die Ende-Erkennung: Höchstwerte ab jetzt, Ausgangs-
        temperatur = ältester Temperaturwert im Beobachtungsfenster (also
        vor dem Anstieg)."""
        self._shower_peak_humidity = humidity
        self._shower_peak_humidity_at = now
        self._shower_peak_temp = temperature
        self._shower_baseline_temp = (
            self._temp_samples[0][1] if self._temp_samples else temperature
        )

    def _shower_end_reason(
        self, humidity: float | None, temperature: float | None, now
    ) -> str | None:
        """Prüft während einer laufenden Dusche, ob sie schon vorbei ist -
        schneller als das 10-Minuten-Fenster der Anstiegs-Rate allein.

        - Luftfeuchtigkeit (nur wenn der Sensor NICHT gesättigt ist, sonst sind
          Plateau/Absinken nicht erkennbar): seit SHOWER_END_NO_PEAK_MINUTES
          kein neuer Höchstwert oder SHOWER_END_HUMIDITY_DROP Punkte darunter.
        - Temperatur (hilft bei gesättigter Luftfeuchtigkeit): gilt nur, wenn
          sie während der Dusche um mindestens SHOWER_MIN_TEMP_RISE gestiegen
          ist; Ende, sobald sie SHOWER_END_TEMP_DROP unter den Höchstwert fällt.
        Liefert den Grund als Text oder None (Dusche läuft weiter)."""
        if self._shower_peak_humidity is None:
            self._shower_peak_humidity = humidity
            self._shower_peak_humidity_at = now
        if self._shower_peak_temp is None:
            self._shower_peak_temp = temperature
        if self._shower_baseline_temp is None and self._temp_samples:
            self._shower_baseline_temp = self._temp_samples[0][1]
        if (
            humidity is not None
            and self._shower_peak_humidity is not None
            and humidity > self._shower_peak_humidity
        ):
            self._shower_peak_humidity = humidity
            self._shower_peak_humidity_at = now
        if (
            temperature is not None
            and self._shower_peak_temp is not None
            and temperature > self._shower_peak_temp
        ):
            self._shower_peak_temp = temperature

        if (
            humidity is not None
            and self._shower_peak_humidity is not None
            and self._shower_peak_humidity < SHOWER_HUMIDITY_SATURATED
        ):
            if self._shower_peak_humidity - humidity >= SHOWER_END_HUMIDITY_DROP:
                return (
                    f"Feuchte {humidity} % fiel unter den Höchstwert "
                    f"{self._shower_peak_humidity} %"
                )
            if (
                self._shower_peak_humidity_at is not None
                and (now - self._shower_peak_humidity_at).total_seconds() / 60
                >= SHOWER_END_NO_PEAK_MINUTES
            ):
                return (
                    f"Feuchte seit {SHOWER_END_NO_PEAK_MINUTES:.0f} min nicht mehr "
                    f"gestiegen (Höchstwert {self._shower_peak_humidity} %)"
                )
        if (
            temperature is not None
            and self._shower_peak_temp is not None
            and self._shower_baseline_temp is not None
            and self._shower_peak_temp - self._shower_baseline_temp >= SHOWER_MIN_TEMP_RISE
            and self._shower_peak_temp - temperature >= SHOWER_END_TEMP_DROP - 1e-9
        ):
            return (
                f"Temperatur {temperature} °C fiel unter den Höchstwert "
                f"{self._shower_peak_temp} °C"
            )
        return None

    def _shower_log_add(self, text: str) -> None:
        stamp = dt_util.as_local(dt_util.utcnow()).strftime("%d.%m. %H:%M:%S")
        self._shower_log.appendleft(f"{stamp} {text}")
        _LOGGER.debug("Duscherkennung (%s): %s", self._config[CONF_ROOM_NAME], text)

    def _log_shower_start(
        self, humidity: float | None, gap_minutes: float | None = None
    ) -> None:
        """Protokolliert, WARUM die Duscherkennung gerade anschlägt (Rate,
        Beobachtungsdauer, Verlauf, Fensterzustand, Zeit seit Start) - für
        die Diagnose von Fehlalarmen (Attribut `dusche_verlauf`)."""
        parts = [
            f"Fortsetzung nach {gap_minutes:.1f} min Pause: Feuchte {humidity} %"
            if gap_minutes is not None
            else f"Start: Feuchte {humidity} %"
        ]
        shower_temp_entity = self._config.get(CONF_SHOWER_TEMPERATURE_ENTITY)
        if shower_temp_entity:
            parts.append(f"Temperatursensor {shower_temp_entity}")
        if self._shower_last_eval is not None:
            rate, elapsed, oldest = self._shower_last_eval
            parts.append(
                f"Anstieg {rate:.1f} %/min über {elapsed:.1f} min (von {oldest} %)"
            )
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        window_state = self.hass.states.get(window_entity) if window_entity else None
        parts.append(f"Fenster {window_state.state if window_state else '–'}")
        since_start = (dt_util.utcnow() - self._started_at).total_seconds() / 60
        parts.append(f"{since_start:.1f} min nach Start")
        samples = ", ".join(
            f"{dt_util.as_local(t).strftime('%H:%M:%S')}={v}"
            for t, v in list(self._humidity_samples)[-8:]
        )
        parts.append(f"Verlauf: {samples}")
        self._shower_log_add("; ".join(parts))

    def _log_shower_end(self, humidity: float | None, reason: str | None = None) -> None:
        minutes = (
            (dt_util.utcnow() - self._shower_on_since).total_seconds() / 60
            if self._shower_on_since is not None
            else 0
        )
        text = f"Ende nach {minutes:.1f} min: Feuchte {humidity} %"
        text += f" ({reason})" if reason else " (Anstieg unter der Schwelle)"
        self._shower_log_add(text)

    def _window_action_needed(self, target_open: bool) -> bool:
        """Prüft, ob eine Benachrichtigung überhaupt nötig ist, oder ob das
        Fenster laut Fensterkontakt-Sensor bereits im gewünschten Zustand ist.

        Ohne konfigurierten Fensterkontakt (oder bei unbekanntem/
        unverfügbarem Zustand) wird sicherheitshalber immer benachrichtigt.
        Erwartete Konvention: Zustand "on" = Fenster offen, "off" = zu
        (Standard bei binary_sensor mit device_class window/door/opening).
        """
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        if not window_entity:
            return True
        state = self.hass.states.get(window_entity)
        if state is None or state.state not in ("on", "off"):
            return True
        is_open = state.state == "on"
        return is_open != target_open

    def _is_window_confirmed_open(self) -> bool:
        """Liest den Fensterkontakt-Sensor live und liefert True nur bei
        einer tatsächlichen Bestätigung "offen" - ohne konfigurierten
        Fensterkontakt oder bei unbekanntem/unverfügbarem Zustand wird
        permissiv False zurückgegeben (kein Grund, davon auszugehen, dass
        das Fenster offen ist). Für die Luftentfeuchter-Pausier-Logik
        gedacht (siehe _update_devices()) - bewusst unabhängig von
        _window_action_needed(), das eine andere Frage beantwortet
        (Benachrichtigung nötig?) und bei fehlenden Daten absichtlich das
        Gegenteil (True) liefert.
        """
        window_entity = self._config.get(CONF_WINDOW_ENTITY)
        if not window_entity:
            return False
        state = self.hass.states.get(window_entity)
        if state is None or state.state not in ("on", "off"):
            return False
        return state.state == "on"

    def _is_heating_window_open(self) -> bool:
        """Fenster-Pause der Heizung (bestätigt "offen").

        Raumoption CONF_HEATING_IGNORE_WINDOW schaltet die Pause ganz ab
        (z. B. Hebeschiebetür, deren Kontakt auch "entriegelt" als offen
        meldet). Ist ein eigener Heizungs-Fensterkontakt gewählt, gilt nur
        er; sonst der normale Fensterkontakt des Raums. Unbekannt/nicht
        verfügbar zählt wie bisher als nicht offen. Lüftungsempfehlung und
        Anzeige nutzen weiter _is_window_confirmed_open()."""
        if self._config.get(CONF_HEATING_IGNORE_WINDOW, False):
            return False
        entity_id = self._config.get(CONF_HEATING_WINDOW_ENTITY)
        if not entity_id:
            return self._is_window_confirmed_open()
        state = self.hass.states.get(entity_id)
        return state is not None and state.state == "on"

    def _is_heating_presence_away(self) -> bool:
        """True nur, wenn für die Heizung mindestens eine Anwesenheits-
        Entität konfiguriert ist UND ALLE davon seit mindestens
        HEATING_PRESENCE_AWAY_DELAY_MINUTES (Fußbodenheizung:
        ..._FLOOR) ununterbrochen nicht "home" melden (Lektion 171/172).

        "Nicht home" ist jeder Zustand außer home - auch eine benannte Zone
        wie Schule oder Sport (die Person steht dann im Zustand des
        Zonennamens, nicht "not_home"). Ist der Zustand einer Entität
        gerade unbekannt/nicht verfügbar, wird permissiv False
        zurückgegeben (kein Grund, die Heizung deswegen zu pausieren).
        Die Rückkehr (eine Person "home") wirkt sofort und setzt die
        Wartezeit zurück. Ohne konfigurierte Entität immer False."""
        entities = self._config.get(CONF_HEATING_PRESENCE_ENTITIES) or []
        if not entities:
            return False
        for entity_id in entities:
            state = self.hass.states.get(entity_id)
            if state is None or state.state in ("home", "unknown", "unavailable"):
                self._presence_away_since = None
                return False
        now = dt_util.utcnow()
        if self._presence_away_since is None:
            self._presence_away_since = now
        delay = (
            HEATING_PRESENCE_AWAY_DELAY_MINUTES_FLOOR
            if self._config.get(CONF_HEATING_TYPE) == HEATING_TYPE_FLOOR
            else HEATING_PRESENCE_AWAY_DELAY_MINUTES
        )
        return now - self._presence_away_since >= timedelta(minutes=delay)

    # ------------------------------------------------------------------
    # Nutzungserkennung (Stufe 2, CLAUDE.md Lektion 131)
    # ------------------------------------------------------------------
    def _usage_entities(self) -> list[str]:
        return [e for e in self._as_list(self._config.get(CONF_USAGE_ENTITIES)) if e]

    def _usage_learning_available(self) -> bool:
        """Gelernt wird mit Nutzungs-Signalen (Licht/Person) und/oder aus
        Handeingriffen an der Heizung (Lektion 137) - also auch in Räumen
        mit Heizung, aber ohne Signale."""
        return bool(self._usage_entities() or self._get_heating_entity_id())

    def _mark_manual_usage(self, signal: str) -> None:
        """Trägt einen Handeingriff als Lernsignal für die aktuelle Stunde
        ein ("used" = Comfort von Hand, "unused" = bewusst abgesenkt)."""
        if self._usage_store is None:
            return
        now = dt_util.now()
        today = now.strftime("%Y-%m-%d")
        if self._usage.mark_manual(
            today, self._usage_day_type(now), now.hour, signal == "used"
        ):
            self._usage.prune(today)
            self._usage_store.async_delay_save(lambda: self._usage.to_dict(), 60)

    def _classify_manual_heating_mode(self, entity_id: str) -> str | None:
        """Lernsignal eines erkannten Handeingriffs: Meldet das Gerät live
        genau den Comfort-Wert/-Preset, ist es "used", genau einen der
        Absenk-Werte (Standby/Nacht/Gebäudeschutz) "unused"; ein anderer
        (nicht zuordenbarer) Wert ist kein Signal - es wird nicht geraten."""
        for mode in ("comfort", "standby", "night", "building_protection"):
            if self._heating_live_matches(entity_id, mode) is True:
                return "used" if mode == "comfort" else "unused"
        return None

    def _usage_day_type(self, now) -> str:
        """"we" für Wochenende UND freie Tage (Ferien-/Werktagssensor sperrt
        Comfort), sonst "wd"."""
        if now.weekday() >= 5 or self._is_heating_comfort_blocked_by_sensor():
            return "we"
        return "wd"

    def _usage_params(self) -> tuple[float, int]:
        glob = self._global_config()
        return (
            float(glob.get(CONF_USAGE_THRESHOLD_PERCENT, DEFAULT_USAGE_THRESHOLD_PERCENT)),
            int(glob.get(CONF_USAGE_MIN_DAYS, DEFAULT_USAGE_MIN_DAYS)),
        )

    def _usage_active_now(self) -> bool | None:
        """Wird der Raum jetzt genutzt? Signal an UND (falls Personen
        hinterlegt) mindestens eine nicht bestätigt abwesend. None, wenn
        kein Signal einen gültigen Zustand meldet (dann keine Beobachtung)."""
        known = False
        any_on = False
        for entity_id in self._usage_entities():
            state = self.hass.states.get(entity_id)
            if state is None or state.state in ("unknown", "unavailable"):
                continue
            known = True
            if state.state in ("on", "home"):
                any_on = True
        if not known:
            return None
        if any_on and self._is_heating_presence_away():
            return False
        return any_on

    def _observe_usage(self) -> None:
        if not self._usage_entities() or self._usage_store is None:
            return
        used = self._usage_active_now()
        if used is None:
            return
        now = dt_util.now()
        today = now.strftime("%Y-%m-%d")
        if self._usage.mark(today, self._usage_day_type(now), now.hour, used):
            self._usage.prune(today)
            self._usage_store.async_delay_save(lambda: self._usage.to_dict(), 60)

    def _heating_type(self) -> str | None:
        """Heizungsart dieses Raums (nur pro Raum) oder None (= keine
        Vorheizzeit, Verhalten wie bisher)."""
        value = self._config.get(CONF_HEATING_TYPE)
        return value if value in DEFAULT_HEATING_PREHEAT_MINUTES else None

    def _preheat_lead_minutes(self, indoor_temp: float | None) -> int:
        """Vorlaufzeit, um die Comfort früher beginnt (Lektion 136): sobald
        genug Aufheizläufe gemessen wurden, aus Aufheizrate und
        Temperaturabstand zum Comfort-Sollwert (mit automatischer Vorheizzeit
        aktiv), sonst die feste Vorheizzeit des Raums bzw. die Vorbelegung
        der Heizungsart. 0 ohne Heizungsart. Ist der Raum schon auf oder über
        dem bekannten Comfort-Sollwert, ist auch ohne gemessene Rate kein
        Vorheizen nötig (Lektion 204). Der Grund steht in `_preheat_info`
        (Dashboard)."""
        self._preheat_info = None
        htype = self._heating_type()
        if htype is None:
            return 0
        if htype != HEATING_TYPE_FLOOR and self._is_free_day(dt_util.now().date()):
            # Wochenende/Feiertag: Heizkörper heizen nicht vor (seit 1.41.0),
            # die träge Fußbodenheizung schon (seit 1.44.0).
            return 0
        if self._light_controlled():
            # Komfort erst mit der Beleuchtung (seit 1.43.0).
            return 0
        cap = HEATING_PREHEAT_AUTO_MAX_MINUTES[htype]
        if self._config.get(CONF_HEATING_PREHEAT_AUTO, DEFAULT_HEATING_PREHEAT_AUTO):
            comfort = self._heating_comfort_setpoint()
            rate = self._heat_rates.median_rate()
            info = {"soll": comfort, "ist": indoor_temp, "rate": rate}
            if comfort is not None and indoor_temp is not None and indoor_temp >= comfort:
                self._preheat_info = {**info, "grund": "warm"}
                return 0
            auto = (
                preheat_minutes(rate, comfort, indoor_temp)
                if comfort is not None
                else None
            )
            if auto is not None:
                lead = min(auto, cap)
                self._preheat_info = {
                    **info,
                    "grund": "begrenzt" if auto > cap else "berechnet",
                    "minuten": lead,
                    "grenze": cap,
                }
                return lead
        configured = self._config.get(CONF_HEATING_PREHEAT_MINUTES)
        try:
            fixed = int(configured) if configured else 0
        except (TypeError, ValueError):
            fixed = 0
        own = fixed > 0
        if fixed <= 0:
            fixed = DEFAULT_HEATING_PREHEAT_MINUTES[htype]
        self._preheat_info = {
            "grund": "fest" if own else "keine_rate",
            "minuten": fixed,
            "soll": self._heating_comfort_setpoint(),
            "ist": indoor_temp,
        }
        return fixed

    def _get_scheduled_heating_mode_with_preheat(self) -> str | None:
        """Zeitplan-Modus; beginnt Comfort innerhalb der Vorlaufzeit, gilt
        schon jetzt Comfort (nur Comfort wird vorgezogen, Standby/Nacht
        nicht)."""
        mode = self._get_scheduled_heating_mode()
        if mode == "comfort" or self._preheat_lead <= 0:
            self._schedule_preheat_until = None
            return mode
        now = dt_util.now()
        if self._schedule_preheat_until is not None:
            if now < self._schedule_preheat_until:
                # Einmal begonnenes Vorheizen läuft bis zum Comfort-Start durch.
                self._preheating = True
                return "comfort"
            self._schedule_preheat_until = None
        ahead_at = now + timedelta(minutes=self._preheat_lead)
        ahead = self._get_scheduled_heating_mode(ahead_at)
        if ahead == "comfort" and not self._learned_unused_at(ahead_at):
            # Comfort-Start suchen (Minutenraster), damit der Vorlauf bis
            # dahin festgehalten werden kann.
            start = self._preheat_lead
            for minute in range(1, self._preheat_lead + 1):
                if self._get_scheduled_heating_mode(now + timedelta(minutes=minute)) == "comfort":
                    start = minute
                    break
            self._schedule_preheat_until = now + timedelta(minutes=start)
            self._preheating = True
            return "comfort"
        return mode

    def _learned_unused_at(self, when) -> bool:
        """True, wenn das Gelernte für den Zeitpunkt `when` sicher sagt, dass
        der Raum dann NICHT genutzt wird (dann wird für einen Zeitplan-Comfort
        dort nicht vorgeheizt - das Gelernte hätte Vorrang und Comfort
        wieder beenden)."""
        if not self._usage_learning_available() or not self._effective(
            CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED
        ):
            return False
        threshold, min_days = self._usage_params()
        return (
            self._usage.is_used(self._usage_day_type(when), when.hour, threshold, min_days)
            is False
        )

    def _heating_valve_active(self, entity_id: str) -> bool | None:
        """Heizt das Ventil gerade? hvac_action "heating", ersatzweise
        command_value > 0; None = Gerät meldet nichts davon (unbekannt)."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        action = state.attributes.get("hvac_action")
        if action is not None:
            return action == "heating"
        value = state.attributes.get("command_value")
        if isinstance(value, (int, float)):
            return value > 0
        return None

    def _track_heating_valve(self, entity_id: str) -> bool:
        """Zählt die Heizdauer des Ventils für heute (idempotent, beim Lesen
        der Attribute aufgerufen wie _log_heating_actual). Liefert True, wenn
        ein Tageswert anzuzeigen ist."""
        now = dt_util.now()
        today = now.date()
        if self._valve_day != today:
            midnight = dt_util.start_of_local_day(now)
            self._valve_day = today
            self._valve_seconds = 0.0
            if self._valve_since is not None:
                self._valve_since = midnight
        active = self._heating_valve_active(entity_id)
        if active and self._valve_since is None:
            self._valve_since = now
        elif not active and self._valve_since is not None:
            self._valve_seconds += max(
                0.0, (now - self._valve_since).total_seconds()
            )
            self._valve_since = None
        return active is not None or self._valve_seconds > 0

    def _log_heating_actual(self, mode: str | None) -> None:
        """Hält den live gemeldeten Heizmodus für den Heizplan-Balken fest
        (nur bei Änderung, je Tag; "" = unbekannt). Idempotent, deshalb ohne
        Problem direkt beim Lesen der Attribute aufrufbar (Lektion 31)."""
        now = dt_util.now()
        today = now.date()
        mode_str = mode or ""
        if self._heating_log_day != today:
            carry = self._heating_log[-1][1] if self._heating_log else ""
            self._heating_log_day = today
            self._heating_log = [[0, carry]] if carry else []
        minute = now.hour * 60 + now.minute
        last = self._heating_log[-1] if self._heating_log else None
        if last is not None and last[1] == mode_str:
            return
        if last is None and not mode_str:
            return
        if last is not None and last[0] == minute:
            last[1] = mode_str
            return
        self._heating_log.append([minute, mode_str])

    def _track_heating_switch(self, entity_id: str, mode: str | None) -> None:
        """Protokolliert jeden Wechsel des live gemeldeten Heizmodus mit
        Quelle und Grund (idempotent, beim Lesen der Attribute aufgerufen
        wie _log_heating_actual) und schreibt ihn in die Aktivität von Home
        Assistant. Unbekannte Modi (None) werden übergangen."""
        if not mode or mode == self._switch_last_mode:
            return
        previous = self._switch_last_mode
        self._switch_last_mode = mode
        if previous is None:
            return
        now = dt_util.utcnow()
        command = self._heating_command
        if (
            command is not None
            and command[0] == mode
            and (now - command[1]).total_seconds()
            <= HEATING_COMMAND_ATTRIBUTION_SECONDS
        ):
            source, reason = "Integration", command[2]
            self._heating_command = None
        else:
            state = self.hass.states.get(entity_id)
            context = getattr(state, "context", None)
            if getattr(context, "user_id", None):
                source = "App/Dashboard"
            elif getattr(context, "parent_id", None):
                source = "Automation/Skript"
            else:
                source = "Gerät (Thermostat/KNX)"
            reason = "von außen geändert"
        entry = {
            "zeit": now.isoformat(timespec="seconds"),
            "von": previous,
            "nach": mode,
            "quelle": source,
            "grund": reason,
        }
        self._switch_log = (self._switch_log + [entry])[-HEATING_SWITCH_LOG_SIZE:]
        labels = {
            "comfort": "Comfort",
            "standby": "Standby",
            "night": "Eco",
            "building_protection": "Gebäudeschutz",
        }
        self.hass.bus.async_fire(
            "logbook_entry",
            {
                "name": f"{self._config[CONF_ROOM_NAME]} Heizung",
                "message": (
                    f"{labels.get(previous, previous)} → {labels.get(mode, mode)}"
                    f" ({source}: {reason})"
                ),
                "entity_id": self.entity_id,
                "domain": DOMAIN,
            },
        )

    def _heating_day_plan(self) -> list | None:
        """Plan der Heizungs-Modi für den ganzen heutigen Tag als Liste von
        [Startminute, Modus] (Modus "comfort"/"standby"/"night", "" = kein
        Plan für diesen Abschnitt), nur zur Anzeige (Karte).

        Dieselbe Rangfolge wie in _evaluate(): Sommerbetrieb (ganztägig
        Standby) vor Gelerntem vor Zeitplan, ein Nacht-Profil des Zeitplans
        hat Vorrang vor dem Gelernten; die Vorheizzeit ist eingerechnet, ein
        Ferien-/Werktagssensor stuft Comfort auf Standby herab. NICHT
        enthalten (nicht vorausplanbar): offenes Fenster, Anwesenheit,
        dynamischer Auslöser, Handeingriffe. Ohne aktiven Zeitplan und ohne
        aktives Gelerntes gibt es keinen Plan (None)."""
        sched_on = bool(self._effective(CONF_HEATING_SCHEDULE_ENABLED, False))
        learn_on = bool(
            self._usage_learning_available()
            and self._effective(CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED)
        )
        if not sched_on and not learn_on:
            return None
        now = dt_util.now()
        summer = self._is_summer_mode_active()
        blocked = self._is_heating_comfort_blocked_by_sensor()
        lead = self._preheat_lead if self._heating_type() is not None else 0
        light = self._light_controlled()
        key = (
            light,
            now.date(),
            now.hour * 60 + now.minute // 5 * 5,
            sched_on,
            learn_on,
            summer,
            blocked,
            self._is_free_day(now.date()),
            lead,
            self._usage.observed_days() if learn_on else 0,
        )
        if self._heating_plan_cache is not None and self._heating_plan_cache[0] == key:
            return self._heating_plan_cache[1]
        threshold, min_days = self._usage_params()
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)

        def mode_at(minute: int) -> str:
            if summer:
                return "standby"
            at = midnight + timedelta(minutes=minute)
            window = self._comfort_window_open(at)
            if light:
                # Komfort im Zeitraum ist möglich, nicht sicher (Beleuchtung).
                if not window:
                    return "night"
                return "standby" if blocked else "comfort"
            if window is False:
                ahead_open = lead > 0 and self._comfort_window_open(
                    at + timedelta(minutes=lead)
                )
                if not ahead_open:
                    return "night"
                return "standby" if blocked else "comfort"
            scheduled = self._get_scheduled_heating_mode(at) if sched_on else None
            mode = None
            if learn_on and not (sched_on and scheduled == "night"):
                used = self._usage.is_used(
                    self._usage_day_type(at), at.hour, threshold, min_days
                )
                if used is not None:
                    mode = "comfort" if used else "standby"
                    if not used and lead > 0:
                        ahead = at + timedelta(minutes=lead)
                        if self._usage.is_used(
                            self._usage_day_type(ahead), ahead.hour, threshold, min_days
                        ):
                            mode = "comfort"
            if mode is None and sched_on:
                mode = scheduled
                if (
                    mode is not None
                    and mode != "comfort"
                    and lead > 0
                    and self._get_scheduled_heating_mode(at + timedelta(minutes=lead))
                    == "comfort"
                ):
                    mode = "comfort"
            if mode is None:
                return ""
            if mode == "comfort" and blocked:
                return "standby"
            return mode

        candidates = {h * 60 for h in range(25)}
        if sched_on:
            for start, _order, _mode in self._scheduled_profile_starts(
                now.weekday(), self._is_free_day(now.date())
            ):
                candidates.add(start.hour * 60 + start.minute)
        if lead > 0:
            candidates |= {c - lead for c in list(candidates)}
        plan: list = []
        for minute in sorted(c for c in candidates if 0 <= c < 1440):
            mode = mode_at(minute)
            if not plan or plan[-1][1] != mode:
                plan.append([minute, mode])
        plan = self._smooth_day_plan(plan, now.hour * 60 + now.minute)
        if all(entry[1] == "" for entry in plan):
            plan = None
        self._heating_plan_cache = (key, plan)
        return plan

    @staticmethod
    def _smooth_day_plan(plan: list, now_minute: int) -> list:
        """Glättet den Tagesplan für die Anzeige: Abschnitte unter
        HEATING_PLAN_MIN_SEGMENT_MINUTES gehen im vorherigen auf (der erste
        Abschnitt und der gerade laufende bleiben), danach werden gleiche
        Nachbarn zusammengefasst. Die Steuerung bleibt unberührt."""
        minimum = HEATING_PLAN_MIN_SEGMENT_MINUTES
        changed = True
        while changed and len(plan) > 1:
            changed = False
            for i in range(1, len(plan)):
                end = plan[i + 1][0] if i + 1 < len(plan) else 1440
                start = plan[i][0]
                if end - start < minimum and not (start <= now_minute < end):
                    del plan[i]
                    changed = True
                    break
        merged: list = []
        for entry in plan:
            if not merged or merged[-1][1] != entry[1]:
                merged.append(entry)
        return merged

    def _track_heating_run(self, mode: str | None, indoor_temp: float | None) -> None:
        """Misst Aufheizläufe: Ein Lauf beginnt mit dem Zielmodus Comfort
        (Raum noch unter dem Sollwert) und endet, sobald der Sollwert
        (minus 0,2 K) erreicht ist; ein anderer Zielmodus davor beendet ihn
        mit dem bis dahin erreichten Anstieg (Fenster offen oder manuelle
        Übersteuerung = verworfen). Zu kurze/kleine Läufe wertet
        HeatingRates nicht."""
        if self._heat_rates_store is None:
            return
        now = dt_util.now()
        if mode != "comfort":
            run = self._heat_run
            self._heat_run = None
            self._heat_run_closed = False
            if run is not None and mode in ("standby", "night"):
                minutes = (now - run[0]).total_seconds() / 60
                if self._heat_rates.add_run(minutes, run[2] - run[1]):
                    self._heat_rates_store.async_delay_save(
                        lambda: self._heat_rates.to_dict(), 60
                    )
            return
        if indoor_temp is None or self._heat_run_closed:
            return
        comfort = self._heating_comfort_setpoint()
        if comfort is None:
            return
        if self._heat_run is None:
            if indoor_temp < comfort - 0.5:
                self._heat_run = (now, indoor_temp, indoor_temp)
            return
        start, start_temp, max_temp = self._heat_run
        max_temp = max(max_temp, indoor_temp)
        self._heat_run = (start, start_temp, max_temp)
        if indoor_temp >= comfort - 0.2:
            minutes = (now - start).total_seconds() / 60
            if self._heat_rates.add_run(minutes, max_temp - start_temp):
                self._heat_rates_store.async_delay_save(
                    lambda: self._heat_rates.to_dict(), 60
                )
            self._heat_run = None
            self._heat_run_closed = True

    def _get_learned_heating_mode(self) -> str | None:
        """"comfort"/"standby" aus dem Gelernten, wenn die Funktion aktiv ist
        und genug gelernt wurde; sonst None (dann gilt der Zeitplan bzw. die
        Schwellenwert-Logik). Ein aktives Nacht-Profil des Zeitplans hat
        Vorrang (Nutzerentscheidung)."""
        self._usage_note = ""
        if not self._usage_learning_available() or not self._effective(
            CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED
        ):
            return None
        if (
            self._effective(CONF_HEATING_SCHEDULE_ENABLED, False)
            and self._get_scheduled_heating_mode() == "night"
        ):
            return None
        now = dt_util.now()
        day_type = self._usage_day_type(now)
        threshold, min_days = self._usage_params()
        used = self._usage.is_used(day_type, now.hour, threshold, min_days)
        if used is None:
            return None
        if used:
            self._preheat_until = None
        elif self._preheat_lead > 0 or self._preheat_until is not None:
            if self._preheat_until is not None and now < self._preheat_until:
                # Einmal begonnenes Vorheizen läuft bis zum Beginn der
                # Nutzung durch (sonst schaltet die mit der Temperatur
                # schrumpfende Vorheizzeit hin und her).
                self._preheating = True
                self._usage_note = "Comfort beginnt bald"
                return "comfort"
            self._preheat_until = None
            ahead = now + timedelta(minutes=self._preheat_lead)
            if self._preheat_lead > 0 and self._usage.is_used(
                self._usage_day_type(ahead), ahead.hour, threshold, min_days
            ):
                self._preheat_until = ahead.replace(minute=0, second=0, microsecond=0)
                self._preheating = True
                self._usage_note = "Comfort beginnt bald"
                return "comfort"
        count, observed = self._usage.hour_stats(day_type, now.hour)
        self._usage_note = (
            f"{'genutzt' if used else 'nicht genutzt'} "
            f"({count} von {observed} "
            f"{'Wochenend-/Freitagen' if day_type == 'we' else 'Werktagen'})"
        )
        return "comfort" if used else "standby"

    async def _async_backfill_usage(self) -> None:
        """Lädt die Nutzung der letzten Tage aus dem Recorder (Licht/Signale
        und Personen), ohne live beobachtete Stunden zu überschreiben."""
        try:
            from homeassistant.components.recorder import get_instance
            from homeassistant.components.recorder.history import (
                state_changes_during_period,
            )

            usage_ids = self._usage_entities()
            person_ids = list(self._config.get(CONF_HEATING_PRESENCE_ENTITIES) or [])
            end = dt_util.utcnow()
            start = end - timedelta(days=KEEP_DAYS)

            def _fetch():
                out = {}
                for eid in usage_ids + person_ids:
                    result = state_changes_during_period(
                        self.hass,
                        start,
                        end,
                        entity_id=eid,
                        no_attributes=True,
                        include_start_time_state=True,
                    )
                    out[eid] = [
                        (dt_util.as_local(st.last_changed), st.state)
                        for st in sorted(result.get(eid, []), key=lambda s: s.last_changed)
                    ]
                return out

            rows = await get_instance(self.hass).async_add_executor_job(_fetch)
            days = backfill_days(
                {e: rows[e] for e in usage_ids if rows.get(e)},
                {e: rows[e] for e in person_ids if rows.get(e)},
                dt_util.as_local(start),
                dt_util.as_local(end),
                lambda d: d.weekday() >= 5,
            )
        except Exception:  # noqa: BLE001 - Nachladen ist nur eine Beschleunigung
            _LOGGER.debug("Nutzungsverlauf nicht nachladbar", exc_info=True)
            return
        for date_str, (day_type, bits) in days.items():
            self._usage.merge_backfill(date_str, day_type, bits)
        self._usage.prune(dt_util.now().strftime("%Y-%m-%d"))
        if self._usage_store is not None:
            self._usage_store.async_delay_save(lambda: self._usage.to_dict(), 5)
        await self._evaluate()
        if self.hass is not None and self.entity_id:
            self.async_write_ha_state()

    async def async_reset_usage_learning(self) -> None:
        """Entity-Dienst `reset_usage_learning`: verwirft das Gelernte."""
        self._usage = UsageProfile()
        if self._usage_store is not None:
            await self._usage_store.async_save(self._usage.to_dict())
        self._heat_rates = HeatingRates()
        self._heat_run = None
        if self._heat_rates_store is not None:
            await self._heat_rates_store.async_save(self._heat_rates.to_dict())
        await self._evaluate()
        self.async_write_ha_state()

    def _usage_attributes(self) -> dict:
        if not self._usage_learning_available():
            return {}
        threshold, min_days = self._usage_params()
        attrs = {
            "nutzung_lerntage": self._usage.observed_days(),
            "nutzung_aktiv": bool(
                self._effective(CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED)
            ),
        }
        weekday = format_windows(self._usage.windows("wd", threshold, min_days))
        weekend = format_windows(self._usage.windows("we", threshold, min_days))
        if weekday:
            attrs["nutzung_gelernt_werktag"] = weekday
        if weekend:
            attrs["nutzung_gelernt_wochenende"] = weekend
        return attrs

    def _is_free_day(self, day) -> bool:
        """Wochenende, oder (nur für heute) der global hinterlegte
        Werktag-Sensor meldet seinen Frei-Zustand (Feiertag, Standard "off"). Für andere Tage kennt der
        Sensor keinen Wert, dort zählt nur der Wochentag; fehlt er oder ist er
        unbekannt, ebenso."""
        if day.weekday() >= 5:
            return True
        if day != dt_util.now().date():
            return False
        entity_id = self._global_config().get(CONF_HEATING_WORKDAY_ENTITY)
        if not entity_id:
            return False
        state = self.hass.states.get(entity_id)
        free_state = self._global_config().get(
            CONF_HEATING_WORKDAY_FREE_STATE, DEFAULT_HEATING_WORKDAY_FREE_STATE
        )
        return state is not None and state.state == free_state

    def _is_heating_comfort_blocked_by_sensor(self) -> bool:
        """True nur, wenn für diesen Raum der Ferien-/Werktagssensor
        berücksichtigt wird (CONF_HEATING_FREE_DAY_ENABLED, global Standard
        aus, pro Raum überschreibbar), global ein Sensor hinterlegt ist UND
        dieser einen anderen Zustand meldet als den unter
        CONF_HEATING_FREE_DAY_STATE gewählten "Comfort erlaubt"-Zustand
        ("on" für einen Ferien-Sensor: Ferien = an -> Comfort normal;
        "off" für einen Werktag-Sensor: Werktag = an -> kein Comfort).
        Unbekannter/nicht verfügbarer Zustand oder fehlende Entität:
        permissiv False - die Heizung läuft dann normal weiter."""
        if not self._effective(
            CONF_HEATING_FREE_DAY_ENABLED, DEFAULT_HEATING_FREE_DAY_ENABLED
        ):
            return False
        global_config = self._global_config()
        entity_id = global_config.get(CONF_HEATING_FREE_DAY_ENTITY)
        if not entity_id:
            return False
        state = self.hass.states.get(entity_id)
        if state is None or state.state not in ("on", "off"):
            return False
        allowed_state = global_config.get(
            CONF_HEATING_FREE_DAY_STATE, DEFAULT_HEATING_FREE_DAY_STATE
        )
        return state.state != allowed_state

    @staticmethod
    def _time_in_window(current, start_str: str, end_str: str) -> bool:
        """Prüft, ob "current" (datetime.time) innerhalb des Zeitfensters
        [start, end) liegt - inklusive Mitternachts-Wraparound (start >
        end, z. B. 22:00:00-06:00:00, wie beim typischen Nacht-Fenster).
        Ungültige/leere Zeitstrings werden permissiv als "trifft nicht zu"
        behandelt (kein Absturz bei fehlerhafter Konfiguration)."""
        start = dt_util.parse_time(start_str) if start_str else None
        end = dt_util.parse_time(end_str) if end_str else None
        if start is None or end is None:
            return False
        if start <= end:
            return start <= current < end
        return current >= start or current < end

    def _is_tts_quiet_hours_active(self) -> bool:
        """True, wenn die Sprachausgabe-Nachtruhe (CONF_TTS_QUIET_HOURS_
        ENABLED) für diesen Raum aktiv ist UND die aktuelle Uhrzeit im
        konfigurierten Zeitfenster liegt. Betrifft ausschließlich die
        Sprachausgabe (siehe _notify()/_notify_tank_full()) - App-Push und
        persistente Benachrichtigung laufen unverändert weiter (Lektion 16:
        "silent" für einen Kanal bedeutet nicht automatisch "silent" für
        alle)."""
        if not self._effective(
            CONF_TTS_QUIET_HOURS_ENABLED, DEFAULT_TTS_QUIET_HOURS_ENABLED
        ):
            return False
        start = self._effective(CONF_TTS_QUIET_START, DEFAULT_TTS_QUIET_START)
        end = self._effective(CONF_TTS_QUIET_END, DEFAULT_TTS_QUIET_END)
        return self._time_in_window(dt_util.now().time(), start, end)

    def _is_tts_light_off(self) -> bool:
        """True, wenn für diesen Raum eine Licht-Entität
        (CONF_TTS_LIGHT_ENTITY) konfiguriert ist UND diese aktuell
        bestätigt "aus" meldet -
        unterdrückt in diesem Fall die Sprachausgabe (siehe _notify()/
        _notify_tank_full()). Betrifft ausschließlich die Sprachausgabe,
        analog zu _is_tts_quiet_hours_active() (Lektion 16).

        Bewusst PERMISSIV bei unbekanntem/nicht verfügbarem Lichtzustand
        (liefert dann False, die Ansage bleibt aktiv) - anders als z. B.
        beim Frostschutz ist Unsicherheit hier nicht sicherheitsrelevant,
        sondern reiner Komfort, eine konservative Behandlung wäre also
        unnötig. Ohne konfigurierte Entität immer False (unverändertes
        Verhalten wie bisher)."""
        light_entity = self._config.get(CONF_TTS_LIGHT_ENTITY)
        if not light_entity:
            return False
        state = self.hass.states.get(light_entity)
        return state is not None and state.state == "off"

    def _auto_light_enabled(self) -> bool:
        """Hauptbeleuchtung als automatischer Auslöser (Lektion 220): Raum-
        Schalter, sonst Standard des Raumtyps (Schlaf-/Kinderzimmer)."""
        value = self._config.get(CONF_HEATING_AUTO_LIGHT)
        if value is not None and value != "":
            return bool(value)
        return self._config.get(CONF_ROOM_TYPE) in HEATING_AUTO_LIGHT_ROOM_TYPES

    def _auto_light_entity_id(self) -> str | None:
        """Hauptbeleuchtung des Raums aus dem HA-Bereich (direkt oder über das
        Gerät): ein `light` mit "Decken" im Namen (bei mehreren die Gruppe
        "Beleuchtung"), sonst die Gruppe "Beleuchtung", sonst die einzige
        Lampe. Nachttisch-, LED-, Status-, Ring- und Spiegellampen zählen
        nicht. Das Ergebnis wird 10 Minuten gemerkt."""
        now = dt_util.utcnow()
        if self._auto_light_cache and now - self._auto_light_cache[0] < timedelta(
            minutes=10
        ):
            return self._auto_light_cache[1]
        result = None
        area_id = self._config.get("area_id")
        if area_id:
            try:
                registry = er.async_get(self.hass)
                entries = list(er.async_entries_for_area(registry, area_id))
                for device in dr.async_entries_for_area(
                    dr.async_get(self.hass), area_id
                ):
                    entries.extend(
                        e
                        for e in er.async_entries_for_device(registry, device.id)
                        if e.area_id is None
                    )
                skip = (
                    "nachttisch", "_led", " led", "status", "ring", "screen",
                    "spiegel", "druckraum", "wled", "garderobe",
                )
                candidates = {}
                for e in entries:
                    if e.domain != "light" or e.disabled_by:
                        continue
                    text = f"{e.entity_id} {e.name or e.original_name or ''}".lower()
                    if any(word in text for word in skip):
                        continue
                    candidates[e.entity_id] = text
                deckens = sorted(i for i, t in candidates.items() if "decken" in t)
                groups = sorted(i for i, t in candidates.items() if "beleuchtung" in t)
                if len(deckens) == 1:
                    result = deckens[0]
                elif groups:
                    result = groups[0]
                elif deckens:
                    result = deckens[0]
                elif len(candidates) == 1:
                    result = next(iter(candidates))
            except Exception:  # noqa: BLE001 - nie die Bewertung stören
                result = None
        self._auto_light_cache = (now, result)
        return result

    def _uses_auto_light(self) -> bool:
        """True, wenn statt eines eigenen Auslösers die Hauptbeleuchtung gilt."""
        if any(
            e for e in self._as_list(self._config.get(CONF_HEATING_TRIGGER_ENTITY))
        ):
            return False
        return self._auto_light_enabled() and self._auto_light_entity_id() is not None

    def _comfort_window_open(self, at: datetime | None = None) -> bool | None:
        """Liegt `at` im Komfort-Zeitraum (ab der Komfort-Startzeit bis zur
        Nacht-Startzeit des Tages)? None, wenn der Heizungs-Zeitplan aus ist
        oder keine Komfort-Startzeit gesetzt ist - dann gibt es keinen
        Zeitraum. Außerhalb gilt immer Eco (seit 1.43.0)."""
        if not self._effective(CONF_HEATING_SCHEDULE_ENABLED, False):
            return None
        now = at or dt_util.now()
        starts = {
            mode: start
            for start, _order, mode in self._scheduled_profile_starts(
                now.weekday(), self._is_free_day(now.date())
            )
        }
        comfort = starts.get("comfort")
        if comfort is None:
            return None
        night = starts.get("night")
        current = now.time()
        if night is None:
            return current >= comfort
        if night > comfort:
            return comfort <= current < night
        # Nacht-Start nach Mitternacht.
        return current >= comfort or current < night

    def _light_controlled(self) -> bool:
        """Raum, in dem Beleuchtung bzw. Auslöser über Komfort/Standby
        entscheidet: Auslöser (eigener oder automatische Hauptbeleuchtung)
        mit Profil Comfort und ein Komfort-Zeitraum."""
        return (
            bool(self._get_heating_entity_id())
            and self._config.get(
                CONF_HEATING_TRIGGER_PROFILE, DEFAULT_HEATING_TRIGGER_PROFILE
            )
            == "comfort"
            and bool(self._trigger_entities())
            and self._comfort_window_open() is not None
        )

    def _trigger_names(self) -> str:
        """Namen der gerade aktiven Auslöser (für Grund und Protokoll)."""
        names = []
        for entity_id in self._trigger_entities():
            state = self.hass.states.get(entity_id)
            if state is not None and state.state in ("on", "home"):
                names.append(state.attributes.get("friendly_name") or entity_id)
        return ", ".join(names)

    def _trigger_entities(self) -> list[str]:
        """Auslöser-Entitäten als Liste (ein alter Einzelwert zählt als
        Liste mit einem Eintrag). Ohne eigenen Auslöser gilt - falls
        aktiviert - die automatisch gefundene Hauptbeleuchtung."""
        explicit = [
            e
            for e in self._as_list(self._config.get(CONF_HEATING_TRIGGER_ENTITY))
            if e
        ]
        if explicit:
            return explicit
        if self._auto_light_enabled():
            light = self._auto_light_entity_id()
            if light:
                return [light]
        return []

    def _heating_trigger_engaged(self) -> bool:
        """Dynamischer Auslöser (CONF_HEATING_TRIGGER_ENTITY): True, wenn er
        seit mindestens der Einschalt-Verzögerung ununterbrochen aktiv ("on"
        bzw. "home") ist, und nach seinem Ende noch für die Nachlaufzeit.
        Unbekannt/nicht verfügbar zählt als nicht aktiv. Plant bei einer
        noch laufenden Verzögerung eine Neubewertung zum Ablauf ein."""
        entity_ids = self._trigger_entities()
        if not entity_ids:
            self._trigger_engaged = False
            return False
        now = dt_util.utcnow()
        actives = []
        for entity_id in entity_ids:
            state = self.hass.states.get(entity_id)
            actives.append(state is not None and state.state in ("on", "home"))
        # ODER (Standard): eine Entität genügt; UND: alle müssen aktiv sein.
        # Unbekannt/nicht verfügbar zählt als nicht aktiv.
        if self._config.get(CONF_HEATING_TRIGGER_REQUIRE_ALL, False):
            raw = all(actives)
        else:
            raw = any(actives)
        if self._uses_auto_light():
            # Automatische Hauptbeleuchtung: eigene, feste Zeiten; bei
            # Fußbodenheizung (träge) deutlich länger.
            floor = self._config.get(CONF_HEATING_TYPE) == HEATING_TYPE_FLOOR
            on_delay = timedelta(
                minutes=HEATING_AUTO_LIGHT_ON_DELAY_MINUTES_FLOOR
                if floor
                else HEATING_AUTO_LIGHT_ON_DELAY_MINUTES
            )
            hold = timedelta(
                minutes=HEATING_AUTO_LIGHT_HOLD_MINUTES_FLOOR
                if floor
                else HEATING_AUTO_LIGHT_HOLD_MINUTES
            )
        else:
            on_delay = timedelta(
                minutes=float(
                    self._config.get(
                        CONF_HEATING_TRIGGER_ON_DELAY_MINUTES,
                        DEFAULT_HEATING_TRIGGER_ON_DELAY_MINUTES,
                    )
                )
            )
            hold = timedelta(
                minutes=float(
                    self._config.get(
                        CONF_HEATING_TRIGGER_HOLD_MINUTES,
                        DEFAULT_HEATING_TRIGGER_HOLD_MINUTES,
                    )
                )
            )
        wait = None
        if raw:
            if self._trigger_active_since is None:
                self._trigger_active_since = now
            self._trigger_last_active = now
            if now - self._trigger_active_since >= on_delay:
                self._trigger_engaged = True
            else:
                wait = on_delay - (now - self._trigger_active_since)
        else:
            self._trigger_active_since = None
            if self._trigger_engaged:
                if self._trigger_last_active is None or now - self._trigger_last_active >= hold:
                    self._trigger_engaged = False
                else:
                    wait = hold - (now - self._trigger_last_active)
        if self._trigger_timer is not None:
            self._trigger_timer()
            self._trigger_timer = None
        if wait is not None:
            self._trigger_timer = async_call_later(
                self.hass,
                wait.total_seconds() + 1,
                self._handle_trigger_timer,
            )
        return self._trigger_engaged

    def _stop_trigger_timer(self) -> None:
        if self._trigger_timer is not None:
            self._trigger_timer()
            self._trigger_timer = None

    async def _handle_trigger_timer(self, _now) -> None:
        self._trigger_timer = None
        await self._evaluate()
        self.async_write_ha_state()

    def _get_scheduled_heating_mode(self, at: datetime | None = None) -> str | None:
        """Bestimmt den vom Heizungs-Zeitplan (CONF_HEATING_SCHEDULE_ENABLED)
        für den aktuellen Zeitpunkt erzwungenen Modus - "comfort",
        "standby" oder "night" - bzw. None, wenn keine einzige Startzeit
        konfiguriert ist. Nur relevant, wenn der Zeitplan aktiv ist (siehe
        _evaluate()) - dort ersetzt das Ergebnis die reine Schwellenwert-
        Logik aus Lektion 40 vollständig, das Profil erzwingt den Sollwert
        unabhängig von der Innentemperatur (CLAUDE.md Lektion 44).

        Jedes Profil hat nur eine STARTZEIT (je Werktag/Wochenende, ein
        leeres Feld = Profil nicht genutzt); das Ende ergibt sich dadurch,
        dass ein anderes Profil startet. Es gilt das Profil mit der zuletzt
        erreichten Startzeit des heutigen Tages; vor der ersten Startzeit
        des Tages gilt das zuletzt gestartete Profil des Vortags (mit dessen
        Wochentyp - z. B. gilt in der Nacht auf Samstag noch der Freitag).
        Gibt es für den Vortag kein Profil, wird das zuletzt startende
        Profil des heutigen Tages genommen (Umlauf). `at` bewertet einen
        anderen Zeitpunkt (Vorheizen, Lektion 136)."""
        now = at or dt_util.now()
        today = self._scheduled_profile_starts(
            now.weekday(), self._is_free_day(now.date())
        )
        current_time = now.time()
        started = [(start, order, mode) for start, order, mode in today if start <= current_time]
        if started:
            return max(started)[2]
        yesterday = self._scheduled_profile_starts((now.weekday() - 1) % 7)
        if yesterday:
            return max(yesterday)[2]
        if today:
            return max(today)[2]
        return None

    def _scheduled_profile_starts(
        self, weekday: int, free_day: bool | None = None
    ) -> list:
        """Liefert die konfigurierten Profil-Startzeiten für den Tag mit dem
        Wochentag `weekday` (0 = Montag) als Liste von (Startzeit,
        Reihenfolge, Modus) - nur Profile mit gültiger Startzeit. Die
        Reihenfolge entscheidet nur bei exakt gleicher Startzeit (später in
        der Liste gewinnt: Nacht vor Standby vor Comfort).

        Komfort und Standby richten sich nach dem Tag selbst (Samstag/
        Sonntag = Wochenende), die Nacht (Eco) nach dem FOLGETAG: sie gilt
        bis zum nächsten Morgen, "Wochenende-Nacht" heißt also "vor einem
        freien Tag" (Freitag- und Samstagabend), Sonntagabend zählt als
        Werktag-Nacht (seit 1.35.19). `free_day` (Feiertag laut
        Werktag-Sensor) lässt Comfort und Standby wie am Wochenende laufen.

        Bei Fußbodenheizung beginnt die Nacht eine Stunde früher (frühestens
        um 00:00); ein Standby-Start in dieser Stunde entfällt, sonst würde er
        die Nacht wieder ablösen (seit 1.44.0)."""
        if free_day is None:
            free_day = weekday >= 5
        suffix = "WEEKEND" if free_day else "WEEKDAY"
        night_suffix = "WEEKEND" if (weekday + 1) % 7 >= 5 else "WEEKDAY"
        keys = (
            ("comfort", {"WEEKDAY": CONF_HEATING_COMFORT_START_WEEKDAY, "WEEKEND": CONF_HEATING_COMFORT_START_WEEKEND}),
            ("standby", {"WEEKDAY": CONF_HEATING_STANDBY_START_WEEKDAY, "WEEKEND": CONF_HEATING_STANDBY_START_WEEKEND}),
            ("night", {"WEEKDAY": CONF_HEATING_NIGHT_START_WEEKDAY, "WEEKEND": CONF_HEATING_NIGHT_START_WEEKEND}),
        )
        result = []
        for order, (mode, by_suffix) in enumerate(keys):
            raw = self._effective(
                by_suffix[night_suffix if mode == "night" else suffix], None
            )
            start = dt_util.parse_time(raw) if raw else None
            if start is not None:
                result.append((start, order, mode))
        if self._heating_type() == HEATING_TYPE_FLOOR:
            result = self._advance_night_start(result)
        return result

    @staticmethod
    def _advance_night_start(starts: list) -> list:
        """Zieht den Nacht-Start um HEATING_FLOOR_NIGHT_LEAD_MINUTES vor."""
        night = next((start for start, _order, mode in starts if mode == "night"), None)
        if night is None:
            return starts
        minutes = max(night.hour * 60 + night.minute - HEATING_FLOOR_NIGHT_LEAD_MINUTES, 0)
        early = night.replace(hour=minutes // 60, minute=minutes % 60)
        return [
            (early if mode == "night" else start, order, mode)
            for start, order, mode in starts
            if not (mode == "standby" and early <= start < night)
        ]

    def _is_summer_mode_active(self) -> bool:
        """Liefert den aktuellen Live-Zustand des unter
        CONF_SUMMER_MODE_SWITCH_ENTITY ausgewählten, bereits vorhandenen
        Schalters (CLAUDE.md Lektion 46/47 - KEINE von dieser Integration
        selbst erzeugte Entität, siehe _update_summer_mode()). Permissiv
        False (Winterbetrieb, Heizung läuft normal), falls keine Entität
        konfiguriert ist, sie fehlt, oder ihr Zustand gerade unbekannt/
        nicht verfügbar ist."""
        entity_id = self._effective(CONF_SUMMER_MODE_SWITCH_ENTITY, None)
        if not entity_id:
            return False
        state = self.hass.states.get(entity_id)
        if state is None or state.state not in ("on", "off"):
            return False
        return state.state == "on"

    def _get_summer_mode_forecast_temperature(self) -> float | None:
        """Liest den aktuellen Vorhersagewert aus der global konfigurierten
        Vorhersage-Entität (CONF_SUMMER_MODE_FORECAST_ENTITY) - entweder
        direkt aus deren state (kein Attribut konfiguriert) oder aus dem
        über CONF_SUMMER_MODE_FORECAST_ATTRIBUTE benannten Attribut, analog
        zum bestehenden Muster für CONF_TEMP_SOURCE_ENTITY/
        CONF_TEMP_ATTRIBUTE. None, falls keine Vorhersage-Entität
        konfiguriert ist, sie fehlt/nicht verfügbar ist, oder sich der Wert
        nicht in eine Zahl umwandeln lässt - _update_summer_mode() lässt
        den ausgewählten Schalter in diesem Fall bewusst unverändert (weder
        Sicherheits- noch Komfort-relevant, ein falsches Timing ist hier
        unkritisch)."""
        entity_id = self._effective(CONF_SUMMER_MODE_FORECAST_ENTITY, None)
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        attribute = self._effective(CONF_SUMMER_MODE_FORECAST_ATTRIBUTE, None)
        raw_value = state.attributes.get(attribute) if attribute else state.state
        try:
            return float(raw_value)
        except (TypeError, ValueError):
            return None

    def _is_device_on(self, entity_id: str) -> bool:
        """Liest den tatsächlichen Live-Zustand einer Geräte-Entität
        (Luftentfeuchter/Klimaanlage) für die Dashboard-Anzeige - unabhängig
        davon, ob DIESE Integration das Gerät zuletzt selbst ein-/
        ausgeschaltet hat (dafür dienen weiterhin die intern getrackten
        _dehumidifier_state/_ac_state, siehe _update_single_device()).
        Ohne diesen Live-Read zeigte die Karte ein manuell oder von einer
        anderen Automation eingeschaltetes Gerät fälschlich als "aus" an.

        `switch`/`humidifier` nutzen das binäre "on"/"off"-Schema; `climate`
        dagegen echte Betriebsmodi (z. B. "cool"/"heat"/"auto") - dort
        bedeutet "an" jeder Zustand außer "off".
        """
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return False
        if entity_id.split(".")[0] == "climate":
            return state.state != "off"
        return state.state == "on"

    def _get_device_live_state(self, entity_id: str) -> bool | None:
        """Wie _is_device_on(), aber für die Idempotenz-Prüfung in
        _update_single_device() gedacht statt für die Dashboard-Anzeige:
        liefert None bei unavailable/unknown, statt beides wie
        _is_device_on() zu False zusammenzufassen - "wissen wir nicht"
        muss hier von "ist aus" unterscheidbar bleiben, sonst würde bei
        jeder kurzen Nichtverfügbarkeit unnötig ein Befehl gegen eine
        gerade nicht antwortende Entität wiederholt (siehe CLAUDE.md
        Lektion 56, analog zu _get_heating_target_temperature())."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        if entity_id.split(".")[0] == "climate":
            return state.state != "off"
        return state.state == "on"

    def _get_heating_entity_id(self) -> str | None:
        """Liefert die für die Heizungssteuerung tatsächlich zu verwendende
        Entity-ID.

        Ist CONF_HEATING_USE_TEMP_SOURCE aktiv, wird die bereits als
        Innentemperatur-Quelle gewählte Entität wiederverwendet, statt eine
        zweite, eigene Auswahl in CONF_HEATING_ENTITY zu verlangen - erspart
        die doppelte Auswahl derselben climate-Entität. Nur wirksam, wenn
        diese Entität tatsächlich aus der "climate"-Domain kommt (siehe
        HEATING_DOMAINS) - eine sensor-/number-/input_number-Temperaturquelle
        unterstützt kein climate.set_temperature und wird daher wie "keine
        Heizung konfiguriert" behandelt (permissiv, kein Formularfehler).
        CONF_HEATING_ENTITY selbst bleibt bei aktivem Schalter unbeachtet."""
        if self._config.get(CONF_HEATING_USE_TEMP_SOURCE, False):
            temp_source = self._config[CONF_TEMP_SOURCE_ENTITY]
            return temp_source if temp_source.split(".")[0] == "climate" else None
        return self._config.get(CONF_HEATING_ENTITY)

    def _get_heating_target_temperature(self, entity_id: str) -> float | None:
        """Liest den aktuell am Heizungs-Gerät eingestellten Sollwert
        (Attribut "temperature") live aus - dient sowohl der Dashboard-
        Anzeige als auch der Bestimmung, ob das Gerät gerade näher am
        Comfort- oder am Standby-Sollwert steht (siehe extra_state_attributes)."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return None
        try:
            return float(state.attributes.get("temperature"))
        except (TypeError, ValueError):
            return None

    def _heating_supports_preset_mode(self, entity_id: str) -> bool:
        """True, wenn die Heizungs-Entität preset_mode überhaupt
        unterstützt (ClimateEntityFeature.PRESET_MODE) - Grundlage für die
        Opt-out-Absicherung von CONF_HEATING_USE_PRESET_MODE (Standard
        Ja): Entitäten ohne diese Unterstützung bleiben automatisch bei
        der reinen Sollwert-Steuerung, ganz ohne dass der Nutzer etwas
        einstellen müsste."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return False
        supported_features = state.attributes.get("supported_features", 0)
        return bool(supported_features & ClimateEntityFeature.PRESET_MODE)

    def _heating_system_is_preset(self) -> bool:
        """True beim globalen Heizungssystem "Preset-System" (KNX, Lektion
        138): Sollwerte und Preset-Namen kommen vom Raumregler, die
        Integration schaltet nur Presets."""
        return (
            self._global_config().get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
            == HEATING_SYSTEM_PRESET
        )

    def _update_preset_reference(
        self, preset: str | None, target: float | None
    ) -> tuple[float | None, bool]:
        """Lernt je Preset den Sollwert, den das Gerät unmittelbar nach dem
        Wechsel meldet, und liefert (Vergleichswert, weicht ab).

        Der allererste beobachtete Preset nach einem Start wird nicht gelernt
        (das Gerät könnte schon verstellt sein) - die Anzeige bleibt dann
        neutral, bis ein Wechsel stattfindet. Nach einem Wechsel gilt der
        Sollwert als Vergleichswert, sobald er PRESET_REFERENCE_SETTLE_SECONDS
        unverändert blieb (KNX meldet Preset und Temperatur nacheinander).
        Spätere Änderungen bei gleichem Preset sind Handeingriffe."""
        if preset is None:
            return None, False
        now = dt_util.utcnow()
        if preset != self._preset_ref_preset:
            known = self._preset_ref_preset is not None
            self._preset_ref_preset = preset
            if known:
                # Echter Wechsel: Vergleichswert neu lernen. Der erste Preset
                # nach einem Start behält den wiederhergestellten Wert.
                self._preset_setpoints.pop(preset, None)
            if known:
                # Auch ohne Sollwert (KNX meldet ihn 1-2 s nach dem Preset)
                # mit dem Lernen beginnen: der Sollwert startet den Timer neu.
                self._preset_ref_pending_since = now
                self._preset_ref_pending_target = target
                self._schedule_preset_reference_check()
            else:
                self._preset_ref_pending_since = None
                self._preset_ref_pending_target = None
        elif self._preset_ref_pending_since is not None:
            if target is None:
                pass
            elif (
                self._preset_ref_pending_target is None
                or abs(target - self._preset_ref_pending_target) > 0.01
            ):
                self._preset_ref_pending_target = target
                self._preset_ref_pending_since = now
                self._schedule_preset_reference_check()
            elif (
                now - self._preset_ref_pending_since
            ).total_seconds() >= PRESET_REFERENCE_SETTLE_SECONDS:
                self._preset_setpoints[preset] = target
                self._preset_ref_pending_since = None
                self._preset_ref_pending_target = None
        ref = self._preset_setpoints.get(preset)
        if ref is None or target is None:
            return ref, False
        return ref, abs(target - ref) >= PRESET_DEVIATION_THRESHOLD

    def _schedule_preset_reference_check(self) -> None:
        """Schreibt den Zustand nach der Beruhigungszeit noch einmal, damit
        der Vergleichswert auch ohne weitere Zustandsänderung übernommen wird."""
        if self.hass is None:
            return

        @callback
        def _later(_now) -> None:
            self.async_write_ha_state()

        async_call_later(self.hass, PRESET_REFERENCE_SETTLE_SECONDS + 2, _later)

    def _heating_comfort_setpoint(self) -> float | None:
        """Comfort-Sollwert für Vorheizen/Aufheizrate: beim Sollwert-
        Thermostat der eingestellte Wert, beim Preset-System der zuletzt in
        Comfort live gemeldete `temperature`-Wert (None, solange unbekannt)."""
        if not self._heating_system_is_preset():
            return self._effective(CONF_HEATING_COMFORT_TEMP, DEFAULT_HEATING_COMFORT_TEMP)
        return self._comfort_setpoint_cache

    def _update_comfort_setpoint_cache(self) -> None:
        """Merkt sich beim Preset-System den Sollwert, den der Raumregler
        im Comfort-Preset meldet - erst, wenn er
        PRESET_REFERENCE_SETTLE_SECONDS unverändert blieb. KNX meldet beim
        Wechsel kurz "Comfort" noch mit dem Sollwert des vorigen Presets."""
        if not self._heating_system_is_preset():
            return
        entity_id = self._get_heating_entity_id()
        if not entity_id:
            return
        comfort_name = self._get_heating_preset_name("comfort")
        target = None
        if comfort_name and self._get_heating_live_preset_mode(entity_id) == comfort_name:
            target = self._get_heating_target_temperature(entity_id)
        if target is None:
            self._comfort_pending_target = None
            self._comfort_pending_since = None
            return
        now = dt_util.utcnow()
        if (
            self._comfort_pending_target is None
            or abs(target - self._comfort_pending_target) > 0.01
        ):
            self._comfort_pending_target = target
            self._comfort_pending_since = now
            self._schedule_comfort_setpoint_check()
        elif (
            now - self._comfort_pending_since
        ).total_seconds() >= PRESET_REFERENCE_SETTLE_SECONDS:
            self._comfort_setpoint_cache = target

    def _schedule_comfort_setpoint_check(self) -> None:
        """Prüft den Comfort-Sollwert nach der Beruhigungszeit erneut, falls
        bis dahin keine Neubewertung stattfindet."""
        if self.hass is None:
            return

        @callback
        def _later(_now) -> None:
            self._update_comfort_setpoint_cache()
            self.async_write_ha_state()

        async_call_later(self.hass, PRESET_REFERENCE_SETTLE_SECONDS + 2, _later)

    def _heating_preset_mode_effective(self, entity_id: str) -> bool:
        """True, wenn für diesen Raum tatsächlich über preset_mode statt
        über einen Zahlen-Sollwert gesteuert/angezeigt werden soll - nur,
        wenn CONF_HEATING_USE_PRESET_MODE (Standard Ja) nicht explizit auf
        "Nein" gesetzt UND die Entität preset_mode tatsächlich
        unterstützt."""
        if self._heating_system_is_preset():
            return self._heating_supports_preset_mode(entity_id)
        if not self._effective(CONF_HEATING_USE_PRESET_MODE, DEFAULT_HEATING_USE_PRESET_MODE):
            return False
        return self._heating_supports_preset_mode(entity_id)

    def _get_heating_preset_name(self, mode: str) -> str:
        """Liefert den für `mode` ("comfort"/"standby"/"night"/
        "building_protection") konfigurierten preset_mode-Namen der
        Heizungs-Entität - leer, falls für diesen Modus (noch) kein
        Preset-Name hinterlegt ist (siehe CONF_HEATING_PRESET_*-Konstanten
        in const.py); _update_heating() fällt in diesem Fall für genau
        diesen Modus auf die Sollwert-Steuerung zurück."""
        if self._heating_system_is_preset():
            # Preset-System: Zuordnung automatisch aus den echten
            # preset_modes der Entität, sonst KNX-Standardnamen.
            entity_id = self._get_heating_entity_id()
            state = self.hass.states.get(entity_id) if entity_id else None
            available = list(state.attributes.get("preset_modes") or []) if state else []
            for keyword in HEATING_PRESET_KEYWORDS[mode]:
                match = next((p for p in available if keyword in str(p).lower()), None)
                if match:
                    return match
            return HEATING_PRESET_KNX_FALLBACK[mode]
        key = {
            "comfort": CONF_HEATING_PRESET_COMFORT,
            "standby": CONF_HEATING_PRESET_STANDBY,
            "night": CONF_HEATING_PRESET_NIGHT,
            "building_protection": CONF_HEATING_PRESET_BUILDING_PROTECTION,
        }[mode]
        return self._effective(key, "") or ""

    def _get_heating_live_preset_mode(self, entity_id: str) -> str | None:
        """Liest den aktuell am Heizungs-Gerät eingestellten preset_mode
        live aus - dient der Idempotenz-Prüfung in _update_heating(),
        analog zu _get_heating_target_temperature() für die reine
        Sollwert-Steuerung."""
        state = self.hass.states.get(entity_id)
        if state is None:
            return None
        return state.attributes.get("preset_mode")

    def _get_heating_mode_from_live_preset(self, entity_id: str) -> str | None:
        """Ordnet den live vom Gerät gemeldeten preset_mode einem unserer
        vier Bezeichner zu (Umkehrung von _get_heating_preset_name()) -
        liefert None, wenn das Gerät gerade einen anderen, uns nicht
        bekannten Preset meldet (z. B. vom Nutzer direkt am Thermostat
        gewählt) oder preset_mode (noch) nicht lesbar ist - bewusst kein
        Rateversuch wie bei der Temperatur-Näherung."""
        current_preset = self._get_heating_live_preset_mode(entity_id)
        if not current_preset:
            return None
        for mode in ("comfort", "standby", "night", "building_protection"):
            if self._get_heating_preset_name(mode) == current_preset:
                return mode
        return None

    def _device_entity_missing(self, entity_id: str) -> bool:
        """True, wenn die Entität komplett aus dem Zustandsautomaten
        verschwunden ist - z. B. weil ihr Integrationseintrag deaktiviert
        wurde. Anders als eine bloß vorübergehende "unavailable"/"unknown"-
        Meldung (Gerät kurz offline, Entität aber weiterhin registriert,
        siehe _is_device_on()) gibt es hier gar keine Entität mehr, die
        gesteuert werden könnte - das Gerät soll dann für die aktuelle
        Neubewertung komplett unberücksichtigt bleiben, nicht nur als "aus"
        angezeigt werden.
        """
        return self.hass.states.get(entity_id) is None

    def _heating_entity_pending(self, entity_id: str) -> bool:
        """True, wenn die Heizungs-Entität nur vorübergehend fehlt: Home
        Assistant startet noch, oder sie ist in der Entity-Registry aktiv
        eingetragen, ihr Zustand ist aber noch nicht da (die Integration,
        z. B. KNX, lädt noch). Dann bleibt eine manuelle Übersteuerung
        erhalten und es wird nichts gesendet. Eine deaktivierte oder
        gelöschte Entität gilt weiter als fehlend (Lektion 33)."""
        if self.hass.states.get(entity_id) is not None:
            return False
        if not self.hass.is_running:
            return True
        try:
            reg_entry = er.async_get(self.hass).async_get(entity_id)
        except Exception:  # noqa: BLE001 - nur eine Absicherung
            return False
        return reg_entry is not None and reg_entry.disabled_by is None

    def _get_float_state(
        self, entity_id: str | None, decimals: int | None = None
    ) -> float | None:
        """Liest einen Sensorwert als float. `decimals` rundet direkt beim
        Einlesen (z. B. auf die auch angezeigte/verglichene Genauigkeit) -
        damit Entscheidungslogik, Dashboard-Anzeige und Benachrichtigungs-
        text nie mit unterschiedlich präzisen Werten desselben Sensors
        arbeiten (sonst könnte die Karte z. B. "55 %" zeigen, während intern
        noch mit 55.4 % verglichen wird)."""
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        return round(value, decimals) if decimals is not None else value

    def _get_shower_temperature(self, indoor_temp: float | None) -> float | None:
        """Temperatur für die Duscherkennung: der optionale eigene Sensor
        (CONF_SHOWER_TEMPERATURE_ENTITY), sonst die Raum-Temperatur. Ist ein
        eigener Sensor gesetzt, aber ohne Wert, gibt es bewusst KEINEN
        Rückfall auf die Raum-Temperatur (zwei Quellen mit unterschiedlicher
        Empfindlichkeit würden sich im Verlauf vermischen) - die Temperatur-
        Kriterien greifen dann einfach nicht."""
        entity_id = self._config.get(CONF_SHOWER_TEMPERATURE_ENTITY)
        if not entity_id:
            return indoor_temp
        return self._get_indoor_temperature(entity_id)

    def _get_indoor_temperature(self, entity_id: str | None = None) -> float | None:
        if entity_id is None:
            entity_id = self._config[CONF_TEMP_SOURCE_ENTITY]
        domain = entity_id.split(".")[0]
        state = self.hass.states.get(entity_id)
        if state is None:
            return None

        if domain == "climate":
            attribute = self._config.get(CONF_TEMP_ATTRIBUTE) or DEFAULT_TEMP_ATTRIBUTE
            value = state.attributes.get(attribute)
        else:
            # sensor / number / input_number: Zustand direkt als Temperatur lesen
            if state.state in ("unknown", "unavailable"):
                return None
            value = state.state

        try:
            # Auf 1 Nachkommastelle gerundet - dieselbe Genauigkeit, mit der
            # die Innentemperatur überall angezeigt/verglichen wird (siehe
            # _get_float_state()).
            return round(float(value), 1)
        except (TypeError, ValueError):
            return None

    async def _evaluate(self) -> None:  # noqa: C901 - bewusst als ein Ablauf gehalten
        """Prüft alle Bedingungen und aktualisiert ggf. den Zustand."""
        if self._ha_stopping or getattr(self.hass, "is_stopping", False):
            return
        await self._async_update_window_since()
        indoor_temp = self._get_indoor_temperature()
        humidity = self._get_float_state(self._config.get(CONF_HUMIDITY_ENTITY), decimals=0)
        co2 = self._get_float_state(self._config.get(CONF_CO2_ENTITY), decimals=0)
        outdoor_entity = self._effective(CONF_OUTDOOR_TEMP_ENTITY, None)
        outdoor_temp = self._get_float_state(outdoor_entity, decimals=1)
        outdoor_humidity_entity = self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None)
        outdoor_humidity = self._get_float_state(outdoor_humidity_entity, decimals=0)

        temp_open = self._effective(CONF_TEMP_THRESHOLD_OPEN, DEFAULT_TEMP_THRESHOLD_OPEN)
        temp_close = self._effective(CONF_TEMP_THRESHOLD_CLOSE, DEFAULT_TEMP_THRESHOLD_CLOSE)
        hum_open = self._effective(CONF_HUMIDITY_THRESHOLD_OPEN, DEFAULT_HUMIDITY_THRESHOLD_OPEN)
        hum_close = self._effective(CONF_HUMIDITY_THRESHOLD_CLOSE, DEFAULT_HUMIDITY_THRESHOLD_CLOSE)
        co2_open = self._effective(CONF_CO2_THRESHOLD_OPEN, DEFAULT_CO2_THRESHOLD_OPEN)
        co2_close = self._effective(CONF_CO2_THRESHOLD_CLOSE, DEFAULT_CO2_THRESHOLD_CLOSE)
        margin = self._effective(CONF_TEMP_MARGIN, DEFAULT_TEMP_MARGIN)
        frost_temp = self._effective(CONF_FROST_PROTECTION_TEMP, DEFAULT_FROST_PROTECTION_TEMP)
        frost_debounce_minutes = self._effective(
            CONF_FROST_DEBOUNCE_MINUTES, DEFAULT_FROST_DEBOUNCE_MINUTES
        )
        heat_temp = self._effective(CONF_HEAT_PROTECTION_TEMP, DEFAULT_HEAT_PROTECTION_TEMP)
        heating_threshold = self._effective(
            CONF_HEATING_THRESHOLD_TEMP, DEFAULT_HEATING_THRESHOLD_TEMP
        )
        winter_threshold = self._effective(
            CONF_WINTER_OUTDOOR_THRESHOLD, DEFAULT_WINTER_OUTDOOR_THRESHOLD
        )
        max_duration = self._effective(
            CONF_MAX_OPEN_DURATION_WINTER, DEFAULT_MAX_OPEN_DURATION_WINTER
        )
        reminder_interval = self._effective(
            CONF_REMINDER_INTERVAL, DEFAULT_REMINDER_INTERVAL
        )
        has_window = not self._config.get(CONF_NO_WINDOW, False)

        # --- Grundbedingungen ---
        # Bewusst strikt (>/<), nicht inklusiv (>=/<=): Der Schwellenwert
        # selbst gilt noch als Teil des Normalbereichs ("öffnet ab hier"/
        # "schließt ab hier" meint "sobald überschritten", nicht "bei
        # exaktem Erreichen"), siehe CLAUDE.md Lektion 61.
        humidity_needs_open = humidity is not None and humidity > hum_open
        humidity_needs_close = humidity is not None and humidity < hum_close
        co2_needs_open = co2 is not None and co2 > co2_open
        co2_needs_close = co2 is not None and co2 < co2_close
        temp_needs_open = indoor_temp is not None and indoor_temp > temp_open
        temp_needs_close = indoor_temp is not None and indoor_temp < temp_close

        # --- Frostschutz: harte Grenze ---
        # Ist ein Außentemperatur-Sensor konfiguriert, aber aktuell nicht
        # verfügbar (z. B. während Home Assistant startet/stoppt, wenn
        # andere Integrationen noch laden), wird sicherheitshalber so
        # getan, als könnte Frost vorliegen (blockiert das Öffnen) - statt
        # das fälschlich wie "kein Sensor konfiguriert" zu behandeln.
        # frost_sensor_missing unterscheidet den konservativen Fallback
        # (Sensor konfiguriert, aber gerade unavailable/unknown) von einer
        # tatsächlich niedrigen Außentemperatur - beide lösen weiterhin
        # gleichermaßen frost_block aus (sicherer Standard bleibt
        # unverändert), aber nur Ersteres bekommt unten einen eigenen,
        # ehrlichen Auslöser-Grund statt fälschlich "frost" zu melden.
        frost_sensor_missing = outdoor_entity is not None and outdoor_temp is None
        frost_block = outdoor_entity is not None and (
            outdoor_temp is None or outdoor_temp <= frost_temp
        )

        # --- Debounce für das tatsächliche Schließen wegen Frost ---
        # Ein einzelner Ausreißer-Messwert oder eine kurze Sensor-
        # Nichtverfügbarkeit (Sensor-Glitch, typischerweise durch einen
        # HA-Neustart bedingt - der Außensensor lädt noch, siehe Lektion 2)
        # soll nicht sofort eine bereits aktive Öffnen-Empfehlung samt
        # Benachrichtigung beenden. Gilt daher gleichermaßen für einen
        # tatsächlich niedrigen Messwert UND für einen fehlenden Sensor -
        # beide Fälle lösen frost_block gleichermaßen aus (siehe oben) und
        # werden hier über EINEN gemeinsamen Zeitstempel verfolgt, seit wann
        # frost_block ununterbrochen aktiv ist. Das reine Blockieren des
        # Öffnens (frost_block oben) bleibt dagegen bewusst sofort/
        # ungebounct - konservativ zu bleiben ist risikofrei.
        # frost_debounce_minutes <= 0 schaltet den Debounce komplett ab
        # (sofortiges Schließen wie vor 0.36.0).
        if frost_block:
            if self._frost_block_since is None:
                self._frost_block_since = dt_util.utcnow()
        else:
            self._frost_block_since = None
        frost_block_confirmed = frost_block and (
            frost_debounce_minutes <= 0
            or (
                self._frost_block_since is not None
                and (dt_util.utcnow() - self._frost_block_since).total_seconds() / 60
                >= frost_debounce_minutes
            )
        )

        # --- Hitzeschutz: harte Grenze, Pendant zum Frostschutz ---
        # Oberhalb dieser Außentemperatur wird nie geöffnet - Lüften würde
        # absehbar nur noch Hitze hereinlassen, unabhängig davon, ob
        # eigentlich wegen Temperatur, Luftfeuchtigkeit oder CO2 gelüftet
        # werden sollte. Anders als beim Frostschutz wird eine fehlende
        # Außentemperatur hier NICHT als "zu heiß" gewertet (das übernimmt
        # bereits frost_block als konservativer Fallback) - sonst würde ein
        # einzelner fehlender Messwert beide Schutzmechanismen gleichzeitig
        # auslösen, ohne zusätzlichen Nutzen.
        heat_block = outdoor_entity is not None and (
            outdoor_temp is not None and outdoor_temp >= heat_temp
        )

        # --- Öffnen: drinnen zu warm UND draußen spürbar kühler ---
        # Kein Außentemperatur-Sensor konfiguriert = wie bisher permissiv
        # (Vergleich entfällt, Lüften wird angenommen zu helfen). Ist aber
        # ein Sensor konfiguriert und nur gerade nicht verfügbar, wird das
        # KONSERVATIV behandelt (kein Öffnen auf dieser Basis) - sonst
        # könnte eine kurzzeitige Nichtverfügbarkeit (z. B. beim Neustart
        # von Home Assistant) fälschlich eine Öffnen-Empfehlung samt
        # Benachrichtigung auslösen, nur weil der Vergleich mangels Daten
        # übersprungen wird.
        outdoor_cooler_enough = outdoor_entity is None or (
            outdoor_temp is not None
            and indoor_temp is not None
            and outdoor_temp <= indoor_temp - margin
        )
        # --- Öffnen wegen Feuchtigkeit nur, wenn es draußen auch trockener
        # ist als drinnen - sonst würde Lüften die Situation verschlimmern.
        # Vergleich über ABSOLUTE Luftfeuchtigkeit (g/m³), nicht über die
        # relative: kalte Luft mit hoher RH% ist absolut oft trotzdem sehr
        # trocken (typischer Winter-Lüften-Effekt) - ein reiner RH%-Vergleich
        # würde in diesem, praktisch sehr häufigen Fall fälschlich vom
        # Lüften abraten. Kein Außen-Luftfeuchtigkeitssensor konfiguriert =
        # wie bisher permissiv (Vergleich entfällt). Ist ein Sensor
        # konfiguriert, aber gerade nicht verfügbar (oder fehlen sonstige
        # nötige Werte), wird das - wie beim Temperatur-Vergleich oben -
        # KONSERVATIV behandelt, nicht permissiv.
        outdoor_drier_enough = outdoor_humidity_entity is None or (
            outdoor_humidity is not None
            and humidity is not None
            and indoor_temp is not None
            and outdoor_temp is not None
            and self._absolute_humidity(outdoor_temp, outdoor_humidity)
            < self._absolute_humidity(indoor_temp, humidity)
        )
        # Außenluft bei offenem Fenster BESTÄTIGT nicht trockener: Sensor
        # konfiguriert UND alle nötigen Werte vorhanden UND nicht trockener.
        # Fehlt ein Wert (Sensorausfall), bleibt das False (Lektion 207/222).
        outdoor_humidity_confirmed_unfavourable = (
            outdoor_humidity_entity is not None
            and outdoor_humidity is not None
            and humidity is not None
            and indoor_temp is not None
            and outdoor_temp is not None
            and not outdoor_drier_enough
        )
        # --- Luftentfeuchter pausieren, solange das Fenster offen ist UND
        # die Außenluft dabei nicht hilft (nicht absolut trockener als
        # drinnen) - sonst arbeitet er nur gegen ständig nachströmende
        # feuchte Luft an und verschwendet Energie. Nutzt bewusst dasselbe
        # outdoor_drier_enough-Flag wie die Fenster-Öffnen-Empfehlung (keine
        # doppelte Vergleichslogik): ohne Außen-Luftfeuchtigkeitssensor
        # bleibt es wie bisher permissiv (nie pausiert), mit Sensor pausiert
        # es NUR bei bestätigt feuchterer Außenluft - bei fehlenden Werten
        # (Sensorausfall) läuft der Luftentfeuchter weiter (Lektion 222).
        # Ist das Fenster geschlossen, hat diese
        # Bedingung keine Wirkung - der Luftentfeuchter läuft dann weiterhin
        # rein nach den Innen-Luftfeuchtigkeits-Schwellen.
        #
        # Ausnahme: Ist genug Einspeiseleistung vorhanden (derselbe Check wie
        # beim eigentlichen Einschalten, siehe _check_power_ok()), entfällt
        # das Energiespar-Argument dieser Pausierung - überschüssige, sonst
        # ungenutzte Leistung zu verbrauchen ist kein Verlust, auch wenn der
        # Luftentfeuchter dabei "nur" gegen nachströmende feuchte Luft
        # ankämpft. Nur relevant, wenn überhaupt ein Leistungssensor
        # konfiguriert ist - ohne Sensor bleibt die Pausierung unverändert
        # wirksam (nicht permissiv, siehe _check_power_ok()s eigener
        # Rückgabewert `True` ohne konfigurierten Sensor).
        power_entity_configured = bool(self._effective(CONF_POWER_ENTITY, None))
        dehumidifier_pause_open_window = (
            self._is_window_confirmed_open()
            and outdoor_humidity_confirmed_unfavourable
            and not (power_entity_configured and self._check_power_ok())
        )
        # --- Heizung: drei feste Sollwerte (Comfort/Standby/Nacht) statt
        # einfachem Ein/Aus, wie für Heizungen üblich - siehe
        # CONF_HEATING_COMFORT_TEMP/CONF_HEATING_STANDBY_TEMP/
        # CONF_HEATING_NIGHT_TEMP in const.py. Pausiert (Standby) mit
        # höchster Priorität, solange das Fenster bestätigt offen ist
        # (_is_window_confirmed_open(), dasselbe Muster wie bei der
        # Luftentfeuchter-Pausierung - gegen ein offenes Fenster zu heizen
        # verschwendet nur Energie) - unabhängig davon, ob der Zeitplan
        # aktiv ist oder nicht, da das ein Pausier-, kein Komfort-Grund ist.
        #
        # Anwesenheit (_is_heating_presence_away(), nur relevant, wenn
        # mindestens eine Anwesenheits-Entität konfiguriert ist) ist KEIN
        # gleichrangiger Pausier-Grund wie Fenster/Sommerbetrieb, sondern
        # verhindert ausdrücklich NUR den Wechsel in den Comfort-Modus - der
        # ansonsten "natürliche" Zielmodus (Zeitplan-Fenster ODER
        # Schwellenwert-Logik) wird dafür zunächst ganz normal berechnet und
        # erst danach auf Standby herabgestuft, falls er "comfort" ergeben
        # hätte. Standby, Gebäudeschutz und Eco/Nacht laufen bei Abwesenheit
        # dadurch unverändert normal weiter (Nutzerentscheidung) - anders als
        # Fenster/Sommerbetrieb, die den Modus unabhängig vom eigentlich
        # gewollten Ziel erzwingen.
        #
        # Ist der Zeitplan aktiv (CONF_HEATING_SCHEDULE_ENABLED,
        # 0.60.0/Lektion 44), erzwingt das jeweilige Zeitfenster den Modus
        # unabhängig von der Innentemperatur (_get_scheduled_heating_mode(),
        # Nutzerentscheidung - siehe dort). Sonst gilt weiterhin exakt die
        # ursprüngliche Lektion-40-Schwellenwert-Logik: Comfort unterhalb
        # der Schwelle, Standby erst ab Schwelle + Toleranz-Marge (Hysterese,
        # dieselbe margin wie bei den anderen Temperaturvergleichen) -
        # dazwischen sowie bei fehlendem indoor_temp bleibt der zuletzt
        # gesetzte Sollwert unverändert (heating_target_mode = None) - anders
        # als beim Frostschutz ist ein falsches Timing hier nicht
        # sicherheitsrelevant, nur unkomfortabel, ein Umschalten ohne
        # verlässlichen Messwert also nicht gerechtfertigt.
        #
        # --- Sommer-/Winterbetrieb (0.61.0/Lektion 46/47): EIN bereits
        # vorhandener, unter CONF_SUMMER_MODE_SWITCH_ENTITY ausgewählter
        # Schalter (KEINE eigene Entität dieser Integration) pausiert bei
        # Aktivierung die Heizung ALLER Räume gleichzeitig. Automatisch
        # anhand einer Vorhersage-Temperatur geschaltet (Hysterese über
        # dieselbe Toleranz-Marge wie bei den anderen Temperaturvergleichen)
        # - bewusst mit den GLOBALEN Werten für Schwelle/Marge, nicht
        # self._effective() (das würde bei einem Raum-Override eine je nach
        # Raum unterschiedliche Entscheidung für ein und dieselbe gemeinsame
        # Entität liefern können). want_summer_mode wird NICHT einfach aus
        # dem Vergleich berechnet, sondern fällt in der Totzone (und ohne
        # verfügbare Vorhersage) auf den aktuellen Live-Zustand des
        # Schalters zurück: das lässt sowohl einen manuellen Schaltvorgang
        # als auch den zuletzt automatisch gesetzten Zustand unangetastet,
        # bis die Vorhersage eine der beiden Grenzen eindeutig über-/
        # unterschreitet. Ohne konfigurierten Schalter bleibt es bei False
        # (kein Einfluss).
        summer_mode_forecast = self._get_summer_mode_forecast_temperature()
        summer_mode_current = self._is_summer_mode_active()
        global_config = self._global_config()
        summer_mode_threshold = global_config.get(
            CONF_SUMMER_MODE_THRESHOLD_TEMP, DEFAULT_SUMMER_MODE_THRESHOLD_TEMP
        )
        summer_mode_margin = global_config.get(CONF_TEMP_MARGIN, DEFAULT_TEMP_MARGIN)
        if summer_mode_forecast is not None and summer_mode_forecast >= (
            summer_mode_threshold + summer_mode_margin
        ):
            want_summer_mode = True
        elif summer_mode_forecast is not None and summer_mode_forecast < (
            summer_mode_threshold - summer_mode_margin
        ):
            want_summer_mode = False
        else:
            want_summer_mode = summer_mode_current
        # Nutzt bewusst die frisch entschiedene want_summer_mode direkt als
        # Pausier-Grund, nicht den (u. U. noch veralteten) summer_mode_current
        # von vor dem Schreiben in _update_summer_mode() - eine Grenz-
        # überschreitung wirkt sich so noch in DIESEM Bewertungslauf auf die
        # Heizung aus, ohne einen Zyklus Verzögerung.
        heating_summer_mode_active = want_summer_mode

        window_confirmed_open = self._is_heating_window_open()
        heating_presence_away = self._is_heating_presence_away()
        heating_free_day = self._is_heating_comfort_blocked_by_sensor()
        heating_schedule_enabled = self._effective(CONF_HEATING_SCHEDULE_ENABLED, False)
        heating_trigger_engaged = (
            bool(self._get_heating_entity_id()) and self._heating_trigger_engaged()
        )
        heating_trigger_mode = self._config.get(
            CONF_HEATING_TRIGGER_PROFILE, DEFAULT_HEATING_TRIGGER_PROFILE
        )
        self._observe_usage()
        self._preheating = False
        self._update_comfort_setpoint_cache()
        self._preheat_lead = self._preheat_lead_minutes(indoor_temp)
        heating_learned_mode = self._get_learned_heating_mode()
        # "Gebäudeschutz" (Preset, kein eigener Zahlen-Sollwert) ersetzt
        # Standby bewusst NUR beim Pausier-Grund "Fenster offen" - bei
        # aktivem Sommerbetrieb bleibt es bei Standby (Nutzerentscheidung).
        heating_window = self._comfort_window_open()
        heating_light_controlled = self._light_controlled()
        if window_confirmed_open:
            heating_target_mode = "building_protection"
        elif heating_summer_mode_active:
            heating_target_mode = "standby"
        elif heating_light_controlled:
            if not heating_window:
                heating_target_mode = "night"
            elif heating_trigger_engaged:
                heating_target_mode = "comfort"
            else:
                heating_target_mode = "standby"
        elif heating_window is False:
            # Außerhalb des Zeitraums Eco; nur das Vorheizen auf den
            # Komfort-Start darf hineinreichen.
            heating_target_mode = (
                "comfort"
                if self._get_scheduled_heating_mode_with_preheat() == "comfort"
                else "night"
            )
        elif heating_trigger_engaged:
            heating_target_mode = heating_trigger_mode
        elif heating_learned_mode is not None:
            heating_target_mode = heating_learned_mode
        elif heating_schedule_enabled:
            heating_target_mode = self._get_scheduled_heating_mode_with_preheat()
        elif self._heating_system_is_preset():
            # Preset-System: keine Schwellenwert-Logik (Lektion 138).
            heating_target_mode = None
        elif indoor_temp is not None and indoor_temp < heating_threshold:
            heating_target_mode = "comfort"
        elif indoor_temp is not None and indoor_temp >= heating_threshold + margin:
            heating_target_mode = "standby"
        else:
            heating_target_mode = None

        # Anwesenheit greift erst HIER, nachdem der eigentlich gewollte
        # Zielmodus feststeht (Zeitplan/Schwelle/Sommerbetrieb/Fenster) -
        # sie verhindert ausdrücklich nur den Wechsel in Comfort, alle
        # anderen bereits ermittelten Modi (Standby/Nacht/Gebäudeschutz)
        # bleiben unverändert. Siehe Kommentar oben.
        heating_presence_blocked_comfort = (
            heating_presence_away and heating_target_mode == "comfort"
        )
        if heating_presence_blocked_comfort:
            heating_target_mode = "standby"
        # Freier Tag (Ferien/kein Arbeitstag): wie die Anwesenheit nur ein
        # Comfort-Verhinderer. Ist Comfort schon durch die Anwesenheit
        # herabgestuft, ist hier nichts mehr zu tun (Grund: Anwesenheit).
        heating_free_day_blocked_comfort = (
            heating_free_day and heating_target_mode == "comfort"
        )
        if heating_free_day_blocked_comfort:
            heating_target_mode = "standby"

        # Manuelle Übersteuerung: ein von Hand (oder einer anderen
        # Automation) geänderter Preset/Sollwert bleibt bis zum nächsten
        # Moduswechsel der Regeln erhalten - die Integration schickt dann
        # keinen Befehl (heating_target_mode = None). Fenster offen und
        # Sommerbetrieb beenden sie immer.
        heating_overridden = self._resolve_heating_override(
            heating_target_mode,
            window_confirmed_open or heating_summer_mode_active,
        )
        if heating_overridden:
            heating_target_mode = None
        self._track_heating_run(heating_target_mode, indoor_temp)
        self._heating_prevented = (
            "anwesenheit"
            if heating_presence_blocked_comfort
            else "ferien"
            if heating_free_day_blocked_comfort
            else None
        )
        if (
            heating_target_mode is not None
            and heating_target_mode != self._heating_mode_wanted
        ):
            self._heating_mode_wanted = heating_target_mode
            self._heating_mode_since = dt_util.utcnow()

        # --- Rein informative Ein-/Ausschalt-Gründe für Luftentfeuchter/
        # Klimaanlage (Dashboard-Karte, neue Geräte-Tabelle, siehe README) -
        # spiegeln dieselbe Priorität wie want_on/want_off in
        # _update_devices() wider, haben selbst aber keine Steuerungswirkung.
        # Live bei jeder Neubewertung neu gesetzt (wie self._showering),
        # nicht nur bei einem tatsächlichen Zustandswechsel.
        if self._config.get(CONF_DEHUMIDIFIER_ENTITY):
            if not self._config.get(CONF_HUMIDITY_ENTITY):
                self._dehumidifier_reason = "kein Feuchtigkeitssensor konfiguriert"
            elif (
                self._dehumidifier_max_runtime_cooldown_until is not None
                and dt_util.utcnow() < self._dehumidifier_max_runtime_cooldown_until
            ):
                self._dehumidifier_reason = (
                    "Ruhezeit nach Höchstlaufzeit, bis "
                    + dt_util.as_local(
                        self._dehumidifier_max_runtime_cooldown_until
                    ).strftime("%H:%M")
                )
            elif humidity_needs_close:
                self._dehumidifier_reason = "Luftfeuchtigkeit unter Schwelle"
            elif dehumidifier_pause_open_window:
                self._dehumidifier_reason = (
                    "pausiert: Fenster offen, Außenluft nicht trockener"
                )
            elif humidity_needs_open:
                self._dehumidifier_reason = "Luftfeuchtigkeit über Schwelle"
            else:
                self._dehumidifier_reason = "im Sollbereich, hält letzten Zustand"
            if self._effective(CONF_POWER_ENTITY, None) and not self._check_power_ok():
                if (
                    self._dehumidifier_reason == "Luftfeuchtigkeit über Schwelle"
                    and self._is_extreme_humidity()
                ):
                    self._dehumidifier_reason = (
                        "extreme Luftfeuchtigkeit (läuft trotz geringer Einspeiseleistung)"
                    )
                else:
                    self._dehumidifier_reason += " (Einspeiseleistung zu gering)"
        if self._config.get(CONF_AC_ENTITY):
            if (
                self._ac_max_runtime_cooldown_until is not None
                and dt_util.utcnow() < self._ac_max_runtime_cooldown_until
            ):
                self._ac_reason = (
                    "Ruhezeit nach Höchstlaufzeit, bis "
                    + dt_util.as_local(self._ac_max_runtime_cooldown_until).strftime(
                        "%H:%M"
                    )
                )
            elif temp_needs_close:
                self._ac_reason = "Innentemperatur unter Schwelle"
            elif outdoor_cooler_enough:
                self._ac_reason = (
                    "Lüften reicht aus (Außenluft kühler)"
                    if temp_needs_open
                    else "im Sollbereich, hält letzten Zustand"
                )
            elif temp_needs_open:
                self._ac_reason = "Innentemperatur über Schwelle"
            else:
                self._ac_reason = "im Sollbereich, hält letzten Zustand"
            if self._effective(CONF_POWER_ENTITY, None) and not self._check_power_ok():
                self._ac_reason += " (Einspeiseleistung zu gering)"
        if self._get_heating_entity_id():
            if window_confirmed_open:
                self._heating_reason = "pausiert: Fenster offen"
            elif heating_overridden:
                self._heating_reason = (
                    "manuell geändert (bleibt bis zum nächsten Moduswechsel)"
                )
            elif heating_presence_blocked_comfort:
                self._heating_reason = "pausiert: niemand zuhause (kein Comfort)"
            elif heating_free_day_blocked_comfort:
                self._heating_reason = "pausiert: Ferien-/Werktagssensor (kein Comfort)"
            elif heating_summer_mode_active:
                self._heating_reason = "pausiert: Sommerbetrieb aktiv"
            elif heating_window is False and heating_target_mode == "night":
                self._heating_reason = "Außerhalb der Komfortzeit: Eco"
            elif heating_light_controlled:
                if heating_trigger_engaged:
                    names = self._trigger_names()
                    self._heating_reason = (
                        f"An: {names} (Comfort)"
                        if names
                        else "Licht/Auslöser aus, Nachlauf (Comfort)"
                    )
                elif self._trigger_names():
                    self._heating_reason = "Licht/Auslöser gerade an, Verzögerung (Standby)"
                else:
                    self._heating_reason = "Licht/Auslöser aus (Standby)"
            elif heating_trigger_engaged:
                self._heating_reason = "Auslöser aktiv: " + {
                    "comfort": "Comfort",
                    "standby": "Standby",
                    "night": "Nacht",
                }.get(heating_target_mode, "Comfort")
            elif heating_learned_mode is not None:
                self._heating_reason = "Gelernt: " + self._usage_note
                if self._preheating and heating_target_mode == "comfort":
                    self._heating_reason = (
                        "Gelernt: Vorheizen (Comfort beginnt in "
                        f"{self._preheat_lead} Min.)"
                    )
            elif heating_schedule_enabled:
                self._heating_reason = {
                    "comfort": "Zeitplan: Comfort",
                    "night": "Zeitplan: Nacht",
                    "standby": "Zeitplan: Standby",
                }.get(heating_target_mode, "Zeitplan: keine Startzeit konfiguriert")
                if self._preheating and heating_target_mode == "comfort":
                    self._heating_reason = (
                        "Zeitplan: Vorheizen (Comfort beginnt in "
                        f"{self._preheat_lead} Min.)"
                    )
            elif heating_target_mode == "comfort":
                self._heating_reason = "Innentemperatur unter Schwelle, Comfort"
            elif heating_target_mode == "standby":
                self._heating_reason = "Innentemperatur über Schwelle, Standby"
            elif self._heating_system_is_preset():
                self._heating_reason = "kein Zeitplan/Gelerntes aktiv, Raumregler bestimmt"
            else:
                self._heating_reason = "im Sollbereich, hält letzten Zustand"
        # --- Schließen: Außenluft ist inzwischen (wieder) absolut feuchter
        # als der Normalbereich (Feuchtigkeits-Öffnen-Schwelle, umgerechnet
        # in absolute Luftfeuchtigkeit über die aktuelle Innentemperatur) -
        # das Pendant zu outdoor_warmer_again weiter unten, nur für
        # Luftfeuchtigkeit statt Temperatur. Vergleicht bewusst NICHT mehr
        # gegen den aktuellen Live-Innenwert (siehe Git-Historie vor diesem
        # "Normalbereich"-Umbau), sondern gegen dieselbe Schwelle, die auch
        # das Öffnen auslöst - identisches Prinzip wie bei der Temperatur:
        # Erst wenn die Außenluft selbst außerhalb des Normalbereichs liegt,
        # macht Lüften die Lage schlechter statt besser. outdoor_drier_enough
        # oben gilt nur einmalig als Öffnen-Gate; einmal geöffnet, wird dieser
        # Vergleich sonst nicht mehr erneut geprüft - eine bereits aktive
        # "bitte öffnen"-Empfehlung wegen Luftfeuchtigkeit bliebe sonst auch
        # dann bestehen, wenn Lüften die Luftfeuchtigkeit längst nur noch
        # verschlimmern würde. Bewusst NUR bei vollständig vorliegenden
        # Werten ausgelöst (nicht schon bei fehlendem Sensor/Messwert - anders
        # als beim konservativen Öffnen-Gate oben ist "wir wissen es nicht"
        # hier kein Sicherheits-, sondern ein reiner Komfort-Fall, der ohne
        # positive Bestätigung nicht vorsorglich schließen soll). `humidity`
        # bleibt bewusst als reines Scope-Gate erhalten (Mechanismus nur für
        # Räume mit konfiguriertem Innen-Feuchtigkeitssensor), fließt aber
        # nicht mehr selbst in den Vergleich ein.
        outdoor_humidity_confirmed_worse = (
            outdoor_humidity_entity is not None
            and outdoor_humidity is not None
            and humidity is not None
            and indoor_temp is not None
            and outdoor_temp is not None
            and self._absolute_humidity(outdoor_temp, outdoor_humidity)
            > self._absolute_humidity(indoor_temp, hum_open)
        )

        # --- Duscherkennung: solange die Luftfeuchtigkeit gerade schnell
        # ansteigt (typisch beim Duschen), wird die Öffnen-Empfehlung wegen
        # Luftfeuchtigkeit zurückgehalten - Lüften währenddessen bringt
        # nichts. Optional, Standard aus (siehe _update_shower_detection).
        # Nur pro Raum einstellbar, keine globale Einstellung.
        self._update_shower_state(
            humidity, self._get_shower_temperature(indoor_temp), dt_util.utcnow()
        )
        self._sync_shower_tick()
        await self._check_shower_too_long()
        if self._shower_sensor is not None and self._shower_sensor.hass is not None:
            # hass kann bei der allerersten Bewertung noch None sein, falls
            # beide Entitäten gerade erst gleichzeitig hinzugefügt werden
            # (Reihenfolge zwischen den beiden async_added_to_hass()-Aufrufen
            # nicht garantiert) - der Shower-Sensor schreibt seinen eigenen
            # Startzustand in diesem Fall selbst (siehe dort), spätestens der
            # nächste Tick/Zustandswechsel holt den Rest nach.
            self._shower_sensor.async_write_ha_state()

        open_by_temp = temp_needs_open and outdoor_cooler_enough
        open_by_humidity = (
            humidity_needs_open and outdoor_drier_enough and not self._showering
        )
        # CO2 braucht - anders als Temperatur/Luftfeuchtigkeit - keinen
        # Außenluft-Vergleich der Luftqualität selbst: Außenluft liegt
        # praktisch immer bei ~420 ppm, also weit unter jeder sinnvollen
        # Innenschwelle. Lüften kann aber den Raum aufheizen: liegt die
        # Außentemperatur über der Temperatur-Obergrenze, öffnet CO2 nur bei
        # deutlich erhöhtem Wert (siehe _co2_blocked_by_warm_outdoor).
        open_by_co2 = co2_needs_open and not self._co2_blocked_by_warm_outdoor(
            co2, co2_open, outdoor_temp, temp_open
        )

        # --- Schutz vor Schließen aus einem anderen Grund: bleibt für jede
        # der drei Größen (Temperatur, Luftfeuchtigkeit, CO2) aktiv, solange
        # sie die jeweilige SCHLIESSEN-Schwelle noch nicht erreicht hat -
        # nicht nur bis sie unter die (höhere) ÖFFNEN-Schwelle fällt. Ohne
        # diese Unterscheidung würde die Empfehlung bei Werten zwischen den
        # beiden Schwellen (z. B. Luftfeuchtigkeit zwischen 50 % und 60 %
        # bei Standard-Schwellen) ständig zwischen "wegen Temperatur/CO2
        # schließen" und "wegen Luftfeuchtigkeit wieder öffnen" hin- und
        # herflackern, sobald zufällig gleichzeitig eine andere
        # Schließbedingung erfüllt ist - obwohl die Luftfeuchtigkeit die
        # ganze Zeit über unverändert im Lüftungsbedarf-Bereich blieb.
        # Symmetrisch für alle drei Größen: jede schützt die beiden anderen
        # davor, allein deswegen zu schließen.
        # Der Halt in der Totzone gilt nur für eine Größe, die die Empfehlung
        # selbst ausgelöst hat - sonst hielte z. B. 20,2 °C (zwischen 20 und
        # 23) eine wegen CO2 geöffnete Empfehlung ewig offen.
        if self._attr_is_on and self._open_reasons is not None:
            if open_by_temp:
                self._open_reasons.add("temp")
            if open_by_humidity:
                self._open_reasons.add("humidity")
            if open_by_co2:
                self._open_reasons.add("co2")

        def _holds(reason: str) -> bool:
            return self._open_reasons is None or reason in self._open_reasons

        temp_still_needed = open_by_temp or (
            self._attr_is_on
            and indoor_temp is not None
            and not temp_needs_close
            and _holds("temp")
        )
        humidity_still_needed = open_by_humidity or (
            self._attr_is_on
            and humidity is not None
            and not humidity_needs_close
            and _holds("humidity")
        )
        co2_still_needed = open_by_co2 or (
            self._attr_is_on
            and co2 is not None
            and not co2_needs_close
            and _holds("co2")
        )

        # Ohne Fenster in diesem Raum gibt es grundsätzlich nichts zu öffnen
        # oder zu schließen - die Empfehlungs-/Benachrichtigungslogik entfällt
        # komplett. Die oben berechneten temp_needs_*/humidity_needs_*-Flags
        # bleiben aber unverändert für die Geräte-Steuerung (Luftentfeuchter/
        # Klimaanlage) nutzbar, die weiter unten unabhängig davon läuft.
        if not has_window:
            if self._attr_is_on:
                self._attr_is_on = False
                self._open_since = None
                self._last_reason = None
                self._last_notified_at = None
            # Immer schreiben (nicht nur bei Zustandswechsel), damit die
            # angezeigten Attribute (z. B. aktuelle Luftfeuchtigkeit) stets
            # den aktuellen Sensorwert zeigen und nicht auf dem Stand des
            # letzten Wechsels "einfrieren".
            self.async_write_ha_state()
            await self._update_devices(
                temp_needs_open=temp_needs_open,
                temp_needs_close=temp_needs_close,
                humidity_needs_open=humidity_needs_open,
                humidity_needs_close=humidity_needs_close,
                outdoor_cooler_enough=outdoor_cooler_enough,
                dehumidifier_pause_open_window=dehumidifier_pause_open_window,
                heating_target_mode=heating_target_mode,
                want_summer_mode=want_summer_mode,
            )
            return

        should_open = (
            open_by_temp or open_by_humidity or open_by_co2
        ) and not frost_block and not heat_block

        # --- Schließen: Sommer-Fall (draußen wieder spürbar wärmer) ---
        # Vergleicht bewusst NICHT mehr gegen die aktuelle Live-Innentemperatur
        # + Toleranz-Marge (siehe Git-Historie), sondern gegen die Öffnen-
        # Schwelle des Raums selbst ("Normalbereich"-Obergrenze) - erst wenn
        # die Außenluft selbst außerhalb dieses Normalbereichs liegt, macht
        # Lüften die Lage schlechter statt besser. Vermeidet damit den Fall,
        # dass eine noch gar nicht kritische, aber knapp unter der Öffnen-
        # Schwelle liegende Innentemperatur bereits eine Schließempfehlung
        # auslöst, sobald die Außentemperatur diese knapp übersteigt.
        outdoor_warmer_again = outdoor_temp is not None and outdoor_temp > temp_open
        # Blockiert bewusst NUR, wenn Luftfeuchtigkeit/CO2 AKTUELL selbst
        # noch eine Öffnen-Bedingung erfüllen (open_by_humidity/open_by_co2),
        # nicht schon, wenn sie nur noch nicht bis zur eigenen Schließen-
        # Schwelle gefallen sind (die breitere *_still_needed-Hysterese, die
        # für die drei PRIMÄREN Schließgründe unten weiterhin richtig ist,
        # um deren eigenes Geflacker zu verhindern) - sonst blockiert z. B.
        # eine noch nicht ganz abgeklungene Luftfeuchtigkeit diesen
        # Außenluft-Mechanismus, obwohl sie gar nicht der Grund fürs
        # aktuelle Offenbleiben war (siehe CLAUDE.md Lektion 30/61).
        # Zusätzlich `not outdoor_cooler_enough`: Verhindert ein Geflacker
        # direkt nach dem Öffnen - `outdoor_cooler_enough` (Öffnen-Gate)
        # vergleicht gegen den aktuellen LIVE-Innenwert, `outdoor_warmer_again`
        # dagegen bewusst gegen die feste Öffnen-Schwelle (siehe deren
        # Kommentar). Direkt beim Öffnen liegen beide Referenzwerte dicht
        # beieinander - fällt die Außentemperatur in die schmale Lücke
        # dazwischen, würde ohne diese Zusatzbedingung sofort wieder
        # geschlossen, obwohl das Öffnen-Gate die Außenluft gerade erst als
        # (knapp) kühler genug bewertet hat. Kann eine bestehende Dauerschleife
        # (öffnen → sofort schließen → sofort wieder öffnen → ...) auslösen,
        # solange die Außentemperatur in dieser Lücke verharrt.
        close_by_summer_outdoor = (
            self._attr_is_on
            and outdoor_warmer_again
            and not open_by_humidity
            and not open_by_co2
            and not outdoor_cooler_enough
        )

        # --- Schließen: Pendant zu close_by_summer_outdoor, nur für
        # Luftfeuchtigkeit statt Temperatur (siehe outdoor_humidity_confirmed_worse
        # oben) - schließt nicht, solange Temperatur oder CO2 AKTUELL selbst
        # noch eine Öffnen-Bedingung erfüllen (siehe Kommentar oben). Zusätzlich
        # `not outdoor_drier_enough` - identische Begründung wie bei
        # close_by_summer_outdoor oben, nur für Luftfeuchtigkeit statt
        # Temperatur.
        close_by_humidity_outdoor_reversal = (
            self._attr_is_on
            and outdoor_humidity_confirmed_worse
            and not open_by_temp
            and not open_by_co2
            and not outdoor_drier_enough
        )

        # --- Schließen: Winter-Höchstdauer ---
        # Ob dabei ein noch bestehender Feuchtigkeits-/CO2-Lüftungsbedarf
        # Vorrang hat (Standard) oder die Höchstdauer strikt durchgesetzt
        # wird, ist konfigurierbar (Raum-Override möglich, sonst globale
        # Einstellung).
        humidity_priority = self._effective(
            CONF_HUMIDITY_PRIORITY_OVER_DURATION,
            DEFAULT_HUMIDITY_PRIORITY_OVER_DURATION,
        )
        winter_conditions = outdoor_temp is not None and outdoor_temp <= winter_threshold
        open_duration_minutes = None
        if self._attr_is_on and self._open_since is not None:
            duration_start = self._open_since
            # Die Höchstdauer misst, wie lange das Fenster offen ist - nicht,
            # wie lange die Empfehlung schon besteht (Lektion 159): wurde das
            # Fenster erst nach Beginn der Empfehlung geöffnet, zählt dessen
            # Öffnungszeit.
            window_entity = self._config.get(CONF_WINDOW_ENTITY)
            if window_entity and self._window_since is not None:
                window_state = self.hass.states.get(window_entity)
                if (
                    window_state is not None
                    and window_state.state == "on"
                    and self._window_since_state == "on"
                    and self._window_since > duration_start
                ):
                    duration_start = self._window_since
            open_duration_minutes = (
                dt_util.utcnow() - duration_start
            ).total_seconds() / 60
        close_by_duration = (
            self._attr_is_on
            and winter_conditions
            and open_duration_minutes is not None
            and open_duration_minutes >= max_duration
            and not (humidity_priority and (humidity_still_needed or co2_still_needed))
        )

        # --- Schließen: Frost-/Hitzeschutz erzwingt sofortiges Schließen ---
        # close_by_frost nutzt bewusst NICHT frost_block direkt, sondern
        # frost_block_confirmed (erst nach Debounce, siehe oben) - gilt für
        # fehlenden Sensor UND echten niedrigen Messwert gleichermaßen.
        close_by_frost = self._attr_is_on and frost_block_confirmed
        close_by_heat = self._attr_is_on and heat_block

        # Jede der drei reinen Schließbedingungen (Temperatur, Luftfeuchtigkeit,
        # CO2) wird nicht angewendet, solange eine der beiden ANDEREN Größen
        # noch Lüftungsbedarf anzeigt - sonst würde direkt im Anschluss
        # wieder eine "bitte öffnen"-Empfehlung deswegen folgen (Schließen-
        # dann-sofort-wieder-Öffnen-Flackern). Frost-/Hitzeschutz sowie der
        # Sommer-Fall/Winter-Höchstdauer sind davon unabhängig (siehe dort).
        close_by_temp = (
            temp_needs_close and not humidity_still_needed and not co2_still_needed
        )
        close_by_humidity = (
            humidity_needs_close and not temp_still_needed and not co2_still_needed
        )
        close_by_co2 = (
            co2_needs_close and not temp_still_needed and not humidity_still_needed
        )

        # Auf Raumwunsch abschaltbar: Temperatur/Luftfeuchtigkeit/CO2/
        # Winter-Höchstdauer/Sommer-Fall sind reine Komfort-Empfehlungen und
        # werden komplett übersprungen, wenn eine "bitte schließen"-
        # Empfehlung für diesen Raum nicht sinnvoll umsetzbar ist (z. B.
        # unzuverlässiger Fensterkontakt oder eine Klimaanlage, die die
        # Kühlung ohnehin übernimmt) - siehe CONF_DISABLE_CLOSE_RECOMMENDATION
        # in const.py. Frost-/Hitzeschutz sind davon bewusst AUSGENOMMEN:
        # das sind Sicherheits-, keine Komfort-Bedingungen und schließen
        # weiterhin immer sofort.
        disable_close_recommendation = self._config.get(
            CONF_DISABLE_CLOSE_RECOMMENDATION, False
        )
        should_close = close_by_frost or close_by_heat or (
            not disable_close_recommendation
            and (
                close_by_temp
                or close_by_humidity
                or close_by_co2
                or close_by_summer_outdoor
                or close_by_humidity_outdoor_reversal
                or close_by_duration
            )
        )

        # Ein einziger strukturierter Debug-Log-Eintrag pro Neubewertung mit
        # allen Zwischenergebnissen - aktivierbar ganz ohne eigenes Feature
        # über Home Assistants Standardmechanismus (Einstellungen → Geräte &
        # Dienste → Smart Climate → Zahnrad am jeweiligen Raum →
        # Debug-Protokollierung aktivieren, oder global über `logger:` in
        # der configuration.yaml für
        # custom_components.ha_smart_ventilation). Gedacht, um Flacker-
        # artige Probleme (wiederholtes Öffnen/Schließen) anhand der
        # Logzeilen nachvollziehen zu können, ohne die Entscheidungskette
        # gedanklich (oder im Chat) durchspielen zu müssen.
        _LOGGER.debug(
            "%s: is_on=%s indoor_temp=%s outdoor_temp=%s humidity=%s co2=%s | "
            "needs open/close: temp=%s/%s hum=%s/%s co2=%s/%s | "
            "open_by: temp=%s hum=%s co2=%s | frost_block=%s (sensor_missing=%s block_confirmed=%s) heat_block=%s | "
            "still_needed: temp=%s hum=%s co2=%s | "
            "close_by: temp=%s hum=%s co2=%s summer=%s hum_outdoor_reversal=%s duration=%s frost=%s heat=%s | "
            "should_open=%s should_close=%s",
            self._config[CONF_ROOM_NAME],
            self._attr_is_on,
            indoor_temp,
            outdoor_temp,
            humidity,
            co2,
            temp_needs_open,
            temp_needs_close,
            humidity_needs_open,
            humidity_needs_close,
            co2_needs_open,
            co2_needs_close,
            open_by_temp,
            open_by_humidity,
            open_by_co2,
            frost_block,
            frost_sensor_missing,
            frost_block_confirmed,
            heat_block,
            temp_still_needed,
            humidity_still_needed,
            co2_still_needed,
            close_by_temp,
            close_by_humidity,
            close_by_co2,
            close_by_summer_outdoor,
            close_by_humidity_outdoor_reversal,
            close_by_duration,
            close_by_frost,
            close_by_heat,
            should_open,
            should_close,
        )

        new_state = self._attr_is_on
        reason = None
        silent_frost_close = False

        if should_open and not self._attr_is_on:
            new_state = True
            if open_by_temp:
                reason = "temp"
            elif open_by_humidity:
                reason = "humidity"
            else:
                reason = "co2"
        elif should_close and self._attr_is_on:
            new_state = False
            if close_by_frost:
                if frost_sensor_missing:
                    # Kein tatsächlicher Messwert, nur ein konservativer
                    # Sicherheits-Fallback (siehe frost_sensor_missing oben) -
                    # das Schließen bleibt aus Sicherheitsgründen bestehen,
                    # aber ohne eigenen Auslöser/Benachrichtigung, da es sich
                    # um kein echtes Ereignis handelt, das gemeldet werden
                    # sollte (typischerweise nur durch einen HA-Neustart
                    # bedingt).
                    silent_frost_close = True
                else:
                    reason = "frost"
            elif close_by_heat:
                reason = "heat"
            elif close_by_duration:
                reason = "duration"
            elif close_by_humidity:
                reason = "humidity"
            elif close_by_co2:
                reason = "co2"
            elif close_by_temp:
                reason = "temp"
            elif close_by_summer_outdoor:
                reason = "outdoor_warmer"
            elif close_by_humidity_outdoor_reversal:
                reason = "outdoor_wetter"

        # Schließen wegen CO2 (Rückkehr unter die Schließen-Schwelle) ist
        # anders als Frost-/Hitzeschutz kein Sicherheitsrisiko - niedriges
        # CO2 ist unproblematisch, es gibt dafür keine "zu niedrig"-Gefahr.
        # Der Grund bleibt trotzdem ehrlich "co2" (anders als
        # silent_frost_close - hier gibt es einen echten Messwert, keine
        # irreführende Anzeige zu vermeiden), nur die Benachrichtigung
        # entfällt, da kein zwingender Handlungsbedarf besteht.
        silent_co2_close = reason == "co2" and should_close and self._attr_is_on

        # Wassertank-Benachrichtigung - bewusst als eigener, von der
        # eigentlichen Lüftungsempfehlung komplett unabhängiger Schritt VOR
        # der should_open/should_close-Verzweigung, damit sie in JEDEM
        # Neubewertungs-Durchlauf geprüft wird, unabhängig davon, welcher
        # der beiden Zweige unten folgt.
        await self._check_tank_full()
        # Der Fenster-Gerät-Konflikt wird nur bei BESTÄTIGT ungünstiger
        # Außenluft gemeldet: fehlt ein Wert (Sensor ausgefallen/unbekannt),
        # bleibt die Meldung still (Lektion 207); seit 1.40.2 gilt dasselbe
        # für das Pausieren des Luftentfeuchters (Lektion 222).
        outdoor_temp_confirmed_unfavourable = (
            outdoor_entity is not None
            and outdoor_temp is not None
            and indoor_temp is not None
            and not outdoor_cooler_enough
        )
        await self._check_device_window_conflict(
            humidity_needs_open=humidity_needs_open,
            temp_needs_open=temp_needs_open,
            outdoor_humidity_confirmed_unfavourable=outdoor_humidity_confirmed_unfavourable,
            outdoor_temp_confirmed_unfavourable=outdoor_temp_confirmed_unfavourable,
        )

        if new_state != self._attr_is_on:
            self._attr_is_on = new_state
            self._last_reason = None if silent_frost_close else reason
            self._last_state_change_at = dt_util.utcnow()
            if new_state:
                self._open_since = dt_util.utcnow()
                self._open_reasons = {
                    name
                    for name, flag in (
                        ("temp", open_by_temp),
                        ("humidity", open_by_humidity),
                        ("co2", open_by_co2),
                    )
                    if flag
                }
            else:
                self._open_since = None
                self._open_reasons = set()
            self.async_write_ha_state()
            if silent_frost_close or silent_co2_close:
                self._last_notified_at = None
                self._log_push(
                    "keine Benachrichtigung (bewusst still: "
                    + (
                        "Frostschutz-Sensor fehlt"
                        if silent_frost_close
                        else "CO2 wieder im Normalbereich"
                    )
                    + ")"
                )
            elif self._window_action_needed(new_state):
                self._last_notified_at = dt_util.utcnow()
                await self._notify(new_state, reason)
            else:
                # Fensterkontakt zeigt bereits den gewünschten Zustand
                # (offen/geschlossen) - keine Benachrichtigung nötig.
                self._last_notified_at = None
                self._log_push(
                    "keine Benachrichtigung: Fensterkontakt zeigt bereits den "
                    f"Zielzustand ({'Öffnen' if new_state else 'Schließen'})"
                )
            await self._maybe_clear_notifications()
            await self._update_devices(
                temp_needs_open=temp_needs_open,
                temp_needs_close=temp_needs_close,
                humidity_needs_open=humidity_needs_open,
                humidity_needs_close=humidity_needs_close,
                outdoor_cooler_enough=outdoor_cooler_enough,
                dehumidifier_pause_open_window=dehumidifier_pause_open_window,
                heating_target_mode=heating_target_mode,
                want_summer_mode=want_summer_mode,
            )
            return

        await self._update_devices(
            temp_needs_open=temp_needs_open,
            temp_needs_close=temp_needs_close,
            humidity_needs_open=humidity_needs_open,
            humidity_needs_close=humidity_needs_close,
            outdoor_cooler_enough=outdoor_cooler_enough,
            dehumidifier_pause_open_window=dehumidifier_pause_open_window,
            heating_target_mode=heating_target_mode,
            want_summer_mode=want_summer_mode,
        )

        # Immer schreiben (nicht nur bei Zustandswechsel), damit die
        # angezeigten Attribute (z. B. aktuelle Temperatur/Luftfeuchtigkeit)
        # stets den aktuellen Sensorwert zeigen und nicht auf dem Stand des
        # letzten Wechsels "einfrieren".
        self.async_write_ha_state()

        # Kein Zustandswechsel - ggf. Erinnerung, falls die Empfehlung seit
        # längerem aktiv ist und ignoriert wird. Zeigt der Fensterkontakt
        # (falls konfiguriert) bereits den gewünschten Zustand, wird nicht
        # erinnert - das Fenster wurde ja offensichtlich schon entsprechend
        # bedient.
        if (
            self._attr_is_on
            and reminder_interval
            and reminder_interval > 0
            and self._window_action_needed(True)
        ):
            if self._last_notified_at is None:
                self._last_notified_at = dt_util.utcnow()
            elapsed = (dt_util.utcnow() - self._last_notified_at).total_seconds() / 60
            if elapsed >= reminder_interval:
                self._last_notified_at = dt_util.utcnow()
                await self._notify(True, "reminder")

        # Auch ohne Zustandswechsel der Empfehlung selbst kann sich eine
        # laufende Benachrichtigung erledigt haben - z. B. wenn die Person
        # das Fenster bereits geöffnet/geschlossen hat, die zugrunde
        # liegenden Werte sich aber noch nicht normalisiert haben
        # (Fensterkontakt ist eine verfolgte Entität, löst also ebenfalls
        # eine Neubewertung aus).
        await self._maybe_clear_notifications()

    async def _maybe_clear_notifications(self) -> None:
        """Löst eine zuvor gesendete Push- und/oder persistente Web-
        Benachrichtigung auf, sobald der Fensterkontakt bereits den aktuell
        gewünschten Zustand erreicht hat - unabhängig davon, ob dies durch
        einen echten Zustandswechsel der Empfehlung ausgelöst wurde (dann
        übernimmt das für die Web-Benachrichtigung bereits
        persistent_notification.dismiss in _notify() selbst) oder die
        Person das Fenster einfach bereits von sich aus bedient hat, ohne
        dass sich die Empfehlung selbst ändert - dafür ist diese zentrale
        Prüfung nötig, da sie nicht an einen Zustandswechsel gebunden ist
        und für beide Kanäle gleichermaßen gelten soll."""
        if self._window_action_needed(self._attr_is_on):
            return
        if self._mobile_notification_active:
            await self._clear_mobile_notification()
        if self._persistent_notification_active:
            await self._clear_persistent_notification()

    @staticmethod
    def _as_list(value) -> list:
        """Normalisiert Config-Werte zu einer Liste (abwärtskompatibel zu
        älteren Konfigurationen, die noch einen einzelnen String speichern)."""
        if not value:
            return []
        if isinstance(value, str):
            return [value]
        return list(value)

    def _check_power_ok(self) -> bool:
        """Prüft, ob genug Einspeiseleistung für den Gerätestart vorhanden ist.

        Leistungssensor und Mindestschwelle können pro Raum überschrieben
        werden, fallen sonst auf die globalen Einstellungen zurück. Ohne
        Leistungssensor (weder Raum noch global) ist die Bedingung immer
        erfüllt. Gilt ausschließlich fürs Einschalten - das Ausschalten ist
        davon nie abhängig.
        """
        power_entity = self._effective(CONF_POWER_ENTITY, None)
        if not power_entity:
            return True
        power_value = self._get_float_state(power_entity)
        min_power = self._effective(CONF_MIN_SURPLUS_POWER, DEFAULT_MIN_SURPLUS_POWER)
        return power_value is not None and power_value >= min_power

    def _is_extreme_humidity(self) -> bool:
        """True, wenn die Luftfeuchtigkeit mindestens so hoch ist wie die
        Schwelle "Extreme Luftfeuchtigkeit" (CONF_DEHUMIDIFIER_EXTREME_HUMIDITY,
        0 = aus). Dann läuft der Luftentfeuchter auch bei zu geringer
        Einspeiseleistung - nur die Leistungsbedingung entfällt, Pausen,
        Tankstatus und Höchstlaufzeit bleiben wirksam (siehe
        _update_single_device()). Ohne Feuchtigkeitswert immer False."""
        threshold = self._effective(
            CONF_DEHUMIDIFIER_EXTREME_HUMIDITY, DEFAULT_DEHUMIDIFIER_EXTREME_HUMIDITY
        )
        if not threshold or threshold <= 0:
            return False
        humidity = self._get_float_state(
            self._config.get(CONF_HUMIDITY_ENTITY), decimals=0
        )
        return humidity is not None and humidity >= threshold

    async def _set_device_state(self, entity_id: str, turn_on: bool) -> None:
        """Schaltet eine Geräte-Entität ein/aus (funktioniert generisch für
        switch, humidifier und climate, da alle turn_on/turn_off unterstützen)."""
        domain = entity_id.split(".")[0]
        service = "turn_on" if turn_on else "turn_off"
        try:
            await self.hass.services.async_call(
                domain, service, {"entity_id": entity_id}, blocking=False
            )
        except HomeAssistantError:
            _LOGGER.warning(
                "Konnte %s nicht %s (Raum %s)",
                entity_id,
                "einschalten" if turn_on else "ausschalten",
                self._config[CONF_ROOM_NAME],
            )

    async def _update_devices(
        self,
        *,
        temp_needs_open: bool,
        temp_needs_close: bool,
        humidity_needs_open: bool,
        humidity_needs_close: bool,
        outdoor_cooler_enough: bool,
        dehumidifier_pause_open_window: bool,
        heating_target_mode: str | None,
        want_summer_mode: bool,
    ) -> None:
        """Steuert optionalen Luftentfeuchter, optionale Klimaanlage,
        optionale Heizung und den globalen Sommer-/Winterbetrieb-Schalter.

        - Luftentfeuchter: an bei hoher Luftfeuchtigkeit, aus bei niedriger -
          unabhängig vom Fenster-Status, außer das Fenster ist offen UND die
          Außenluft ist dabei nicht absolut trockener als drinnen
          (dehumidifier_pause_open_window - siehe _evaluate()) - dann
          pausiert er, statt gegen nachströmende feuchte Luft zu arbeiten.
        - Klimaanlage: an, wenn drinnen zu warm UND Lüften nicht helfen würde
          (draußen nicht kühler) - ergänzt also die Fensterlogik, statt sie zu
          duplizieren. Aus, sobald die Zieltemperatur erreicht ist oder Lüften
          wieder ausreicht. Ist ein Rollladen hinterlegt, fährt dieser beim
          Einschalten herunter und beim Ausschalten wieder hoch.
        - Heizung: kein Ein/Aus, sondern Umschalten zwischen Comfort-/
          Standby-/Nacht-Sollwert (siehe _update_heating()) - heating_target_
          mode wurde in _evaluate() bereits final entschieden (inkl. Fenster-/
          Anwesenheits-/Sommermodus-Pausierung und optionalem Zeitplan);
          None = unverändert lassen (Totzone/fehlender Messwert).
        - Sommer-/Winterbetrieb: EIN bereits vorhandener, global unter
          CONF_SUMMER_MODE_SWITCH_ENTITY ausgewählter Schalter wird
          automatisch anhand einer Vorhersage-Temperatur ein-/
          ausgeschaltet (siehe _update_summer_mode()) - keine eigene
          Entität dieser Integration, bleibt jederzeit auch manuell
          bedienbar.
        - Ein konfigurierter Leistungssensor blockiert das Einschalten von
          Luftentfeuchter/Klimaanlage. Ist ein Gerät bereits an, wird es erst
          nach Ablauf der Abschalt-Verzögerung wegen dauerhaft zu geringer
          Einspeisung wieder ausgeschaltet. Heizung und Sommer-/
          Winterbetrieb-Schalter sind davon unberührt.
        """
        await self._update_single_device(
            entity_key=CONF_DEHUMIDIFIER_ENTITY,
            state_attr="_dehumidifier_state",
            low_power_attr="_dehumidifier_low_power_since",
            want_on=humidity_needs_open and not dehumidifier_pause_open_window,
            want_off=humidity_needs_close or dehumidifier_pause_open_window,
            power_override=self._is_extreme_humidity(),
            runtime_since_attr="_dehumidifier_max_runtime_since",
            cooldown_until_attr="_dehumidifier_max_runtime_cooldown_until",
        )
        await self._update_single_device(
            entity_key=CONF_AC_ENTITY,
            state_attr="_ac_state",
            low_power_attr="_ac_low_power_since",
            want_on=temp_needs_open and not outdoor_cooler_enough,
            want_off=temp_needs_close or outdoor_cooler_enough,
            shutter_key=CONF_SHUTTER_ENTITY,
            runtime_since_attr="_ac_max_runtime_since",
            cooldown_until_attr="_ac_max_runtime_cooldown_until",
        )
        await self._update_summer_mode(want_summer_mode=want_summer_mode)
        await self._update_heating(target_mode=heating_target_mode)

    async def _update_single_device(
        self,
        *,
        entity_key: str,
        state_attr: str,
        low_power_attr: str,
        want_on: bool,
        want_off: bool,
        shutter_key: str | None = None,
        runtime_since_attr: str | None = None,
        cooldown_until_attr: str | None = None,
        power_override: bool = False,
    ) -> None:
        """power_override: die Leistungsbedingung (Mindest-Einspeiseleistung
        fürs Einschalten, Karenz-Abschaltung bei zu geringer Einspeisung)
        gilt als erfüllt - nur für den Luftentfeuchter bei extremer
        Luftfeuchtigkeit gesetzt. Die Höchstlaufzeit richtet sich weiter nach
        der TATSÄCHLICHEN Einspeiseleistung (real_power_ok)."""
        entity_id = self._config.get(entity_key)
        if not entity_id:
            return
        if self._device_entity_missing(entity_id):
            # Integrationseintrag deaktiviert oder Entität sonst komplett
            # entfernt - kein Steuerversuch gegen eine nicht existierende
            # Entität, und die internen Tracker werden zurückgesetzt, damit
            # bei Rückkehr der Entität eine sauber neue Synchronisierung
            # stattfindet, statt auf einem veralteten Zustand aufzusetzen.
            setattr(self, state_attr, None)
            setattr(self, low_power_attr, None)
            if runtime_since_attr is not None:
                setattr(self, runtime_since_attr, None)
            if cooldown_until_attr is not None:
                setattr(self, cooldown_until_attr, None)
            return

        current = getattr(self, state_attr)
        power_entity_configured = bool(self._effective(CONF_POWER_ENTITY, None))
        real_power_ok = self._check_power_ok()
        power_ok = real_power_ok or power_override
        grace_minutes = self._effective(
            CONF_POWER_GRACE_PERIOD, DEFAULT_POWER_GRACE_PERIOD
        )

        # Verzögertes Abschalten: erst wenn die Einspeisung ununterbrochen
        # seit mindestens "grace_minutes" zu niedrig ist, wird ein bereits
        # laufendes Gerät deswegen abgeschaltet.
        # Maßgeblich ist der LIVE gelesene Gerätezustand, nicht nur der
        # interne Tracker: Ein von Hand/anderer Automation eingeschaltetes
        # oder nach einem Neustart nicht mehr zugeordnetes Gerät (Tracker
        # None/False) lief sonst bei zu geringer Einspeisung unbegrenzt weiter.
        live_state = self._get_device_live_state(entity_id)
        device_running = live_state is True or (current is True and live_state is None)
        force_off_due_to_power = False
        if device_running and power_entity_configured:
            if power_ok:
                setattr(self, low_power_attr, None)
            else:
                low_since = getattr(self, low_power_attr)
                if low_since is None:
                    setattr(self, low_power_attr, dt_util.utcnow())
                else:
                    elapsed = (dt_util.utcnow() - low_since).total_seconds() / 60
                    if elapsed >= grace_minutes:
                        force_off_due_to_power = True
        elif live_state is False:
            setattr(self, low_power_attr, None)

        # Der interne Tracker allein bestätigt nur, dass ein Befehl
        # erfolgreich AN Home Assistant übergeben wurde - nicht, dass das
        # Gerät ihn auch tatsächlich übernommen hat (siehe CLAUDE.md
        # Lektion 47/56: bei instabiler Funk-/Zigbee-Anbindung kann ein
        # Befehl unbemerkt verschluckt werden). Der live gelesene
        # Gerätezustand entscheidet deshalb zusätzlich mit, ob ein Befehl
        # als bereits erledigt gilt - ist er gerade nicht lesbar
        # (unavailable/unknown), bleibt es beim reinen Tracker-Vergleich,
        # um kein Kommando gegen eine gerade nicht antwortende Entität zu
        # wiederholen.
        off_confirmed = current is False and live_state is not True
        on_confirmed = current is True and live_state is not False

        # Höchstlaufzeit-Begrenzung (CONF_DEVICE_MAX_RUNTIME_MINUTES) -
        # verfolgt die tatsächliche, LIVE abgefragte Laufzeit (nicht den
        # internen Tracker "current", der nur bestätigt, dass wir zuletzt
        # "an" kommandiert haben, siehe Lektion 47/56). Ein vorhandener
        # Einspeiseleistungs-Überschuss (Leistung mindestens so hoch wie die
        # Mindesteinspeiseleistung, nur mit Leistungssensor) verwendet eine
        # EIGENE Höchstlaufzeit (CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
        # Standard 0 = unbegrenzt wie bisher); bei geringer Einspeiseleistung
        # bzw. ohne Leistungssensor gilt CONF_DEVICE_MAX_RUNTIME_MINUTES.
        force_off_due_to_max_runtime = False
        if runtime_since_attr is not None:
            if live_state is True:
                if getattr(self, runtime_since_attr) is None:
                    setattr(self, runtime_since_attr, dt_util.utcnow())
            elif live_state is False:
                setattr(self, runtime_since_attr, None)
            # live_state is None (Entität kurz nicht lesbar): Timer bleibt
            # unverändert stehen - sonst würde ein einzelner Ausrutscher die
            # bereits gelaufene Zeit verschleiern (analog zur on_confirmed/
            # off_confirmed-Behandlung von "nicht lesbar" oben).

            runtime_since = getattr(self, runtime_since_attr)
            if power_entity_configured and real_power_ok:
                max_minutes = self._effective(
                    CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
                    DEFAULT_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
                )
            else:
                max_minutes = self._effective(
                    CONF_DEVICE_MAX_RUNTIME_MINUTES, DEFAULT_DEVICE_MAX_RUNTIME_MINUTES
                )
            if (
                max_minutes > 0
                and runtime_since is not None
                and (dt_util.utcnow() - runtime_since).total_seconds() / 60
                >= max_minutes
            ):
                force_off_due_to_max_runtime = True
                if cooldown_until_attr is not None:
                    cooldown_minutes = self._effective(
                        CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
                        DEFAULT_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
                    )
                    setattr(
                        self,
                        cooldown_until_attr,
                        dt_util.utcnow() + timedelta(minutes=cooldown_minutes),
                    )

        # Ruhezeit nach einem Zwangs-Abschalten wegen Höchstlaufzeit - ohne
        # diese würde das Gerät bei weiterhin hoher Luftfeuchtigkeit/
        # Temperatur sofort wieder einschalten und die Begrenzung wäre
        # wirkungslos.
        block_on_due_to_cooldown = False
        if cooldown_until_attr is not None:
            cooldown_until = getattr(self, cooldown_until_attr)
            if cooldown_until is not None:
                if dt_util.utcnow() < cooldown_until:
                    block_on_due_to_cooldown = True
                else:
                    setattr(self, cooldown_until_attr, None)

        if (
            want_off or force_off_due_to_power or force_off_due_to_max_runtime
        ) and not off_confirmed:
            await self._set_device_state(entity_id, False)
            setattr(self, state_attr, False)
            setattr(self, low_power_attr, None)
            if shutter_key:
                await self._set_shutter(self._config.get(shutter_key), close=False)
            self.async_write_ha_state()
        elif (
            want_on
            and not force_off_due_to_power
            and not block_on_due_to_cooldown
            and not on_confirmed
        ):
            if power_ok:
                await self._set_device_state(entity_id, True)
                setattr(self, state_attr, True)
                setattr(self, low_power_attr, None)
                if shutter_key:
                    await self._set_shutter(self._config.get(shutter_key), close=True)
                self.async_write_ha_state()
            # sonst: noch nicht genug Einspeiseleistung - beim nächsten
            # Tick (spätestens alle 5 Minuten) wird erneut geprüft.

    async def _update_heating(self, *, target_mode: str | None) -> None:
        """Steuert eine optionale Heizung über vier feste Stufen (Comfort/
        Standby/Nacht/Gebäudeschutz, siehe const.py) statt eines einfachen
        Ein/Aus wie bei Luftentfeuchter/Klimaanlage - für Heizungen ist das
        die übliche Betriebsart. target_mode wurde in _evaluate() bereits
        final entschieden (Priorität Fenster/Anwesenheit/Sommermodus vor
        Zeitplan vor Schwellenwert-Hysterese) - None bedeutet "unverändert
        lassen" (Totzone der Schwellenwert-Hysterese oder fehlender
        Innentemperatur-Messwert, siehe _evaluate()).

        Ist Preset-Steuerung wirksam (siehe _heating_preset_mode_effective())
        UND für target_mode ein Preset-Name konfiguriert, wird
        climate.set_preset_mode gerufen - sonst (kein Preset-Name für genau
        diesen Modus hinterlegt, z. B. Gebäudeschutz, oder Preset-Steuerung
        insgesamt nicht wirksam) wie bisher über climate.set_temperature
        (Gebäudeschutz nutzt dafür ersatzweise den Standby-Sollwert, da es
        dafür keinen eigenen Zahlen-Sollwert gibt).

        self._heating_state merkt sich zwar weiterhin den zuletzt
        kommandierten Modus (vermeidet unnötige Wiederholungen bei
        unverändertem target_mode), reicht als alleinige Idempotenz-Prüfung
        aber nicht: sowohl climate.set_temperature als auch
        climate.set_preset_mode laufen mit blocking=True, das bestätigt nur,
        dass Home Assistant den Service-Aufruf erfolgreich verarbeitet hat -
        bei einer instabilen Funk-/Zigbee-Anbindung kann das Gerät den
        Befehl trotzdem nie tatsächlich übernehmen, ohne dass das hier als
        Fehler ankommt. Deshalb zusätzlich der live vom Gerät gelesene
        Sollwert/preset_mode gegen den gewünschten Wert geprüft - weicht er
        ab, wird der Befehl erneut geschickt, auch wenn sich target_mode
        gegenüber self._heating_state nicht geändert hat. Ist der aktuelle
        Wert gerade nicht lesbar (Entität kurz nicht verfügbar), bleibt es
        beim reinen Tracker-Vergleich, um kein Kommando gegen eine gerade
        nicht antwortende Entität zu wiederholen."""
        entity_id = self._get_heating_entity_id()
        if not entity_id:
            return
        if self._device_entity_missing(entity_id):
            # Nur kurz nicht da (Start): den letzten Stand behalten, sonst
            # würde nach dem Erscheinen eine Handänderung überschrieben.
            if not self._heating_entity_pending(entity_id):
                self._heating_state = None
            return
        if target_mode is None:
            return

        if self._heating_preset_mode_effective(entity_id):
            preset_name = self._get_heating_preset_name(target_mode)
            if preset_name:
                current_preset = self._get_heating_live_preset_mode(entity_id)
                already_confirmed = current_preset is None or current_preset == preset_name
                if target_mode == self._heating_state and already_confirmed:
                    return
                self._remember_heating_command(target_mode)
                await self._set_heating_preset_mode(entity_id, preset_name)
                self._heating_state = target_mode
                self._heating_confirmed = False
                return
            # Kein Preset-Name für diesen einzelnen Modus hinterlegt - fällt
            # NUR für diesen Aufruf auf die Sollwert-Steuerung unten zurück.

        temperature = self._effective(
            {
                "comfort": CONF_HEATING_COMFORT_TEMP,
                "standby": CONF_HEATING_STANDBY_TEMP,
                "night": CONF_HEATING_NIGHT_TEMP,
                "building_protection": CONF_HEATING_STANDBY_TEMP,
            }[target_mode],
            {
                "comfort": DEFAULT_HEATING_COMFORT_TEMP,
                "standby": DEFAULT_HEATING_STANDBY_TEMP,
                "night": DEFAULT_HEATING_NIGHT_TEMP,
                "building_protection": DEFAULT_HEATING_STANDBY_TEMP,
            }[target_mode],
        )
        current_target = self._get_heating_target_temperature(entity_id)
        already_confirmed = current_target is None or abs(current_target - temperature) < 0.05
        if target_mode == self._heating_state and already_confirmed:
            return

        self._remember_heating_command(target_mode)
        await self._set_heating_temperature(entity_id, temperature)
        self._heating_state = target_mode
        self._heating_confirmed = False

    def _remember_heating_command(self, mode: str) -> None:
        """Merkt den gesendeten Befehl, damit das Protokoll den folgenden
        Wechsel der Integration zuordnet."""
        self._heating_command = (mode, dt_util.utcnow(), self._heating_reason)

    def _heating_live_matches(self, entity_id: str, mode: str) -> bool | None:
        """True/False: meldet das Heizungs-Gerät live den Preset bzw.
        Sollwert, den _update_heating() für `mode` setzen würde? None, wenn
        der Live-Wert gerade nicht lesbar ist. Gleiche Zuordnung wie in
        _update_heating() (Preset-Name, sonst Sollwert mit 0,05 °C
        Toleranz)."""
        if self._heating_preset_mode_effective(entity_id):
            preset_name = self._get_heating_preset_name(mode)
            if preset_name:
                live = self._get_heating_live_preset_mode(entity_id)
                return None if live is None else live == preset_name
        temperature = self._effective(
            {
                "comfort": CONF_HEATING_COMFORT_TEMP,
                "standby": CONF_HEATING_STANDBY_TEMP,
                "night": CONF_HEATING_NIGHT_TEMP,
                "building_protection": CONF_HEATING_STANDBY_TEMP,
            }[mode],
            {
                "comfort": DEFAULT_HEATING_COMFORT_TEMP,
                "standby": DEFAULT_HEATING_STANDBY_TEMP,
                "night": DEFAULT_HEATING_NIGHT_TEMP,
                "building_protection": DEFAULT_HEATING_STANDBY_TEMP,
            }[mode],
        )
        live_temp = self._get_heating_target_temperature(entity_id)
        return None if live_temp is None else abs(live_temp - temperature) < 0.05

    def _clear_heating_override(self) -> None:
        self._heating_override_since = None
        self._heating_override_baseline = None
        self._manual_usage_signal = None
        # Nach dem Ende wieder Regel-Befehl senden und erst nach neuer
        # Live-Bestätigung wieder auf Handeingriffe achten.
        self._heating_confirmed = False

    def _resolve_heating_override(
        self, rule_target: str | None, pause_active: bool
    ) -> bool:
        """Manuelle Übersteuerung der Heizung. Gibt True zurück, solange ein
        Handeingriff gilt - _evaluate() sendet dann keinen Befehl.

        Erkennung: Das Gerät hatte den zuletzt von der Integration
        kommandierten Wert live bestätigt (_heating_confirmed) und meldet
        jetzt einen anderen. Ohne vorherige Bestätigung gilt eine Abweichung
        als nie angekommener Befehl (Lektion 47) und wird wie bisher
        wiederholt. Eine Abweichung, die genau dem Regel-Zielmodus
        entspricht, ist kein Eingriff.

        Ende: Fenster offen/Sommerbetrieb (pause_active), der Regel-
        Zielmodus wechselt gegenüber dem Zeitpunkt des Eingriffs, das Gerät
        erreicht von selbst den Regel-Zielmodus, oder nach
        HEATING_MANUAL_OVERRIDE_MAX_HOURS. Ein Regel-Zielmodus None
        (Totzone der Schwellenwert-Logik) beendet nichts."""
        entity_id = self._get_heating_entity_id()
        if entity_id and self._device_entity_missing(entity_id) and self._heating_entity_pending(entity_id):
            # Heizung lädt noch (z. B. nach einem Neustart): eine bestehende
            # Übersteuerung bleibt bestehen, solange nichts bewertbar ist.
            return self._heating_override_since is not None
        if not entity_id or self._device_entity_missing(entity_id):
            self._heating_override_since = None
            self._heating_override_baseline = None
            return False

        if self._heating_override_since is not None:
            expired = dt_util.utcnow() - self._heating_override_since > timedelta(
                hours=HEATING_MANUAL_OVERRIDE_MAX_HOURS
            )
            rule_changed = (
                rule_target is not None
                and self._heating_override_baseline is not None
                and rule_target != self._heating_override_baseline
            )
            reached_rule = (
                rule_target is not None
                and self._heating_live_matches(entity_id, rule_target) is True
            )
            if pause_active or expired or rule_changed or reached_rule:
                self._clear_heating_override()
            else:
                # Eine bewusste Absenkung gilt für jede Stunde, in der sie
                # noch besteht (Lektion 137).
                if self._manual_usage_signal == "unused":
                    self._mark_manual_usage("unused")
                return True

        if pause_active or rule_target is None or self._heating_state is None:
            return False

        matches = self._heating_live_matches(entity_id, self._heating_state)
        if matches is True:
            self._heating_confirmed = True
            return False
        if matches is False and self._heating_confirmed:
            if self._heating_live_matches(entity_id, rule_target) is True:
                self._heating_state = rule_target
                return False
            self._heating_override_since = dt_util.utcnow()
            self._heating_override_baseline = rule_target
            self._heating_confirmed = False
            self._manual_usage_signal = self._classify_manual_heating_mode(entity_id)
            if self._manual_usage_signal is not None:
                self._mark_manual_usage(self._manual_usage_signal)
            return True
        return False

    async def _update_summer_mode(self, *, want_summer_mode: bool) -> None:
        """Schaltet den unter CONF_SUMMER_MODE_SWITCH_ENTITY ausgewählten,
        bereits vorhandenen Schalter (CLAUDE.md Lektion 46/47 - KEINE
        eigene Entität dieser Integration) - nur, wenn sich der Zielzustand
        vom aktuellen Live-Zustand unterscheidet (idempotent, analog zu
        _update_single_device()/_update_heating()). Dadurch bleibt ein
        manueller Schaltvorgang ebenso wie der zuletzt automatisch gesetzte
        Zustand unangetastet, solange want_summer_mode (siehe _evaluate())
        sich nicht ändert. Da mehrere Räume unabhängig voneinander dieselbe
        Entscheidung (siehe _evaluate(): global statt raum-effektiv
        berechnete Schwelle/Marge) treffen und denselben Schalter ansteuern
        können, ist ein redundanter, aber harmloser Schreibversuch mehrerer
        Räume im selben Bewertungslauf möglich - dank Idempotenz-Prüfung
        hier bleibt das folgenlos."""
        entity_id = self._effective(CONF_SUMMER_MODE_SWITCH_ENTITY, None)
        if not entity_id or self._device_entity_missing(entity_id):
            return
        current = self._is_summer_mode_active()
        if want_summer_mode and not current:
            await self._set_summer_mode_switch(entity_id, True)
        elif not want_summer_mode and current:
            await self._set_summer_mode_switch(entity_id, False)

    async def _set_summer_mode_switch(self, entity_id: str, turn_on: bool) -> None:
        try:
            await self.hass.services.async_call(
                "switch",
                "turn_on" if turn_on else "turn_off",
                {"entity_id": entity_id},
                blocking=False,
            )
        except HomeAssistantError:
            _LOGGER.warning(
                "Konnte Sommer-/Winterbetrieb-Schalter %s nicht %s (Raum %s)",
                entity_id,
                "einschalten" if turn_on else "ausschalten",
                self._config[CONF_ROOM_NAME],
            )

    async def _set_heating_temperature(self, entity_id: str, temperature: float) -> None:
        """Setzt den Sollwert einer Heizungs-climate-Entität.

        blocking=True (anders als _set_device_state()/_set_shutter(), die
        bewusst blocking=False verwenden) - climate.set_temperature validiert
        den übergebenen Wert gegen das Schema der Ziel-Entität (u. a.
        min_temp/max_temp/target_temp_step), ein Validierungsfehler passiert
        bei blocking=False in einem unbeobachteten Hintergrund-Task und würde
        vom try/except hier nicht abgefangen (siehe CLAUDE.md, Lektion 35).

        Bewusst `except Exception` statt nur `except HomeAssistantError`
        (Nachtrag zu Lektion 35, 0.64.x): Ein Schema-Validierungsfehler von
        hass.services.async_call() ist KEINE HomeAssistantError-Unterklasse
        (beobachtet als `probatio.error.MultipleInvalid: not a valid option
        at 'data'`, unverändert durchgereicht aus homeassistant/core.py) -
        `except HomeAssistantError` allein ließ genau diesen Fehler trotz
        blocking=True weiterhin bis zum unbeobachteten Task durchreichen.
        Der try-Block enthält ausschließlich diesen einen Service-Aufruf,
        ein bewusst breiter Except-Typ maskiert hier keine anderen Fehler."""
        try:
            await self.hass.services.async_call(
                "climate",
                "set_temperature",
                {"entity_id": entity_id, "temperature": temperature},
                blocking=True,
            )
        except Exception:  # noqa: BLE001 - siehe Docstring oben
            _LOGGER.warning(
                "Konnte Sollwert für Heizung %s nicht auf %s setzen (Raum %s)",
                entity_id,
                temperature,
                self._config[CONF_ROOM_NAME],
            )

    async def _set_heating_preset_mode(self, entity_id: str, preset_mode: str) -> None:
        """Setzt den preset_mode einer Heizungs-climate-Entität - analog zu
        _set_heating_temperature() (blocking=True, siehe Lektion 35: ein
        Schema-Validierungsfehler, z. B. ein preset_mode, den die Entität
        aktuell nicht in ihrer preset_modes-Liste führt, muss synchron
        ankommen, um ihn hier abzufangen statt als "Task exception was
        never retrieved" im Log zu landen).

        `except Exception` statt nur `except HomeAssistantError` - siehe
        Docstring von _set_heating_temperature() (Nachtrag zu Lektion 35)."""
        try:
            await self.hass.services.async_call(
                "climate",
                "set_preset_mode",
                {"entity_id": entity_id, "preset_mode": preset_mode},
                blocking=True,
            )
        except Exception:  # noqa: BLE001 - siehe Docstring oben
            _LOGGER.warning(
                "Konnte Preset für Heizung %s nicht auf %s setzen (Raum %s)",
                entity_id,
                preset_mode,
                self._config[CONF_ROOM_NAME],
            )

    async def _set_shutter(self, shutter_entity: str | None, *, close: bool) -> None:
        """Fährt eine optionale Fenstersperre/Rollladen herunter/hoch (an die
        Klimaanlage gekoppelt: zu/gesperrt beim Einschalten, auf/entsperrt
        beim Ausschalten).

        Unterstützt zwei Entity-Typen:
        - cover: close_cover / open_cover
        - switch: turn_on (= herunterfahren + sperren) / turn_off (= hoch)
        """
        if not shutter_entity:
            return

        domain = shutter_entity.split(".")[0]
        if domain == "switch":
            service = "turn_on" if close else "turn_off"
        else:
            service = "close_cover" if close else "open_cover"

        try:
            await self.hass.services.async_call(
                domain, service, {"entity_id": shutter_entity}, blocking=False
            )
        except HomeAssistantError:
            _LOGGER.warning(
                "Konnte Fenstersperre/Rollladen %s nicht steuern (Raum %s)",
                shutter_entity,
                self._config[CONF_ROOM_NAME],
            )

    @staticmethod
    def _format_measurement(value: float | None, unit: str, decimals: int = 0) -> str:
        """Formatiert einen Mess- oder Schwellenwert inkl. Einheit für die
        Platzhalter {wert}/{schwelle} in den Benachrichtigungstexten."""
        if value is None:
            return "–"
        try:
            return f"{float(value):.{decimals}f} {unit}"
        except (TypeError, ValueError):
            return str(value)

    def _measurement_context(
        self, context_reason: str | None, opening: bool
    ) -> tuple[str, str]:
        """Liefert (aktueller Wert, Schwellenwert) - fertig formatiert inkl.
        Einheit - für die Platzhalter {wert}/{schwelle}, passend zum
        jeweiligen Grund und zur Richtung (Öffnen/Schließen: Öffnen- und
        Schließen-Schwelle unterscheiden sich bei Temperatur/Luftfeuchtigkeit/
        CO2)."""
        if context_reason == "humidity":
            humidity = self._get_float_state(self._config.get(CONF_HUMIDITY_ENTITY), decimals=0)
            threshold = self._effective(
                CONF_HUMIDITY_THRESHOLD_OPEN if opening else CONF_HUMIDITY_THRESHOLD_CLOSE,
                DEFAULT_HUMIDITY_THRESHOLD_OPEN if opening else DEFAULT_HUMIDITY_THRESHOLD_CLOSE,
            )
            return (
                self._format_measurement(humidity, "%"),
                self._format_measurement(threshold, "%"),
            )
        if context_reason == "co2":
            co2 = self._get_float_state(self._config.get(CONF_CO2_ENTITY), decimals=0)
            threshold = self._effective(
                CONF_CO2_THRESHOLD_OPEN if opening else CONF_CO2_THRESHOLD_CLOSE,
                DEFAULT_CO2_THRESHOLD_OPEN if opening else DEFAULT_CO2_THRESHOLD_CLOSE,
            )
            return (
                self._format_measurement(co2, "ppm"),
                self._format_measurement(threshold, "ppm"),
            )
        if context_reason == "frost":
            outdoor_temp = self._get_float_state(
                self._effective(CONF_OUTDOOR_TEMP_ENTITY, None), decimals=1
            )
            threshold = self._effective(
                CONF_FROST_PROTECTION_TEMP, DEFAULT_FROST_PROTECTION_TEMP
            )
            return (
                self._format_measurement(outdoor_temp, "°C", 1),
                self._format_measurement(threshold, "°C", 1),
            )
        if context_reason == "heat":
            outdoor_temp = self._get_float_state(
                self._effective(CONF_OUTDOOR_TEMP_ENTITY, None), decimals=1
            )
            threshold = self._effective(
                CONF_HEAT_PROTECTION_TEMP, DEFAULT_HEAT_PROTECTION_TEMP
            )
            return (
                self._format_measurement(outdoor_temp, "°C", 1),
                self._format_measurement(threshold, "°C", 1),
            )
        if context_reason == "outdoor_warmer":
            outdoor_temp = self._get_float_state(
                self._effective(CONF_OUTDOOR_TEMP_ENTITY, None), decimals=1
            )
            indoor_temp = self._get_indoor_temperature()
            return (
                self._format_measurement(outdoor_temp, "°C", 1),
                self._format_measurement(indoor_temp, "°C", 1),
            )
        if context_reason == "outdoor_wetter":
            outdoor_humidity = self._get_float_state(
                self._effective(CONF_OUTDOOR_HUMIDITY_ENTITY, None), decimals=0
            )
            outdoor_temp = self._get_float_state(
                self._effective(CONF_OUTDOOR_TEMP_ENTITY, None), decimals=1
            )
            indoor_temp = self._get_indoor_temperature()
            humidity = self._get_float_state(self._config.get(CONF_HUMIDITY_ENTITY), decimals=0)
            outdoor_abs = (
                self._absolute_humidity(outdoor_temp, outdoor_humidity)
                if outdoor_temp is not None and outdoor_humidity is not None
                else None
            )
            indoor_abs = (
                self._absolute_humidity(indoor_temp, humidity)
                if indoor_temp is not None and humidity is not None
                else None
            )
            return (
                self._format_measurement(outdoor_abs, "g/m³", 1),
                self._format_measurement(indoor_abs, "g/m³", 1),
            )
        if context_reason == "duration":
            elapsed = None
            if self._open_since is not None:
                elapsed = (dt_util.utcnow() - self._open_since).total_seconds() / 60
            threshold = self._effective(
                CONF_MAX_OPEN_DURATION_WINTER, DEFAULT_MAX_OPEN_DURATION_WINTER
            )
            return (
                self._format_measurement(elapsed, "min"),
                self._format_measurement(threshold, "min"),
            )
        # "temp" oder unbekannt/None -> Innentemperatur vs. Temperatur-Schwelle
        indoor_temp = self._get_indoor_temperature()
        threshold = self._effective(
            CONF_TEMP_THRESHOLD_OPEN if opening else CONF_TEMP_THRESHOLD_CLOSE,
            DEFAULT_TEMP_THRESHOLD_OPEN if opening else DEFAULT_TEMP_THRESHOLD_CLOSE,
        )
        return (
            self._format_measurement(indoor_temp, "°C", 1),
            self._format_measurement(threshold, "°C", 1),
        )

    def _build_message(self, should_ventilate: bool, reason: str | None) -> str:
        room = self._config[CONF_ROOM_NAME]

        if reason == "reminder":
            # Muss VOR "should_ventilate" geprüft werden: die Erinnerung wird
            # mit should_ventilate=True gesendet und landete sonst im
            # Öffnen-Zweig (eigener Erinnerungstext nie verwendet).
            template = self._effective(CONF_MSG_REMINDER, DEFAULT_MSG_REMINDER)
            wert, schwelle = self._measurement_context(self._last_reason, opening=True)
        elif should_ventilate:
            if reason == "humidity":
                template = self._effective(
                    CONF_MSG_OPEN_HUMIDITY, DEFAULT_MSG_OPEN_HUMIDITY
                )
            elif reason == "co2":
                template = self._effective(CONF_MSG_OPEN_CO2, DEFAULT_MSG_OPEN_CO2)
            else:
                template = self._effective(CONF_MSG_OPEN_TEMP, DEFAULT_MSG_OPEN_TEMP)
            wert, schwelle = self._measurement_context(reason, opening=True)
        elif reason == "frost":
            template = self._effective(CONF_MSG_CLOSE_FROST, DEFAULT_MSG_CLOSE_FROST)
            wert, schwelle = self._measurement_context("frost", opening=False)
        elif reason == "heat":
            template = self._effective(CONF_MSG_CLOSE_HEAT, DEFAULT_MSG_CLOSE_HEAT)
            wert, schwelle = self._measurement_context("heat", opening=False)
        elif reason == "duration":
            template = self._effective(
                CONF_MSG_CLOSE_DURATION, DEFAULT_MSG_CLOSE_DURATION
            )
            wert, schwelle = self._measurement_context("duration", opening=False)
        elif reason == "humidity":
            template = self._effective(
                CONF_MSG_CLOSE_HUMIDITY, DEFAULT_MSG_CLOSE_HUMIDITY
            )
            wert, schwelle = self._measurement_context("humidity", opening=False)
        elif reason == "co2":
            template = self._effective(CONF_MSG_CLOSE_CO2, DEFAULT_MSG_CLOSE_CO2)
            wert, schwelle = self._measurement_context("co2", opening=False)
        elif reason == "outdoor_warmer":
            template = self._effective(
                CONF_MSG_CLOSE_OUTDOOR_WARMER, DEFAULT_MSG_CLOSE_OUTDOOR_WARMER
            )
            wert, schwelle = self._measurement_context("outdoor_warmer", opening=False)
        elif reason == "outdoor_wetter":
            template = self._effective(
                CONF_MSG_CLOSE_OUTDOOR_WETTER, DEFAULT_MSG_CLOSE_OUTDOOR_WETTER
            )
            wert, schwelle = self._measurement_context("outdoor_wetter", opening=False)
        else:
            template = self._effective(
                CONF_MSG_CLOSE_DEFAULT, DEFAULT_MSG_CLOSE_DEFAULT
            )
            wert, schwelle = self._measurement_context("temp", opening=False)

        try:
            return template.format(raum=room, wert=wert, schwelle=schwelle)
        except (KeyError, ValueError, IndexError):
            # Fehlerhafter Platzhalter in einem selbst angepassten Text -
            # lieber den unformatierten Text senden als die Benachrichtigung
            # ganz zu verlieren.
            _LOGGER.warning(
                "Benachrichtigungstext für Raum %s enthält einen ungültigen "
                "Platzhalter - wird unverändert gesendet: %s",
                room,
                template,
            )
            return template

    def _speech_message(self, should_ventilate: bool, reason: str | None) -> str:
        """Allgemeiner Text für die SPRACHAUSGABE - ohne Messwerte und
        Schwellen (z. B. "Bitte das Fenster im Büro öffnen, weil die
        Luftfeuchtigkeit zu hoch ist."). Fest eingebaut, nicht einstellbar;
        Push und persistente Benachrichtigung nutzen weiter _build_message()
        mit den einstellbaren Texten."""
        room = self._config[CONF_ROOM_NAME]
        if reason == "reminder":
            template = DEFAULT_TTS_MSG_REMINDER
        elif should_ventilate:
            template = {
                "humidity": DEFAULT_TTS_MSG_OPEN_HUMIDITY,
                "co2": DEFAULT_TTS_MSG_OPEN_CO2,
            }.get(reason, DEFAULT_TTS_MSG_OPEN_TEMP)
        else:
            template = {
                "frost": DEFAULT_TTS_MSG_CLOSE_FROST,
                "heat": DEFAULT_TTS_MSG_CLOSE_HEAT,
                "duration": DEFAULT_TTS_MSG_CLOSE_DURATION,
                "humidity": DEFAULT_TTS_MSG_CLOSE_HUMIDITY,
                "co2": DEFAULT_TTS_MSG_CLOSE_CO2,
                "outdoor_warmer": DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WARMER,
                "outdoor_wetter": DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WETTER,
            }.get(reason, DEFAULT_TTS_MSG_CLOSE_DEFAULT)
        return template.format(raum=room)

    def _is_present(self, presence_entity: str | None) -> bool:
        """Prüft, ob die zu einem Notify-Ziel gehörende Person/das Gerät
        zuhause ist. Ohne Anwesenheits-Entität ist die Bedingung immer
        erfüllt (Push wird wie bisher immer gesendet)."""
        if not presence_entity:
            return True
        state = self.hass.states.get(presence_entity)
        if state is None:
            return True
        return state.state == "home"

    def _get_mobile_targets(self) -> list[dict]:
        """Liefert die Liste der {mobile_notify_entity, presence_entity}-Paare
        - Raum-Override falls gesetzt, sonst die globale Liste.

        Abwärtskompatibel: ältere Konfigurationen, die noch die frühere
        flache Mehrfachauswahl (CONF_MOBILE_NOTIFY_ENTITY als Liste/String)
        gespeichert haben, werden automatisch in die neue Struktur überführt
        - ohne Anwesenheitsprüfung, also wie bisher immer gesendet.
        """
        targets = self._effective_list(CONF_MOBILE_TARGETS)
        if targets:
            return targets
        legacy = self._as_list(self._config.get(CONF_MOBILE_NOTIFY_ENTITY))
        return [{CONF_MOBILE_NOTIFY_ENTITY: entity_id} for entity_id in legacy]

    def _get_current_volumes(self, entity_ids: list[str]) -> dict[str, float]:
        """Liest die aktuelle Lautstärke jedes Lautsprechers, BEVOR sie für
        die Ansage überschrieben wird - Grundlage für das automatische
        Zurücksetzen danach (siehe _restore_tts_volume()). Lautsprecher, die
        aktuell keinen numerischen `volume_level` melden (z. B. gerade aus
        oder nicht verfügbar), werden ausgelassen - für sie wird später auch
        nichts zurückgesetzt."""
        volumes: dict[str, float] = {}
        for entity_id in entity_ids:
            state = self.hass.states.get(entity_id)
            if state is None:
                continue
            volume = state.attributes.get("volume_level")
            if isinstance(volume, (int, float)):
                volumes[entity_id] = float(volume)
        return volumes

    async def _restore_tts_volume(
        self, original_volumes: dict[str, float], message: str
    ) -> None:
        """Setzt die Lautstärke je Lautsprecher nach der Ansage auf den
        zuvor gelesenen Wert zurück.

        `tts.speak` liefert kein plattformübergreifend zuverlässiges
        "Wiedergabe beendet"-Ereignis (dieselbe Einschränkung, die
        _play_tts() bereits für das nicht automatisch fortgesetzte
        Pausieren dokumentiert) - daher wird die ungefähre Sprechdauer aus
        der Nachrichtenlänge geschätzt (rund 12 Zeichen/Sekunde plus 5 Sekunden
        Puffer für TTS-Generierung/Netzwerk) und entsprechend lange
        gewartet, bevor zurückgesetzt wird. Läuft als eigener
        Hintergrund-Task (siehe _play_tts()), damit die Neubewertung nicht
        auf die geschätzte Ansagedauer warten muss."""
        # Nach Zeichen statt Wörtern geschätzt: Zahlen und "%" werden
        # ausgesprochen ("sechzig Prozent") und sind länger als ihre Wortzahl.
        # Dazu großzügiger Puffer für TTS-Erzeugung und Lautsprecher-Start -
        # eine zu späte Rückstellung ist harmlos, eine zu frühe schneidet das
        # Satzende in der alten Lautstärke ab.
        estimated_seconds = max(4.0, len(message) / 12) + 5.0
        await asyncio.sleep(estimated_seconds)
        for entity_id, volume in original_volumes.items():
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "volume_set",
                    {"entity_id": entity_id, "volume_level": volume},
                    blocking=False,
                )
            except (HomeAssistantError, TypeError, ValueError):
                _LOGGER.debug(
                    "Konnte Lautstärke für %s nicht zurücksetzen (Raum %s)",
                    entity_id,
                    self._config[CONF_ROOM_NAME],
                )

    async def _play_tts(
        self,
        sonos_entities: list[str],
        tts_entity: str,
        message: str,
        source: str = "",
    ) -> None:
        """Spielt die Ansage ab - inkl. global konfigurierter Lautstärke und
        Pausieren/Überlagern der vorhandenen Wiedergabe.

        Hinweis: `tts.speak` selbst unterstützt keine Lautstärkeangabe: die
        Lautstärke wird deshalb vorher separat per media_player.volume_set
        gesetzt und nach der (geschätzten) Ansagedauer automatisch wieder
        auf den vorherigen Wert zurückgesetzt (siehe _restore_tts_volume()).
        Beim Pausieren wird die vorherige Wiedergabe dagegen weiterhin nicht
        automatisch fortgesetzt - das ist plattformübergreifend nicht
        zuverlässig lösbar.
        """
        # Jede Ansage steht im push_verlauf (mit Anlass und Text) - sonst ist
        # nachträglich nicht erkennbar, WARUM eine Ansage kam.
        self._log_push(f"Sprachausgabe ({source or 'ohne Angabe'}): {message}")
        for word, spoken in TTS_PRONUNCIATION.items():
            message = message.replace(word, spoken)
        volume_percent = self._effective(CONF_TTS_VOLUME, DEFAULT_TTS_VOLUME)
        playback_mode = self._effective(CONF_TTS_PLAYBACK_MODE, DEFAULT_TTS_PLAYBACK_MODE)

        # Sonos-Lautsprecher im Modus "Überlagern": Ansage als Überlagerung
        # (announce) mit eigener Ansage-Lautstärke - die Musik wird dabei vom
        # Lautsprecher selbst abgesenkt und danach wiederhergestellt, ihre
        # Lautstärke bleibt unangetastet (Lektion 139).
        announce_entities: list[str] = []
        if playback_mode != TTS_PLAYBACK_MODE_PAUSE:
            announce_entities = [e for e in sonos_entities if self._is_sonos_player(e)]
        classic_entities = [e for e in sonos_entities if e not in announce_entities]
        if announce_entities:
            self._log_push(
                "Sprachausgabe-Weg: Sonos-Ansage (announce) auf "
                + ", ".join(announce_entities)
            )
            self.hass.async_create_task(
                self._play_tts_announce(
                    announce_entities, tts_entity, message, volume_percent, playback_mode
                )
            )
        if classic_entities:
            await self._play_tts_classic(
                classic_entities, tts_entity, message, volume_percent, playback_mode
            )

    def _is_sonos_player(self, entity_id: str) -> bool:
        """True, wenn die media_player-Entität zur Sonos-Integration gehört."""
        entry = er.async_get(self.hass).async_get(entity_id)
        return entry is not None and entry.platform == "sonos"

    async def _play_tts_announce(
        self,
        entities: list[str],
        tts_entity: str,
        message: str,
        volume_percent,
        playback_mode: str,
    ) -> None:
        """Sonos-Ansage über media_player.play_media mit announce: true und
        extra.volume. Läuft in einem eigenen Task (blocking=True kann bis zum
        Ende der Ansage dauern, _evaluate() soll nicht warten); scheitert ein
        Aufruf, fällt genau dieser Lautsprecher auf den klassischen Ablauf
        zurück (Lautstärke setzen/zurücksetzen)."""
        media_id = f"media-source://tts/{tts_entity}?message={quote(message)}"
        try:
            volume = int(max(0.0, min(100.0, float(volume_percent))))
        except (TypeError, ValueError):
            volume = int(DEFAULT_TTS_VOLUME)
        for entity_id in entities:
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": entity_id,
                        "media_content_id": media_id,
                        "media_content_type": "music",
                        "announce": True,
                        "extra": {"volume": volume},
                    },
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001 - siehe Lektion 50
                _LOGGER.warning(
                    "Sonos-Ansage auf %s fehlgeschlagen (%s), nutze den "
                    "klassischen Ablauf (Raum %s)",
                    entity_id,
                    err,
                    self._config[CONF_ROOM_NAME],
                )
                self._log_push(f"Sonos-Ansage auf {entity_id} fehlgeschlagen: {err}")
                await self._play_tts_classic(
                    [entity_id], tts_entity, message, volume_percent, playback_mode
                )

    async def _play_tts_classic(
        self,
        sonos_entities: list[str],
        tts_entity: str,
        message: str,
        volume_percent,
        playback_mode: str,
    ) -> None:
        """Klassischer Ablauf: Lautstärke setzen, optional pausieren,
        tts.speak, Lautstärke nach der geschätzten Ansagedauer zurücksetzen."""
        original_volumes = self._get_current_volumes(sonos_entities)

        try:
            await self.hass.services.async_call(
                "media_player",
                "volume_set",
                {
                    "entity_id": sonos_entities,
                    "volume_level": max(0.0, min(100.0, float(volume_percent))) / 100,
                },
                blocking=False,
            )
        except (HomeAssistantError, TypeError, ValueError):
            _LOGGER.debug(
                "Konnte Lautstärke für %s nicht setzen (Raum %s)",
                sonos_entities,
                self._config[CONF_ROOM_NAME],
            )

        if playback_mode == TTS_PLAYBACK_MODE_PAUSE:
            try:
                await self.hass.services.async_call(
                    "media_player",
                    "media_pause",
                    {"entity_id": sonos_entities},
                    blocking=False,
                )
            except HomeAssistantError:
                # Best effort - z. B. wenn gerade nichts läuft/pausierbar ist
                _LOGGER.debug(
                    "Konnte Wiedergabe auf %s nicht pausieren (Raum %s)",
                    sonos_entities,
                    self._config[CONF_ROOM_NAME],
                )

        await self.hass.services.async_call(
            "tts",
            "speak",
            {
                "entity_id": tts_entity,
                "media_player_entity_id": sonos_entities,
                "message": message,
            },
            blocking=False,
        )

        if original_volumes:
            self.hass.async_create_task(
                self._restore_tts_volume(original_volumes, message)
            )

    async def _notify(self, should_ventilate: bool, reason: str | None) -> None:
        """Verschickt die Benachrichtigung per Sprachausgabe, App-Push
        und/oder persistenter Web-Benachrichtigung.

        Sprachausgabe ist aktiv, sobald der Raum mindestens einen
        Lautsprecher ausgewählt hat (reine Raum-Einstellung, kein globaler
        Fallback). App-Push und persistente Benachrichtigung werden dagegen
        bei jedem Aufruf live über _effective() ermittelt (Raum-Override,
        sonst globale Einstellung) - genau wie bei den Schwellenwerten.
        Änderungen an den globalen Benachrichtigungseinstellungen wirken
        sich also auch auf Räume aus, die dafür keinen eigenen Override
        gesetzt haben, ohne dass der Raum neu gespeichert werden muss.

        Alle Methoden können gleichzeitig aktiv sein, und jede Methode
        (außer der Web-Benachrichtigung) kann mehrere Ziel-Entitäten haben
        (mehrere Lautsprecher bzw. mehrere notify.*-Entitäten) - in dem
        Fall werden alle bedient.
        """
        room = self._config[CONF_ROOM_NAME]
        message = self._build_message(should_ventilate, reason)

        # Sprachausgabe ist aktiv, sobald der Raum mindestens einen
        # Lautsprecher ausgewählt hat - kein eigener Ja/Nein-Schalter mehr,
        # keine globale Einstellung.
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        persistent_enabled = self._effective(CONF_PERSISTENT_ENABLED, False)

        if sonos_entities:
            tts_entity = self._effective(CONF_TTS_ENTITY, None)
            if tts_entity:
                if self._is_tts_quiet_hours_active():
                    _LOGGER.debug(
                        "Sprachausgabe in Raum %s wegen Nachtruhe unterdrückt",
                        room,
                    )
                elif self._is_tts_light_off():
                    _LOGGER.debug(
                        "Sprachausgabe in Raum %s unterdrückt, da das "
                        "konfigurierte Licht aus ist",
                        room,
                    )
                else:
                    if reason == "reminder":
                        source = "Erinnerung"
                    elif should_ventilate:
                        source = f"Empfehlung Öffnen, Grund {reason}"
                    else:
                        source = f"Empfehlung Schließen, Grund {reason}"
                    await self._play_tts(
                        sonos_entities,
                        tts_entity,
                        self._speech_message(should_ventilate, reason),
                        source,
                    )
            else:
                _LOGGER.warning(
                    "Sprachausgabe-Lautsprecher ausgewählt, aber keine "
                    "TTS-Entity konfiguriert (%s)",
                    room,
                )

        # Fester tag pro Raum (Standard von _send_mobile_push): eine neue
        # Benachrichtigung ersetzt auf dem Gerät automatisch eine ggf. noch
        # angezeigte ältere (z. B. "bitte öffnen" -> "bitte schließen"), und
        # markiert, dass hier ggf. noch eine "clean notification" fällig
        # wird (siehe _maybe_clear_notifications()).
        if await self._push_to_targets(
            message,
            title=self._notification_title("Lüften"),
            log_label=(
                "Erinnerung"
                if reason == "reminder"
                else ("Öffnen" if should_ventilate else "Schließen")
            ),
        ):
            self._mobile_notification_active = True

        if persistent_enabled:
            notification_id = self._notification_id()
            if should_ventilate:
                # Erstellt die Benachrichtigung oder aktualisiert eine
                # bereits vorhandene mit derselben notification_id (z. B.
                # bei einer Erinnerung) - keine Duplikate im Verlauf.
                await self.hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "notification_id": notification_id,
                        "title": self._notification_title("Lüften"),
                        "message": message,
                    },
                    blocking=False,
                )
                self._persistent_notification_active = True
            else:
                # Löst die Benachrichtigung automatisch auf, sobald sich
                # die Empfehlung erledigt hat.
                await self.hass.services.async_call(
                    "persistent_notification",
                    "dismiss",
                    {"notification_id": notification_id},
                    blocking=False,
                )
                self._persistent_notification_active = False

    def _notification_title(self, base: str) -> str:
        """Titel für Push und persistente Benachrichtigung: Raumname zuerst,
        dann die eigentliche Überschrift ("Wohnzimmer – Lüften"), damit der
        Raum auch in der Push-Vorschau sofort erkennbar ist."""
        return f"{self._config[CONF_ROOM_NAME]} – {base}"

    def _notification_id(self) -> str:
        """Fester, raumeindeutiger Bezeichner - als notification_id für die
        persistente Web-Benachrichtigung und als tag für Push-
        Benachrichtigungen. Erlaubt in beiden Fällen sowohl das Ersetzen
        einer bereits angezeigten Benachrichtigung durch eine neue als auch
        das gezielte Auflösen (persistent_notification.dismiss bzw.
        clear_notification)."""
        return f"smart_ventilation_{self._entry.entry_id}"

    def _tank_notification_id(self) -> str:
        """Wie _notification_id(), aber eigenständig für die Wassertank-
        Benachrichtigung (siehe _notify_tank_full()) - verhindert, dass eine
        Tank-Benachrichtigung eine gerade angezeigte Lüftungsempfehlung (oder
        umgekehrt) auf demselben Gerät überschreibt, da beide sonst densel-
        ben tag/dieselbe notification_id teilen würden."""
        return f"{self._notification_id()}_tank"

    async def _send_mobile_push(
        self,
        entity_id: str,
        message: str,
        *,
        title: str | None = None,
        tag: str | None = None,
    ) -> str | None:
        """Verschickt eine App-Push-Nachricht an ein einzelnes notify-Ziel.

        WICHTIG (CLAUDE.md Lektion 66): Der Entity-Dienst `notify.send_message`
        akzeptiert ausschließlich `message` und `title` - ein `data`-Feld
        (und damit `tag`/`clear_notification` der Companion-App) wird von
        Home Assistant mit "not a valid option at 'data'" abgelehnt. Genau
        das ließ bis 0.79.0 JEDEN Push scheitern. Ersetzen/Auflösen einer
        Benachrichtigung (`tag`, "clean notification", Lektion 18) kennt nur
        der klassische Companion-Dienst `notify.mobile_app_<gerät>`. Deshalb:

        1. Existiert für das Ziel ein passender `notify.mobile_app_*`-Dienst
           (siehe _mobile_app_service_name()), wird er mit `data.tag`
           aufgerufen - volle Funktion inkl. Ersetzen und Auflösen.
        2. Sonst geht die Nachricht über `notify.send_message` OHNE `data`
           raus: sie kommt an, lässt sich aber nicht ersetzen/auflösen. Ein
           "clear_notification" wird dann gar nicht gesendet (es würde als
           Klartext-Nachricht angezeigt).

        Bewusst `blocking=True`, obwohl der Rest dieser Integration
        Geräte-Steuerbefehle üblicherweise mit `blocking=False` abfeuert:
        Ein Schema-Fehler muss synchron in diesem `await` ankommen, um hier
        abgefangen zu werden (Lektion 35). `except Exception` statt nur
        `except HomeAssistantError`: die Schema-Validierung wirft
        `MultipleInvalid`, keine HomeAssistantError-Unterklasse (Lektion 35,
        Nachtrag). Der try-Block enthält ausschließlich den einen
        Service-Aufruf, ein breiter Except-Typ maskiert hier nichts anderes.

        Liefert None bei Erfolg (aus Sicht von Home Assistant - ob das
        Gerät die Nachricht tatsächlich anzeigt, ist damit nicht belegt),
        sonst den Fehlertext. Jeder Versuch landet im `push_verlauf` (mit
        dem genutzten Weg); das reine Auflösen ("clear_notification") nur
        im Fehlerfall, um den Verlauf nicht mit Routine-Einträgen zu
        füllen."""
        is_clear = message == "clear_notification"
        service = self._mobile_app_service_name(entity_id)
        if service is not None:
            call_domain, call_service = "notify", service
            data: dict = {
                "message": message,
                "data": {"tag": tag or self._notification_id()},
            }
            via = f"über notify.{service}"
        else:
            if is_clear:
                _LOGGER.debug(
                    "Auflösen für %s übersprungen: kein notify.mobile_app_*-"
                    "Dienst gefunden, ohne tag nicht möglich",
                    entity_id,
                )
                return None
            call_domain, call_service = "notify", "send_message"
            data = {"entity_id": entity_id, "message": message}
            via = (
                "ohne tag (kein notify.mobile_app_*-Dienst zu diesem Ziel "
                "gefunden - Ersetzen/Auflösen nicht möglich)"
            )
        if title is not None:
            data["title"] = title
        try:
            await self.hass.services.async_call(
                call_domain, call_service, data, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - siehe Docstring oben
            error = f"{type(err).__name__}: {err}"
            self._log_push(
                f"FEHLER beim Senden an {entity_id} {via}: {error}",
                level=logging.WARNING,
            )
            return error
        if not is_clear:
            self._log_push(
                f"gesendet an {entity_id} {via} ({title or 'ohne Titel'})"
            )
        return None

    def _mobile_app_service_name(self, entity_id: str) -> str | None:
        """Ermittelt zu einem notify-Ziel (Entität der Companion App) den
        klassischen Dienstnamen `mobile_app_<gerät>` unter der `notify`-
        Domain, falls dieser existiert - nur er unterstützt `data`
        (`tag`, `clear_notification`), siehe _send_mobile_push().

        Kandidaten: der aus dem Gerätenamen (Geräteregister) abgeleitete
        Slug, danach der Objekt-Teil der Entity-ID selbst (bei Companion-App-
        Entitäten stimmt beides in aller Regel überein). Gilt nur, wenn der
        Dienst tatsächlich registriert ist."""
        candidates: list[str] = []
        try:
            entry = er.async_get(self.hass).async_get(entity_id)
            if entry is not None and entry.device_id:
                device = dr.async_get(self.hass).async_get(entry.device_id)
                if device is not None:
                    for name in (device.name, device.name_by_user):
                        if name:
                            candidates.append(slugify(name))
        except Exception:  # noqa: BLE001 - reine Komfort-Ermittlung
            _LOGGER.debug("Geräteregister-Abfrage für %s fehlgeschlagen", entity_id)
        candidates.append(entity_id.split(".", 1)[-1])
        for candidate in candidates:
            service = f"mobile_app_{candidate}"
            if self.hass.services.has_service("notify", service):
                return service
        return None

    def _log_push(self, text: str, *, level: int = logging.INFO) -> None:
        """Hängt einen Eintrag (neueste zuerst) an den `push_verlauf` an,
        schreibt ihn ins Log und aktualisiert den Zustand, damit das
        Attribut sofort sichtbar ist."""
        stamp = dt_util.as_local(dt_util.utcnow()).strftime("%d.%m. %H:%M:%S")
        self._push_log.appendleft(f"{stamp} {text}")
        _LOGGER.log(level, "Push (%s): %s", self._config[CONF_ROOM_NAME], text)
        if self.hass is not None and self.entity_id is not None:
            self.async_write_ha_state()

    async def _push_to_targets(
        self,
        message: str,
        *,
        title: str,
        log_label: str,
        tag: str | None = None,
    ) -> bool:
        """Sendet `message` an alle konfigurierten App-Push-Ziele des Raums
        (Raum-Override bzw. globale Liste) und protokolliert jede
        Entscheidung im `push_verlauf` - auch die, NICHT zu senden (Push
        wirksam deaktiviert, kein Ziel konfiguriert, Anwesenheits-Entität
        steht nicht auf "home"), die früher still übergangen wurden.

        Liefert True, wenn Push aktiv ist und mindestens ein Ziel
        konfiguriert war (damit der Aufrufer eine spätere "clean
        notification" einplanen kann), unabhängig davon, ob die
        Anwesenheitsprüfung einzelne Ziele übersprungen hat."""
        if not self._effective(CONF_MOBILE_ENABLED, False):
            self._log_push(
                f"nicht gesendet ({log_label}): App-Push ist wirksam "
                "deaktiviert (weder im Raum noch global aktiviert)"
            )
            return False
        targets = [
            t for t in self._get_mobile_targets() if t.get(CONF_MOBILE_NOTIFY_ENTITY)
        ]
        if not targets:
            self._log_push(
                f"nicht gesendet ({log_label}): keine notify-Entität "
                "konfiguriert",
                level=logging.WARNING,
            )
            return False
        for target in targets:
            entity_id = target[CONF_MOBILE_NOTIFY_ENTITY]
            presence_entity = target.get(CONF_PRESENCE_ENTITY)
            if self._is_present(presence_entity):
                await self._send_mobile_push(
                    entity_id, message, title=title, tag=tag
                )
            else:
                presence_state = self.hass.states.get(presence_entity)
                self._log_push(
                    f"übersprungen ({log_label}): {entity_id} - "
                    "Anwesenheits-Entität steht auf "
                    f"'{presence_state.state if presence_state else 'unbekannt'}'"
                    ", nicht auf 'home'"
                )
        return True

    async def async_send_test_push(self) -> None:
        """Entity-Dienst `send_test_push`: schickt eine Test-Nachricht über
        exakt denselben Sendeweg (`_send_mobile_push`) an alle App-Push-
        Ziele des Raums - unabhängig davon, ob Push für den Raum aktiv ist
        oder die Person gerade zuhause ist - und protokolliert zusätzlich
        je Ziel, ob eine ECHTE Benachrichtigung jetzt gesendet würde. Ein
        Sendefehler wird dem Aufrufer als Fehler gemeldet (sichtbar in den
        Entwicklerwerkzeugen)."""
        room = self._config[CONF_ROOM_NAME]
        targets = [
            t for t in self._get_mobile_targets() if t.get(CONF_MOBILE_NOTIFY_ENTITY)
        ]
        if not targets:
            self._log_push(
                "Test: keine notify-Entität konfiguriert (weder im Raum noch "
                "global)",
                level=logging.WARNING,
            )
            raise HomeAssistantError(
                f"Raum {room}: keine notify-Entität für App-Push konfiguriert"
            )
        enabled = self._effective(CONF_MOBILE_ENABLED, False)
        failures: list[str] = []
        for target in targets:
            entity_id = target[CONF_MOBILE_NOTIFY_ENTITY]
            error = await self._send_mobile_push(
                entity_id,
                f"Test-Push aus Raum {room}",
                title=self._notification_title("Smart Climate Test"),
                tag=f"{self._notification_id()}_test",
            )
            if error is not None:
                failures.append(f"{entity_id}: {error}")
                continue
            if not enabled:
                verdict = "NICHT gesendet: App-Push ist wirksam deaktiviert"
            elif not self._is_present(target.get(CONF_PRESENCE_ENTITY)):
                verdict = "NICHT gesendet: Anwesenheits-Entität steht nicht auf 'home'"
            else:
                verdict = "würde gesendet"
            self._log_push(
                f"Test an {entity_id} von Home Assistant angenommen - echte "
                f"Benachrichtigung {verdict}"
            )
        if failures:
            raise HomeAssistantError(
                "Test-Push fehlgeschlagen: " + "; ".join(failures)
            )

    async def _clear_mobile_notification(self) -> None:
        """Löst eine zuvor gesendete Push-Benachrichtigung auf allen
        konfigurierten Zielgeräten auf ("clean notification") - unabhängig
        von der aktuellen Anwesenheit, da ein clear_notification an ein
        Gerät ohne passende (oder bereits aufgelöste) Benachrichtigung
        wirkungslos, aber unschädlich ist."""
        for target in self._get_mobile_targets():
            entity_id = target.get(CONF_MOBILE_NOTIFY_ENTITY)
            if not entity_id:
                continue
            await self._send_mobile_push(entity_id, "clear_notification")
        self._mobile_notification_active = False

    async def _clear_persistent_notification(self) -> None:
        """Löst eine zuvor erstellte persistente Web-Benachrichtigung auf
        ("clean notification") - identisches Muster zu
        _clear_mobile_notification(), nur eben nicht an einen
        Zustandswechsel der Empfehlung gebunden (den deckt bereits
        _notify() über should_ventilate=False ab)."""
        await self.hass.services.async_call(
            "persistent_notification",
            "dismiss",
            {"notification_id": self._notification_id()},
            blocking=False,
        )
        self._persistent_notification_active = False

    async def _check_shower_too_long(self) -> None:
        """Sprachansage, sobald die erkannte Dusche länger als
        CONF_SHOWER_MAX_DURATION Minuten ununterbrochen läuft - einmal pro
        Dusche (self._shower_long_announced). Nur Sprachausgabe (keine
        App-/Web-Benachrichtigung, Nutzerwunsch) und nur, wenn für den Raum
        Lautsprecher und eine TTS-Entität vorhanden sind; Nachtruhe und
        Licht-aus-Regel gelten wie bei der Wassertank-Ansage. Ist die Ansage
        durch Nachtruhe/Licht unterdrückt, gilt sie trotzdem als erledigt -
        sonst würde sie mitten in der Dusche nachgeholt, sobald die
        Nachtruhe endet. Standard 0 = aus."""
        max_minutes = self._effective(CONF_SHOWER_MAX_DURATION, DEFAULT_SHOWER_MAX_DURATION)
        if (
            not max_minutes
            or not self._showering
            or self._shower_on_since is None
            or self._shower_long_announced
        ):
            return
        minutes = int(
            (dt_util.utcnow() - self._shower_on_since).total_seconds() / 60
        )
        if minutes < max_minutes:
            return
        self._shower_long_announced = True
        # Fenster nach dem Duschstart geöffnet: die Person ist fertig und
        # lüftet - die Ansage wäre überflüssig (gilt als erledigt).
        if (
            self._is_window_confirmed_open()
            and self._window_since is not None
            and self._window_since > self._shower_on_since
        ):
            return
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        tts_entity = self._effective(CONF_TTS_ENTITY, None)
        if (
            not sonos_entities
            or not tts_entity
            or self._is_tts_quiet_hours_active()
            or self._is_tts_light_off()
        ):
            return
        room = self._config[CONF_ROOM_NAME]
        template = self._effective(CONF_MSG_SHOWER_LONG, DEFAULT_MSG_SHOWER_LONG)
        try:
            message = template.format(raum=room, wert=minutes, schwelle=max_minutes)
        except (KeyError, ValueError, IndexError):
            _LOGGER.warning(
                "Duschdauer-Ansagetext für Raum %s enthält einen ungültigen "
                "Platzhalter - wird unverändert gesendet: %s",
                room,
                template,
            )
            message = template
        await self._play_tts(sonos_entities, tts_entity, message, "Duschdauer")

    async def _check_tank_full(self) -> None:
        """Prüft bei jeder Neubewertung, ob sich der Wassertank-Status des
        Luftentfeuchters geändert hat, und benachrichtigt bei Bedarf (siehe
        CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED) - komplett unabhängig
        von der eigentlichen Lüftungsempfehlung. Ohne konfigurierten
        Tank-Sensor oder ohne aktivierte Benachrichtigung bleibt
        _tank_full_state unverändert auf None, es passiert nichts."""
        tank_full_entity = self._config.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY)
        if not tank_full_entity or not self._config.get(
            CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
            DEFAULT_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
        ):
            return
        tank_state = self.hass.states.get(tank_full_entity)
        tank_full = tank_state is not None and tank_state.state == "on"
        if tank_full != self._tank_full_state:
            self._tank_full_state = tank_full
            await self._notify_tank_full(tank_full)

    def _tank_speech_message(self) -> str:
        """Fester Sprachtext "Wassertank voll" (ohne schwer sprechbare Wörter)."""
        return DEFAULT_TTS_MSG_TANK_FULL.format(raum=self._config[CONF_ROOM_NAME])

    def _tank_full_message(self) -> str:
        """Text "Wassertank voll" (CONF_MSG_TANK_FULL) für diesen Raum."""
        room = self._config[CONF_ROOM_NAME]
        template = self._effective(CONF_MSG_TANK_FULL, DEFAULT_MSG_TANK_FULL)
        try:
            return template.format(raum=room)
        except (KeyError, ValueError, IndexError):
            _LOGGER.warning(
                "Wassertank-Benachrichtigungstext für Raum %s enthält einen "
                "ungültigen Platzhalter - wird unverändert gesendet: %s",
                room,
                template,
            )
            return template

    async def _notify_tank_full(self, tank_full: bool) -> None:
        """Benachrichtigt über den vollen Wassertank des Luftentfeuchters -
        nutzt dieselben, für den Raum aktuell wirksamen Kanäle wie die
        Lüftungsempfehlung (_notify()), aber mit eigenem Text
        (CONF_MSG_TANK_FULL) und eigener notification_id/tag (siehe
        _tank_notification_id()), damit sich beide Benachrichtigungen nicht
        gegenseitig überschreiben. Löst sich automatisch wieder auf, sobald
        der Tank wieder als "leer" gemeldet wird (analog zum "Clean
        Notification"-Muster, Lektion 18/43), unabhängig vom Zustand der
        eigentlichen Lüftungsempfehlung."""
        room = self._config[CONF_ROOM_NAME]
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        persistent_enabled = self._effective(CONF_PERSISTENT_ENABLED, False)

        if not tank_full:
            if self._tank_mobile_notification_active:
                for target in self._get_mobile_targets():
                    entity_id = target.get(CONF_MOBILE_NOTIFY_ENTITY)
                    if entity_id:
                        await self._send_mobile_push(
                            entity_id,
                            "clear_notification",
                            tag=self._tank_notification_id(),
                        )
                self._tank_mobile_notification_active = False
            if self._tank_persistent_notification_active:
                await self.hass.services.async_call(
                    "persistent_notification",
                    "dismiss",
                    {"notification_id": self._tank_notification_id()},
                    blocking=False,
                )
                self._tank_persistent_notification_active = False
            return

        message = self._tank_full_message()

        if sonos_entities:
            tts_entity = self._effective(CONF_TTS_ENTITY, None)
            if (
                tts_entity
                and not self._is_tts_quiet_hours_active()
                and not self._is_tts_light_off()
            ):
                await self._play_tts(
                    sonos_entities, tts_entity, self._tank_speech_message(), "Wassertank"
                )

        if await self._push_to_targets(
            message,
            title=self._notification_title("Wassertank"),
            log_label="Wassertank voll",
            tag=self._tank_notification_id(),
        ):
            self._tank_mobile_notification_active = True

        if persistent_enabled:
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {
                    "notification_id": self._tank_notification_id(),
                    "title": self._notification_title("Wassertank"),
                    "message": message,
                },
                blocking=False,
            )
            self._tank_persistent_notification_active = True

    def _dehumidifier_window_conflict_notification_id(self) -> str:
        """Wie _tank_notification_id(), aber eigenständig für die
        Fenster-Konflikt-Benachrichtigung des Luftentfeuchters (siehe
        _check_device_window_conflict())."""
        return f"{self._notification_id()}_dehum_window_conflict"

    def _ac_window_conflict_notification_id(self) -> str:
        """Wie _dehumidifier_window_conflict_notification_id(), aber für die
        Klimaanlage - eigener Bezeichner, damit sich beide Fenster-Konflikt-
        Benachrichtigungen nicht gegenseitig überschreiben, falls in einem
        Raum sowohl Luftentfeuchter als auch Klimaanlage konfiguriert sind
        und beide Konflikte gleichzeitig auftreten."""
        return f"{self._notification_id()}_ac_window_conflict"

    async def _check_device_window_conflict(
        self,
        *,
        humidity_needs_open: bool,
        temp_needs_open: bool,
        outdoor_humidity_confirmed_unfavourable: bool,
        outdoor_temp_confirmed_unfavourable: bool,
    ) -> None:
        """Prüft bei jeder Neubewertung, ob ein konfigurierter Luftentfeuchter
        und/oder eine konfigurierte Klimaanlage bei offenem Fenster gegen
        nachströmende, ungünstigere Außenluft ankämpft (siehe
        CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED) - komplett
        unabhängig von der eigentlichen Lüftungsempfehlung, da diese hier
        durchaus bereits "aus"/neutral sein kann (should_close hat in diesem
        Zustand keine Wirkung mehr, siehe CLAUDE.md).

        Bewusst UNABHÄNGIG vom Einspeiseleistungs-Überschuss (anders als
        dehumidifier_pause_open_window/das reine Einschalten selbst) - das
        Schließen des Fensters hilft dem Gerät, sein Ziel tatsächlich zu
        erreichen, auch wenn der Betrieb gerade "kostenlos" ist.

        Luftentfeuchter und Klimaanlage werden unabhängig voneinander
        geprüft und benachrichtigt (eigene Zustands-Tracker/Notification-
        IDs) - beide Konflikte können gleichzeitig, aber auch zeitlich
        versetzt auftreten und enden."""
        if not self._config.get(
            CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
            DEFAULT_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
        ):
            return
        window_open = self._is_window_confirmed_open()

        if self._config.get(CONF_DEHUMIDIFIER_ENTITY):
            conflict = (
                window_open
                and humidity_needs_open
                and outdoor_humidity_confirmed_unfavourable
            )
            if conflict != self._dehumidifier_window_conflict_state:
                self._dehumidifier_window_conflict_state = conflict
                await self._notify_device_window_conflict(
                    conflict,
                    mobile_active_attr="_dehumidifier_window_conflict_mobile_active",
                    persistent_active_attr="_dehumidifier_window_conflict_persistent_active",
                    notification_id=self._dehumidifier_window_conflict_notification_id(),
                    device_label="Luftentfeuchter",
                    speech_device="Der Luftentfeuchter",
                )

        if self._config.get(CONF_AC_ENTITY):
            conflict = (
                window_open
                and temp_needs_open
                and outdoor_temp_confirmed_unfavourable
            )
            if conflict != self._ac_window_conflict_state:
                self._ac_window_conflict_state = conflict
                await self._notify_device_window_conflict(
                    conflict,
                    mobile_active_attr="_ac_window_conflict_mobile_active",
                    persistent_active_attr="_ac_window_conflict_persistent_active",
                    notification_id=self._ac_window_conflict_notification_id(),
                    device_label="Klimaanlage",
                    speech_device="Die Klimaanlage",
                )

    async def _notify_device_window_conflict(
        self,
        conflict: bool,
        *,
        mobile_active_attr: str,
        persistent_active_attr: str,
        notification_id: str,
        device_label: str,
        speech_device: str,
    ) -> None:
        """Benachrichtigt über einen Fenster-Gerät-Konflikt (siehe
        _check_device_window_conflict()) - nutzt dieselben, für den Raum
        aktuell wirksamen Kanäle wie die Lüftungsempfehlung (_notify()),
        aber mit eigenem Text (CONF_MSG_DEVICE_WINDOW_CONFLICT) und eigener
        notification_id/eigenem tag, parametrisiert über mobile_active_attr/
        persistent_active_attr/notification_id, damit dieselbe Methode für
        Luftentfeuchter UND Klimaanlage wiederverwendet werden kann, ohne
        sich gegenseitig zu überschreiben. Löst sich automatisch wieder auf
        ("clean notification", Lektion 18/43/62), sobald der Konflikt nicht
        mehr besteht."""
        room = self._config[CONF_ROOM_NAME]
        sonos_entities = self._as_list(self._config.get(CONF_SONOS_ENTITY))
        persistent_enabled = self._effective(CONF_PERSISTENT_ENABLED, False)

        if not conflict:
            if getattr(self, mobile_active_attr):
                for target in self._get_mobile_targets():
                    entity_id = target.get(CONF_MOBILE_NOTIFY_ENTITY)
                    if entity_id:
                        await self._send_mobile_push(
                            entity_id, "clear_notification", tag=notification_id
                        )
                setattr(self, mobile_active_attr, False)
            if getattr(self, persistent_active_attr):
                await self.hass.services.async_call(
                    "persistent_notification",
                    "dismiss",
                    {"notification_id": notification_id},
                    blocking=False,
                )
                setattr(self, persistent_active_attr, False)
            return

        template = self._effective(
            CONF_MSG_DEVICE_WINDOW_CONFLICT, DEFAULT_MSG_DEVICE_WINDOW_CONFLICT
        )
        try:
            message = template.format(raum=room, geraet=device_label)
        except (KeyError, ValueError, IndexError):
            _LOGGER.warning(
                "Benachrichtigungstext für Fenster-Gerät-Konflikt in Raum "
                "%s enthält einen ungültigen Platzhalter - wird unverändert "
                "gesendet: %s",
                room,
                template,
            )
            message = template

        if sonos_entities:
            tts_entity = self._effective(CONF_TTS_ENTITY, None)
            if (
                tts_entity
                and not self._is_tts_quiet_hours_active()
                and not self._is_tts_light_off()
            ):
                await self._play_tts(
                    sonos_entities,
                    tts_entity,
                    DEFAULT_TTS_MSG_DEVICE_WINDOW_CONFLICT.format(
                        raum=room, geraet=speech_device
                    ),
                    "Fenster-Gerät-Konflikt",
                )

        if await self._push_to_targets(
            message,
            title=self._notification_title("Fenster schließen"),
            log_label=f"Fenster-Konflikt {device_label}",
            tag=notification_id,
        ):
            setattr(self, mobile_active_attr, True)

        if persistent_enabled:
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {
                    "notification_id": notification_id,
                    "title": self._notification_title("Fenster schließen"),
                    "message": message,
                },
                blocking=False,
            )
            setattr(self, persistent_active_attr, True)


class SmartVentilationShowerBinarySensor(BinarySensorEntity):
    """True = aktuell wird geduscht (siehe Duscherkennung in
    SmartVentilationBinarySensor._update_shower_detection()).

    Rein abgeleitete Anzeige-Entität ohne eigenen Zustand - liest den
    Duscherkennungs-Wert live vom Haupt-Sensor des Raums (`room_sensor`)
    und wird von diesem bei jeder Neubewertung mit aktualisiert (siehe
    attach_shower_sensor() dort). Nur vorhanden, wenn die Duscherkennung
    für diesen Raum aktiviert ist (siehe async_setup_entry()).
    """

    _attr_device_class = BinarySensorDeviceClass.MOISTURE
    _attr_should_poll = False

    def __init__(
        self, entry: ConfigEntry, room_sensor: SmartVentilationBinarySensor
    ) -> None:
        self._room_sensor = room_sensor
        room = entry.data[CONF_ROOM_NAME]
        self._attr_name = f"{room} Dusche aktiv"
        self._attr_unique_id = f"{entry.entry_id}_dusche_aktiv"

    @property
    def is_on(self) -> bool:
        return self._room_sensor.showering

    @property
    def icon(self) -> str:
        return "mdi:shower" if self.is_on else "mdi:shower-head"

    async def async_added_to_hass(self) -> None:
        """Schreibt einmalig den aktuellen Zustand, sobald diese Entität
        vollständig hinzugefügt ist - unabhängig davon, ob der Haupt-Sensor
        (der ansonsten bei jeder Neubewertung mit aktualisiert, siehe
        attach_shower_sensor()) zu diesem Zeitpunkt bereits selbst
        hinzugefügt wurde (Reihenfolge nicht garantiert)."""
        await super().async_added_to_hass()
        self.async_write_ha_state()
