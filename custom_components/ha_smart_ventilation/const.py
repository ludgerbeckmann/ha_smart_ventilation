"""Konstanten für die Smart Climate Integration."""

DOMAIN = "ha_smart_ventilation"

# Marker im Config-Entry-Data, der eine Entry als "Allgemeine Einstellungen"
# statt als Raum kennzeichnet. Davon darf es maximal eine geben. Der
# angezeigte Name/Titel kommt - wie bei einem Raum - vom vom Nutzer
# eingegebenen CONF_ROOM_NAME ("virtueller Raum").
CONF_IS_GLOBAL = "is_global"
GLOBAL_SETTINGS_UNIQUE_ID = "ha_smart_ventilation_global_settings"
# Schlüssel in hass.data[DOMAIN], unter dem die entry_id der globalen
# Einstellungen (falls vorhanden) hinterlegt wird.
GLOBAL_ENTRY_ID_KEY = "_global_entry_id"
# Schlüssel in hass.data[DOMAIN], unter dem die aktuell installierte
# Versionsnummer (aus manifest.json) für die Dashboard-Karte hinterlegt
# wird (siehe __init__.py:async_setup / binary_sensor.py:extra_state_attributes).
VERSION_KEY = "_integration_version"

# Raumstatus (Ampel 🟢/🟠/🔴): Zustände des Sensors "‹Raum› Raumstatus" und
# des Attributs `raumstatus` am Raum-Binärsensor. Die Berechnung steht einmal
# in binary_sensor.py, Sensor und Dashboard-Karte lesen nur das Ergebnis.
ROOM_STATUS_OK = "ok"
ROOM_STATUS_HINT = "hinweis"
ROOM_STATUS_ACTION = "handlungsbedarf"
ROOM_STATUS_OPTIONS = [ROOM_STATUS_OK, ROOM_STATUS_HINT, ROOM_STATUS_ACTION]
# Schonfrist (Minuten) für ein offenes Fenster ohne Lüftungsbedarf bei Winter-
# Außentemperatur: bis dahin nur "Hinweis" (orange), danach "Handlungsbedarf"
# mit der Empfehlung "Schließen" (CLAUDE.md Lektion 166).
WINDOW_NO_NEED_GRACE_MINUTES = 30
# Schlüssel in hass.data[DOMAIN]: zuletzt berechneter Raumstatus je entry_id
# (Zwischenspeicher für den Sensor) sowie das Dispatcher-Signal, mit dem der
# Raum-Binärsensor dem Sensor eine Änderung meldet (kein Objektverweis
# zwischen den Plattformen, siehe CLAUDE.md Lektion 25/45).
ROOM_STATUS_KEY = "_room_status"
ROOM_STATUS_SIGNAL = DOMAIN + "_room_status_{}"

# Name des automatisch angelegten globalen Eintrags (CONF_ROOM_NAME-Wert,
# gleichzeitig der angezeigte Entry-Titel), seit 0.59.0 "Smart Climate"
# (CLAUDE.md Lektion 43).
GLOBAL_ROOM_NAME = "- Smart Climate Optionen -"

CONF_ROOM_NAME = "room_name"
# Optional: die HA-Bereich-ID (area_registry), aus der beim Anlegen der
# Raumname vorbelegt und die Sensor-/Geräte-Auswahllisten auf die dem
# Bereich zugeordneten Entitäten eingeschränkt wurden. Rein eine
# Config-Flow-Komfortfunktion - wird zur Laufzeit (binary_sensor.py) nicht
# ausgewertet. Kein Pflichtfeld, da nicht jeder Raum einem HA-Bereich
# entsprechen muss.
CONF_AREA_ID = "area_id"
CONF_TEMP_SOURCE_ENTITY = "temperature_source_entity"
CONF_TEMP_ATTRIBUTE = "temperature_attribute"
# Standard False (bestehende Räume verhalten sich unverändert - sie haben
# ein Fenster). True = dieser Raum hat KEIN Fenster - es werden nie
# Öffnen-/Schließen-Benachrichtigungen erzeugt, die Geräte-Steuerung
# (Luftentfeuchter/Klimaanlage) läuft trotzdem normal anhand der
# Sensorwerte weiter.
CONF_NO_WINDOW = "no_window"
CONF_HUMIDITY_ENTITY = "humidity_entity"
# CO2-Sensor (ppm) - analog zur Luftfeuchtigkeit, aber ohne Außenluft-
# Vergleich: Außenluft liegt praktisch immer bei ~420 ppm, also weit unter
# jeder sinnvollen Innenschwelle - Lüften hilft bei CO2 immer.
CONF_CO2_ENTITY = "co2_entity"
CONF_OUTDOOR_TEMP_ENTITY = "outdoor_temp_entity"
# Nur in den globalen Einstellungen ("Smart Climate Optionen") verfügbar,
# nicht pro Raum überschreibbar - wie CONF_OUTDOOR_TEMP_ENTITY.
CONF_OUTDOOR_HUMIDITY_ENTITY = "outdoor_humidity_entity"
# Vorhersage-Quelle für die Sommer-/Winterbetrieb-Automatik (siehe
# CONF_SUMMER_MODE_SWITCH_ENTITY unten) - wie CONF_OUTDOOR_TEMP_ENTITY
# NUR global verfügbar (eine Wetter-/Vorhersage-Quelle gilt fürs ganze Haus,
# nicht pro Raum). Bewusst KEINE eigene weather.get_forecasts-Integration -
# stattdessen wird eine bereits vom Nutzer selbst gepflegte Entität
# (z. B. ein Template-Sensor, der die tägliche Vorhersage als Attribut
# bereitstellt, oder eine reine Zahlen-Entität mit der Vorhersage als
# state) wie jeder andere Sensor über hass.states gelesen - konsistent mit
# dem übrigen, ausschließlich lesenden Sensor-Zugriff dieser Integration,
# ohne eigene Service-Aufruf-/Wetter-Domain-Anbindung.
CONF_SUMMER_MODE_FORECAST_ENTITY = "summer_mode_forecast_entity"
# Optional: Name eines Attributs der obigen Entität, aus dem der
# Vorhersagewert gelesen wird (z. B. "temperature" bei einem
# Template-Sensor, der mehrere Vorhersagewerte als Attribute bereitstellt).
# Leer = state der Entität direkt als Zahl lesen (für eine reine
# Zahlen-Vorhersage-Entität, deren state selbst der Temperaturwert ist).
CONF_SUMMER_MODE_FORECAST_ATTRIBUTE = "summer_mode_forecast_attribute"
# Vorschlagsliste für das Feld oben (Dropdown, weiterhin per custom_value
# frei editierbar, z. B. für den Namen eines eigenen Template-Sensor-
# Attributs). Enthält die von Home Assistants ClimateEntity-Basisklasse
# `WeatherEntity` standardisierten, offiziell dokumentierten
# extra_state_attributes JEDER weather-Entität (nicht nur Temperatur, da
# das Feld auch für eine andere Vorhersage-Größe genutzt werden könnte,
# auch wenn CONF_SUMMER_MODE_THRESHOLD_TEMP selbst nur einen Temperaturwert
# erwartet) - keine geratenen, herstellerspezifischen Namen (siehe
# Lektion 48/52 zu unverifizierten Vorschlagswerten).
COMMON_SUMMER_MODE_FORECAST_ATTRIBUTES = [
    "temperature",
    "templow",
    "dew_point",
    "humidity",
    "pressure",
    "wind_speed",
    "wind_bearing",
    "wind_gust_speed",
    "visibility",
    "uv_index",
    "cloud_coverage",
    "ozone",
]
# Eine bereits VORHANDENE switch-Entität (kein von dieser Integration
# erzeugter eigener Schalter, siehe CLAUDE.md Lektion 46/47) - analog zu
# CONF_DEHUMIDIFIER_ENTITY/CONF_AC_ENTITY/CONF_HEATING_ENTITY (Entitäten,
# die aktiv GESTEUERT werden, nicht selbst von dieser Integration angelegt
# werden), nur eben global statt pro Raum, da Sommer-/Winterbetrieb eine
# hausweite, nicht raumspezifische Entscheidung ist. NUR global verfügbar,
# kein Raum-Override (siehe CONF_SUMMER_MODE_THRESHOLD_TEMP unten - würden
# unterschiedliche Räume unterschiedliche Schwellen/Margen für dieselbe
# gemeinsame Entität verwenden, könnten sie gegensätzlich auf denselben
# Schalter schreiben). An = Sommerbetrieb (Heizung ALLER Räume pausiert),
# Aus = Winterbetrieb (Heizung läuft normal). Automatisch anhand der obigen
# Vorhersage-Quelle geschaltet (Schwelle + Toleranz-Marge als Hysterese),
# bleibt aber jederzeit manuell bedienbar - dieselbe Integration schreibt
# nur, wenn ihre Entscheidung vom aktuellen Live-Zustand abweicht (wie bei
# Luftentfeuchter/Klimaanlage/Heizung).
CONF_SUMMER_MODE_SWITCH_ENTITY = "summer_mode_switch_entity"
CONF_WINDOW_ENTITY = "window_entity"
# Standard False. True = für diesen Raum wird nie "bitte schließen"
# empfohlen (Temperatur/Luftfeuchtigkeit/CO2/Winter-Höchstdauer/Sommer-Fall
# bleiben ohne Wirkung auf das Schließen) - gedacht für Räume, in denen eine
# Schließen-Empfehlung nicht sinnvoll umsetzbar ist, z. B. weil der
# Fensterkontakt den tatsächlichen Zustand nicht zuverlässig widerspiegelt
# (z. B. eine Schiebetür) oder weil eine Klimaanlage die Kühlung ohnehin
# unabhängig vom Fenster übernimmt. Frost-/Hitzeschutz bleiben davon
# UNBERÜHRT und schließen weiterhin sofort - das sind Sicherheits-, keine
# reinen Komfort-Bedingungen. Öffnen-Empfehlungen sind ebenfalls unberührt.
CONF_DISABLE_CLOSE_RECOMMENDATION = "disable_close_recommendation"
CONF_TEMP_THRESHOLD_OPEN = "temp_threshold_open"
CONF_TEMP_THRESHOLD_CLOSE = "temp_threshold_close"
CONF_HUMIDITY_THRESHOLD_OPEN = "humidity_threshold_open"
CONF_HUMIDITY_THRESHOLD_CLOSE = "humidity_threshold_close"
CONF_CO2_THRESHOLD_OPEN = "co2_threshold_open"
CONF_CO2_THRESHOLD_CLOSE = "co2_threshold_close"
CONF_SONOS_ENTITY = "sonos_entity"
CONF_TTS_ENTITY = "tts_entity"
# Optional, nur pro Raum: eine light-Entität, deren Zustand die
# Sprachausgabe für diesen Raum zusätzlich gattet - Grundidee: eine Ansage
# ergibt nur Sinn, wenn sich vermutlich jemand im Raum befindet, und ein
# eingeschaltetes Licht ist dafür ein brauchbarer, bereits vorhandener
# Anhaltspunkt. Leer = Sprachausgabe unverändert wie bisher, unabhängig vom
# Licht. Bewusst PERMISSIV bei unbekanntem/nicht verfügbarem Lichtzustand
# (z. B. kurz nach einem Neustart) - nur ein tatsächlich bestätigtes "aus"
# unterdrückt die Ansage, ein unbekannter Zustand tut es nicht (anders als
# z. B. bei Frostschutz, wo Unsicherheit sicherheitsrelevant konservativ
# behandelt wird - hier geht es nur um Komfort, siehe binary_sensor.py:
# _is_tts_light_off()). Betrifft ausschließlich den Sprachausgabe-Kanal,
# App-Push und persistente Benachrichtigung bleiben unverändert (Lektion 16
# - "silent" für einen Kanal bedeutet nicht automatisch "silent" für alle).
CONF_TTS_LIGHT_ENTITY = "tts_light_entity"
# Aktivierungs-Checkbox im Raum-Formular (Abschnitt "Benachrichtigungs-
# methoden") - ersetzt die frühere Mehrfachauswahl als eigenständiges Feld.
# Sprachausgabe hat keine eigene Checkbox mehr - sie ist aktiv, sobald
# mindestens ein Lautsprecher (CONF_SONOS_ENTITY) ausgewählt ist.
CONF_MOBILE_ENABLED = "mobile_enabled"
CONF_PERSISTENT_ENABLED = "persistent_enabled"
CONF_MOBILE_NOTIFY_ENTITY = "mobile_notify_entity"
CONF_PRESENCE_ENTITY = "presence_entity"
# Liste von {mobile_notify_entity, presence_entity}-Paaren - ersetzt die
# frühere gemeinsame Mehrfachauswahl, damit die Anwesenheitsprüfung pro
# Person/Gerät statt pauschal für alle Notify-Ziele gilt.
CONF_MOBILE_TARGETS = "mobile_targets"

# TTS-Wiedergabe (nur global einstellbar, nicht pro Raum überschreibbar)
CONF_TTS_VOLUME = "tts_volume"
CONF_TTS_PLAYBACK_MODE = "tts_playback_mode"
TTS_PLAYBACK_MODE_PAUSE = "pause"
TTS_PLAYBACK_MODE_OVERLAY = "overlay"
DEFAULT_TTS_VOLUME = 40  # Prozent
DEFAULT_TTS_PLAYBACK_MODE = TTS_PLAYBACK_MODE_OVERLAY

# Sprachausgabe-Stummschaltung ("Nachtruhe") - unterdrückt ausschließlich
# die Sprachausgabe (TTS), App-Push und persistente Benachrichtigung
# bleiben unberührt (siehe Lektion 16 - "silent" für einen Kanal bedeutet
# nicht automatisch "silent" für alle). Ein Zeitfenster für alle
# Wochentage gleich (kein Werktag-/Wochenende-Split wie beim Heizungs-
# Zeitplan, Lektion 44) - Standard aus, global + Raum-Override wie die
# übrigen Zeitfelder (_time_selector()/_time_override_selector() in
# config_flow.py, _time_in_window() in binary_sensor.py).
CONF_TTS_QUIET_HOURS_ENABLED = "tts_quiet_hours_enabled"
CONF_TTS_QUIET_START = "tts_quiet_start"
CONF_TTS_QUIET_END = "tts_quiet_end"
DEFAULT_TTS_QUIET_HOURS_ENABLED = False
DEFAULT_TTS_QUIET_START = "22:00:00"
DEFAULT_TTS_QUIET_END = "07:00:00"

# Erweiterte Lüftungslogik
CONF_TEMP_MARGIN = "temp_margin"
CONF_FROST_PROTECTION_TEMP = "frost_protection_temp"
CONF_HEAT_PROTECTION_TEMP = "heat_protection_temp"
CONF_WINTER_OUTDOOR_THRESHOLD = "winter_outdoor_threshold"
CONF_MAX_OPEN_DURATION_WINTER = "max_open_duration_winter_minutes"
CONF_REMINDER_INTERVAL = "reminder_interval_minutes"
CONF_FROST_DEBOUNCE_MINUTES = "frost_debounce_minutes"

# Optionale Geräte-Steuerung
CONF_DEHUMIDIFIER_ENTITY = "dehumidifier_entity"
# Optional: ein binary_sensor, der "an" meldet, sobald der Tank des
# Luftentfeuchters voll ist/einen Fehler hat - nur zur Anzeige (Dashboard-
# Karte), keine Auswirkung auf die Lüftungs-/Geräte-Logik selbst.
CONF_DEHUMIDIFIER_TANK_FULL_ENTITY = "dehumidifier_tank_full_entity"
# Echte Benachrichtigung (nicht nur die rein informative Dashboard-Anzeige
# über luftentfeuchter_tank_fehler oben), sobald der Wassertank voll ist -
# nutzt dieselben, für den Raum aktuell wirksamen Kanäle wie die
# Lüftungsempfehlung (Sprachausgabe/Push/persistent). Standard aus
# (Opt-in), nur pro Raum einstellbar - keine globale Einstellung, analog
# zur Duscherkennung (CONF_SHOWER_DETECTION_ENABLED), da an die bereits
# raumspezifische Tank-Sensor-Auswahl gekoppelt.
CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED = "dehumidifier_tank_notification_enabled"
DEFAULT_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED = False
CONF_AC_ENTITY = "ac_entity"
# Echte Benachrichtigung ("bitte Fenster schließen"), wenn ein konfigurierter
# Luftentfeuchter ODER eine konfigurierte Klimaanlage bei offenem Fenster
# gegen nachströmende, ungünstigere Außenluft ankämpft (siehe
# dehumidifier_pause_open_window/outdoor_cooler_enough in binary_sensor.py) -
# EIN gemeinsamer Schalter für beide Geräte, da beide dieselbe physikalische
# Situation ("Gerät läuft ins Leere, solange das Fenster offen bleibt")
# betreffen. Bewusst UNABHÄNGIG vom Einspeiseleistungs-Überschuss (anders
# als die reine Pausier-Logik, siehe Lektion 34) - das Schließen hilft dem
# Gerät, sein Ziel tatsächlich zu erreichen, auch wenn der Betrieb gerade
# "kostenlos" ist; die physikalische Ineffizienz besteht unabhängig vom
# Stromkosten-Argument. Standard aus (Opt-in), nur pro Raum einstellbar -
# analog zu CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED, keine globale
# Einstellung.
CONF_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED = (
    "device_window_conflict_notification_enabled"
)
DEFAULT_DEVICE_WINDOW_CONFLICT_NOTIFICATION_ENABLED = False
# Heizung: bewusst nur "climate"-Entitäten (siehe HEATING_DOMAINS) - anders
# als Luftentfeuchter/Klimaanlage kein einfaches Ein/Aus, sondern zwei feste
# Sollwerte (Comfort/Standby, siehe CONF_HEATING_COMFORT_TEMP/
# CONF_HEATING_STANDBY_TEMP), wie für Heizungen typisch. Braucht dafür
# climate.set_temperature, das nur climate-Entitäten unterstützen.
CONF_HEATING_ENTITY = "heating_entity"
# Standard False. True = die bereits als Innentemperatur-Quelle (CONF_
# TEMP_SOURCE_ENTITY) gewählte Entität wird zusätzlich als Heizungs-Gerät
# verwendet, statt eine zweite, eigene Entität in CONF_HEATING_ENTITY
# auszuwählen - erspart die doppelte Auswahl derselben climate-Entität für
# Räume, in denen dieselbe Entität sowohl die Innentemperatur liefert als
# auch geheizt werden soll. Nur wirksam, wenn die Temperaturquelle
# tatsächlich eine climate-Entität ist (siehe HEATING_DOMAINS) - sonst wie
# "keine Heizung konfiguriert" behandelt (permissiv, kein Formularfehler).
# CONF_HEATING_ENTITY selbst bleibt bei aktivem Schalter wirkungslos.
CONF_HEATING_USE_TEMP_SOURCE = "heating_use_temp_source"
# Fensterkontakt nur fürs Heizen (ersetzt dort den Lüftungs-Fensterkontakt) bzw.
# Schalter, der die Heizungs-Pause bei offenem Fenster für den Raum abschaltet.
CONF_HEATING_WINDOW_ENTITY = "heating_window_entity"
CONF_HEATING_IGNORE_WINDOW = "heating_ignore_window"
# Unterhalb dieser Innentemperatur wird auf den Comfort-Sollwert geschaltet;
# ab Erreichen von CONF_HEATING_THRESHOLD_TEMP + CONF_TEMP_MARGIN (dieselbe
# Toleranz-Marge wie bei den anderen Temperaturvergleichen) wieder auf den
# Standby-Sollwert - dazwischen bleibt der zuletzt gesetzte Sollwert
# unverändert (Hysterese, verhindert Flackern nahe der Schwelle).
CONF_HEATING_THRESHOLD_TEMP = "heating_threshold_temp"
CONF_HEATING_COMFORT_TEMP = "heating_comfort_temp"
CONF_HEATING_STANDBY_TEMP = "heating_standby_temp"
# Optionale Liste von person-/device_tracker-Entitäten (Mehrfachauswahl,
# analog zu CONF_SONOS_ENTITY) - ist mindestens eine konfiguriert, pausiert
# die Heizung (Standby), solange ALLE davon bestätigt "not_home" melden;
# meldet mindestens eine "home", oder ist der Zustand einer von ihnen
# gerade unbekannt/nicht verfügbar, läuft die Heizung normal weiter
# (permissiv - ein GPS-Aussetzer soll nicht fälschlich die Heizung
# abschalten). Ohne konfigurierte Entität keine Auswirkung (wie bisher).
CONF_HEATING_PRESENCE_ENTITIES = "heating_presence_entities"
# Freier-Tag-/Ferien-Sensor (nur global): Binärsensor (auch input_boolean
# oder schedule). CONF_HEATING_FREE_DAY_STATE legt fest, bei welchem
# Zustand ("on"/"off") der Tag als frei gilt - so passt sowohl ein
# Ferien-Sensor (an = frei) als auch ein Arbeitstag-Sensor (aus = frei).
# CONF_HEATING_FREE_DAY_ENABLED (global Standard False, pro Raum
# überschreibbar) entscheidet, ob ein Raum den Sensor berücksichtigt. An
# einem freien Tag wird nur Comfort zu Standby herabgestuft (wie bei der
# Anwesenheit); Nacht/Standby/Gebäudeschutz bleiben unberührt. Unbekannter/
# nicht verfügbarer Zustand: permissiv, die Heizung läuft normal weiter.
CONF_HEATING_FREE_DAY_ENTITY = "heating_free_day_entity"
CONF_HEATING_FREE_DAY_STATE = "heating_free_day_state"
CONF_HEATING_FREE_DAY_ENABLED = "heating_free_day_enabled"
DEFAULT_HEATING_FREE_DAY_STATE = "on"
DEFAULT_HEATING_FREE_DAY_ENABLED = False
FREE_DAY_DOMAINS = ["binary_sensor", "input_boolean", "schedule"]
# Werktag-Sensor für den Heizungs-Zeitplan (nur global, z. B. Workday mit
# Feiertagen): meldet er "off", gilt der Tag wie Wochenende (Startzeiten,
# kein Vorheizen). Unabhängig vom Ferien-/Werktagssensor oben.
CONF_HEATING_WORKDAY_ENTITY = "heating_workday_entity"
# Zustand des Werktag-Sensors, der einen freien Tag bedeutet (seit 1.45.0;
# "on" für einen andersherum angelegten Sensor).
CONF_HEATING_WORKDAY_FREE_STATE = "heating_workday_free_state"
DEFAULT_HEATING_WORKDAY_FREE_STATE = "off"
# Standard False. True = die Heizung folgt zusätzlich einem Zeitplan
# (Comfort-/Standby-/Nacht-Profile, siehe die sechs
# CONF_HEATING_*_START_*-Felder unten) statt ausschließlich der reinen
# Schwellenwert-Logik (CONF_HEATING_THRESHOLD_TEMP). Bewusst als eigener
# Schalter mit Standard False, nicht implizit über gesetzte Zeitfelder
# aktiv - macht die Umstellung für bestehende Installationen komplett
# rückwärtskompatibel (ohne Aktivierung ändert sich am Verhalten aus
# Lektion 40 nichts) und erlaubt, den Zeitplan jederzeit ohne Datenverlust
# der Zeitfelder wieder zu deaktivieren.
# Dynamischer Auslöser für die Heizung (nur pro Raum, ein Auslöser): eine
# light-/switch-/binary_sensor-/input_boolean-/person-/device_tracker-
# Entität, die bei "on"/"home" das gewählte Profil erzwingt und dabei
# Zeitplan bzw. Schwellenwert-Logik ersetzt (Pausen, manuelle Übersteuerung
# und "niemand zuhause" stehen darüber). Mit Einschalt-Verzögerung und
# Nachlaufzeit gegen Flackern.
CONF_HEATING_TRIGGER_ENTITY = "heating_trigger_entity"
CONF_HEATING_TRIGGER_REQUIRE_ALL = "heating_trigger_require_all"
CONF_HEATING_TRIGGER_PROFILE = "heating_trigger_profile"
CONF_HEATING_TRIGGER_ON_DELAY_MINUTES = "heating_trigger_on_delay_minutes"
CONF_HEATING_TRIGGER_HOLD_MINUTES = "heating_trigger_hold_minutes"

# Heizungsart und Vorheizzeit (nur pro Raum, CLAUDE.md Lektion 136)
CONF_HEATING_TYPE = "heating_type"
CONF_HEATING_PREHEAT_MINUTES = "heating_preheat_minutes"
CONF_HEATING_PREHEAT_AUTO = "heating_preheat_auto"
HEATING_TYPE_NONE = "none"
HEATING_TYPE_RADIATOR = "radiator"
HEATING_TYPE_FLOOR = "floor"
HEATING_TYPE_LABELS = {
    HEATING_TYPE_RADIATOR: "Heizkörper",
    HEATING_TYPE_FLOOR: "Fußbodenheizung",
}
# Vorbelegung der festen Vorheizzeit je Heizungsart (Minuten); gilt, bis
# genug Aufheizläufe gemessen wurden (automatische Vorheizzeit).
DEFAULT_HEATING_PREHEAT_MINUTES = {
    HEATING_TYPE_RADIATOR: 20,
    HEATING_TYPE_FLOOR: 60,
}
# Obergrenze der AUTOMATISCHEN Vorheizzeit (Minuten): die aus der gelernten
# Aufheizrate berechnete Zeit kann bei langsamen Läufen auf viele Stunden
# anwachsen (Lektion 193); die feste, vom Nutzer gesetzte Zeit bleibt
# davon unberührt.
# Abschnitte des Heizplans unter dieser Länge werden in der Anzeige geglättet.
HEATING_PLAN_MIN_SEGMENT_MINUTES = 30
# Sollwert-Abweichung vom Preset: ab diesem Unterschied (°C) gilt der Sollwert als
# angepasst; Beruhigungszeit, bis der Sollwert nach einem Preset-Wechsel als
# Vergleichswert übernommen wird (Lektion 215).
PRESET_DEVIATION_THRESHOLD = 0.5
PRESET_REFERENCE_SETTLE_SECONDS = 30
# Fußbodenheizung kühlt langsam aus: Eco (Nacht) beginnt so viele Minuten
# früher als die Startzeit (seit 1.44.0).
HEATING_FLOOR_NIGHT_LEAD_MINUTES = 60
HEATING_PREHEAT_AUTO_MAX_MINUTES = {
    HEATING_TYPE_RADIATOR: 60,
    HEATING_TYPE_FLOOR: 60,
}
DEFAULT_HEATING_PREHEAT_AUTO = True
DEFAULT_HEATING_TRIGGER_PROFILE = "comfort"
# Hauptbeleuchtung des Raums (aus dem HA-Bereich) als automatischer Auslöser
# (1.40.0, Lektion 220). Raum-Schalter (Ja/Nein); leer = Standard des
# Raumtyps. Greift nur, wenn im Raum kein eigener Auslöser gewählt ist.
CONF_HEATING_AUTO_LIGHT = "heating_auto_light"
HEATING_AUTO_LIGHT_ROOM_TYPES = ("bedroom", "kids")
HEATING_AUTO_LIGHT_ON_DELAY_MINUTES = 5
HEATING_AUTO_LIGHT_HOLD_MINUTES = 30
HEATING_AUTO_LIGHT_ON_DELAY_MINUTES_FLOOR = 20
HEATING_AUTO_LIGHT_HOLD_MINUTES_FLOOR = 120
DEFAULT_HEATING_TRIGGER_ON_DELAY_MINUTES = 5
DEFAULT_HEATING_TRIGGER_HOLD_MINUTES = 15
CONF_HEATING_SCHEDULE_ENABLED = "heating_schedule_enabled"
# Nutzungserkennung (Stufe 2, Lektion 131): Je Raum Lichter (später Präsenz)
# als "Nutzungs-Signale"; gelernt wird je Tagestyp und Stunde, wie oft der
# Raum genutzt wurde (nur, solange mindestens eine der unter
# CONF_HEATING_PRESENCE_ENTITIES gewählten Personen zuhause ist). Der
# Schalter (global Standard aus, pro Raum überschreibbar) entscheidet, ob
# das Gelernte die Heizung steuert (Comfort in genutzten Stunden, sonst
# Standby) - sonst wird nur gelernt und angezeigt (Vorschlagsmodus).
CONF_USAGE_ENTITIES = "usage_entities"
CONF_USAGE_LEARNING_ENABLED = "usage_learning_enabled"
CONF_USAGE_THRESHOLD_PERCENT = "usage_threshold_percent"
CONF_USAGE_MIN_DAYS = "usage_min_days"
DEFAULT_USAGE_LEARNING_ENABLED = False
# Seit 1.40.0 ist das statistische Lernen standardmäßig AUS (zu willkürlich,
# Lektion 220); ein früher gespeichertes Ja wird einmalig auf Nein gesetzt
# (_migrate_usage_learning_default in __init__.py), danach gilt die Wahl des
# Nutzers.
CONF_USAGE_LEARNING_OFF_MIGRATED = "usage_learning_off_migrated"
DEFAULT_USAGE_THRESHOLD_PERCENT = 40
DEFAULT_USAGE_MIN_DAYS = 14
USAGE_DOMAINS = ["light", "switch", "binary_sensor", "input_boolean"]
# Dritter Sollwert (neben Comfort/Standby) für das Nacht-Zeitfenster -
# typischerweise die tiefste der drei Stufen (tiefer als Standby), da
# nachts i. d. R. weder Komfort- noch Grundwärme in vollem Umfang nötig
# ist. Nur relevant, wenn CONF_HEATING_SCHEDULE_ENABLED aktiv ist.
CONF_HEATING_NIGHT_TEMP = "heating_night_temp"
# Heizungs-Zeitplan: drei gleichwertige Profile (Comfort/Standby/Nacht), je
# Werktag UND Wochenende getrennt (sechs Felder) - Nutzeranforderung, da sich
# z. B. der Aufstehzeitpunkt am Wochenende typischerweise verschiebt. Jedes
# Profil hat nur eine STARTZEIT; das Ende ergibt sich dadurch, dass ein
# anderes Profil startet (es gilt immer das Profil mit der zuletzt
# erreichten Startzeit, vor der ersten Startzeit des Tages das letzte Profil
# vom Vortag). Ein leeres Feld heißt: dieses Profil wird nicht genutzt.
# Werte als "HH:MM:SS"-String (Format von selector.TimeSelector), siehe
# binary_sensor.py:_get_scheduled_heating_mode(). Frühere Endzeit-Felder
# (heating_*_end_*) werden nicht mehr gelesen und bleiben ungenutzt in
# bestehenden Einträgen stehen.
CONF_HEATING_COMFORT_START_WEEKDAY = "heating_comfort_start_weekday"
CONF_HEATING_COMFORT_START_WEEKEND = "heating_comfort_start_weekend"
CONF_HEATING_STANDBY_START_WEEKDAY = "heating_standby_start_weekday"
CONF_HEATING_STANDBY_START_WEEKEND = "heating_standby_start_weekend"
CONF_HEATING_NIGHT_START_WEEKDAY = "heating_night_start_weekday"
CONF_HEATING_NIGHT_START_WEEKEND = "heating_night_start_weekend"
# Presets/Betriebsarten statt Sollwert-Steuerung (0.64.0) - manche
# climate-Integrationen (z. B. KNX) bilden Comfort/Standby/Nacht/
# Gebäudeschutz nativ als preset_mode ab, nicht nur als Zahlen-Sollwert.
# Standard True (Opt-out, nicht Opt-in): automatisch wirksam, sobald die
# konfigurierte Heizungs-Entität preset_mode tatsächlich unterstützt
# (siehe binary_sensor.py:_heating_supports_preset_mode()) - Installationen
# ohne Preset-Unterstützung verhalten sich dadurch unverändert wie bisher,
# ganz ohne dass der Nutzer etwas einstellen müsste. Explizit auf "Nein"
# gesetzt, bleibt es bei der reinen Sollwert-Steuerung, selbst wenn die
# Entität Presets unterstützen würde.
CONF_HEATING_USE_PRESET_MODE = "heating_use_preset_mode"
# Die vier tatsächlichen preset_mode-Namen der Heizungs-Entität, wie sie
# als Auswahlliste (state.attributes["preset_modes"]) vom jeweiligen Gerät
# gemeldet werden - diese Namen sind zwischen Herstellern/Integrationen
# NICHT standardisiert (anders als der reine Zahlen-Sollwert, siehe
# Lektion 40), deshalb frei konfigurierbar statt hart codiert. Leer = für
# diesen Modus wird (weiterhin) der entsprechende Zahlen-Sollwert gesetzt,
# nicht climate.set_preset_mode aufgerufen - erlaubt eine teilweise
# Konfiguration (z. B. nur Gebäudeschutz als Preset, der Rest über
# Sollwerte). "Nacht" wird dem Nutzer als "Eco (Nacht)" angezeigt, da
# dieser Modus auf vielen Geräten "Eco" genannt wird, aber - wie der Name
# hier weiterhin sagt - über Nacht aktiviert wird.
# Heizungssystem (nur global, Lektion 138): "setpoint" = Sollwert-Thermostat
# (bisheriges Verhalten), "preset" = Preset-System (z. B. KNX: Raumregler
# liefert Sollwerte und Presets, die Integration schaltet nur Presets).
CONF_HEATING_SYSTEM = "heating_system"
HEATING_SYSTEM_SETPOINT = "setpoint"
HEATING_SYSTEM_PRESET = "preset"
HEATING_SYSTEM_LABELS = {
    HEATING_SYSTEM_SETPOINT: "Sollwert-Thermostat (Temperaturen einstellbar)",
    HEATING_SYSTEM_PRESET: "Preset-System (z. B. KNX, Raumregler gibt Sollwerte vor)",
}
DEFAULT_HEATING_SYSTEM = HEATING_SYSTEM_SETPOINT
# Schlüsselwörter, mit denen im Preset-System die echten preset_modes der
# Heizungs-Entität den vier Modi zugeordnet werden (Reihenfolge = Priorität);
# letzter Eintrag je Modus = KNX-Standardname als Rückfall.
HEATING_PRESET_KEYWORDS = {
    "comfort": ("comfort", "komfort", "home"),
    "standby": ("standby",),
    "night": ("economy", "eco", "night", "nacht", "sleep"),
    "building_protection": ("building", "protection", "frost", "gebäude"),
}
HEATING_PRESET_KNX_FALLBACK = {
    "comfort": "comfort",
    "standby": "standby",
    "night": "economy",
    "building_protection": "building_protection",
}
CONF_HEATING_PRESET_COMFORT = "heating_preset_comfort"
CONF_HEATING_PRESET_STANDBY = "heating_preset_standby"
CONF_HEATING_PRESET_NIGHT = "heating_preset_night"
# Vierter Zustand, der bei der reinen Sollwert-Steuerung nicht existiert
# (kein eigener Zahlen-Sollwert dafür) - ersetzt Standby ausschließlich,
# solange das Fenster bestätigt offen ist (nicht bei Abwesenheit/
# Sommerbetrieb, die bleiben Standby). Ohne konfigurierten Preset-Namen
# fällt _update_heating() für diesen Fall auf den Standby-Sollwert zurück.
CONF_HEATING_PRESET_BUILDING_PROTECTION = "heating_preset_building_protection"
# Vorhersage-Temperatur, ab der (+/- CONF_TEMP_MARGIN Hysterese) die
# Sommer-/Winterbetrieb-Automatik den unter CONF_SUMMER_MODE_SWITCH_ENTITY
# gewählten Schalter ein-/ausschaltet. Bewusst NUR global auswertbar, KEIN
# Raum-Override (anders als die meisten anderen Schwellenwerte) - es gibt
# nur eine gemeinsame Schalter-Entität für alle Räume, ein Raum-Override
# hätte hier keinen wohldefinierten Effekt (bei unterschiedlichen Räumen
# mit unterschiedlichen Schwellen könnten diese gegensätzlich auf dieselbe
# Entität schreiben).
CONF_SUMMER_MODE_THRESHOLD_TEMP = "summer_mode_threshold_temp"
CONF_SHUTTER_ENTITY = "shutter_entity"
CONF_POWER_ENTITY = "power_entity"
CONF_MIN_SURPLUS_POWER = "min_surplus_power_watts"
CONF_POWER_GRACE_PERIOD = "power_grace_period_minutes"
# Höchstlaufzeit für Luftentfeuchter UND Klimaanlage (gemeinsames Feld, da
# strukturell identisches Szenario) - verfolgt die tatsächliche, live
# abgefragte Laufzeit (nicht den internen Steuerungs-Tracker, siehe
# Lektion 47/56) und erzwingt bei Überschreiten ein Abschalten, siehe
# binary_sensor.py:_update_single_device(). Standard 0 = deaktiviert, damit
# sich bestehende Installationen nicht unbemerkt ändern. Ein vorhandener
# Einspeiseleistungs-Überschuss hebt die Begrenzung auf (identisches Muster
# zu dehumidifier_pause_open_window, Lektion 34) - ohne konfigurierten
# Leistungssensor gilt sie immer.
CONF_DEVICE_MAX_RUNTIME_MINUTES = "device_max_runtime_minutes"
DEFAULT_DEVICE_MAX_RUNTIME_MINUTES = 0
# Höchstlaufzeit bei HOHER Einspeiseleistung (Leistung mindestens so hoch wie
# die Mindesteinspeiseleistung CONF_MIN_SURPLUS_POWER, nur mit konfiguriertem
# Leistungssensor). Das Feld CONF_DEVICE_MAX_RUNTIME_MINUTES gilt dagegen bei
# GERINGER Einspeiseleistung (darunter bzw. ohne Leistungssensor). Standard 0
# = unbegrenzt - entspricht dem bisherigen Verhalten (bei ausreichendem
# Überschuss gab es keine Begrenzung), bestehende Installationen ändern sich
# also nicht.
CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES = "device_max_runtime_high_surplus_minutes"
DEFAULT_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES = 0
# Mindest-Ruhezeit nach einem Zwangs-Abschalten wegen Höchstlaufzeit, bevor
# das Gerät wieder einschalten darf - ohne diese würde es bei weiterhin
# hoher Luftfeuchtigkeit/Temperatur sofort wieder anspringen und die
# Begrenzung wäre wirkungslos.
CONF_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES = "device_max_runtime_cooldown_minutes"
DEFAULT_DEVICE_MAX_RUNTIME_COOLDOWN_MINUTES = 30

# Entitäten, die als Innentemperatur-Quelle ausgewählt werden können.
# "climate" nutzt ein Attribut (siehe CONF_TEMP_ATTRIBUTE), alle anderen
# Domains lesen direkt den Entitätszustand als Temperaturwert.
TEMP_SOURCE_DOMAINS = ["climate", "sensor", "number", "input_number"]

DEFAULT_TEMP_ATTRIBUTE = "current_temperature"
COMMON_TEMP_ATTRIBUTES = [
    "current_temperature",
    "temperature",
    "target_temperature",
]

DEFAULT_TEMP_THRESHOLD_OPEN = 23.0
DEFAULT_TEMP_THRESHOLD_CLOSE = 21.0
DEFAULT_HUMIDITY_THRESHOLD_OPEN = 60.0
DEFAULT_HUMIDITY_THRESHOLD_CLOSE = 50.0

# CO2 in ppm. 1000 ppm ist die gängige Empfehlung für "spätestens jetzt
# lüften" (z. B. Umweltbundesamt), 800 ppm als Schließen-Schwelle ergibt
# dieselbe relative Hysterese wie bei der Luftfeuchtigkeit (60/50).
DEFAULT_CO2_THRESHOLD_OPEN = 1000.0
DEFAULT_CO2_THRESHOLD_CLOSE = 800.0

# CO2 öffnet nicht, solange die Außentemperatur über der Temperatur-
# Öffnen-Schwelle liegt (Lüften würde den Raum aufheizen) - es sei denn, der
# CO2-Wert überschreitet die CO2-Öffnen-Schwelle um mehr als diesen Faktor
# (dann hat die Luftqualität Vorrang). Bewusst fest, keine Einstellung.
CO2_WARM_OUTDOOR_OVERRIDE_FACTOR = 1.5

# Toleranz-Marge (°C) bei allen Außen-/Innentemperatur-Vergleichen, um
# Flackern der Empfehlung bei Werten nahe der Schwelle zu vermeiden.
DEFAULT_TEMP_MARGIN = 1.0

# Unterhalb dieser Außentemperatur wird nie geöffnet (Frostschutz); ein
# bereits geöffneter Zustand wird auf "Schließen" gesetzt, sobald die
# Außentemperatur ununterbrochen für mindestens DEFAULT_FROST_DEBOUNCE_MINUTES
# darunter liegt (siehe unten) - das reine Blockieren des Öffnens greift
# dagegen weiterhin sofort, ohne Verzögerung.
DEFAULT_FROST_PROTECTION_TEMP = 0.0

# Mindestdauer (Minuten), die die Außentemperatur ununterbrochen auf/unter
# der Frostschutz-Grenze liegen muss, bevor ein bereits geöffneter Zustand
# tatsächlich auf "Schließen" gesetzt wird. Schützt vor einem einzelnen
# unplausiblen Ausreißer-Messwert (Sensor-Glitch), der sonst sofort und ohne
# echten Grund schließen würde. 0 = kein Debounce, sofortiges Schließen wie
# vor Einführung dieser Einstellung.
DEFAULT_FROST_DEBOUNCE_MINUTES = 10

# Oberhalb dieser Außentemperatur wird nie geöffnet (Hitzeschutz, Pendant
# zum Frostschutz) - Lüften würde absehbar nur noch Hitze hereinlassen und
# die Innentemperatur weiter über die Schwelle treiben, unabhängig davon,
# ob eigentlich wegen Temperatur, Luftfeuchtigkeit oder CO2 gelüftet werden
# sollte. Ein bereits geöffneter Zustand wird sofort auf "Schließen"
# gesetzt.
DEFAULT_HEAT_PROTECTION_TEMP = 30.0

# Unterhalb dieser Außentemperatur gilt die Situation als "Winter" - dann
# greift die maximale Öffnungsdauer, um Wärmeverlust zu begrenzen.
DEFAULT_WINTER_OUTDOOR_THRESHOLD = 5.0

# Maximale Dauer (Minuten), die bei "Winter"-Bedingungen geöffnet bleiben darf,
# bevor automatisch zum Schließen aufgefordert wird.
DEFAULT_MAX_OPEN_DURATION_WINTER = 20

# Erinnerungsintervall (Minuten), falls die Empfehlung ignoriert wird.
# 0 = deaktiviert.
DEFAULT_REMINDER_INTERVAL = 0

# Domains, aus denen ein Luftentfeuchter bzw. eine Klimaanlage gewählt werden
# kann. "switch" deckt einfache Steckdosen-gesteuerte Geräte ab, "humidifier"
# native HA-Luftentfeuchter-Entitäten, "climate" native Klimaanlagen.
DEHUMIDIFIER_DOMAINS = ["switch", "humidifier"]
AC_DOMAINS = ["climate", "switch"]

# Nur "climate" - Comfort/Standby-Sollwerte (climate.set_temperature)
# funktionieren nur mit echten climate-Entitäten, anders als das einfache
# Ein/Aus von Luftentfeuchter/Klimaanlage.
HEATING_DOMAINS = ["climate"]

# UI-Hinweis (kein erzwungener Filter, siehe Lektion 36) für die Auswahl der
# Sommermodus-Vorhersagequelle - sowohl eine echte weather-Entität als auch
# ein sensor (z. B. ein Template-Sensor mit der Vorhersage als Attribut/
# state) sind sinnvoll.
SUMMER_MODE_FORECAST_DOMAINS = ["sensor", "weather"]

# Fenstersperre/Rollladen: entweder eine "cover"-Entität (auf/zu) oder eine
# "switch"-Entität (1 = herunterfahren+sperren, 0 = hochfahren+entsperren).
SHUTTER_DOMAINS = ["cover", "switch"]

# Anwesenheitsprüfung für Push-Benachrichtigungen: person- oder
# device_tracker-Entität.
PRESENCE_DOMAINS = ["person", "device_tracker"]

# Mindest-Einspeiseleistung (Watt), ab der ein Gerät eingeschaltet werden
# darf, falls ein Leistungssensor konfiguriert ist. 0 = jede vorhandene
# Einspeisung reicht aus. Gilt nur für das Einschalten, nicht fürs Ausschalten.
DEFAULT_MIN_SURPLUS_POWER = 0.0

# Verzögerung (Minuten), bevor ein bereits laufendes Gerät wegen dauerhaft zu
# geringer Einspeisung abgeschaltet wird. Verhindert Abschalten bei kurzen
# Einspeise-Schwankungen (z. B. vorbeiziehende Wolke).
DEFAULT_POWER_GRACE_PERIOD = 15

# Typische Wohnraum-Heizungswerte: Standby knapp unter, Comfort knapp über
# der Schwelle - siehe CONF_HEATING_THRESHOLD_TEMP in const.py oben.
DEFAULT_HEATING_THRESHOLD_TEMP = 20.0
DEFAULT_HEATING_COMFORT_TEMP = 21.0
DEFAULT_HEATING_STANDBY_TEMP = 17.0

# Tiefste der drei Heizungsstufen - siehe CONF_HEATING_NIGHT_TEMP oben.
DEFAULT_HEATING_NIGHT_TEMP = 16.0

# Opt-out (nicht Opt-in) - siehe CONF_HEATING_USE_PRESET_MODE oben.
DEFAULT_HEATING_USE_PRESET_MODE = True

# Vorschlagsliste für die vier Preset-Namen-Felder in den GLOBALEN
# Einstellungen (siehe _heating_preset_selector() in config_flow.py) - dort
# gibt es anders als im Raum-Formular keine konkrete Heizungs-Entität,
# deren tatsächlich gemeldete preset_modes sich auslesen ließen (jeder Raum
# kann eine andere Entität haben). Bewusst NUR die acht offiziellen,
# in homeassistant.components.climate.const definierten PRESET_*-Werte
# (nicht als Import, um keine Abhängigkeit von internen HA-Modulnamen
# einzugehen, siehe Lektion 40) - keine zusätzlichen, unverifizierten
# Vermutungen für herstellerspezifische Namen (z. B. "building_protection"),
# analog zur in Lektion 48 kritisierten, vermutlich falschen Ergänzung bei
# COMMON_TEMP_ATTRIBUTES. Das Feld bleibt über custom_value trotzdem frei
# editierbar, falls die tatsächliche Entität einen anderen Namen meldet.
COMMON_HEATING_PRESET_MODES = [
    "comfort",
    "eco",
    "home",
    "sleep",
    "away",
    "boost",
    "activity",
    "none",
]

# Standard-Startzeiten für neue Installationen des optionalen Heizungs-
# Zeitplans (siehe CONF_HEATING_SCHEDULE_ENABLED oben) - Comfort ab dem
# Morgen, Nacht-Absenkung ab spätem Abend, Wochenende mit üblichem späterem
# Aufsteh-/Schlafengehzeitpunkt. Standby hat bewusst keinen Standardwert
# (leer = Profil nicht genutzt). Die Werte werden nur beim Anlegen des
# globalen Eintrags gesetzt, nicht beim Speichern aufgefüllt - sonst ließe
# sich eine Startzeit nie leeren.
DEFAULT_HEATING_COMFORT_START_WEEKDAY = "06:00:00"
DEFAULT_HEATING_COMFORT_START_WEEKEND = "08:00:00"
DEFAULT_HEATING_NIGHT_START_WEEKDAY = "22:00:00"
DEFAULT_HEATING_NIGHT_START_WEEKEND = "23:00:00"

# Manuelle Übersteuerung der Heizung: ein von Hand (oder durch eine andere
# Automation) geänderter Preset/Sollwert bleibt bis zum nächsten
# Moduswechsel der Regeln erhalten, höchstens aber so viele Stunden.
HEATING_MANUAL_OVERRIDE_MAX_HOURS = 24

# Abwesenheit (Heizung): "weg" gilt erst, wenn ALLE Personen so lange
# ununterbrochen nicht "home" sind (GPS-Rauschen: home <-> not_home im
# Minutentakt). Die Rückkehr wirkt sofort. Bewertet wird bei der nächsten
# Neubewertung (Personen-Wechsel oder 5-Minuten-Takt).
HEATING_PRESENCE_AWAY_DELAY_MINUTES = 10
# Fußbodenheizung (träge, Vorheizzeit 2 h): erst nach so langer Abwesenheit,
# sonst wäre der Raum bei kurzen Wegen beim Heimkommen kalt.
HEATING_PRESENCE_AWAY_DELAY_MINUTES_FLOOR = 60

# Übliche Heizgrenztemperatur (klassischer HVAC-Richtwert, "heating degree
# day"-Basistemperatur) - ab einer Tages-Vorhersage von/über diesem Wert
# bringt Heizen kaum noch Komfortgewinn. Siehe CONF_SUMMER_MODE_THRESHOLD_TEMP.
DEFAULT_SUMMER_MODE_THRESHOLD_TEMP = 18.0

# Priorität bei Konflikt zwischen Winter-Höchstdauer und noch bestehendem
# Feuchtigkeits-Lüftungsbedarf. True (Standard) = Luftfeuchtigkeit hat
# Vorrang (Winter-Höchstdauer wird bei Bedarf ignoriert). False = die
# Winter-Höchstdauer wird strikt durchgesetzt, auch bei noch hoher
# Luftfeuchtigkeit. Frostschutz hat davon unabhängig immer Vorrang.
CONF_HUMIDITY_PRIORITY_OVER_DURATION = "humidity_priority_over_duration"
DEFAULT_HUMIDITY_PRIORITY_OVER_DURATION = True

# Duscherkennung: verzögert die Öffnen-Empfehlung wegen Luftfeuchtigkeit,
# solange die Luftfeuchtigkeit gerade schnell ansteigt (typisch beim
# Duschen) - Lüften direkt während des Duschens bringt nichts, da weiter
# Dampf entsteht. Erkennung rein anhand des Anstiegs des bereits
# konfigurierten Luftfeuchtigkeitssensors, kein zusätzlicher Sensor nötig.
# Standard aus, nur pro Raum einstellbar (Abschnitt "Sensoren") - keine
# globale Einstellung, da nur für Räume mit Dusche/Badewanne relevant.
CONF_SHOWER_DETECTION_ENABLED = "shower_detection_enabled"
CONF_SHOWER_RISE_THRESHOLD = "shower_rise_threshold"
# Optionaler eigener Temperatursensor NUR für die Duscherkennung (ersetzt dort
# die Raum-Temperaturquelle; Lüften/Frost/Heizung nutzen sie weiter).
CONF_SHOWER_TEMPERATURE_ENTITY = "shower_temperature_entity"
# Sprachansage, wenn die erkannte Dusche länger als diese Zeit (Minuten)
# ununterbrochen läuft - einmal pro Dusche, nur über die media_player-
# Lautsprecher des Raums (Sprachausgabe), nur mit aktivierter Duscherkennung.
# Standard 0 = aus (bestehende Installationen ändern sich nicht).
CONF_SHOWER_MAX_DURATION = "shower_max_duration_minutes"
DEFAULT_SHOWER_MAX_DURATION = 0
# Extreme Luftfeuchtigkeit (%): ab diesem Wert läuft der Luftentfeuchter auch bei
# zu geringer Einspeiseleistung (Mindest-Einspeiseleistung und Karenz-Abschaltung
# gelten dann nicht). Pausen (offenes Fenster), Tankstatus und Höchstlaufzeit
# bleiben unverändert wirksam. 0 = aus.
CONF_DEHUMIDIFIER_EXTREME_HUMIDITY = "dehumidifier_extreme_humidity"
DEFAULT_DEHUMIDIFIER_EXTREME_HUMIDITY = 80
DEFAULT_SHOWER_DETECTION_ENABLED = False
# %-Punkte relative Luftfeuchtigkeit pro Minute, oberhalb der ein laufendes
# Duschen angenommen wird.
DEFAULT_SHOWER_RISE_THRESHOLD = 1.5
# Zeitfenster (Minuten), über das der Anstieg gemessen wird - je kürzer,
# desto schneller reagiert die Erkennung auf ein Ende des Duschens, aber
# desto störanfälliger gegen kurze Messschwankungen. Bewusst fest verdrahtet,
# nicht über die UI einstellbar.
SHOWER_RISE_LOOKBACK_MINUTES = 10
# Mindest-Verlaufslänge (Minuten), bevor die Duscherkennung überhaupt
# bewertet: direkt nach einem Start/Neuladen der Integration ist der
# Feuchteverlauf leer - ein normaler Ausschlag des Sensors (z. B. bei offenem
# Fenster) sähe dann schon nach 1-2 Minuten wie ein Duschen aus. Betrifft nur
# die ersten Minuten nach dem Start bzw. nach einem Sensorausfall, im
# Normalbereich ist der Verlauf ohnehin voll.
SHOWER_MIN_HISTORY_MINUTES = 3
# Mindestanstieg (%-Punkte relative Luftfeuchtigkeit) im Beobachtungsfenster,
# unabhängig von der Rate: liegt über dem normalen Rauschen des Hygrometers
# (typisch +-3 bis 5, in Spitzen bis ca. 9 Punkte bei offenem Fenster), eine
# echte Dusche steigt um deutlich mehr (typisch +30 bis 40 Punkte).
SHOWER_MIN_RISE_POINTS = 8.0
# Bei niedrigem Ausgangswert ist ein größerer Anstieg nötig:
# max(SHOWER_MIN_RISE_POINTS, Faktor * (100 - Tiefpunkt)), höchstens
# SHOWER_MAX_RISE_POINTS (20 -> 20 Punkte, 40 -> 15, 50 -> 12,5, 75 -> 8).
SHOWER_RISE_HEADROOM_FACTOR = 0.25
SHOWER_MAX_RISE_POINTS = 20.0
# Ein kurzer, nie angesagter Lauf unter dieser Dauer wird beim Zusammenfassen
# (SHOWER_MERGE_MINUTES) nicht mitgezählt.
SHOWER_MERGE_MIN_RUN_MINUTES = 5.0
# Beginn der Dusche = Einsetzen des Anstiegs (Lektion 221):
# Ende der flachen Phase am Tiefpunkt (Werte höchstens so viele Punkte darüber),
# höchstens so viele Minuten vor der Erkennung.
SHOWER_PLATEAU_TOLERANCE = 2.0
SHOWER_MAX_BACKDATE_MINUTES = 4.0

# Ende der Dusche (siehe SmartVentilationBinarySensor._shower_end_reason()):
# Das 10-Minuten-Fenster der Anstiegs-Rate allein erkennt das Ende erst, wenn
# der Anstieg aus dem Fenster gerutscht ist (viele Minuten nach dem Ausschalten).
# Zusätzlich gilt die Dusche als beendet, sobald die Luftfeuchtigkeit nicht
# mehr steigt (Plateau/Absinken, solange der Sensor nicht gesättigt ist) oder
# die Raumtemperatur vom Höchstwert fällt. Bewusst fest verdrahtet.
# Luftfeuchtigkeit gilt als gesättigt (der Sensor kann nicht höher anzeigen und
# Plateau/Absinken sind dann nicht erkennbar), ab diesem Wert:
SHOWER_HUMIDITY_SATURATED = 97.0
# Ende, wenn die Luftfeuchtigkeit so viele %-Punkte unter ihren Höchstwert
# seit Start der Dusche gefallen ist ...
SHOWER_END_HUMIDITY_DROP = 3.0
# ... oder so lange (Minuten) keinen neuen Höchstwert mehr erreicht hat.
SHOWER_END_NO_PEAK_MINUTES = 3.0
# Beginnt innerhalb dieser Zeit (Minuten) nach dem Ende wieder eine Dusche,
# gilt sie als dieselbe: Start und Dauer laufen dann über die ganze Dusche
# (eine echte Dusche hat oft kurze Pausen, die die Ende-Erkennung sonst in
# mehrere Duschen zerlegt).
SHOWER_MERGE_MINUTES = 10.0
# Temperatur-Kriterium (hilft, wenn die Luftfeuchtigkeit gesättigt ist): nur
# gültig, wenn die Temperatur während der Dusche um mindestens diesen Wert (°C)
# über den Ausgangswert gestiegen ist ...
SHOWER_MIN_TEMP_RISE = 0.3
# ... Ende, sobald sie um diesen Wert (°C) unter ihren Höchstwert gefallen ist.
SHOWER_END_TEMP_DROP = 0.3
# Gesättigter Feuchtesensor: Solange die Temperatur in den letzten so vielen
# Minuten noch auf einen neuen Höchstwert gestiegen ist, endet die Dusche nicht
# über die Anstiegs-Rate (sie wäre sonst ca. 10 Minuten nach der Sättigung
# vorbei) - höchstens so viele Minuten nach dem Start (Sicherheitsnetz).
SHOWER_TEMP_RISE_RECENT_MINUTES = 8.0
SHOWER_SATURATED_MAX_MINUTES = 30.0
# Während einer laufenden Dusche wird jede Minute neu bewertet (sonst nur bei
# Sensoränderung bzw. alle 5 Minuten - bei unverändertem Messwert, z. B. auf
# dem Plateau, käme kein Ereignis).
SHOWER_TICK_SECONDS = 60

# Konfigurierbare Benachrichtigungstexte (nur in den globalen Einstellungen
# "Smart Climate Optionen" - {raum} wird durch den jeweiligen Raumnamen
# ersetzt). Über _effective() aufgelöst wie die anderen Werte - technisch
# wäre damit sogar ein zukünftiger Raum-Override ohne weitere Codeänderung
# möglich, aktuell aber bewusst nur global im Formular angeboten.
CONF_MSG_OPEN_HUMIDITY = "msg_open_humidity"
CONF_MSG_OPEN_CO2 = "msg_open_co2"
CONF_MSG_OPEN_TEMP = "msg_open_temp"
CONF_MSG_CLOSE_FROST = "msg_close_frost"
CONF_MSG_CLOSE_HEAT = "msg_close_heat"
CONF_MSG_CLOSE_DURATION = "msg_close_duration"
CONF_MSG_CLOSE_HUMIDITY = "msg_close_humidity"
CONF_MSG_CLOSE_CO2 = "msg_close_co2"
CONF_MSG_CLOSE_OUTDOOR_WARMER = "msg_close_outdoor_warmer"
CONF_MSG_CLOSE_OUTDOOR_WETTER = "msg_close_outdoor_wetter"
CONF_MSG_CLOSE_DEFAULT = "msg_close_default"
CONF_MSG_REMINDER = "msg_reminder"
CONF_MSG_TANK_FULL = "msg_tank_full"
CONF_MSG_SHOWER_LONG = "msg_shower_long"
CONF_MSG_DEVICE_WINDOW_CONFLICT = "msg_device_window_conflict"

DEFAULT_MSG_OPEN_HUMIDITY = (
    "Bitte das Fenster im {raum} öffnen - die Luftfeuchtigkeit liegt mit "
    "{wert} über dem Schwellenwert von {schwelle}."
)
DEFAULT_MSG_OPEN_CO2 = (
    "Bitte das Fenster im {raum} öffnen - der CO2-Wert liegt mit {wert} "
    "über dem Schwellenwert von {schwelle}."
)
DEFAULT_MSG_OPEN_TEMP = (
    "Bitte das Fenster im {raum} zum Lüften öffnen - die Innentemperatur "
    "liegt mit {wert} über dem Schwellenwert von {schwelle}, draußen ist "
    "es kühler."
)
DEFAULT_MSG_CLOSE_FROST = (
    "Bitte das Fenster im {raum} wegen Frostgefahr wieder schließen - die "
    "Außentemperatur liegt mit {wert} auf/unter der Frostschutz-Grenze "
    "von {schwelle}."
)
DEFAULT_MSG_CLOSE_HEAT = (
    "Bitte das Fenster im {raum} wieder schließen - draußen ist es mit "
    "{wert} zu heiß, um sinnvoll zu lüften (Hitzeschutz-Grenze: "
    "{schwelle})."
)
DEFAULT_MSG_CLOSE_DURATION = (
    "Das Fenster im {raum} ist schon {wert} offen - bitte wegen der Kälte "
    "draußen wieder schließen (Höchstdauer: {schwelle})."
)
DEFAULT_MSG_CLOSE_HUMIDITY = (
    "Die Luftfeuchtigkeit im {raum} liegt mit {wert} wieder im normalen "
    "Bereich (Schwellenwert: {schwelle}) - Fenster kann geschlossen "
    "werden."
)
DEFAULT_MSG_CLOSE_CO2 = (
    "Der CO2-Wert im {raum} liegt mit {wert} wieder im normalen Bereich "
    "(Schwellenwert: {schwelle}) - Fenster kann geschlossen werden."
)
DEFAULT_MSG_CLOSE_OUTDOOR_WARMER = (
    "Draußen ist es mit {wert} jetzt wärmer als im {raum} ({schwelle}) - "
    "bitte Fenster wieder schließen."
)
DEFAULT_MSG_CLOSE_OUTDOOR_WETTER = (
    "Draußen ist die Luft mit {wert} inzwischen feuchter als im {raum} "
    "({schwelle}) - Lüften würde die Luftfeuchtigkeit jetzt erhöhen statt "
    "senken, bitte Fenster wieder schließen."
)
DEFAULT_MSG_CLOSE_DEFAULT = (
    "Bitte das Fenster im {raum} wieder schließen - die Innentemperatur "
    "liegt mit {wert} auf/unter dem Schwellenwert von {schwelle}."
)
DEFAULT_MSG_REMINDER = (
    "Erinnerung: Das Fenster im {raum} sollte noch geöffnet sein "
    "({wert}, Schwellenwert {schwelle})."
)
DEFAULT_MSG_TANK_FULL = (
    "Der Wassertank des Luftentfeuchters im {raum} ist voll - bitte leeren."
)
DEFAULT_MSG_SHOWER_LONG = (
    "Die Dusche im {raum} läuft schon seit {wert} Minuten."
)
DEFAULT_MSG_DEVICE_WINDOW_CONFLICT = (
    "Bitte das Fenster im {raum} schließen - {geraet} arbeitet sonst gegen "
    "die einströmende Luft."
)

# Allgemeine Texte für die SPRACHAUSGABE (nur {raum}, keine Messwerte oder
# Schwellen) - fest eingebaut, nicht einstellbar. App-Push und persistente
# Benachrichtigung nutzen weiterhin die einstellbaren Texte oben (mit
# {wert}/{schwelle}); Wassertank, Fenster-Gerät-Konflikt und Duschdauer
# bleiben für alle Kanäle gleich.
DEFAULT_TTS_MSG_OPEN_HUMIDITY = (
    "Bitte das Fenster im {raum} öffnen, weil die Luftfeuchtigkeit zu hoch ist."
)
DEFAULT_TTS_MSG_OPEN_CO2 = (
    "Bitte das Fenster im {raum} öffnen, weil der CO2-Wert zu hoch ist."
)
DEFAULT_TTS_MSG_OPEN_TEMP = (
    "Bitte das Fenster im {raum} zum Lüften öffnen, weil es drinnen zu warm "
    "und draußen kühler ist."
)
DEFAULT_TTS_MSG_CLOSE_FROST = (
    "Bitte das Fenster im {raum} wegen Frostgefahr wieder schließen."
)
DEFAULT_TTS_MSG_CLOSE_HEAT = (
    "Bitte das Fenster im {raum} wieder schließen, weil es draußen zu heiß "
    "ist."
)
DEFAULT_TTS_MSG_CLOSE_DURATION = (
    "Das Fenster im {raum} ist schon lange offen. Bitte wegen der Kälte "
    "draußen wieder schließen."
)
DEFAULT_TTS_MSG_CLOSE_HUMIDITY = (
    "Die Luftfeuchtigkeit im {raum} ist wieder normal. Das Fenster kann "
    "geschlossen werden."
)
DEFAULT_TTS_MSG_CLOSE_CO2 = (
    "Der CO2-Wert im {raum} ist wieder normal. Das Fenster kann geschlossen "
    "werden."
)
DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WARMER = (
    "Draußen ist es jetzt wärmer als im {raum}. Bitte das Fenster wieder "
    "schließen."
)
DEFAULT_TTS_MSG_CLOSE_OUTDOOR_WETTER = (
    "Draußen ist die Luft jetzt feuchter als im {raum}. Bitte das Fenster "
    "wieder schließen."
)
DEFAULT_TTS_MSG_CLOSE_DEFAULT = (
    "Bitte das Fenster im {raum} wieder schließen, es ist wieder kühl genug."
)
DEFAULT_TTS_MSG_TANK_FULL = "Im {raum} ist der Wassertank voll. Bitte leeren."

# Aussprache-Korrekturen nur für die Sprachausgabe (Teilstring-Ersetzung vor
# dem Sprechen); Push/Web-Texte bleiben unverändert.
TTS_PRONUNCIATION: dict[str, str] = {}
DEFAULT_TTS_MSG_DEVICE_WINDOW_CONFLICT = (
    "Bitte das Fenster im {raum} schließen. {geraet} arbeitet sonst gegen "
    "die einströmende Luft."
)
DEFAULT_TTS_MSG_REMINDER = (
    "Erinnerung: Das Fenster im {raum} sollte noch geöffnet sein."
)

# --- Dashboard-Darstellung (nur globale Einstellungen, Bubble-Card-Modul
# "climate_status", siehe dashboard.py und CLAUDE.md Lektion 111) ---
# Werte stehen als Attribute am Sensor "Smart Climate Darstellung", das
# Modul liest sie live; fehlt ein Wert, gilt der jeweilige Standard.
CONF_DASH_TINT = "dash_tint"  # farbiger Hintergrund nach Raumstatus
CONF_DASH_HEAT_BAR = "dash_heat_bar"  # Preset-/Ventilbalken
CONF_DASH_HEAT_CORNERS = "dash_heat_corners"  # Ventilwert nur auf der geraden Kante, Rundungen als Kappen
CONF_DASH_HEAT_RADIUS = "dash_heat_radius"  # Eckenradius der Kachel in px (nur mit den Ecken-Schaltern, gilt für beide Balken)
CONF_DASH_COVER_CORNERS = "dash_cover_corners"  # wie dash_heat_corners, für den Rollladenbalken
CONF_DASH_COVER_BAR = "dash_cover_bar"  # Rollladenbalken
CONF_DASH_HEAT_SIDE = "dash_heat_side"  # "left" | "right"
CONF_DASH_COVER_SIDE = "dash_cover_side"  # "left" | "right"
CONF_DASH_BAR_WIDTH = "dash_bar_width"  # px
CONF_DASH_BORDER_WIDTH = "dash_border_width"  # px
CONF_DASH_LINE_HEIGHT = "dash_line_height"  # px
CONF_DASH_EXTRA_SIZE = "dash_extra_size"  # % der Schriftgröße
CONF_DASH_TEMP_TIME = "dash_temp_time"  # Sekunden
CONF_DASH_EXTRA_TIME = "dash_extra_time"  # Sekunden je Wechselwert
CONF_DASH_EXTRA_1 = "dash_extra_1"  # erster Wechselwert
CONF_DASH_EXTRA_2 = "dash_extra_2"  # zweiter Wechselwert

DEFAULT_DASH_TINT = True
DEFAULT_DASH_HEAT_BAR = True
DEFAULT_DASH_HEAT_CORNERS = False
DEFAULT_DASH_COVER_CORNERS = False
DEFAULT_DASH_HEAT_RADIUS = 14
DEFAULT_DASH_COVER_BAR = True
DEFAULT_DASH_HEAT_SIDE = "left"
DEFAULT_DASH_COVER_SIDE = "right"
DEFAULT_DASH_BAR_WIDTH = 8
DEFAULT_DASH_BORDER_WIDTH = 1
DEFAULT_DASH_LINE_HEIGHT = 50
DEFAULT_DASH_EXTRA_SIZE = 80
DEFAULT_DASH_TEMP_TIME = 8
DEFAULT_DASH_EXTRA_TIME = 2
DEFAULT_DASH_EXTRA_1 = "humidity"
DEFAULT_DASH_EXTRA_2 = "co2"
DASH_EXTRA_OPTIONS = ("humidity", "relative", "co2", "dewpoint", "off")
DASH_SIDE_OPTIONS = ("left", "right")
CONF_DASH_WINDOW_SIGNAL = "dash_window_signal"  # Darstellung des Raumstatus am Fenster-Button
CONF_DASH_WINDOW_RING_WIDTH = "dash_window_ring_width"  # Ringbreite in px
CONF_DASH_WINDOW_ICON_COLOR = "dash_window_icon_color"  # Symbol im Fenster-Button in der Signalfarbe
DEFAULT_DASH_WINDOW_ICON_COLOR = False
CONF_DASH_WINDOW_FILL = "dash_window_fill"  # veraltet (1.20.0), wird beim Start migriert
CONF_DASH_WINDOW_FILL_ACTION = "dash_window_fill_action"  # Fensterfarbe bei Handlungsbedarf
CONF_DASH_WINDOW_FILL_NOTICE = "dash_window_fill_notice"  # Fensterfarbe bei Hinweis
DASH_WINDOW_FILL_COLORS = {
    "default": "",  # unverändert (Farbe aus dem Fensterzustand, z. B. subbutton_typfarben)
    "darkblue": "#0D47A1",
    "nightblue": "#1A2B45",
    "anthracite": "#2B2F36",
    "lightblue": "#90CAF9",
    "paleblue": "#BBDEFB",
    "iceblue": "#E3F2FD",
}
DEFAULT_DASH_WINDOW_FILL = "default"
DEFAULT_DASH_WINDOW_SIGNAL = "j"
DEFAULT_DASH_WINDOW_RING_WIDTH = 2
DASH_WINDOW_SIGNAL_OPTIONS = ("off", "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v")

DASHBOARD_SIGNAL = "ha_smart_ventilation_dashboard_update"

# ---------------------------------------------------------------------------
# Raumtypen (Stufe 1, Lektion 132): Vorbelegung der Heizungs-Temperaturen und
# der Zeitplan-Startzeiten je Raumtyp. Die Richtwerte hier sind der Standard;
# Anpassungen des Nutzers stehen im globalen Eintrag unter
# CONF_ROOM_TYPE_PROFILES ({Raumtyp: {Schlüssel: Wert}}, nur abweichende
# Werte; ein leerer String bei einer Startzeit heißt "Profil nicht genutzt").
# Seit 1.35.0 gehören auch die Lüftungsschwellen (Temperatur/Luftfeuchtigkeit/
# CO2, je öffnen/schließen) zum Raumtyp. Für alle ROOM_TYPE_KEYS gilt:
# Raum-Override -> Raumtyp (angepasst, sonst Richtwert); die globale Ebene
# entfällt. Ein Raum ohne (gültigen) Typ gilt als "Nebenraum"
# (ROOM_TYPE_FALLBACK, siehe binary_sensor.py:_effective()).
# ---------------------------------------------------------------------------
CONF_ROOM_TYPE = "room_type"
CONF_ROOM_TYPE_PROFILES = "room_type_profiles"
# Nur im Formular, wird nie gespeichert: welcher Raumtyp als Nächstes
# bearbeitet werden soll.
CONF_ROOM_TYPE_EDIT = "room_type_edit"
ROOM_TYPE_NONE = "none"
# Auswahl "Übersicht anzeigen" im globalen Feld "Raumtyp bearbeiten".
ROOM_TYPE_OVERVIEW = "overview"
ROOM_TYPE_LABELS = {
    "living": "Wohn- und Esszimmer",
    "bedroom": "Schlafzimmer",
    "kids": "Kinderzimmer",
    "office": "Büro",
    "kitchen": "Küche",
    "bathroom": "Bad",
    "hallway": "Flur",
    "utility": "Nebenraum",
}
ROOM_TYPE_FALLBACK = "utility"
# Marker im globalen Eintrag: Umstellung der Schwellen auf Raumtypen
# (1.35.0, __init__.py:_migrate_room_type_thresholds) ist erledigt.
CONF_ROOM_TYPE_THRESHOLDS_MIGRATED = "room_type_thresholds_migrated"
ROOM_TYPE_THRESHOLD_KEYS = (
    CONF_TEMP_THRESHOLD_OPEN,
    CONF_TEMP_THRESHOLD_CLOSE,
    CONF_HUMIDITY_THRESHOLD_OPEN,
    CONF_HUMIDITY_THRESHOLD_CLOSE,
    CONF_CO2_THRESHOLD_OPEN,
    CONF_CO2_THRESHOLD_CLOSE,
)
ROOM_TYPE_TEMP_KEYS = (
    CONF_HEATING_COMFORT_TEMP,
    CONF_HEATING_STANDBY_TEMP,
    CONF_HEATING_NIGHT_TEMP,
)
ROOM_TYPE_START_KEYS = (
    CONF_HEATING_COMFORT_START_WEEKDAY,
    CONF_HEATING_STANDBY_START_WEEKDAY,
    CONF_HEATING_NIGHT_START_WEEKDAY,
    CONF_HEATING_COMFORT_START_WEEKEND,
    CONF_HEATING_STANDBY_START_WEEKEND,
    CONF_HEATING_NIGHT_START_WEEKEND,
)
ROOM_TYPE_KEYS = ROOM_TYPE_THRESHOLD_KEYS + ROOM_TYPE_TEMP_KEYS + ROOM_TYPE_START_KEYS


def _room_type_profile(comfort, standby, night, vent, **starts):
    """vent = (Temp. öffnen, Temp. schließen, Feuchte öffnen, Feuchte
    schließen, CO2 öffnen, CO2 schließen)."""
    profile = dict(zip(ROOM_TYPE_THRESHOLD_KEYS, vent))
    profile.update({
        CONF_HEATING_COMFORT_TEMP: comfort,
        CONF_HEATING_STANDBY_TEMP: standby,
        CONF_HEATING_NIGHT_TEMP: night,
    })
    names = {
        "comfort_wd": CONF_HEATING_COMFORT_START_WEEKDAY,
        "standby_wd": CONF_HEATING_STANDBY_START_WEEKDAY,
        "night_wd": CONF_HEATING_NIGHT_START_WEEKDAY,
        "comfort_we": CONF_HEATING_COMFORT_START_WEEKEND,
        "standby_we": CONF_HEATING_STANDBY_START_WEEKEND,
        "night_we": CONF_HEATING_NIGHT_START_WEEKEND,
    }
    for short, value in starts.items():
        profile[names[short]] = value
    return profile


# Startzeiten, die ein Raumtyp nicht nennt, gelten als "Profil nicht genutzt".
# Lüftungsschwellen (1.35.0) nach Praxisdaten (12 Monate Sensor-Statistik):
# Wohnraum unverändert 23/20, Bad 26 (Duschen treiben es auf 25-27 °C).
ROOM_TYPE_DEFAULTS = {
    "living": _room_type_profile(
        21, 18, 17, (23, 20, 60, 50, 1000, 800),
        comfort_wd="06:30:00", comfort_we="09:00:00",
        night_wd="22:30:00", night_we="23:30:00",
    ),
    "bedroom": _room_type_profile(
        19, 17, 16, (22, 17, 60, 50, 1000, 800),
        comfort_wd="06:00:00", comfort_we="09:00:00",
        standby_wd="07:30:00", standby_we="10:30:00",
        night_wd="21:30:00", night_we="22:30:00",
    ),
    "kids": _room_type_profile(
        21, 18, 18, (24, 18, 60, 50, 1000, 800),
        comfort_wd="06:30:00", comfort_we="09:00:00",
        standby_wd="07:30:00",
        night_wd="20:30:00", night_we="21:00:00",
    ),
    "office": _room_type_profile(
        21, 17, 16, (24, 19, 60, 50, 1000, 800),
        comfort_wd="07:00:00", comfort_we="09:00:00",
        standby_wd="18:00:00", standby_we="00:00:00",
        night_wd="19:00:00", night_we="19:00:00",
    ),
    "kitchen": _room_type_profile(
        20, 17, 16, (25, 19, 60, 50, 1200, 900),
        comfort_wd="06:30:00", comfort_we="09:00:00",
        standby_wd="21:30:00", standby_we="22:30:00",
        night_wd="23:00:00", night_we="23:00:00",
    ),
    "bathroom": _room_type_profile(
        23, 18, 17, (26, 20, 60, 50, 1000, 800),
        comfort_wd="06:00:00", standby_wd="08:00:00", night_wd="22:00:00",
        comfort_we="09:00:00", standby_we="11:00:00", night_we="23:00:00",
    ),
    # Flur 23 °C öffnen: im Flur OG schaltet diese Schwelle die Klimaanlage.
    "hallway": _room_type_profile(
        20, 17, 16, (23, 19, 60, 55, 1000, 800),
        comfort_wd="06:00:00", night_wd="22:00:00",
        comfort_we="09:00:00", night_we="22:30:00",
    ),
    # Nebenraum (Hauswirtschafts-, Abstell-, Technikraum, Keller): kein
    # Zeitplan, niedrige Heizwerte.
    "utility": _room_type_profile(18, 16, 15, (26, 17, 60, 50, 1000, 800)),
}


def room_type_value(profiles, room_type, key):
    """(gilt, Wert) für einen vom Raumtyp vorbelegten Schlüssel.

    `gilt` ist False, wenn der Schlüssel nicht zu den vom Raumtyp
    vorbelegten gehört (dann gilt die normale Auflösung). Ein unbekannter
    oder fehlender Raumtyp gilt als ROOM_TYPE_FALLBACK ("Nebenraum"). Der
    Wert ist die Anpassung des Nutzers, sonst der Richtwert des Typs; bei
    Startzeiten ohne Wert None (Profil nicht genutzt). Ein leerer String
    zählt als None."""
    if key not in ROOM_TYPE_KEYS:
        return False, None
    if room_type not in ROOM_TYPE_DEFAULTS:
        room_type = ROOM_TYPE_FALLBACK
    custom = (profiles or {}).get(room_type) or {}
    value = custom[key] if key in custom else ROOM_TYPE_DEFAULTS[room_type].get(key)
    return True, (None if value == "" else value)

# Protokoll der Heizmodus-Wechsel: Anzahl Einträge (Attribute dürfen für den
# Recorder nicht zu groß werden) und wie lange nach einem eigenen Befehl ein
# passender Wechsel noch der Integration zugeordnet wird.
HEATING_SWITCH_LOG_SIZE = 20
HEATING_COMMAND_ATTRIBUTION_SECONDS = 600
