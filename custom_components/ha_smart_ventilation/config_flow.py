"""Config- und Options-Flow für Smart Climate."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from .const import (
    AC_DOMAINS,
    CONF_AC_ENTITY,
    CONF_AREA_ID,
    CONF_CO2_ENTITY,
    CONF_CO2_THRESHOLD_CLOSE,
    CONF_CO2_THRESHOLD_OPEN,
    CONF_DEHUMIDIFIER_ENTITY,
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
    HEATING_SYSTEM_LABELS,
    HEATING_SYSTEM_PRESET,
    CONF_HEATING_ENTITY,
    CONF_HEATING_NIGHT_START_WEEKDAY,
    CONF_HEATING_NIGHT_START_WEEKEND,
    CONF_HEATING_NIGHT_TEMP,
    CONF_DASH_TINT,
    DASH_EXTRA_OPTIONS,
    DASH_SIDE_OPTIONS,
    DASH_WINDOW_FILL_COLORS,
    DASH_WINDOW_SIGNAL_OPTIONS,
    CONF_DASH_WINDOW_FILL_ACTION,
    CONF_DASH_WINDOW_FILL_NOTICE,
    CONF_DASH_WINDOW_SIGNAL,
    CONF_DASH_WINDOW_ICON_COLOR,
    CONF_DASH_WINDOW_RING_WIDTH,
    DEFAULT_DASH_WINDOW_FILL,
    DEFAULT_DASH_WINDOW_SIGNAL,
    DEFAULT_DASH_WINDOW_ICON_COLOR,
    DEFAULT_DASH_WINDOW_RING_WIDTH,
    CONF_DASH_HEAT_BAR,
    CONF_DASH_COVER_BAR,
    CONF_DASH_HEAT_SIDE,
    CONF_DASH_COVER_SIDE,
    CONF_DASH_BAR_WIDTH,
    CONF_DASH_BORDER_WIDTH,
    CONF_DASH_LINE_HEIGHT,
    CONF_DASH_EXTRA_SIZE,
    CONF_DASH_EXTRA_TIME,
    CONF_DASH_TEMP_TIME,
    CONF_DASH_EXTRA_1,
    CONF_DASH_EXTRA_2,
    DEFAULT_DASH_TINT,
    DEFAULT_DASH_HEAT_BAR,
    DEFAULT_DASH_HEAT_CORNERS,
    DEFAULT_DASH_COVER_CORNERS,
    CONF_DASH_COVER_CORNERS,
    DEFAULT_DASH_HEAT_RADIUS,
    CONF_DASH_HEAT_CORNERS,
    CONF_DASH_HEAT_RADIUS,
    DEFAULT_DASH_COVER_BAR,
    DEFAULT_DASH_HEAT_SIDE,
    DEFAULT_DASH_COVER_SIDE,
    DEFAULT_DASH_BAR_WIDTH,
    DEFAULT_DASH_BORDER_WIDTH,
    DEFAULT_DASH_LINE_HEIGHT,
    DEFAULT_DASH_EXTRA_SIZE,
    DEFAULT_DASH_EXTRA_TIME,
    DEFAULT_DASH_TEMP_TIME,
    DEFAULT_DASH_EXTRA_1,
    DEFAULT_DASH_EXTRA_2,
    CONF_HEATING_PRESENCE_ENTITIES,
    CONF_HEATING_TRIGGER_ENTITY,
    CONF_HEATING_TRIGGER_REQUIRE_ALL,
    CONF_HEATING_TRIGGER_PROFILE,
    CONF_HEATING_TRIGGER_ON_DELAY_MINUTES,
    CONF_HEATING_TRIGGER_HOLD_MINUTES,
    CONF_HEATING_TYPE,
    CONF_HEATING_PREHEAT_AUTO,
    CONF_HEATING_PREHEAT_MINUTES,
    DEFAULT_HEATING_PREHEAT_AUTO,
    HEATING_TYPE_LABELS,
    HEATING_TYPE_NONE,
    DEFAULT_HEATING_TRIGGER_PROFILE,
    DEFAULT_HEATING_TRIGGER_ON_DELAY_MINUTES,
    DEFAULT_HEATING_TRIGGER_HOLD_MINUTES,
    CONF_HEATING_PRESET_BUILDING_PROTECTION,
    CONF_HEATING_PRESET_COMFORT,
    CONF_HEATING_PRESET_NIGHT,
    CONF_HEATING_PRESET_STANDBY,
    CONF_HEATING_SCHEDULE_ENABLED,
    CONF_ROOM_TYPE,
    CONF_ROOM_TYPE_PROFILES,
    CONF_USAGE_LEARNING_OFF_MIGRATED,
    CONF_HEATING_AUTO_LIGHT,
    HEATING_AUTO_LIGHT_ROOM_TYPES,
    CONF_ROOM_TYPE_EDIT,
    ROOM_TYPE_NONE,
    ROOM_TYPE_OVERVIEW,
    ROOM_TYPE_FALLBACK,
    ROOM_TYPE_THRESHOLD_KEYS,
    CONF_ROOM_TYPE_THRESHOLDS_MIGRATED,
    ROOM_TYPE_LABELS,
    ROOM_TYPE_DEFAULTS,
    ROOM_TYPE_TEMP_KEYS,
    ROOM_TYPE_START_KEYS,
    ROOM_TYPE_KEYS,
    room_type_value,
    CONF_USAGE_ENTITIES,
    CONF_USAGE_LEARNING_ENABLED,
    CONF_USAGE_THRESHOLD_PERCENT,
    CONF_USAGE_MIN_DAYS,
    DEFAULT_USAGE_LEARNING_ENABLED,
    DEFAULT_USAGE_THRESHOLD_PERCENT,
    DEFAULT_USAGE_MIN_DAYS,
    USAGE_DOMAINS,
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
    CONF_IS_GLOBAL,
    CONF_MAX_OPEN_DURATION_WINTER,
    CONF_DEHUMIDIFIER_EXTREME_HUMIDITY,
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
    COMMON_HEATING_PRESET_MODES,
    COMMON_SUMMER_MODE_FORECAST_ATTRIBUTES,
    COMMON_TEMP_ATTRIBUTES,
    DEFAULT_CO2_THRESHOLD_CLOSE,
    DEFAULT_CO2_THRESHOLD_OPEN,
    DEFAULT_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
    DEFAULT_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
    DEFAULT_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
    DEFAULT_DEVICE_MAX_RUNTIME_MINUTES,
    DEFAULT_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
    DEFAULT_FROST_DEBOUNCE_MINUTES,
    DEFAULT_FROST_PROTECTION_TEMP,
    DEFAULT_HEATING_COMFORT_START_WEEKDAY,
    DEFAULT_HEATING_COMFORT_START_WEEKEND,
    DEFAULT_HEATING_COMFORT_TEMP,
    DEFAULT_HEATING_NIGHT_START_WEEKDAY,
    DEFAULT_HEATING_NIGHT_START_WEEKEND,
    DEFAULT_HEATING_NIGHT_TEMP,
    DEFAULT_HEATING_STANDBY_TEMP,
    DEFAULT_HEATING_THRESHOLD_TEMP,
    DEFAULT_HEATING_USE_PRESET_MODE,
    DEFAULT_HEATING_FREE_DAY_ENABLED,
    DEFAULT_HEATING_FREE_DAY_STATE,
    FREE_DAY_DOMAINS,
    CONF_HEATING_FREE_DAY_ENABLED,
    CONF_HEATING_FREE_DAY_ENTITY,
    CONF_HEATING_FREE_DAY_STATE,
    CONF_HEATING_WORKDAY_ENTITY,
    CONF_HEATING_WORKDAY_FREE_STATE,
    DEFAULT_HEATING_WORKDAY_FREE_STATE,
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
    DEFAULT_MSG_OPEN_CO2,
    DEFAULT_MSG_OPEN_HUMIDITY,
    DEFAULT_MSG_OPEN_TEMP,
    DEFAULT_MSG_REMINDER,
    DEFAULT_MSG_SHOWER_LONG,
    DEFAULT_MSG_TANK_FULL,
    DEFAULT_DEHUMIDIFIER_EXTREME_HUMIDITY,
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
    DEHUMIDIFIER_DOMAINS,
    DOMAIN,
    GLOBAL_ENTRY_ID_KEY,
    GLOBAL_ROOM_NAME,
    GLOBAL_SETTINGS_UNIQUE_ID,
    HEATING_DOMAINS,
    PRESENCE_DOMAINS,
    SHUTTER_DOMAINS,
    SUMMER_MODE_FORECAST_DOMAINS,
    TEMP_SOURCE_DOMAINS,
    TTS_PLAYBACK_MODE_OVERLAY,
    TTS_PLAYBACK_MODE_PAUSE,
)

# Formular-Abschnitte - identisch aufgebaut im Raum- und im globalen Formular
# (in dieser Reihenfolge, wichtiges zuerst; ein Abschnitt, der in einem der
# beiden Formulare keine Felder hätte, entfällt dort - z. B. die
# Benachrichtigungstexte, die nur global existieren). Die Abschnitte sind
# reine UI-Gruppierungen, _flatten_step_data() führt sie wieder zu einem
# flachen Dict zusammen - JEDER neue Abschnitt muss dort in `section_keys`
# stehen, sonst gehen seine Werte beim Speichern verloren (Lektion 49).
SECTION_SENSORS = "sensors"  # Messwerte (Raum: Innen, global: Außen)
SECTION_VENTILATION = "ventilation"  # Fenster & Lüften: Schwellen, Schutz, Logik
SECTION_DEVICES = "devices"  # Luftentfeuchter, Klima & Dusche
SECTION_HEATING = "heating"  # Heizung (Gerät, Sollwerte, Presets, Sommermodus)
SECTION_HEATING_SCHEDULE = "heating_schedule"  # Heizungs-Zeitplan
SECTION_NOTIFY = "notify"  # Benachrichtigungen (Sprache, Push, Web, Erinnerung)
SECTION_DASHBOARD = "dashboard"  # Dashboard: Bubble-Card (nur global, Bubble-Card-Modul)
SECTION_DASHBOARD_BUTTON = "dashboard_button"  # Dashboard: Fenster-Button (nur global)
SECTION_MESSAGES = "messages"  # Benachrichtigungstexte (nur global)
SECTION_ROOM_TYPES = "room_types"  # Raumtypen bearbeiten (nur global)

# Alle im Raum-Formular über _entity_marker(..., required=False) erzeugten
# EntitySelector-Felder (siehe _build_room_schema). Anders als Zahlen-/
# Text-Felder ohne festen Schema-default (_override_selector) übermittelt
# Home Assistants Formular ein geleertes EntitySelector-Feld nicht als
# leeren/None-Wert, sondern lässt den Schlüssel im gesendeten user_input
# komplett weg - der einfache {**current, **defaults}-Merge in
# async_step_room würde einen zuvor gesetzten Wert dadurch fälschlich
# unverändert beibehalten, selbst wenn der Nutzer das Feld sichtbar
# geleert hat. Für genau diese Felder wird der Merge deshalb gesondert
# behandelt (siehe async_step_room).
ROOM_OPTIONAL_ENTITY_KEYS = (
    CONF_SONOS_ENTITY,
    CONF_TTS_LIGHT_ENTITY,
    CONF_HUMIDITY_ENTITY,
    CONF_CO2_ENTITY,
    CONF_WINDOW_ENTITY,
    CONF_SHUTTER_ENTITY,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_DEHUMIDIFIER_TANK_FULL_ENTITY,
    CONF_AC_ENTITY,
    CONF_HEATING_ENTITY,
    CONF_HEATING_WINDOW_ENTITY,
    CONF_HEATING_PRESENCE_ENTITIES,
    CONF_HEATING_TRIGGER_ENTITY,
    CONF_USAGE_ENTITIES,
    CONF_HEATING_TYPE,  # dito (SelectSelector)
    CONF_HEATING_PREHEAT_MINUTES,  # leer/0 = Vorbelegung der Heizungsart
    CONF_SHOWER_TEMPERATURE_ENTITY,
)

TRIGGER_DOMAINS = ["light", "switch", "binary_sensor", "input_boolean", "person"]
# Davon bereichsgebunden (Personen sind es nicht, Lektion 9):
TRIGGER_AREA_DOMAINS = ["light", "switch", "binary_sensor", "input_boolean"]

# Reine Flow-interne Checkbox in den globalen Einstellungen (siehe
# async_step_global) - wird nie in den Config-Entry übernommen, sondern vor
# dem Speichern wieder herausgenommen. Kein CONF_*-Konstante in const.py,
# da es sich um keinen gespeicherten Wert handelt.
RESET_TO_DEFAULTS_KEY = "reset_to_defaults"

# Schwellenwerte und weitere Zahlen-Parameter mit Pfeil-hoch/-runter-Steuerung.
# Beim Bearbeiten der GLOBALEN Einstellungen immer mit Standardwert
# vorausgefüllt und beim Leeren automatisch wieder aufgefüllt (siehe
# _threshold_selector / _apply_threshold_defaults). Auf RAUM-Ebene dagegen
# echt optional (siehe _override_selector) - leer bedeutet "globalen Wert
# verwenden".
_THRESHOLD_FIELDS = {
    CONF_TEMP_THRESHOLD_OPEN: (DEFAULT_TEMP_THRESHOLD_OPEN, -20, 40, 0.5, "°C"),
    CONF_TEMP_THRESHOLD_CLOSE: (DEFAULT_TEMP_THRESHOLD_CLOSE, -20, 40, 0.5, "°C"),
    CONF_HUMIDITY_THRESHOLD_OPEN: (DEFAULT_HUMIDITY_THRESHOLD_OPEN, 0, 100, 1, "%"),
    CONF_HUMIDITY_THRESHOLD_CLOSE: (DEFAULT_HUMIDITY_THRESHOLD_CLOSE, 0, 100, 1, "%"),
    CONF_CO2_THRESHOLD_OPEN: (DEFAULT_CO2_THRESHOLD_OPEN, 400, 5000, 50, "ppm"),
    CONF_CO2_THRESHOLD_CLOSE: (DEFAULT_CO2_THRESHOLD_CLOSE, 400, 5000, 50, "ppm"),
    CONF_TEMP_MARGIN: (DEFAULT_TEMP_MARGIN, 0, 5, 0.5, "°C"),
    CONF_FROST_PROTECTION_TEMP: (DEFAULT_FROST_PROTECTION_TEMP, -20, 15, 0.5, "°C"),
    CONF_FROST_DEBOUNCE_MINUTES: (DEFAULT_FROST_DEBOUNCE_MINUTES, 0, 60, 1, "min"),
    CONF_HEAT_PROTECTION_TEMP: (DEFAULT_HEAT_PROTECTION_TEMP, 20, 45, 0.5, "°C"),
    CONF_WINTER_OUTDOOR_THRESHOLD: (DEFAULT_WINTER_OUTDOOR_THRESHOLD, -10, 20, 0.5, "°C"),
    CONF_MAX_OPEN_DURATION_WINTER: (DEFAULT_MAX_OPEN_DURATION_WINTER, 5, 120, 5, "min"),
    CONF_REMINDER_INTERVAL: (DEFAULT_REMINDER_INTERVAL, 0, 180, 5, "min"),
    CONF_MIN_SURPLUS_POWER: (DEFAULT_MIN_SURPLUS_POWER, 0, 10000, 100, "W"),
    CONF_POWER_GRACE_PERIOD: (DEFAULT_POWER_GRACE_PERIOD, 0, 120, 5, "min"),
    CONF_DEHUMIDIFIER_EXTREME_HUMIDITY: (
        DEFAULT_DEHUMIDIFIER_EXTREME_HUMIDITY,
        0,
        100,
        1,
        "%",
    ),
    CONF_TTS_VOLUME: (DEFAULT_TTS_VOLUME, 0, 100, 5, "%"),
    CONF_SHOWER_RISE_THRESHOLD: (DEFAULT_SHOWER_RISE_THRESHOLD, 0.2, 10, 0.1, "%/min"),
    CONF_SHOWER_MAX_DURATION: (DEFAULT_SHOWER_MAX_DURATION, 0, 60, 1, "min"),
    CONF_HEATING_THRESHOLD_TEMP: (DEFAULT_HEATING_THRESHOLD_TEMP, 10, 25, 0.5, "°C"),
    CONF_HEATING_COMFORT_TEMP: (DEFAULT_HEATING_COMFORT_TEMP, 10, 28, 0.5, "°C"),
    CONF_HEATING_STANDBY_TEMP: (DEFAULT_HEATING_STANDBY_TEMP, 5, 25, 0.5, "°C"),
    CONF_HEATING_NIGHT_TEMP: (DEFAULT_HEATING_NIGHT_TEMP, 5, 25, 0.5, "°C"),
    CONF_SUMMER_MODE_THRESHOLD_TEMP: (DEFAULT_SUMMER_MODE_THRESHOLD_TEMP, 5, 30, 0.5, "°C"),
    CONF_DEVICE_MAX_RUNTIME_MINUTES: (
        DEFAULT_DEVICE_MAX_RUNTIME_MINUTES,
        0,
        720,
        15,
        "min",
    ),
    CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES: (
        DEFAULT_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES,
        0,
        720,
        15,
        "min",
    ),
    CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES: (
        DEFAULT_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES,
        0,
        240,
        5,
        "min",
    ),
}

# Für ausgewählte Felder aus _THRESHOLD_FIELDS: überschreibbares Dropdown
# mit gängigen Vorschlagswerten statt eines reinen Zahlen-Spinners
# (Nutzerwunsch) - analog zum bereits bestehenden Muster bei
# COMMON_TEMP_ATTRIBUTES/_heating_preset_selector(), hier aber für
# numerische statt Text-Felder. Gilt sowohl für die globalen Einstellungen
# (_threshold_selector()) als auch für den Raum-Override
# (_override_selector()) - siehe _numeric_field_selector(). Weitere Felder
# auf Zuruf ergänzbar, absichtlich (noch) nicht für alle ~19 Felder aus
# _THRESHOLD_FIELDS umgesetzt.
_THRESHOLD_DROPDOWN_OPTIONS: dict[str, tuple[type, list]] = {
    CONF_REMINDER_INTERVAL: (int, [0, 20, 40, 60]),
    CONF_MIN_SURPLUS_POWER: (float, [500, 1000, 1500, 2000]),
    CONF_TTS_VOLUME: (int, [30, 50, 70, 100]),
    CONF_SHOWER_MAX_DURATION: (int, [0, 8, 10, 12, 15, 20]),
    CONF_DEHUMIDIFIER_EXTREME_HUMIDITY: (int, [0, 70, 75, 80, 85, 90]),
    CONF_HEATING_THRESHOLD_TEMP: (float, [18, 19, 20, 21]),
    CONF_HEATING_COMFORT_TEMP: (float, [19, 20, 21, 22]),
    CONF_HEATING_STANDBY_TEMP: (float, [15, 16, 17, 18]),
    CONF_HEATING_NIGHT_TEMP: (float, [14, 15, 16, 17]),
}

# Zeitfelder der Sprachausgabe-Nachtruhe (CONF_TTS_QUIET_HOURS_ENABLED) -
# Werte als "HH:MM:SS"-String (selector.TimeSelector()-Format). Analoges
# Muster zu _THRESHOLD_FIELDS/_threshold_selector/_override_selector (siehe
# _time_selector/_time_override_selector unten), nur ohne min/max/step/unit,
# die ein TimeSelector nicht braucht. Dient den generischen, section-
# unabhängigen Helfern (_room_override_placeholders(),
# _apply_threshold_defaults()): Diese Felder sind immer vorausgefüllt, ein
# geleertes Feld bekommt beim Speichern der globalen Einstellungen wieder
# den Standardwert.
_TIME_FIELDS = {
    CONF_TTS_QUIET_START: DEFAULT_TTS_QUIET_START,
    CONF_TTS_QUIET_END: DEFAULT_TTS_QUIET_END,
}

# Die sechs Startzeit-Felder des Heizungs-Zeitplans (Comfort/Standby/Nacht,
# je Werktag und Wochenende). Anders als _TIME_FIELDS bewusst OHNE
# Auffüllen mit Standardwerten: ein leeres Feld heißt "dieses Profil wird
# nicht genutzt" und muss auch leer bleiben können. Seit 1.35.0 nur noch als
# Raum-Override und beim Raumtyp, nicht mehr global.
# Die Felder werden für die generische Platzierungs-Schleife in
# _build_room_schema() bzw. _build_global_edit_schema() (Abschnitt
# "Heizungs-Zeitplan") verwendet.
_HEATING_TIME_FIELD_KEYS = (
    CONF_HEATING_COMFORT_START_WEEKDAY,
    CONF_HEATING_STANDBY_START_WEEKDAY,
    CONF_HEATING_NIGHT_START_WEEKDAY,
    CONF_HEATING_COMFORT_START_WEEKEND,
    CONF_HEATING_STANDBY_START_WEEKEND,
    CONF_HEATING_NIGHT_START_WEEKEND,
)



# Die zehn Schwellenwert-/Lüftungs-Parameter des Abschnitts "Fenster &
# Lüften" (globales Formular), die gemeinsam über eine Schleife erzeugt
# werden. Bewusst einzeln (über _threshold_selector()) statt hier erzeugt
# werden die Felder, die in einem anderen Abschnitt stehen oder eine
# eigene Reihenfolge brauchen: Toleranz-Marge, Frostschutz-Debounce (am Ende
# des Abschnitts), Sommermodus-Schwelle (Abschnitt Heizung), Geräte-Felder,
# Heizungs-Sollwerte und Erinnerungsintervall.
# Die Lüftungsschwellen (Temperatur/Luftfeuchtigkeit/CO2) stehen seit 1.35.0
# nicht mehr hier, sondern beim Raumtyp (ROOM_TYPE_THRESHOLD_KEYS).
_CORE_PARAMETER_KEYS = (
    CONF_FROST_PROTECTION_TEMP,
    CONF_HEAT_PROTECTION_TEMP,
    CONF_WINTER_OUTDOOR_THRESHOLD,
    CONF_MAX_OPEN_DURATION_WINTER,
)


def _entity_marker(
    key: str,
    defaults: dict | None,
    required: bool = True,
    multiple: bool = False,
) -> vol.Marker:
    """Erzeugt vol.Required/vol.Optional - inkl. Vorbelegung mit dem aktuellen
    Wert, falls beim Bearbeiten eines bestehenden Eintrags einer vorliegt.

    Für optionale Felder wird die Vorbelegung bewusst NICHT über ein echtes
    `default=` gesetzt, sondern wie bei _override_selector() über
    `description={"suggested_value": ...}` - ein `vol.Optional(key,
    default=value)` verankert `value` als festen Schema-Fallback, auf den
    Home Assistants Formular ein sichtbar geleertes Feld beim erneuten
    Anzeigen/Speichern immer wieder zurückfallen lässt. Das Feld ließ sich
    dadurch in der Praxis nie wirklich leeren, unabhängig davon, wie der
    Merge in async_step_room() mit dem übermittelten user_input umgeht
    (siehe ROOM_OPTIONAL_ENTITY_KEYS) - der Fehler saß schon in der
    Formular-Definition selbst, bevor überhaupt etwas übermittelt wird."""
    defaults = defaults or {}
    value = defaults.get(key)
    marker_cls = vol.Required if required else vol.Optional
    if value in (None, "", []):
        return marker_cls(key)
    if multiple and isinstance(value, str):
        # Ein früher als einzelner String gespeicherter Wert muss bei einer
        # Mehrfachauswahl als Liste vorbelegt werden, sonst lehnt Home
        # Assistant das Absenden mit "Value should be a list" ab (Lektion 213).
        value = [value]
    if required:
        return marker_cls(key, default=value)
    return marker_cls(key, description={"suggested_value": value})


def _numeric_field_selector(key: str, min_v, max_v, step, unit) -> object:
    """Baut den eigentlichen Feld-Selector für ein numerisches Schwellenwert-
    Feld. Für die in _THRESHOLD_DROPDOWN_OPTIONS gelisteten Felder ein
    überschreibbares Dropdown mit Vorschlagswerten (weiterhin frei
    editierbar über custom_value), sonst wie bisher ein reiner
    Zahlen-Spinner (NumberSelector).

    SelectSelector liefert bei custom_value=True IMMER einen String zurück
    - auch für einen frei eingegebenen numerischen Wert - anders als
    NumberSelector, das selbst schon float liefert. vol.Coerce() wandelt
    das Ergebnis daher zurück in den tatsächlich benötigten Zahlentyp (int
    für Minuten, float für Watt, siehe _THRESHOLD_DROPDOWN_OPTIONS) - sonst
    würde z. B. ein späterer Vergleich mit einem Sensor-Messwert (float)
    an einem als String gespeicherten Wert scheitern.

    Nicht gegen eine echte Home-Assistant-Instanz verifiziert, ob ein
    geleertes Dropdown-Feld beim Absenden wie ein Zahlenfeld als leerer
    Wert oder wie ein EntitySelector als fehlender Schlüssel übermittelt
    wird (siehe ROOM_OPTIONAL_ENTITY_KEYS) - folgt hier derselben, bereits
    bei _heating_preset_selector() getroffenen Annahme (leerer Wert)."""
    if key in _THRESHOLD_DROPDOWN_OPTIONS:
        coerce_type, options = _THRESHOLD_DROPDOWN_OPTIONS[key]
        return vol.All(
            selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[str(option) for option in options],
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Coerce(coerce_type),
        )
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            mode=selector.NumberSelectorMode.BOX,
            min=min_v,
            max=max_v,
            step=step,
            unit_of_measurement=unit,
        )
    )


def _dropdown_suggested_value(key: str, value):
    """Für die in _THRESHOLD_DROPDOWN_OPTIONS gelisteten Felder muss der
    Vorschlagswert (suggested_value) ein String sein - SelectSelector
    erwartet beim Validieren zwingend einen String (siehe
    _numeric_field_selector()), ein roher Zahlenwert (int/float, wie er in
    _THRESHOLD_FIELDS/im Config-Entry gespeichert ist) führte sonst zu
    einem 'expected str'-Validierungsfehler beim Öffnen/Speichern des
    Formulars. Ganze Zahlen, die als float gespeichert sind (z. B.
    CONF_MIN_SURPLUS_POWER), werden ohne '.0' dargestellt, damit sie
    optisch mit den angebotenen, ganzzahlig formatierten Vorschlagswerten
    übereinstimmen. Für alle anderen (NumberSelector-)Felder unverändert."""
    if key not in _THRESHOLD_DROPDOWN_OPTIONS or value is None:
        return value
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


def _threshold_selector(key: str, defaults: dict | None) -> tuple[vol.Marker, object]:
    """Immer vorausgefüllt (mit aktuellem Wert oder Standardwert) - für die
    globalen Einstellungen, wo beim Leeren automatisch wieder der
    Standardwert greift (siehe _apply_threshold_defaults)."""
    defaults = defaults or {}
    default_value, min_v, max_v, step, unit = _THRESHOLD_FIELDS[key]
    current = _dropdown_suggested_value(key, defaults.get(key, default_value))
    marker = vol.Optional(key, description={"suggested_value": current})
    return marker, _numeric_field_selector(key, min_v, max_v, step, unit)


def _override_selector(key: str, defaults: dict | None) -> tuple[vol.Marker, object]:
    """Für RAUM-Einstellungen: echt optional, kein erzwungener Standardwert.
    Leer = die globale Einstellung (bzw. deren Standardwert) gilt."""
    defaults = defaults or {}
    _default_value, min_v, max_v, step, unit = _THRESHOLD_FIELDS[key]
    current = _dropdown_suggested_value(key, defaults.get(key))
    kwargs = {}
    if current not in (None, ""):
        kwargs["description"] = {"suggested_value": current}
    marker = vol.Optional(key, **kwargs)
    return marker, _numeric_field_selector(key, min_v, max_v, step, unit)


def _time_selector(key: str, defaults: dict | None) -> tuple[vol.Marker, object]:
    """Für die globalen Einstellungen, analog zu _threshold_selector():
    Nachtruhe-Felder sind immer vorausgefüllt (aktueller Wert oder
    Standardwert); die Heizungs-Startzeiten (_HEATING_TIME_FIELD_KEYS)
    zeigen nur einen gesetzten Wert und bleiben sonst leer (= Profil nicht
    genutzt)."""
    defaults = defaults or {}
    current = defaults.get(key) or _TIME_FIELDS.get(key)
    if current:
        marker = vol.Optional(key, description={"suggested_value": current})
    else:
        marker = vol.Optional(key)
    return marker, selector.TimeSelector()


def _time_override_selector(key: str, defaults: dict | None) -> tuple[vol.Marker, object]:
    """Für RAUM-Einstellungen: echt optional, kein erzwungener Standardwert -
    analog zu _override_selector(). Leer = die globale Einstellung (bzw.
    deren Standardwert) gilt.

    Nutzt bewusst KEIN default= (Lektion 28) - der einfache
    {**current, **defaults}-Merge in async_step_room geht davon aus, dass
    ein geleertes TimeSelector-Feld (wie Zahlen-/Text-Felder, nicht wie
    EntitySelector - siehe ROOM_OPTIONAL_ENTITY_KEYS) als leerer Wert
    übermittelt wird, nicht als fehlender Schlüssel. Sollte sich das als
    falsch herausstellen (bislang nicht mit einer echten Home-Assistant-
    Instanz verifiziert), braucht es dieselbe Sonderbehandlung wie
    ROOM_OPTIONAL_ENTITY_KEYS."""
    defaults = defaults or {}
    current = defaults.get(key)
    kwargs = {}
    if current:
        kwargs["description"] = {"suggested_value": current}
    marker = vol.Optional(key, **kwargs)
    return marker, selector.TimeSelector()


# Schlüsselwörter zum automatischen Vorschlagen eines preset_mode-Namens
# aus der von der Heizungs-Entität tatsächlich gemeldeten preset_modes-
# Liste (siehe _heating_preset_selector()) - rein case-insensitive
# Teilstring-Suche, kein Anspruch auf Vollständigkeit für jeden Hersteller.
# "Nacht" wird dem Nutzer als "Eco (Nacht)" angezeigt (viele Geräte nennen
# diese Stufe "Eco"), daher auch hier zuerst nach "eco" gesucht.
_HEATING_PRESET_GUESS_KEYWORDS = {
    CONF_HEATING_PRESET_COMFORT: ("comfort", "komfort", "home"),
    CONF_HEATING_PRESET_STANDBY: ("standby",),
    CONF_HEATING_PRESET_NIGHT: ("eco", "night", "nacht", "economy", "sleep"),
    CONF_HEATING_PRESET_BUILDING_PROTECTION: (
        "building",
        "protection",
        "frost",
        "gebäude",
    ),
}


def _heating_preset_selector(
    key: str, defaults: dict | None, available_presets: list[str]
) -> tuple[vol.Marker, object]:
    """Echt optional (leer = dieser Modus wird weiterhin über den
    Zahlen-Sollwert statt climate.set_preset_mode gesteuert, siehe
    binary_sensor.py:_update_heating()). Bietet `available_presets` als
    Dropdown an (zusätzlich frei editierbar über custom_value, falls der
    tatsächlich gewünschte Wert nicht in der Liste steht) und schlägt bei
    noch keinem gespeicherten Wert per Schlüsselwort-Suche einen passenden
    Vorschlag vor.

    Zwei Aufrufer mit unterschiedlicher Herkunft von `available_presets`:
    im RAUM-Formular die tatsächlich von der aktuell gewählten
    Heizungs-Entität gemeldeten preset_modes (dort meist ein sehr
    zuverlässiger Vorschlag, da real vom Gerät gemeldet); in den GLOBALEN
    Einstellungen (keine einzelne Entität, siehe COMMON_HEATING_PRESET_MODES)
    stattdessen eine feste, nur die acht offiziellen HA-Standardwerte
    umfassende Liste - dort daher nur ein Hinweis, kein garantiert
    zutreffender Gerätewert.

    Nutzt bewusst KEIN default= (Lektion 28), analog zu
    _time_override_selector()."""
    defaults = defaults or {}
    current = defaults.get(key)
    if current in (None, ""):
        for keyword in _HEATING_PRESET_GUESS_KEYWORDS[key]:
            match = next(
                (p for p in available_presets if keyword in p.lower()), None
            )
            if match:
                current = match
                break
    kwargs = {}
    if current not in (None, ""):
        kwargs["description"] = {"suggested_value": current}
    marker = vol.Optional(key, **kwargs)
    field_selector = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=available_presets,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    return marker, field_selector


def _global_config(hass) -> dict:
    """Liefert die Daten der globalen Einstellungen (falls vorhanden) - via
    hass.data, genau wie binary_sensor.py:_global_config()/diagnostics.py
    (hier gibt es keine Entität, die self._config hätte)."""
    domain_data = hass.data.get(DOMAIN, {})
    global_entry_id = domain_data.get(GLOBAL_ENTRY_ID_KEY)
    if not global_entry_id:
        return {}
    return domain_data.get(global_entry_id) or {}


def _fmt_number(value) -> str:
    """Zahl ohne überflüssiges ".0" (23.0 -> "23", 20.5 -> "20.5")."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(num)) if num.is_integer() else str(num)


def _room_type_overview(data: dict) -> str:
    """Übersicht der wirksamen Heiz-Presets je Raumtyp (Richtwerte plus
    Anpassungen) als Markdown-Tabellen für die Übersichtsseite. Im
    Preset-System gibt der Raumregler die Temperaturen vor, dann nur Zeiten."""
    profiles = data.get(CONF_ROOM_TYPE_PROFILES) or {}
    preset = (
        data.get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
        == HEATING_SYSTEM_PRESET
    )

    def value(room_type, key):
        return room_type_value(profiles, room_type, key)[1]

    days = (
        (
            "Mo–Fr",
            CONF_HEATING_COMFORT_START_WEEKDAY,
            CONF_HEATING_STANDBY_START_WEEKDAY,
            CONF_HEATING_NIGHT_START_WEEKDAY,
        ),
        (
            "Wochenende/Feiertag",
            CONF_HEATING_COMFORT_START_WEEKEND,
            CONF_HEATING_STANDBY_START_WEEKEND,
            CONF_HEATING_NIGHT_START_WEEKEND,
        ),
    )
    blocks = []
    for room_type, label in ROOM_TYPE_LABELS.items():
        title = f"#### {label}"
        if profiles.get(room_type):
            title += " (angepasst)"
        block = [title]
        # Lichtsteuerung ist bei diesen Typen Standard. Ohne Comfort-Startzeit
        # gibt es keinen Zeitraum.
        light = room_type in HEATING_AUTO_LIGHT_ROOM_TYPES
        if light:
            has_window = any(value(room_type, keys[0]) for _day, *keys in days)
            block.append(
                "*Comfort nur bei Licht, sonst Standby*"
                if has_window
                else "*Comfort bei Licht zu jeder Zeit (keine Comfort-Startzeit)*"
            )
        if not preset:
            temps = " / ".join(
                f"{value(room_type, key):g}"
                for key in (
                    CONF_HEATING_COMFORT_TEMP,
                    CONF_HEATING_STANDBY_TEMP,
                    CONF_HEATING_NIGHT_TEMP,
                )
            )
            block.append(f"Comfort / Standby / Eco: {temps} °C")
        rows = []
        for day, *keys in days:
            times = [str(value(room_type, key) or "")[:5] or "–" for key in keys]
            if any(t != "–" for t in times):
                if times[0] != "–":
                    times[0] = f"ab {times[0]}"
                rows.append(f"| {day} | {' | '.join(times)} |")
        if rows:
            block.append(
                "\n".join(
                    [
                        "| Tage | Comfort möglich | Standby | Eco |",
                        "|---|---|---|---|",
                        *rows,
                    ]
                )
            )
        else:
            block.append("Kein Zeitplan")
        blocks.append("\n\n".join(block))
    return "\n\n".join(blocks)


_WEEKDAY_NAMES = (
    "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"
)


def _sensor_check_placeholders(hass, data: dict) -> dict[str, str]:
    """Plausibilitätszeile je Sensor für das globale Formular, bezogen auf
    heute und die gespeicherten Einstellungen. Ohne Feiertagskalender ist nur
    das Wochenende sicher prüfbar."""
    today = dt_util.now().weekday()
    weekend = today >= 5

    def check(entity_key, verdict):
        entity_id = data.get(entity_key)
        if not entity_id:
            return "Prüfung: kein Sensor hinterlegt."
        state = hass.states.get(entity_id)
        if state is None or state.state not in ("on", "off"):
            return "Prüfung: der Sensor meldet gerade keinen Wert."
        shown = "an" if state.state == "on" else "aus"
        return (
            f"Prüfung: heute {_WEEKDAY_NAMES[today]}, Sensor meldet \"{shown}\" "
            f"{verdict(state.state)}"
        )

    def workday(state):
        free = state == data.get(
            CONF_HEATING_WORKDAY_FREE_STATE, DEFAULT_HEATING_WORKDAY_FREE_STATE
        )
        if weekend:
            return (
                "(freier Tag): plausibel."
                if free
                else "(Werktag): passt nicht zum Wochenende, vermutlich verkehrt herum."
            )
        return (
            "(freier Tag): nur richtig, wenn heute Feiertag ist."
            if free
            else "(Werktag): plausibel."
        )

    def comfort(state):
        allowed = state == data.get(
            CONF_HEATING_FREE_DAY_STATE, DEFAULT_HEATING_FREE_DAY_STATE
        )
        if weekend:
            return (
                "(Comfort erlaubt): plausibel."
                if allowed
                else "(Comfort gesperrt): passt nicht zum Wochenende. Die Einstellung "
                "ist verkehrt herum, oder der Sensor kennt keine Wochenenden."
            )
        return (
            "(Comfort erlaubt): nur richtig, wenn heute Ferien oder Feiertag ist."
            if allowed
            else "(Comfort gesperrt): plausibel für einen normalen Werktag."
        )

    return {
        "workday_check": check(CONF_HEATING_WORKDAY_ENTITY, workday),
        "free_day_check": check(CONF_HEATING_FREE_DAY_ENTITY, comfort),
    }


def _room_override_placeholders(hass, room_type: str | None = None) -> dict[str, str]:
    """description_placeholders fürs Raum-Formular: für jedes per
    _override_selector() bzw. _tri_state_bool_selector() überschreibbare
    Feld der aktuell wirksame globale Wert (globale Einstellung, sonst
    deren Standardwert) als Text - zeigt im Formular per data_description
    an, worauf sich ein leer gelassenes Feld gerade bezieht, ohne das Feld
    selbst vorzubelegen (das würde beim Speichern einen Override
    einfrieren, siehe _override_selector)."""
    global_data = _global_config(hass)
    placeholders = {}
    for key, (default_value, _min, _max, _step, unit) in _THRESHOLD_FIELDS.items():
        value = global_data.get(key)
        if value in (None, ""):
            value = default_value
        placeholders[f"global_{key}"] = f"{value} {unit}".strip()
    for key, default_value in _TIME_FIELDS.items():
        value = global_data.get(key) or default_value
        placeholders[f"global_{key}"] = value[:5]
    for key in _HEATING_TIME_FIELD_KEYS:
        value = global_data.get(key)
        placeholders[f"global_{key}"] = value[:5] if value else "nicht genutzt"
    for key, default_value in (
        (CONF_MOBILE_ENABLED, False),
        (CONF_PERSISTENT_ENABLED, False),
        (CONF_HUMIDITY_PRIORITY_OVER_DURATION, DEFAULT_HUMIDITY_PRIORITY_OVER_DURATION),
        (CONF_HEATING_SCHEDULE_ENABLED, False),
        (CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED),
        (CONF_HEATING_FREE_DAY_ENABLED, DEFAULT_HEATING_FREE_DAY_ENABLED),
        (CONF_HEATING_USE_PRESET_MODE, DEFAULT_HEATING_USE_PRESET_MODE),
        (CONF_TTS_QUIET_HOURS_ENABLED, DEFAULT_TTS_QUIET_HOURS_ENABLED),
    ):
        value = global_data.get(key)
        if value is None:
            value = default_value
        placeholders[f"global_{key}"] = "Ja" if value else "Nein"
    for key in (
        CONF_HEATING_PRESET_COMFORT,
        CONF_HEATING_PRESET_STANDBY,
        CONF_HEATING_PRESET_NIGHT,
        CONF_HEATING_PRESET_BUILDING_PROTECTION,
    ):
        value = global_data.get(key)
        placeholders[f"global_{key}"] = value if value else "keiner"
    targets = global_data.get(CONF_MOBILE_TARGETS) or []
    target_entities = [
        t.get(CONF_MOBILE_NOTIFY_ENTITY) for t in targets if t.get(CONF_MOBILE_NOTIFY_ENTITY)
    ]
    placeholders[f"global_{CONF_MOBILE_TARGETS}"] = (
        ", ".join(target_entities) if target_entities else "keine"
    )
    # Raumtyp (Lektion 132): für die vom Raumtyp vorbelegten Felder steht
    # der Wert des Raumtyps statt des globalen Werts im Hinweis.
    # Seit 1.35.0 ohne globale Ebene; ohne gültigen Typ gilt "Nebenraum".
    if room_type not in ROOM_TYPE_LABELS:
        room_type = ROOM_TYPE_FALLBACK
    profiles = global_data.get(CONF_ROOM_TYPE_PROFILES)
    for key in ROOM_TYPE_KEYS:
        _applies, value = room_type_value(profiles, room_type, key)
        if key in ROOM_TYPE_START_KEYS:
            text = value[:5] if value else "nicht genutzt"
        else:
            text = f"{_fmt_number(value)} {_THRESHOLD_FIELDS[key][4]}"
        placeholders[f"global_{key}"] = f"Raumtyp {ROOM_TYPE_LABELS[room_type]}: {text}"
    return placeholders


def _tri_state_bool_selector(
    key: str, defaults: dict | None, yes_label: str, no_label: str
) -> tuple[vol.Marker, object]:
    """Für RAUM-Einstellungen: echte Ja/Nein/Leer-Auswahl (Dropdown) für
    einen booleschen Override. Leer = die globale Einstellung gilt - anders
    als ein normaler Ein/Aus-Schalter kann ein Dropdown auch 'nichts
    ausgewählt' darstellen."""
    defaults = defaults or {}
    current = defaults.get(key)
    kwargs = {}
    if current is not None:
        kwargs["default"] = "true" if current else "false"
    marker = vol.Optional(key, **kwargs)
    field_selector = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(value="true", label=yes_label),
                selector.SelectOptionDict(value="false", label=no_label),
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    return marker, field_selector


_MESSAGE_FIELD_DEFAULTS = {
    CONF_MSG_OPEN_HUMIDITY: DEFAULT_MSG_OPEN_HUMIDITY,
    CONF_MSG_OPEN_CO2: DEFAULT_MSG_OPEN_CO2,
    CONF_MSG_OPEN_TEMP: DEFAULT_MSG_OPEN_TEMP,
    CONF_MSG_CLOSE_DEFAULT: DEFAULT_MSG_CLOSE_DEFAULT,
    CONF_MSG_CLOSE_HUMIDITY: DEFAULT_MSG_CLOSE_HUMIDITY,
    CONF_MSG_CLOSE_CO2: DEFAULT_MSG_CLOSE_CO2,
    CONF_MSG_CLOSE_FROST: DEFAULT_MSG_CLOSE_FROST,
    CONF_MSG_CLOSE_HEAT: DEFAULT_MSG_CLOSE_HEAT,
    CONF_MSG_CLOSE_DURATION: DEFAULT_MSG_CLOSE_DURATION,
    CONF_MSG_CLOSE_OUTDOOR_WARMER: DEFAULT_MSG_CLOSE_OUTDOOR_WARMER,
    CONF_MSG_CLOSE_OUTDOOR_WETTER: DEFAULT_MSG_CLOSE_OUTDOOR_WETTER,
    CONF_MSG_REMINDER: DEFAULT_MSG_REMINDER,
    CONF_MSG_TANK_FULL: DEFAULT_MSG_TANK_FULL,
    CONF_MSG_SHOWER_LONG: DEFAULT_MSG_SHOWER_LONG,
    CONF_MSG_DEVICE_WINDOW_CONFLICT: DEFAULT_MSG_DEVICE_WINDOW_CONFLICT,
}


def _apply_threshold_defaults(data: dict) -> dict:
    """Füllt geleerte Schwellenwert- und Benachrichtigungstext-Felder mit
    ihrem Standardwert auf. Wird ausschließlich für die globalen
    Einstellungen verwendet - auf Raumebene bleiben leere Felder bewusst
    leer (= 'globalen Wert nutzen')."""
    for key, (default_value, *_rest) in _THRESHOLD_FIELDS.items():
        if key in ROOM_TYPE_KEYS:
            # Gehört seit 1.35.0 zum Raumtyp, nicht zu den globalen Werten.
            data.pop(key, None)
            continue
        if data.get(key) in (None, ""):
            data[key] = default_value
    for key, default_value in _TIME_FIELDS.items():
        if data.get(key) in (None, ""):
            data[key] = default_value
    for key, default_value in _MESSAGE_FIELD_DEFAULTS.items():
        if data.get(key) in (None, ""):
            data[key] = default_value
    return data


def _flatten_step_data(data: dict) -> dict:
    """Führt die verschachtelten Sections wieder zu einem flachen Dict
    zusammen. Sections sind nur eine visuelle Gruppierung im Formular -
    intern arbeiten wir weiterhin mit einem flachen dict."""
    section_keys = (
        SECTION_SENSORS,
        SECTION_VENTILATION,
        SECTION_DEVICES,
        SECTION_HEATING,
        SECTION_HEATING_SCHEDULE,
        SECTION_NOTIFY,
        SECTION_DASHBOARD,
        SECTION_DASHBOARD_BUTTON,
        SECTION_MESSAGES,
        SECTION_ROOM_TYPES,
    )
    flat = {k: v for k, v in data.items() if k not in section_keys}
    for key in section_keys:
        flat.update(data.get(key) or {})

    # Tri-State-Dropdown liefert "true"/"false" als String - in echtes bool
    # umwandeln (fehlt der Schlüssel, bleibt er unberührt = "global nutzen")
    for tri_state_key in (
        CONF_HUMIDITY_PRIORITY_OVER_DURATION,
        CONF_MOBILE_ENABLED,
        CONF_PERSISTENT_ENABLED,
        CONF_HEATING_SCHEDULE_ENABLED,
        CONF_USAGE_LEARNING_ENABLED,
        CONF_HEATING_FREE_DAY_ENABLED,
        CONF_HEATING_AUTO_LIGHT,
        CONF_TTS_QUIET_HOURS_ENABLED,
    ):
        value = flat.get(tri_state_key)
        if value in ("true", "false"):
            flat[tri_state_key] = value == "true"

    return flat


def _entities_for_area(hass, area_id: str | None) -> set[str] | None:
    """Liefert alle Entity-IDs, die (direkt oder über ihr Gerät) dem
    angegebenen HA-Bereich zugeordnet sind - None, falls kein Bereich
    übergeben wurde. Eine leere Menge (Bereich existiert, aber ohne
    zugeordnete Entitäten) wird bewusst von None unterschieden, hat aber am
    Aufrufer (_area_include_entities) dieselbe Wirkung: keine Einschränkung."""
    if not area_id:
        return None
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)
    entity_ids: set[str] = set()
    for entity in entity_registry.entities.values():
        entity_area_id = entity.area_id
        if entity_area_id is None and entity.device_id:
            device = device_registry.async_get(entity.device_id)
            entity_area_id = device.area_id if device else None
        if entity_area_id == area_id:
            entity_ids.add(entity.entity_id)
    return entity_ids


def _area_include_entities(
    area_entities: set[str] | None,
    domains: str | list[str],
    current_values: str | list[str] | None = None,
) -> list[str] | None:
    """Schränkt einen EntitySelector auf die dem gewählten Bereich
    zugeordneten Entitäten der passenden Domain(s) ein - liefert None (=
    keine Einschränkung, alle Entitäten wie bisher wählbar), falls kein
    Bereich gewählt wurde oder der Bereich keine passende Entität enthält.
    Ohne diesen Fallback könnte ein Raum, dessen Sensoren (noch) keinem
    HA-Bereich zugeordnet sind, plötzlich gar keine Auswahl mehr anbieten.

    `current_values` (der/die aktuell für dieses Feld gespeicherte(n)
    Wert(e)) wird der erlaubten Liste immer zusätzlich hinzugefügt, auch
    falls die Entität (mehr) nicht dem Bereich zugeordnet ist - z. B. weil
    sie nachträglich in Home Assistant einem anderen Bereich zugewiesen
    wurde, oder der Raum-Bereich selbst geändert wurde. Ohne das würde
    schon das bloße erneute Anzeigen des Formulars mit einem
    "value must be one of [...]"-Validierungsfehler fehlschlagen, da der
    per `_entity_marker()` vorbelegte Wert nicht mehr in der Auswahlliste
    steckt - unabhängig davon, ob der Nutzer dieses Feld überhaupt ändern
    wollte. Der Raum bliebe dadurch dauerhaft unspeicherbar, bis der Wert
    von Hand (z. B. über die YAML-Konfiguration) entfernt wird."""
    extra = (
        [current_values]
        if isinstance(current_values, str)
        else list(current_values or [])
    )
    extra = [e for e in extra if e]
    if area_entities is None:
        # Kein Bereich gewählt - keine Einschränkung, unabhängig von extra.
        return None
    allowed_domains = (domains,) if isinstance(domains, str) else tuple(domains)
    filtered = [
        entity_id
        for entity_id in area_entities
        if entity_id.split(".", 1)[0] in allowed_domains
    ]
    combined = list(dict.fromkeys(filtered + extra))
    return combined or None


def _build_area_schema() -> vol.Schema:
    """Erster Schritt beim Anlegen eines neuen Raums: HA-Bereich wählen
    (optional). Dient ausschließlich dazu, im zweiten Schritt (Formular aus
    _build_room_schema) den Raumnamen vorzubelegen und die Sensor-/
    Geräte-Auswahllisten auf die dem Bereich zugeordneten Entitäten
    einzuschränken."""
    return vol.Schema({vol.Optional(CONF_AREA_ID): selector.AreaSelector()})


def _room_hidden_keys(defaults: dict | None) -> set[str]:
    """Raum-Felder, die im Formular nicht angezeigt werden (Lektion 175):
    individuelle Zeitplan-Startzeiten und feste Vorheizzeit nur, wenn im Raum
    ein Wert gespeichert ist (sonst genügen Raumtyp/Heizungsart), die eigene
    Heizungs-Entität nicht, solange die Temperaturquelle als Heizung dient
    (dann wird sie ignoriert). Gespeicherte Werte bleiben erhalten - das
    Löschen geleerter Felder gilt nur für angezeigte Felder."""
    defaults = defaults or {}
    hidden: set[str] = set()
    if not any(defaults.get(k) for k in _HEATING_TIME_FIELD_KEYS):
        hidden.update(_HEATING_TIME_FIELD_KEYS)
    if not defaults.get(CONF_HEATING_PREHEAT_MINUTES):
        hidden.add(CONF_HEATING_PREHEAT_MINUTES)
    if defaults.get(CONF_HEATING_USE_TEMP_SOURCE, False):
        hidden.add(CONF_HEATING_ENTITY)
    return hidden


def _build_room_schema(
    defaults: dict | None = None,
    area_entities: set[str] | None = None,
    show_area_selector: bool = False,
    hass=None,
) -> vol.Schema:
    """Formular für einen Raum: Raumname, danach sechs Abschnitte (alle
    standardmäßig eingeklappt) - 'Sensoren', 'Fenster & Lüften',
    'Luftentfeuchter, Klima & Dusche', 'Heizung', 'Heizungs-Zeitplan',
    'Benachrichtigungen'. Dieselbe Gliederung (plus 'Benachrichtigungstexte',
    nur global) verwendet _build_global_edit_schema(), sodass jede
    Einstellung in beiden Formularen im gleichen Abschnitt steht.

    Eine climate-Entität kann Temperatur-Quelle UND Heizungs-Gerät sein (siehe
    CONF_HEATING_USE_TEMP_SOURCE) - die Quelle steht in 'Sensoren', die
    Wiederverwendung als Heizung direkt bei den Heizungs-Feldern.

    Im Abschnitt 'Benachrichtigungen' aktiviert eine Checkbox die App-
    Benachrichtigung; das zugehörige Feld steht direkt darunter im selben
    Abschnitt (Home-Assistant-Formulare können Felder nicht abhängig von
    einer Checkbox ein-/ausblenden - es ist daher immer sichtbar, wird aber
    nur ausgewertet, wenn die Checkbox aktiviert ist). Sprachausgabe hat
    keine eigene Checkbox - sie ist aktiv, sobald mindestens ein
    Lautsprecher ausgewählt ist. Die Anwesenheits-Entitäten für die
    Heizungs-Pausierung (CONF_HEATING_PRESENCE_ENTITIES) gehören dagegen
    zum Abschnitt 'Heizung'.

    Die Zahlen-/Zeit-/Ja-Nein-Felder sind echt optional (Überschreibungen):
    leer gelassen wird der Wert aus den allgemeinen Einstellungen übernommen
    (siehe Eintrag "Smart Climate Optionen").

    `defaults` wird sowohl beim Neuanlegen (leer/teilweise befüllt nach
    einem Formularfehler) als auch beim nachträglichen Bearbeiten eines
    bestehenden Eintrags (vollständig mit den aktuellen Werten) genutzt.

    `area_entities` (falls angegeben) schränkt die Sensor-/Geräte-
    Auswahllisten auf die einem HA-Bereich zugeordneten Entitäten ein
    (siehe _entities_for_area/_area_include_entities) - Domains ohne
    passende Entität im Bereich bleiben unbeschränkt.

    `show_area_selector` zeigt zusätzlich ein Feld zur (Neu-)Auswahl des
    HA-Bereichs an - beim Neuanlegen (Options-Flow: async_step_room) NICHT
    nötig, da der Bereich dort bereits in einem eigenen ersten Schritt
    gewählt wurde; beim Bearbeiten (Options-Flow) dagegen schon, da es dort
    keinen eigenen ersten Schritt gibt.
    """
    defaults = defaults or {}
    area_marker, area_sel = None, None
    if show_area_selector:
        current_area = defaults.get(CONF_AREA_ID)
        area_marker = (
            vol.Optional(CONF_AREA_ID, default=current_area)
            if current_area
            else vol.Optional(CONF_AREA_ID)
        )
        area_sel = selector.AreaSelector()

    temp_open_marker, temp_open_sel = _override_selector(CONF_TEMP_THRESHOLD_OPEN, defaults)
    temp_close_marker, temp_close_sel = _override_selector(CONF_TEMP_THRESHOLD_CLOSE, defaults)
    hum_open_marker, hum_open_sel = _override_selector(CONF_HUMIDITY_THRESHOLD_OPEN, defaults)
    hum_close_marker, hum_close_sel = _override_selector(CONF_HUMIDITY_THRESHOLD_CLOSE, defaults)
    co2_open_marker, co2_open_sel = _override_selector(CONF_CO2_THRESHOLD_OPEN, defaults)
    co2_close_marker, co2_close_sel = _override_selector(CONF_CO2_THRESHOLD_CLOSE, defaults)
    margin_marker, margin_sel = _override_selector(CONF_TEMP_MARGIN, defaults)
    frost_marker, frost_sel = _override_selector(CONF_FROST_PROTECTION_TEMP, defaults)
    frost_debounce_marker, frost_debounce_sel = _override_selector(
        CONF_FROST_DEBOUNCE_MINUTES, defaults
    )
    heat_marker, heat_sel = _override_selector(CONF_HEAT_PROTECTION_TEMP, defaults)
    winter_marker, winter_sel = _override_selector(CONF_WINTER_OUTDOOR_THRESHOLD, defaults)
    duration_marker, duration_sel = _override_selector(CONF_MAX_OPEN_DURATION_WINTER, defaults)
    reminder_marker, reminder_sel = _override_selector(CONF_REMINDER_INTERVAL, defaults)
    power_marker, power_sel = _override_selector(CONF_MIN_SURPLUS_POWER, defaults)
    extreme_hum_marker, extreme_hum_sel = _override_selector(
        CONF_DEHUMIDIFIER_EXTREME_HUMIDITY, defaults
    )
    grace_marker, grace_sel = _override_selector(CONF_POWER_GRACE_PERIOD, defaults)
    max_runtime_marker, max_runtime_sel = _override_selector(
        CONF_DEVICE_MAX_RUNTIME_MINUTES, defaults
    )
    max_runtime_high_marker, max_runtime_high_sel = _override_selector(
        CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES, defaults
    )
    max_runtime_cooldown_marker, max_runtime_cooldown_sel = _override_selector(
        CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES, defaults
    )
    priority_marker, priority_sel = _tri_state_bool_selector(
        CONF_HUMIDITY_PRIORITY_OVER_DURATION,
        defaults,
        yes_label="Ja – Luftfeuchtigkeit/CO2 haben Vorrang",
        no_label="Nein – Winter-Höchstdauer hat Vorrang",
    )
    shower_threshold_marker, shower_threshold_sel = _override_selector(
        CONF_SHOWER_RISE_THRESHOLD, defaults
    )
    tts_volume_marker, tts_volume_sel = _override_selector(CONF_TTS_VOLUME, defaults)
    shower_max_marker, shower_max_sel = _override_selector(
        CONF_SHOWER_MAX_DURATION, defaults
    )
    # Globales Heizungssystem "Preset-System" (KNX, Lektion 138): Temperaturen,
    # Heizschwelle und Preset-Namen entfallen im Formular (gespeicherte Werte
    # bleiben unberührt, siehe Lektion 26/27).
    preset_system = (
        hass is not None
        and _global_config(hass).get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
        == HEATING_SYSTEM_PRESET
    )
    heating_threshold_marker, heating_threshold_sel = _override_selector(
        CONF_HEATING_THRESHOLD_TEMP, defaults
    )
    heating_comfort_marker, heating_comfort_sel = _override_selector(
        CONF_HEATING_COMFORT_TEMP, defaults
    )
    heating_standby_marker, heating_standby_sel = _override_selector(
        CONF_HEATING_STANDBY_TEMP, defaults
    )
    heating_night_marker, heating_night_sel = _override_selector(
        CONF_HEATING_NIGHT_TEMP, defaults
    )
    heating_schedule_marker, heating_schedule_sel = _tri_state_bool_selector(
        CONF_HEATING_SCHEDULE_ENABLED,
        defaults,
        yes_label="Ja – Zeitfenster erzwingen den Sollwert",
        no_label="Nein – reine Schwellenwert-Logik",
    )
    heating_auto_light_marker, heating_auto_light_sel = _tri_state_bool_selector(
        CONF_HEATING_AUTO_LIGHT,
        defaults,
        yes_label="Ja – Hauptbeleuchtung als Auslöser",
        no_label="Nein – nicht verwenden",
    )
    heating_free_day_marker, heating_free_day_sel = _tri_state_bool_selector(
        CONF_HEATING_FREE_DAY_ENABLED,
        defaults,
        yes_label="Ja – Sensor kann Comfort sperren (nur Standby)",
        no_label="Nein – Sensor nicht berücksichtigen",
    )
    hidden_keys = _room_hidden_keys(defaults)
    time_field_markers = {
        key: _time_override_selector(key, defaults)
        for key in _HEATING_TIME_FIELD_KEYS
        if key not in hidden_keys
    }
    tts_quiet_hours_marker, tts_quiet_hours_sel = _tri_state_bool_selector(
        CONF_TTS_QUIET_HOURS_ENABLED, defaults, yes_label="Ja", no_label="Nein"
    )
    tts_quiet_start_marker, tts_quiet_start_sel = _time_override_selector(
        CONF_TTS_QUIET_START, defaults
    )
    tts_quiet_end_marker, tts_quiet_end_sel = _time_override_selector(
        CONF_TTS_QUIET_END, defaults
    )

    # App-Push und persistente Benachrichtigung sind überschreibbare
    # Raum-Einstellungen: leer gelassen gilt die globale Einstellung aus
    # "Smart Climate Optionen" (siehe _tri_state_bool_selector).
    # Sprachausgabe hat keinen eigenen Schalter mehr - sie ist aktiv, sobald
    # unten mindestens ein Lautsprecher ausgewählt ist.
    mobile_marker, mobile_sel = _tri_state_bool_selector(
        CONF_MOBILE_ENABLED, defaults, yes_label="Ja", no_label="Nein"
    )
    persistent_marker, persistent_sel = _tri_state_bool_selector(
        CONF_PERSISTENT_ENABLED, defaults, yes_label="Ja", no_label="Nein"
    )

    fields: dict = {}
    if show_area_selector:
        fields[area_marker] = area_sel
    fields[vol.Required(CONF_ROOM_NAME, default=defaults.get(CONF_ROOM_NAME, ""))] = str

    temp_source_include = _area_include_entities(
        area_entities, TEMP_SOURCE_DOMAINS, defaults.get(CONF_TEMP_SOURCE_ENTITY)
    )
    sensor_include = _area_include_entities(
        area_entities,
        "sensor",
        [defaults.get(CONF_HUMIDITY_ENTITY), defaults.get(CONF_CO2_ENTITY)],
    )
    shower_temp_include = _area_include_entities(
        area_entities,
        TEMP_SOURCE_DOMAINS,
        defaults.get(CONF_SHOWER_TEMPERATURE_ENTITY),
    )
    window_include = _area_include_entities(
        area_entities,
        "binary_sensor",
        [
            defaults.get(CONF_WINDOW_ENTITY),
            defaults.get(CONF_DEHUMIDIFIER_TANK_FULL_ENTITY),
            defaults.get(CONF_HEATING_WINDOW_ENTITY),
        ],
    )
    shutter_include = _area_include_entities(
        area_entities, SHUTTER_DOMAINS, defaults.get(CONF_SHUTTER_ENTITY)
    )
    dehumidifier_include = _area_include_entities(
        area_entities, DEHUMIDIFIER_DOMAINS, defaults.get(CONF_DEHUMIDIFIER_ENTITY)
    )
    ac_include = _area_include_entities(
        area_entities, AC_DOMAINS, defaults.get(CONF_AC_ENTITY)
    )
    heating_include = _area_include_entities(
        area_entities, HEATING_DOMAINS, defaults.get(CONF_HEATING_ENTITY)
    )
    trigger_include = _area_include_entities(
        area_entities,
        TRIGGER_AREA_DOMAINS,
        defaults.get(CONF_HEATING_TRIGGER_ENTITY),
    )
    if trigger_include is not None:
        # Personen sind nicht bereichsgebunden und bleiben immer wählbar.
        trigger_include = list(
            dict.fromkeys(
                trigger_include
                + (list(hass.states.async_entity_ids("person")) if hass else [])
            )
        )

    usage_include = _area_include_entities(
        area_entities, USAGE_DOMAINS, defaults.get(CONF_USAGE_ENTITIES)
    )
    usage_learning_marker, usage_learning_sel = _tri_state_bool_selector(
        CONF_USAGE_LEARNING_ENABLED,
        defaults,
        yes_label="Ja – Gelerntes steuert die Heizung",
        no_label="Nein – nur lernen und anzeigen",
    )

    # Für die vier Preset-Auswahlfelder unten: die tatsächlich konfigurierte
    # Heizungs-Entität live auflösen (analog zu binary_sensor.py:
    # _get_heating_entity_id() - hier ohne Entitäts-Instanz, daher separat
    # nachgebildet) und deren gemeldete preset_modes als Dropdown-Optionen
    # lesen. Ohne hass (sollte in der Praxis nicht vorkommen) oder ohne
    # (noch) gewählte/erreichbare Heizungs-Entität bleibt die Liste leer -
    # die Felder bleiben dann frei editierbar (custom_value), nur ohne
    # Dropdown-Vorschläge.
    if defaults.get(CONF_HEATING_USE_TEMP_SOURCE, False):
        _heating_entity_for_presets = defaults.get(CONF_TEMP_SOURCE_ENTITY)
        if _heating_entity_for_presets and _heating_entity_for_presets.split(".")[0] != "climate":
            _heating_entity_for_presets = None
    else:
        _heating_entity_for_presets = defaults.get(CONF_HEATING_ENTITY)
    available_heating_presets: list[str] = []
    if hass is not None and _heating_entity_for_presets:
        heating_state = hass.states.get(_heating_entity_for_presets)
        if heating_state is not None:
            available_heating_presets = list(
                heating_state.attributes.get("preset_modes") or []
            )
    heating_use_preset_marker, heating_use_preset_sel = _tri_state_bool_selector(
        CONF_HEATING_USE_PRESET_MODE,
        defaults,
        yes_label="Ja – Presets steuern/anzeigen, sofern vom Gerät unterstützt",
        no_label="Nein – ausschließlich über Zahlen-Sollwert",
    )
    heating_preset_comfort_marker, heating_preset_comfort_sel = _heating_preset_selector(
        CONF_HEATING_PRESET_COMFORT, defaults, available_heating_presets
    )
    heating_preset_standby_marker, heating_preset_standby_sel = _heating_preset_selector(
        CONF_HEATING_PRESET_STANDBY, defaults, available_heating_presets
    )
    heating_preset_night_marker, heating_preset_night_sel = _heating_preset_selector(
        CONF_HEATING_PRESET_NIGHT, defaults, available_heating_presets
    )
    (
        heating_preset_building_protection_marker,
        heating_preset_building_protection_sel,
    ) = _heating_preset_selector(
        CONF_HEATING_PRESET_BUILDING_PROTECTION, defaults, available_heating_presets
    )

    sonos_include = _area_include_entities(
        area_entities, "media_player", defaults.get(CONF_SONOS_ENTITY)
    )
    light_include = _area_include_entities(
        area_entities, "light", defaults.get(CONF_TTS_LIGHT_ENTITY)
    )

    fields[vol.Required(SECTION_SENSORS)] = section(
        vol.Schema(
            {
                _entity_marker(
                    CONF_TEMP_SOURCE_ENTITY, defaults
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=TEMP_SOURCE_DOMAINS,
                        **(
                            {"include_entities": temp_source_include}
                            if temp_source_include
                            else {}
                        ),
                    )
                ),
                vol.Optional(
                    CONF_TEMP_ATTRIBUTE,
                    default=defaults.get(
                        CONF_TEMP_ATTRIBUTE, DEFAULT_TEMP_ATTRIBUTE
                    ),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=COMMON_TEMP_ATTRIBUTES,
                        custom_value=True,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                _entity_marker(
                    CONF_HUMIDITY_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="sensor",
                        **({"include_entities": sensor_include} if sensor_include else {}),
                    )
                ),
                _entity_marker(
                    CONF_CO2_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="sensor",
                        **({"include_entities": sensor_include} if sensor_include else {}),
                    )
                ),
            }
        ),
        {"collapsed": True},
    )

    fields[vol.Required(SECTION_VENTILATION)] = section(
        vol.Schema(
            {
                _entity_marker(
                    CONF_WINDOW_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="binary_sensor",
                        **({"include_entities": window_include} if window_include else {}),
                    )
                ),
                vol.Optional(
                    CONF_NO_WINDOW, default=defaults.get(CONF_NO_WINDOW, False)
                ): selector.BooleanSelector(),
                _entity_marker(
                    CONF_SHUTTER_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=SHUTTER_DOMAINS,
                        **(
                            {"include_entities": shutter_include}
                            if shutter_include
                            else {}
                        ),
                    )
                ),
                vol.Optional(
                    CONF_DISABLE_CLOSE_RECOMMENDATION,
                    default=defaults.get(CONF_DISABLE_CLOSE_RECOMMENDATION, False),
                ): selector.BooleanSelector(),
                temp_open_marker: temp_open_sel,
                temp_close_marker: temp_close_sel,
                hum_open_marker: hum_open_sel,
                hum_close_marker: hum_close_sel,
                co2_open_marker: co2_open_sel,
                co2_close_marker: co2_close_sel,
                frost_marker: frost_sel,
                heat_marker: heat_sel,
                winter_marker: winter_sel,
                duration_marker: duration_sel,
                margin_marker: margin_sel,
                frost_debounce_marker: frost_debounce_sel,
                priority_marker: priority_sel,
            }
        ),
        {"collapsed": True},
    )

    fields[vol.Required(SECTION_DEVICES)] = section(
        vol.Schema(
            {
                _entity_marker(
                    CONF_DEHUMIDIFIER_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=DEHUMIDIFIER_DOMAINS,
                        **(
                            {"include_entities": dehumidifier_include}
                            if dehumidifier_include
                            else {}
                        ),
                    )
                ),
                _entity_marker(
                    CONF_DEHUMIDIFIER_TANK_FULL_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="binary_sensor",
                        **({"include_entities": window_include} if window_include else {}),
                    )
                ),
                vol.Optional(
                    CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
                    default=defaults.get(
                        CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
                        DEFAULT_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED,
                    ),
                ): selector.BooleanSelector(),
                _entity_marker(
                    CONF_AC_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=AC_DOMAINS,
                        **({"include_entities": ac_include} if ac_include else {}),
                    )
                ),
                vol.Optional(
                    CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
                    default=defaults.get(
                        CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
                        DEFAULT_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED,
                    ),
                ): selector.BooleanSelector(),
                power_marker: power_sel,
                extreme_hum_marker: extreme_hum_sel,
                grace_marker: grace_sel,
                max_runtime_marker: max_runtime_sel,
                max_runtime_high_marker: max_runtime_high_sel,
                max_runtime_cooldown_marker: max_runtime_cooldown_sel,
                vol.Optional(
                    CONF_SHOWER_DETECTION_ENABLED,
                    default=defaults.get(
                        CONF_SHOWER_DETECTION_ENABLED, DEFAULT_SHOWER_DETECTION_ENABLED
                    ),
                ): selector.BooleanSelector(),
                _entity_marker(
                    CONF_SHOWER_TEMPERATURE_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=TEMP_SOURCE_DOMAINS,
                        **(
                            {"include_entities": shower_temp_include}
                            if shower_temp_include
                            else {}
                        ),
                    )
                ),
                shower_threshold_marker: shower_threshold_sel,
                shower_max_marker: shower_max_sel,
            }
        ),
        {"collapsed": True},
    )

    fields[vol.Required(SECTION_HEATING)] = section(
        vol.Schema(
            {
                (
                    vol.Required(CONF_ROOM_TYPE, default=defaults[CONF_ROOM_TYPE])
                    if defaults.get(CONF_ROOM_TYPE) in ROOM_TYPE_LABELS
                    else vol.Required(CONF_ROOM_TYPE)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            {"value": k, "label": v}
                            for k, v in ROOM_TYPE_LABELS.items()
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_HEATING_TYPE,
                    description={
                        "suggested_value": defaults.get(CONF_HEATING_TYPE)
                        or HEATING_TYPE_NONE
                    },
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[{"value": HEATING_TYPE_NONE, "label": "Keine Angabe"}]
                        + [
                            {"value": k, "label": v}
                            for k, v in HEATING_TYPE_LABELS.items()
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                **(
                    {}
                    if CONF_HEATING_PREHEAT_MINUTES in hidden_keys
                    else {
                        vol.Optional(
                            CONF_HEATING_PREHEAT_MINUTES,
                            description={
                                "suggested_value": defaults.get(
                                    CONF_HEATING_PREHEAT_MINUTES
                                )
                            },
                        ): selector.NumberSelector(
                            selector.NumberSelectorConfig(
                                mode=selector.NumberSelectorMode.BOX,
                                min=0, max=360, step=5, unit_of_measurement="min",
                            )
                        )
                    }
                ),
                vol.Optional(
                    CONF_HEATING_PREHEAT_AUTO,
                    default=defaults.get(
                        CONF_HEATING_PREHEAT_AUTO, DEFAULT_HEATING_PREHEAT_AUTO
                    ),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_HEATING_USE_TEMP_SOURCE,
                    default=defaults.get(CONF_HEATING_USE_TEMP_SOURCE, False),
                ): selector.BooleanSelector(),
                **(
                    {}
                    if CONF_HEATING_ENTITY in hidden_keys
                    else {
                        _entity_marker(
                            CONF_HEATING_ENTITY, defaults, required=False
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(
                                domain=HEATING_DOMAINS,
                                **(
                                    {"include_entities": heating_include}
                                    if heating_include
                                    else {}
                                ),
                            )
                        )
                    }
                ),
                **(
                    {}
                    if preset_system
                    else {
                        heating_use_preset_marker: heating_use_preset_sel,
                        heating_preset_comfort_marker: heating_preset_comfort_sel,
                        heating_preset_standby_marker: heating_preset_standby_sel,
                        heating_preset_night_marker: heating_preset_night_sel,
                        heating_preset_building_protection_marker: heating_preset_building_protection_sel,
                    }
                ),
                vol.Optional(
                    CONF_HEATING_IGNORE_WINDOW,
                    default=defaults.get(CONF_HEATING_IGNORE_WINDOW, False),
                ): selector.BooleanSelector(),
                _entity_marker(
                    CONF_HEATING_WINDOW_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="binary_sensor",
                        **(
                            {"include_entities": window_include}
                            if window_include
                            else {}
                        ),
                    )
                ),
                _entity_marker(
                    CONF_HEATING_PRESENCE_ENTITIES, defaults, required=False, multiple=True
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="person",
                        multiple=True,
                    )
                ),
                heating_free_day_marker: heating_free_day_sel,
                **(
                    {}
                    if preset_system
                    else {
                        heating_threshold_marker: heating_threshold_sel,
                        heating_comfort_marker: heating_comfort_sel,
                        heating_standby_marker: heating_standby_sel,
                        heating_night_marker: heating_night_sel,
                    }
                ),
            }
        ),
        {"collapsed": True},
    )

    fields[vol.Required(SECTION_HEATING_SCHEDULE)] = section(
        vol.Schema(
            {
                heating_schedule_marker: heating_schedule_sel,
                heating_auto_light_marker: heating_auto_light_sel,
                _entity_marker(
                    CONF_HEATING_TRIGGER_ENTITY, defaults, required=False, multiple=True
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=TRIGGER_DOMAINS,
                        multiple=True,
                        include_entities=trigger_include,
                    )
                ),
                vol.Optional(
                    CONF_HEATING_TRIGGER_REQUIRE_ALL,
                    default=defaults.get(CONF_HEATING_TRIGGER_REQUIRE_ALL, False),
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_HEATING_TRIGGER_PROFILE,
                    default=defaults.get(
                        CONF_HEATING_TRIGGER_PROFILE, DEFAULT_HEATING_TRIGGER_PROFILE
                    ),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            {"value": "comfort", "label": "Comfort"},
                            {"value": "standby", "label": "Standby"},
                            {"value": "night", "label": "Nacht"},
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_HEATING_TRIGGER_ON_DELAY_MINUTES,
                    default=defaults.get(
                        CONF_HEATING_TRIGGER_ON_DELAY_MINUTES,
                        DEFAULT_HEATING_TRIGGER_ON_DELAY_MINUTES,
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        mode=selector.NumberSelectorMode.BOX,
                        min=0, max=240, step=1, unit_of_measurement="min",
                    )
                ),
                vol.Optional(
                    CONF_HEATING_TRIGGER_HOLD_MINUTES,
                    default=defaults.get(
                        CONF_HEATING_TRIGGER_HOLD_MINUTES,
                        DEFAULT_HEATING_TRIGGER_HOLD_MINUTES,
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        mode=selector.NumberSelectorMode.BOX,
                        min=0, max=720, step=1, unit_of_measurement="min",
                    )
                ),
                _entity_marker(
                    CONF_USAGE_ENTITIES, defaults, required=False, multiple=True
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=USAGE_DOMAINS,
                        multiple=True,
                        **({"include_entities": usage_include} if usage_include else {}),
                    )
                ),
                usage_learning_marker: usage_learning_sel,
                **{
                    marker: sel
                    for marker, sel in time_field_markers.values()
                },
            }
        ),
        {"collapsed": True},
    )

    fields[vol.Required(SECTION_NOTIFY)] = section(
        vol.Schema(
            {
                _entity_marker(
                    CONF_SONOS_ENTITY, defaults, required=False, multiple=True
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="media_player",
                        multiple=True,
                        **({"include_entities": sonos_include} if sonos_include else {}),
                    )
                ),
                _entity_marker(
                    CONF_TTS_LIGHT_ENTITY, defaults, required=False
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain="light",
                        **({"include_entities": light_include} if light_include else {}),
                    )
                ),
                tts_volume_marker: tts_volume_sel,
                tts_quiet_hours_marker: tts_quiet_hours_sel,
                tts_quiet_start_marker: tts_quiet_start_sel,
                tts_quiet_end_marker: tts_quiet_end_sel,
                mobile_marker: mobile_sel,
                vol.Optional(
                    CONF_MOBILE_TARGETS, default=defaults.get(CONF_MOBILE_TARGETS) or []
                ): selector.ObjectSelector(
                    selector.ObjectSelectorConfig(
                        multiple=True,
                        label_field=CONF_MOBILE_NOTIFY_ENTITY,
                        description_field=CONF_PRESENCE_ENTITY,
                        fields={
                            CONF_MOBILE_NOTIFY_ENTITY: {
                                "label": "Notify-Entität",
                                "required": True,
                                "selector": selector.EntitySelector(
                                    selector.EntitySelectorConfig(
                                        domain="notify", integration="mobile_app"
                                    )
                                ),
                            },
                            CONF_PRESENCE_ENTITY: {
                                "label": "Anwesenheits-Entität (optional)",
                                "required": False,
                                "selector": selector.EntitySelector(
                                    selector.EntitySelectorConfig(
                                        domain="person"
                                    )
                                ),
                            },
                        },
                    )
                ),
                persistent_marker: persistent_sel,
                reminder_marker: reminder_sel,
            }
        ),
        {"collapsed": True},
    )

    return vol.Schema(fields)


def _dash_select(options: tuple[str, ...], labels: dict):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[{"value": o, "label": labels[o]} for o in options],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _dash_number(min_v: float, max_v: float, unit: str):
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            mode=selector.NumberSelectorMode.BOX,
            min=min_v,
            max=max_v,
            step=1,
            unit_of_measurement=unit,
        )
    )


def _build_dashboard_section(defaults: dict) -> dict:
    """Felder des Abschnitts "Dashboard-Darstellung" (nur globale
    Einstellungen, siehe dashboard.py)."""
    side_labels = {"left": "links", "right": "rechts"}
    extra_labels = {
        "humidity": "Absolute Luftfeuchtigkeit",
        "relative": "Relative Luftfeuchtigkeit",
        "co2": "CO2",
        "dewpoint": "Taupunkt",
        "off": "Aus",
    }
    fields: dict = {
        vol.Required(
            CONF_DASH_TINT, default=defaults.get(CONF_DASH_TINT, DEFAULT_DASH_TINT)
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_HEAT_BAR,
            default=defaults.get(CONF_DASH_HEAT_BAR, DEFAULT_DASH_HEAT_BAR),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_HEAT_CORNERS,
            default=defaults.get(CONF_DASH_HEAT_CORNERS, DEFAULT_DASH_HEAT_CORNERS),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_HEAT_RADIUS,
            default=defaults.get(CONF_DASH_HEAT_RADIUS, DEFAULT_DASH_HEAT_RADIUS),
        ): _dash_number(0, 40, "px"),
        vol.Required(
            CONF_DASH_HEAT_SIDE,
            default=defaults.get(CONF_DASH_HEAT_SIDE, DEFAULT_DASH_HEAT_SIDE),
        ): _dash_select(DASH_SIDE_OPTIONS, side_labels),
        vol.Required(
            CONF_DASH_COVER_BAR,
            default=defaults.get(CONF_DASH_COVER_BAR, DEFAULT_DASH_COVER_BAR),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_COVER_CORNERS,
            default=defaults.get(CONF_DASH_COVER_CORNERS, DEFAULT_DASH_COVER_CORNERS),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_COVER_SIDE,
            default=defaults.get(CONF_DASH_COVER_SIDE, DEFAULT_DASH_COVER_SIDE),
        ): _dash_select(DASH_SIDE_OPTIONS, side_labels),
        vol.Required(
            CONF_DASH_EXTRA_1,
            default=defaults.get(CONF_DASH_EXTRA_1, DEFAULT_DASH_EXTRA_1),
        ): _dash_select(DASH_EXTRA_OPTIONS, extra_labels),
        vol.Required(
            CONF_DASH_EXTRA_2,
            default=defaults.get(CONF_DASH_EXTRA_2, DEFAULT_DASH_EXTRA_2),
        ): _dash_select(DASH_EXTRA_OPTIONS, extra_labels),
        vol.Required(
            CONF_DASH_TEMP_TIME,
            default=defaults.get(CONF_DASH_TEMP_TIME, DEFAULT_DASH_TEMP_TIME),
        ): _dash_number(1, 30, "s"),
        vol.Required(
            CONF_DASH_EXTRA_TIME,
            default=defaults.get(CONF_DASH_EXTRA_TIME, DEFAULT_DASH_EXTRA_TIME),
        ): _dash_number(1, 15, "s"),
        vol.Required(
            CONF_DASH_BAR_WIDTH,
            default=defaults.get(CONF_DASH_BAR_WIDTH, DEFAULT_DASH_BAR_WIDTH),
        ): _dash_number(2, 24, "px"),
        vol.Required(
            CONF_DASH_BORDER_WIDTH,
            default=defaults.get(CONF_DASH_BORDER_WIDTH, DEFAULT_DASH_BORDER_WIDTH),
        ): _dash_number(0, 6, "px"),
        vol.Required(
            CONF_DASH_LINE_HEIGHT,
            default=defaults.get(CONF_DASH_LINE_HEIGHT, DEFAULT_DASH_LINE_HEIGHT),
        ): _dash_number(20, 120, "px"),
        vol.Required(
            CONF_DASH_EXTRA_SIZE,
            default=defaults.get(CONF_DASH_EXTRA_SIZE, DEFAULT_DASH_EXTRA_SIZE),
        ): _dash_number(40, 150, "%"),
    }
    return fields


_WINDOW_FILL_LABELS = {
    "default": "Unverändert",
    "darkblue": "Dunkelblau",
    "nightblue": "Nachtblau",
    "anthracite": "Anthrazit",
    "lightblue": "Hellblau",
    "paleblue": "Sehr helles Blau",
    "iceblue": "Eisblau",
}


def _build_dashboard_button_section(defaults: dict) -> dict:
    """Felder des Abschnitts "Dashboard: Fenster-Button" (Signal am
    Fenster-Button der Bubble Card, siehe dashboard.py)."""
    window_labels = {
        "off": "Aus",
        "a": "A: Ring innen",
        "b": "B: Ring außen",
        "c": "C: Ring außen mit Lücke",
        "d": "D: Leuchten außen",
        "e": "E: Ring innen + Leuchten außen",
        "f": "F: Ring innen mit dunklem Abstand",
        "g": "G: Weicher Innenschein",
        "h": "H: Stärkerer Innenschein",
        "i": "I: Verlauf Rand zur Mitte",
        "j": "J: Dünner Ring + Innenschein",
        "k": "K: Verlauf von oben",
        "l": "L: Balken links",
        "m": "M: Balken rechts",
        "n": "N: Balken links und rechts",
        "o": "O: Obere Hälfte",
        "p": "P: Untere Hälfte",
        "q": "Q: Linke Hälfte",
        "r": "R: Rechte Hälfte",
        "s": "S: Balken oben",
        "t": "T: Balken unten",
        "u": "U: Ecke oben rechts",
        "v": "V: Balken an allen vier Seiten",
    }
    fields: dict = {
        vol.Required(
            CONF_DASH_WINDOW_SIGNAL,
            default=defaults.get(CONF_DASH_WINDOW_SIGNAL, DEFAULT_DASH_WINDOW_SIGNAL),
        ): _dash_select(DASH_WINDOW_SIGNAL_OPTIONS, window_labels),
        vol.Required(
            CONF_DASH_WINDOW_RING_WIDTH,
            default=defaults.get(
                CONF_DASH_WINDOW_RING_WIDTH, DEFAULT_DASH_WINDOW_RING_WIDTH
            ),
        ): _dash_number(1, 12, "px"),
        vol.Required(
            CONF_DASH_WINDOW_ICON_COLOR,
            default=defaults.get(
                CONF_DASH_WINDOW_ICON_COLOR, DEFAULT_DASH_WINDOW_ICON_COLOR
            ),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_DASH_WINDOW_FILL_ACTION,
            default=defaults.get(CONF_DASH_WINDOW_FILL_ACTION, DEFAULT_DASH_WINDOW_FILL),
        ): _dash_select(tuple(DASH_WINDOW_FILL_COLORS), _WINDOW_FILL_LABELS),
        vol.Required(
            CONF_DASH_WINDOW_FILL_NOTICE,
            default=defaults.get(CONF_DASH_WINDOW_FILL_NOTICE, DEFAULT_DASH_WINDOW_FILL),
        ): _dash_select(tuple(DASH_WINDOW_FILL_COLORS), _WINDOW_FILL_LABELS),
    }
    return fields


def _build_global_edit_schema(defaults: dict | None = None) -> vol.Schema:
    """Formular zum nachträglichen Bearbeiten der allgemeinen Einstellungen
    (Options-Flow): dieselben Abschnitte wie im Raum-Formular (siehe
    _build_room_schema) - 'Sensoren' (hier: Außen), 'Fenster & Lüften',
    'Luftentfeuchter, Klima & Dusche', 'Heizung', 'Heizungs-Zeitplan',
    'Benachrichtigungen' - plus 'Benachrichtigungstexte' (nur global, inkl. aller
    Textvorlagen). Der Name/Titel dieses Eintrags ist hier bewusst nicht
    änderbar (nicht notwendig)."""
    defaults = defaults or {}
    volume_marker, volume_sel = _threshold_selector(CONF_TTS_VOLUME, defaults)
    shower_max_marker, shower_max_sel = _threshold_selector(
        CONF_SHOWER_MAX_DURATION, defaults
    )
    power_marker, power_sel = _threshold_selector(CONF_MIN_SURPLUS_POWER, defaults)
    extreme_hum_marker, extreme_hum_sel = _threshold_selector(
        CONF_DEHUMIDIFIER_EXTREME_HUMIDITY, defaults
    )
    grace_marker, grace_sel = _threshold_selector(CONF_POWER_GRACE_PERIOD, defaults)
    max_runtime_marker, max_runtime_sel = _threshold_selector(
        CONF_DEVICE_MAX_RUNTIME_MINUTES, defaults
    )
    max_runtime_high_marker, max_runtime_high_sel = _threshold_selector(
        CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES, defaults
    )
    max_runtime_cooldown_marker, max_runtime_cooldown_sel = _threshold_selector(
        CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES, defaults
    )
    reminder_marker, reminder_sel = _threshold_selector(CONF_REMINDER_INTERVAL, defaults)
    # Wie volume_marker/power_marker/grace_marker: einzeln erzeugt statt über
    # _CORE_PARAMETER_KEYS, da sie in einem anderen Abschnitt bzw. in anderer
    # Reihenfolge stehen als die Schleife sie erzeugen würde.
    frost_debounce_marker, frost_debounce_sel = _threshold_selector(
        CONF_FROST_DEBOUNCE_MINUTES, defaults
    )
    margin_marker, margin_sel = _threshold_selector(CONF_TEMP_MARGIN, defaults)
    shower_threshold_marker, shower_threshold_sel = _threshold_selector(
        CONF_SHOWER_RISE_THRESHOLD, defaults
    )
    # Die vier Heizungs-Sollwertfelder stehen im Abschnitt "Heizung", daher
    # einzeln erzeugt statt über _CORE_PARAMETER_KEYS.
    heating_threshold_marker, heating_threshold_sel = _threshold_selector(
        CONF_HEATING_THRESHOLD_TEMP, defaults
    )

    ventilation_fields = {}
    for key in _CORE_PARAMETER_KEYS:
        marker, sel = _threshold_selector(key, defaults)
        ventilation_fields[marker] = sel
    ventilation_fields[margin_marker] = margin_sel
    ventilation_fields[frost_debounce_marker] = frost_debounce_sel
    ventilation_fields[
        vol.Required(
            CONF_HUMIDITY_PRIORITY_OVER_DURATION,
            default=defaults.get(
                CONF_HUMIDITY_PRIORITY_OVER_DURATION,
                DEFAULT_HUMIDITY_PRIORITY_OVER_DURATION,
            ),
        )
    ] = selector.BooleanSelector()

    preset_system = (
        defaults.get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
        == HEATING_SYSTEM_PRESET
    )
    heating_fields = {
        vol.Required(
            CONF_HEATING_SYSTEM,
            default=defaults.get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    {"value": k, "label": v} for k, v in HEATING_SYSTEM_LABELS.items()
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
    }
    if not preset_system:
        heating_fields[
            vol.Required(
                CONF_HEATING_USE_PRESET_MODE,
                default=defaults.get(
                    CONF_HEATING_USE_PRESET_MODE, DEFAULT_HEATING_USE_PRESET_MODE
                ),
            )
        ] = selector.BooleanSelector()
    # Dropdown als raumweiter Standard - anders als im Raum-Formular (siehe
    # _heating_preset_selector()) gibt es hier keine konkrete Entität, deren
    # preset_modes sich auslesen ließen (jeder Raum kann eine andere
    # Heizungs-Entität haben) - daher COMMON_HEATING_PRESET_MODES als feste
    # Vorschlagsliste statt eines reinen Freitextfelds, weiterhin über
    # custom_value frei editierbar.
    if not preset_system:
        for key in (
            CONF_HEATING_PRESET_COMFORT,
            CONF_HEATING_PRESET_STANDBY,
            CONF_HEATING_PRESET_NIGHT,
            CONF_HEATING_PRESET_BUILDING_PROTECTION,
        ):
            marker, field_selector = _heating_preset_selector(
                key, defaults, COMMON_HEATING_PRESET_MODES
            )
            heating_fields[marker] = field_selector
        heating_fields[heating_threshold_marker] = heating_threshold_sel
    heating_fields[
        _entity_marker(CONF_SUMMER_MODE_FORECAST_ENTITY, defaults, required=False)
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=SUMMER_MODE_FORECAST_DOMAINS)
    )
    heating_fields[
        _entity_marker(CONF_SUMMER_MODE_FORECAST_ATTRIBUTE, defaults, required=False)
    ] = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=COMMON_SUMMER_MODE_FORECAST_ATTRIBUTES,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    heating_fields[
        _entity_marker(CONF_SUMMER_MODE_SWITCH_ENTITY, defaults, required=False)
    ] = selector.EntitySelector(selector.EntitySelectorConfig(domain="switch"))
    summer_threshold_marker, summer_threshold_sel = _threshold_selector(
        CONF_SUMMER_MODE_THRESHOLD_TEMP, defaults
    )
    heating_fields[summer_threshold_marker] = summer_threshold_sel
    heating_fields[
        _entity_marker(CONF_HEATING_FREE_DAY_ENTITY, defaults, required=False)
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=FREE_DAY_DOMAINS)
    )
    heating_fields[
        vol.Required(
            CONF_HEATING_FREE_DAY_STATE,
            default=defaults.get(
                CONF_HEATING_FREE_DAY_STATE, DEFAULT_HEATING_FREE_DAY_STATE
            ),
        )
    ] = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(
                    value="on", label="An – Sensor an = Comfort erlaubt (Ferien-Sensor)"
                ),
                selector.SelectOptionDict(
                    value="off", label="Aus – Sensor aus = Comfort erlaubt (Werktag-Sensor)"
                ),
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    heating_fields[
        vol.Required(
            CONF_HEATING_FREE_DAY_ENABLED,
            default=defaults.get(
                CONF_HEATING_FREE_DAY_ENABLED, DEFAULT_HEATING_FREE_DAY_ENABLED
            ),
        )
    ] = selector.BooleanSelector()
    heating_fields[
        _entity_marker(CONF_HEATING_WORKDAY_ENTITY, defaults, required=False)
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=FREE_DAY_DOMAINS)
    )
    heating_fields[
        vol.Required(
            CONF_HEATING_WORKDAY_FREE_STATE,
            default=defaults.get(
                CONF_HEATING_WORKDAY_FREE_STATE, DEFAULT_HEATING_WORKDAY_FREE_STATE
            ),
        )
    ] = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(
                    value="off", label="Aus (üblich, z. B. Workday-Sensor)"
                ),
                selector.SelectOptionDict(
                    value="on", label="An (andersherum angelegter Sensor)"
                ),
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )

    schedule_fields = {
        vol.Required(
            CONF_HEATING_SCHEDULE_ENABLED,
            default=defaults.get(CONF_HEATING_SCHEDULE_ENABLED, False),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_USAGE_LEARNING_ENABLED,
            default=defaults.get(
                CONF_USAGE_LEARNING_ENABLED, DEFAULT_USAGE_LEARNING_ENABLED
            ),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_USAGE_THRESHOLD_PERCENT,
            default=defaults.get(
                CONF_USAGE_THRESHOLD_PERCENT, DEFAULT_USAGE_THRESHOLD_PERCENT
            ),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                mode=selector.NumberSelectorMode.BOX,
                min=10, max=90, step=5, unit_of_measurement="%",
            )
        ),
        vol.Required(
            CONF_USAGE_MIN_DAYS,
            default=defaults.get(CONF_USAGE_MIN_DAYS, DEFAULT_USAGE_MIN_DAYS),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                mode=selector.NumberSelectorMode.BOX,
                min=3, max=28, step=1, unit_of_measurement="Tage",
            )
        ),
    }
    # Die Startzeiten stehen seit 1.35.0 nur noch beim Raumtyp (und als
    # Raum-Override), nicht mehr global.

    tts_quiet_start_marker, tts_quiet_start_sel = _time_selector(
        CONF_TTS_QUIET_START, defaults
    )
    tts_quiet_end_marker, tts_quiet_end_sel = _time_selector(
        CONF_TTS_QUIET_END, defaults
    )

    return vol.Schema(
        {
            vol.Required(SECTION_SENSORS): section(
                vol.Schema(
                    {
                        _entity_marker(
                            CONF_OUTDOOR_TEMP_ENTITY, defaults, required=False
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="sensor")
                        ),
                        _entity_marker(
                            CONF_OUTDOOR_HUMIDITY_ENTITY, defaults, required=False
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="sensor")
                        ),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(SECTION_VENTILATION): section(
                vol.Schema(ventilation_fields), {"collapsed": True}
            ),
            vol.Required(SECTION_DEVICES): section(
                vol.Schema(
                    {
                        _entity_marker(
                            CONF_POWER_ENTITY, defaults, required=False
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="sensor")
                        ),
                        power_marker: power_sel,
                        extreme_hum_marker: extreme_hum_sel,
                        grace_marker: grace_sel,
                        max_runtime_marker: max_runtime_sel,
                        max_runtime_high_marker: max_runtime_high_sel,
                        max_runtime_cooldown_marker: max_runtime_cooldown_sel,
                        shower_threshold_marker: shower_threshold_sel,
                        shower_max_marker: shower_max_sel,
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(SECTION_HEATING): section(
                vol.Schema(heating_fields), {"collapsed": True}
            ),
            vol.Required(SECTION_HEATING_SCHEDULE): section(
                vol.Schema(schedule_fields), {"collapsed": True}
            ),
            vol.Required(SECTION_ROOM_TYPES): section(
                vol.Schema(
                    {
                        vol.Optional(
                            CONF_ROOM_TYPE_EDIT, default=ROOM_TYPE_NONE
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=[
                                    {"value": ROOM_TYPE_NONE, "label": "Keinen"},
                                    {
                                        "value": ROOM_TYPE_OVERVIEW,
                                        "label": "Übersicht anzeigen",
                                    },
                                ]
                                + [
                                    {"value": k, "label": v}
                                    for k, v in ROOM_TYPE_LABELS.items()
                                ],
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        ),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(SECTION_NOTIFY): section(
                vol.Schema(
                    {
                        _entity_marker(
                            CONF_TTS_ENTITY, defaults, required=False
                        ): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="tts")
                        ),
                        volume_marker: volume_sel,
                        vol.Required(
                            CONF_TTS_PLAYBACK_MODE,
                            default=defaults.get(
                                CONF_TTS_PLAYBACK_MODE, DEFAULT_TTS_PLAYBACK_MODE
                            ),
                        ): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=[
                                    selector.SelectOptionDict(
                                        value=TTS_PLAYBACK_MODE_OVERLAY,
                                        label="Vorhandene Wiedergabe überlagern",
                                    ),
                                    selector.SelectOptionDict(
                                        value=TTS_PLAYBACK_MODE_PAUSE,
                                        label="Vorhandene Wiedergabe pausieren",
                                    ),
                                ],
                                mode=selector.SelectSelectorMode.LIST,
                            )
                        ),
                        vol.Required(
                            CONF_TTS_QUIET_HOURS_ENABLED,
                            default=defaults.get(
                                CONF_TTS_QUIET_HOURS_ENABLED,
                                DEFAULT_TTS_QUIET_HOURS_ENABLED,
                            ),
                        ): selector.BooleanSelector(),
                        tts_quiet_start_marker: tts_quiet_start_sel,
                        tts_quiet_end_marker: tts_quiet_end_sel,
                        vol.Required(
                            CONF_MOBILE_ENABLED,
                            default=defaults.get(CONF_MOBILE_ENABLED, False),
                        ): selector.BooleanSelector(),
                        vol.Optional(
                            CONF_MOBILE_TARGETS,
                            default=defaults.get(CONF_MOBILE_TARGETS) or [],
                        ): selector.ObjectSelector(
                            selector.ObjectSelectorConfig(
                                multiple=True,
                                label_field=CONF_MOBILE_NOTIFY_ENTITY,
                                description_field=CONF_PRESENCE_ENTITY,
                                fields={
                                    CONF_MOBILE_NOTIFY_ENTITY: {
                                        "label": "Notify-Entität",
                                        "required": True,
                                        "selector": selector.EntitySelector(
                                            selector.EntitySelectorConfig(
                                                domain="notify",
                                                integration="mobile_app",
                                            )
                                        ),
                                    },
                                    CONF_PRESENCE_ENTITY: {
                                        "label": "Anwesenheits-Entität (optional)",
                                        "required": False,
                                        "selector": selector.EntitySelector(
                                            selector.EntitySelectorConfig(
                                                domain="person"
                                            )
                                        ),
                                    },
                                },
                            )
                        ),
                        vol.Required(
                            CONF_PERSISTENT_ENABLED,
                            default=defaults.get(CONF_PERSISTENT_ENABLED, False),
                        ): selector.BooleanSelector(),
                        reminder_marker: reminder_sel,
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(SECTION_DASHBOARD): section(
                vol.Schema(_build_dashboard_section(defaults)), {"collapsed": True}
            ),
            vol.Required(SECTION_DASHBOARD_BUTTON): section(
                vol.Schema(_build_dashboard_button_section(defaults)),
                {"collapsed": True},
            ),
            vol.Required(SECTION_MESSAGES): section(
                vol.Schema(
                    {
                        vol.Required(
                            CONF_MSG_OPEN_HUMIDITY,
                            default=defaults.get(
                                CONF_MSG_OPEN_HUMIDITY, DEFAULT_MSG_OPEN_HUMIDITY
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(
                                multiline=True, type=selector.TextSelectorType.TEXT
                            )
                        ),
                        vol.Required(
                            CONF_MSG_OPEN_CO2,
                            default=defaults.get(
                                CONF_MSG_OPEN_CO2, DEFAULT_MSG_OPEN_CO2
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_OPEN_TEMP,
                            default=defaults.get(
                                CONF_MSG_OPEN_TEMP, DEFAULT_MSG_OPEN_TEMP
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_DEFAULT,
                            default=defaults.get(
                                CONF_MSG_CLOSE_DEFAULT, DEFAULT_MSG_CLOSE_DEFAULT
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_HUMIDITY,
                            default=defaults.get(
                                CONF_MSG_CLOSE_HUMIDITY, DEFAULT_MSG_CLOSE_HUMIDITY
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_CO2,
                            default=defaults.get(
                                CONF_MSG_CLOSE_CO2, DEFAULT_MSG_CLOSE_CO2
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_FROST,
                            default=defaults.get(
                                CONF_MSG_CLOSE_FROST, DEFAULT_MSG_CLOSE_FROST
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_HEAT,
                            default=defaults.get(
                                CONF_MSG_CLOSE_HEAT, DEFAULT_MSG_CLOSE_HEAT
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_DURATION,
                            default=defaults.get(
                                CONF_MSG_CLOSE_DURATION, DEFAULT_MSG_CLOSE_DURATION
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_OUTDOOR_WARMER,
                            default=defaults.get(
                                CONF_MSG_CLOSE_OUTDOOR_WARMER,
                                DEFAULT_MSG_CLOSE_OUTDOOR_WARMER,
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_CLOSE_OUTDOOR_WETTER,
                            default=defaults.get(
                                CONF_MSG_CLOSE_OUTDOOR_WETTER,
                                DEFAULT_MSG_CLOSE_OUTDOOR_WETTER,
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_REMINDER,
                            default=defaults.get(
                                CONF_MSG_REMINDER, DEFAULT_MSG_REMINDER
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_TANK_FULL,
                            default=defaults.get(
                                CONF_MSG_TANK_FULL, DEFAULT_MSG_TANK_FULL
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_SHOWER_LONG,
                            default=defaults.get(
                                CONF_MSG_SHOWER_LONG, DEFAULT_MSG_SHOWER_LONG
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                        vol.Required(
                            CONF_MSG_DEVICE_WINDOW_CONFLICT,
                            default=defaults.get(
                                CONF_MSG_DEVICE_WINDOW_CONFLICT,
                                DEFAULT_MSG_DEVICE_WINDOW_CONFLICT,
                            ),
                        ): selector.TextSelector(
                            selector.TextSelectorConfig(multiline=True)
                        ),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(
                RESET_TO_DEFAULTS_KEY, default=False
            ): selector.BooleanSelector(),
        }
    )


def _validate_room_submission(defaults: dict) -> str | None:
    """Bereinigt die Benachrichtigungs-Zieleinträge. Gibt keinen Fehler mehr
    zurück, da jede der drei Methoden jetzt leer gelassen werden kann (=
    globale Einstellung aus "Smart Climate Optionen" gilt) - fehlende
    Ziel-Entitäten führen zur Laufzeit nur zu einem Log-Hinweis, nicht zu
    einem blockierenden Formularfehler. Innentemperatur wird bereits vom
    Formular selbst als Pflichtfeld erzwungen."""
    targets = defaults.get(CONF_MOBILE_TARGETS)
    if targets:
        defaults[CONF_MOBILE_TARGETS] = [
            t for t in targets if t.get(CONF_MOBILE_NOTIFY_ENTITY)
        ]
    return None


class SmartVentilationConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config Flow für Räume. Die allgemeinen Einstellungen ('Smart
    Climate Optionen') werden NICHT über diesen nutzergesteuerten Flow
    angelegt, sondern automatisch beim allerersten Start von Home Assistant
    (siehe __init__.py: async_setup) über async_step_import."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Erster Schritt: optional einen HA-Bereich wählen. Dient nur dazu,
        im zweiten Schritt (async_step_room) den Raumnamen vorzubelegen und
        die Sensor-/Geräte-Auswahllisten auf den Bereich einzuschränken -
        wird deshalb hier selbst noch nicht in den Config-Entry
        übernommen. Kein eigenes __init__ nötig - das Attribut wird hier
        beim ersten (einzigen) Aufruf dieses Schritts gesetzt, bevor
        async_step_room es liest."""
        if user_input is not None:
            self._area_id = user_input.get(CONF_AREA_ID) or None
            return await self.async_step_room()

        return self.async_show_form(
            step_id="user",
            data_schema=_build_area_schema(),
        )

    async def async_step_room(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}
        defaults: dict = {}
        area_id = getattr(self, "_area_id", None)

        if user_input is not None:
            defaults = _flatten_step_data(user_input)
            error = _validate_room_submission(defaults)

            if error:
                errors["base"] = error
            else:
                defaults[CONF_AREA_ID] = area_id
                unique_id = (
                    f"{defaults[CONF_ROOM_NAME]}_"
                    f"{defaults[CONF_TEMP_SOURCE_ENTITY]}"
                )
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=defaults[CONF_ROOM_NAME], data=defaults
                )
        elif area_id:
            area = ar.async_get(self.hass).async_get_area(area_id)
            if area is not None:
                defaults[CONF_ROOM_NAME] = area.name

        area_entities = _entities_for_area(self.hass, area_id)

        return self.async_show_form(
            step_id="room",
            data_schema=_build_room_schema(
                defaults, area_entities=area_entities, hass=self.hass
            ),
            errors=errors,
            description_placeholders=_room_override_placeholders(
                self.hass, defaults.get(CONF_ROOM_TYPE)
            ),
        )

    async def async_step_import(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Wird ausschließlich intern von __init__.py (async_setup) beim
        allerersten Start automatisch ausgelöst, um den Eintrag "Smart
        Climate Optionen" anzulegen - keine Benutzerinteraktion, keine
        eigene Formularanzeige."""
        await self.async_set_unique_id(GLOBAL_SETTINGS_UNIQUE_ID)
        self._abort_if_unique_id_configured()

        data = _apply_threshold_defaults(
            {
                CONF_IS_GLOBAL: True,
                CONF_ROOM_NAME: GLOBAL_ROOM_NAME,
                CONF_ROOM_TYPE_THRESHOLDS_MIGRATED: True,
            }
        )
        return self.async_create_entry(title=data[CONF_ROOM_NAME], data=data)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> "SmartVentilationOptionsFlow":
        return SmartVentilationOptionsFlow()


class SmartVentilationOptionsFlow(config_entries.OptionsFlow):
    """Options-Flow: bearbeitet einen bestehenden Eintrag - je nachdem, ob es
    sich um einen Raum oder um die allgemeinen Einstellungen handelt, wird
    ein anderes Formular gezeigt. Der Typ selbst (Raum vs. allgemeine
    Einstellungen) lässt sich nachträglich nicht mehr ändern."""

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        if self.config_entry.data.get(CONF_IS_GLOBAL):
            return await self.async_step_global(user_input)
        return await self.async_step_room(user_input)

    async def async_step_room(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}
        current = dict(self.config_entry.data)
        defaults = current

        # Bereich, mit dem die aktuell angezeigten Auswahllisten gefiltert
        # wurden/werden - zu Beginn der gespeicherte, nach einer
        # Bereichs-Änderung (siehe unten) der zuletzt vom Nutzer gewählte.
        if not hasattr(self, "_room_filter_area_id"):
            self._room_filter_area_id = current.get(CONF_AREA_ID)

        if user_input is not None:
            defaults = _flatten_step_data(user_input)
            submitted_area_id = defaults.get(CONF_AREA_ID) or None

            if submitted_area_id != self._room_filter_area_id:
                # Der Bereich wurde gerade erst geändert: noch nicht
                # speichern, sondern zunächst nur die Auswahllisten mit dem
                # neuen Bereich neu berechnen und das Formular mit den
                # bereits gemachten übrigen Eingaben erneut anzeigen - ohne
                # das würden Sensor-/Geräte-Listen trotz Änderung weiterhin
                # auf den alten Bereich eingeschränkt bleiben (siehe
                # CLAUDE.md, Lektion 20).
                self._room_filter_area_id = submitted_area_id
            else:
                error = _validate_room_submission(defaults)
                if error:
                    errors["base"] = error
                else:
                    # Bestehende Werte behalten, neue Eingaben überschreiben sie.
                    # Ein Feld, das jetzt leer gelassen wurde, entfernt eine
                    # zuvor gesetzte Raum-Override wieder (zurück auf "global").
                    new_data = {**current, **defaults}
                    # EntitySelector-Felder werden beim Leeren nicht mit
                    # übermittelt, sondern fehlen komplett in defaults (anders
                    # als Zahlen-/Text-Felder) - der obige Merge würde einen
                    # zuvor gesetzten Wert sonst fälschlich beibehalten, siehe
                    # ROOM_OPTIONAL_ENTITY_KEYS.
                    # Auch die Zeitplan-Startzeiten (TimeSelector): ein
                    # geleertes Feld kommt nicht als Wert an und blieb sonst
                    # für immer im Eintrag stehen (Lektion 170).
                    # Nur Felder, die im Formular angezeigt wurden (Lektion 175):
                    # ausgeblendete Felder fehlen immer in defaults, ihr
                    # gespeicherter Wert muss bleiben.
                    hidden = getattr(self, "_room_hidden_shown", set())
                    for key in (*ROOM_OPTIONAL_ENTITY_KEYS, *_HEATING_TIME_FIELD_KEYS):
                        if key in hidden:
                            continue
                        if not defaults.get(key):
                            new_data.pop(key, None)
                    self.hass.config_entries.async_update_entry(
                        self.config_entry,
                        data=new_data,
                        title=new_data[CONF_ROOM_NAME],
                    )
                    return self.async_create_entry(title="", data={})

        area_entities = _entities_for_area(self.hass, self._room_filter_area_id)
        # Merken, welche Felder dieses Formular ausblendet (siehe Speichern).
        self._room_hidden_shown = _room_hidden_keys(defaults)

        return self.async_show_form(
            step_id="room",
            data_schema=_build_room_schema(
                defaults, area_entities=area_entities, show_area_selector=True, hass=self.hass
            ),
            errors=errors,
            description_placeholders=_room_override_placeholders(
                self.hass, defaults.get(CONF_ROOM_TYPE)
            ),
        )

    async def async_step_global(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        current = dict(self.config_entry.data)

        if user_input is not None:
            flat = _flatten_step_data(user_input)
            if flat.pop(RESET_TO_DEFAULTS_KEY, False):
                # Ignoriert, was aktuell in den Schwellenwert-/Text-Feldern
                # steht, und lässt _apply_threshold_defaults sie unten wie
                # bei geleerten Feldern mit dem einprogrammierten Standard
                # auffüllen. Ausgewählte Entitäten, Sprachausgabe-Modus und
                # Benachrichtigungsmethoden bleiben bewusst unberührt - das
                # sind funktionale Einstellungen, keine Kalibrierungswerte.
                for key in _THRESHOLD_FIELDS:
                    flat[key] = None
                for key in _MESSAGE_FIELD_DEFAULTS:
                    flat[key] = None
            edit_type = flat.pop(CONF_ROOM_TYPE_EDIT, ROOM_TYPE_NONE)
            if flat.get(CONF_HEATING_SYSTEM) == HEATING_SYSTEM_PRESET:
                # Im Preset-System ausgeblendete Felder behalten ihren
                # gespeicherten Wert (Lektion 26/27/138), statt von
                # _apply_threshold_defaults zurückgesetzt zu werden.
                for key in (
                    CONF_HEATING_THRESHOLD_TEMP,
                    CONF_HEATING_USE_PRESET_MODE,
                    CONF_HEATING_PRESET_COMFORT,
                    CONF_HEATING_PRESET_STANDBY,
                    CONF_HEATING_PRESET_NIGHT,
                    CONF_HEATING_PRESET_BUILDING_PROTECTION,
                ):
                    if key not in flat and key in current:
                        flat[key] = current[key]
            flat = _apply_threshold_defaults(flat)
            flat[CONF_IS_GLOBAL] = True
            # Das Speichern ersetzt alle Daten - die Raumtyp-Anpassungen
            # stehen nicht in diesem Formular und müssen erhalten bleiben.
            if current.get(CONF_ROOM_TYPE_PROFILES):
                flat[CONF_ROOM_TYPE_PROFILES] = current[CONF_ROOM_TYPE_PROFILES]
            # Dito der Migrations-Marker (sonst würde ein bewusst gesetztes
            # "Nein" beim nächsten Start erneut auf "Ja" gehoben).
            if current.get(CONF_USAGE_LEARNING_OFF_MIGRATED):
                flat[CONF_USAGE_LEARNING_OFF_MIGRATED] = True
            if current.get(CONF_ROOM_TYPE_THRESHOLDS_MIGRATED):
                flat[CONF_ROOM_TYPE_THRESHOLDS_MIGRATED] = True
            # Name/Titel bleibt unverändert - im Formular nicht editierbar
            flat[CONF_ROOM_NAME] = current.get(
                CONF_ROOM_NAME, self.config_entry.title
            )
            if flat.get(CONF_MOBILE_TARGETS):
                flat[CONF_MOBILE_TARGETS] = [
                    t
                    for t in flat[CONF_MOBILE_TARGETS]
                    if t.get(CONF_MOBILE_NOTIFY_ENTITY)
                ]
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data=flat,
                title=self.config_entry.title,
            )
            if edit_type in ROOM_TYPE_LABELS:
                self._room_type_edit = edit_type
                return await self.async_step_room_type()
            if edit_type == ROOM_TYPE_OVERVIEW:
                return await self.async_step_room_type_overview()
            return self.async_create_entry(title="", data={})

        return self.async_show_form(
            step_id="global",
            data_schema=_build_global_edit_schema(current),
            description_placeholders=_sensor_check_placeholders(self.hass, current),
        )

    async def async_step_room_type_overview(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Reine Anzeigeseite: Heiz-Presets je Raumtyp."""
        if user_input is not None:
            return self.async_create_entry(title="", data={})
        return self.async_show_form(
            step_id="room_type_overview",
            data_schema=vol.Schema({}),
            description_placeholders={
                "overview": _room_type_overview(dict(self.config_entry.data))
            },
        )

    async def async_step_room_type(
        self, user_input: dict | None = None
    ) -> config_entries.FlowResult:
        """Folgeformular der globalen Einstellungen: Werte eines Raumtyps
        anpassen (Lektion 132). Gespeichert werden nur Werte, die vom
        Standard des Typs abweichen; eine geleerte Startzeit heißt "Profil
        nicht genutzt" (leerer String), sofern der Standard eine hat."""
        room_type = self._room_type_edit
        current = dict(self.config_entry.data)
        profiles = dict(current.get(CONF_ROOM_TYPE_PROFILES) or {})

        if user_input is not None:
            if user_input.get(RESET_TO_DEFAULTS_KEY):
                profiles.pop(room_type, None)
            else:
                custom: dict = {}
                defaults_of_type = ROOM_TYPE_DEFAULTS[room_type]
                for key in ROOM_TYPE_THRESHOLD_KEYS:
                    value = user_input.get(key)
                    if value in (None, ""):
                        # Geleert: Richtwert des Typs.
                        continue
                    if float(value) != float(defaults_of_type[key]):
                        custom[key] = value
                for key in ROOM_TYPE_TEMP_KEYS:
                    value = user_input.get(key)
                    if (
                        current.get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
                        == HEATING_SYSTEM_PRESET
                    ):
                        # Im Preset-System ausgeblendet: Gespeichertes bleibt.
                        if key in (profiles.get(room_type) or {}):
                            custom[key] = profiles[room_type][key]
                        continue
                    if value is not None and float(value) != float(defaults_of_type[key]):
                        custom[key] = value
                for key in ROOM_TYPE_START_KEYS:
                    # Ein geleertes Zeitfeld fehlt (Lektion 27/44) oder ist
                    # leer - beides heißt "nicht genutzt".
                    value = user_input.get(key) or ""
                    default = defaults_of_type.get(key, "")
                    if value != default:
                        custom[key] = value
                if custom:
                    profiles[room_type] = custom
                else:
                    profiles.pop(room_type, None)
            new_data = dict(current)
            if profiles:
                new_data[CONF_ROOM_TYPE_PROFILES] = profiles
            else:
                new_data.pop(CONF_ROOM_TYPE_PROFILES, None)
            self.hass.config_entries.async_update_entry(
                self.config_entry, data=new_data, title=self.config_entry.title
            )
            return self.async_create_entry(title="", data={})

        schema: dict = {}
        preset_system = (
            current.get(CONF_HEATING_SYSTEM, DEFAULT_HEATING_SYSTEM)
            == HEATING_SYSTEM_PRESET
        )
        for key in ROOM_TYPE_THRESHOLD_KEYS:
            _applies, value = room_type_value(profiles, room_type, key)
            _default, min_v, max_v, step, unit = _THRESHOLD_FIELDS[key]
            schema[
                vol.Optional(key, description={"suggested_value": value})
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    mode=selector.NumberSelectorMode.BOX,
                    min=min_v, max=max_v, step=step, unit_of_measurement=unit,
                )
            )
        for key in () if preset_system else ROOM_TYPE_TEMP_KEYS:
            _applies, value = room_type_value(profiles, room_type, key)
            schema[
                vol.Optional(key, description={"suggested_value": value})
            ] = selector.NumberSelector(
                selector.NumberSelectorConfig(
                    mode=selector.NumberSelectorMode.BOX,
                    min=5, max=30, step=0.5, unit_of_measurement="°C",
                )
            )
        for key in ROOM_TYPE_START_KEYS:
            _applies, value = room_type_value(profiles, room_type, key)
            marker = (
                vol.Optional(key, description={"suggested_value": value})
                if value
                else vol.Optional(key)
            )
            schema[marker] = selector.TimeSelector()
        schema[vol.Optional(RESET_TO_DEFAULTS_KEY, default=False)] = selector.BooleanSelector()
        return self.async_show_form(
            step_id="room_type",
            data_schema=vol.Schema(schema),
            description_placeholders={"room_type": ROOM_TYPE_LABELS[room_type]},
        )
