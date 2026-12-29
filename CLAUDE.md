# CLAUDE.md – Projektkontext für Claude Code

Diese Datei fasst zusammen, was in einer ausführlichen Entwicklungs-Session
mit Claude (claude.ai-Chat) zu diesem Projekt erarbeitet wurde – gedacht als
Einstiegspunkt, damit Claude Code nicht bei null anfängt. Sie ersetzt nicht
die README.md und den Ordner `docs/` (das ist die eigentliche Nutzerdokumentation), sondern
ergänzt sie um Dinge, die nur "hinter den Kulissen" während der Entwicklung
wichtig wurden.

## Projektüberblick

Home-Assistant Custom Integration `ha_smart_ventilation` (Anzeigename seit
0.59.0 "Smart Climate", technischer Domain-Name unverändert
`ha_smart_ventilation`, siehe Lektion 43): pro Raum ein
`binary_sensor.lueften_empfohlen_<raum>`, der
anhand von Innen-/Außentemperatur und -luftfeuchtigkeit empfiehlt, ob
gelüftet werden sollte. Zusätzlich optionale Steuerung von Luftentfeuchter,
Klimaanlage und Heizung (Comfort-/Standby-Sollwerte), sowie drei
Benachrichtigungswege (Sprachausgabe/TTS, App Push, persistente
Web-Benachrichtigung).

Aktuelle Version: siehe `custom_components/ha_smart_ventilation/manifest.json`.
GitHub: `ludgerbeckmann/ha_smart_ventilation` (Domain `ha_smart_ventilation`).

## Feste Arbeitsanweisungen (immer befolgen, ohne erneute Aufforderung)

- **Vor jeder inhaltlichen Umsetzung (Code-Änderung, neue/geänderte
  Config-Flow-Felder, neue Entitäten, Doku-Änderungen mit Verhaltens-
  Auswirkung) zuerst eine kurze Zusammenfassung der geplanten Umsetzung im
  Chat posten und auf Bestätigung/Korrektur durch den Nutzer warten, bevor
  mit Branch/Commit/PR begonnen wird** (seit 0.60.0, vom Nutzer
  ausdrücklich gewünscht: "es macht mehr Sinn, dass du zukünftig zuerst
  bei Änderungen diese Zusammenfassung ausgibst, bevor es umgesetzt wird,
  um nochmal sicherzustellen, dass alles wie erwartet umgesetzt wird").
  Die Zusammenfassung nennt knapp: welche Dateien/Bereiche betroffen sind,
  welche neuen Optionen/Entitäten/Konstanten entstehen, wie sich das
  Verhalten ändert, und - bei Unklarheiten im Auftrag - welche Annahmen
  getroffen wurden. Kein vollständiger Implementierungsplan mit Codezeilen
  nötig, aber genug, damit der Nutzer Scope und Ansatz vorab erkennen und
  bei Bedarf korrigieren kann, BEVOR Code geschrieben wird - nicht erst im
  fertigen Diff/PR. Gilt für jede inhaltliche Änderung, nicht nur
  besonders große oder mehrdeutige; eine bereits laufende `AskUserQuestion`-
  Rückfrage zur Scope-Klärung ersetzt diese Zusammenfassung nicht
  automatisch, da sie meist nur einzelne Unklarheiten klärt, nicht den
  gesamten geplanten Umsetzungsumfang. Rein exploratorische Fragen ("was
  hältst du von X", siehe bereits bestehende allgemeine Regel dazu)
  bleiben davon unberührt - dort wird ohnehin nicht ungefragt umgesetzt.
- **Dashboard-Karte (nur noch die JS-Karte `www/smart-climate-card.js`; die
  Markdown-Karte wurde vom Nutzer gelöscht und aus der README entfernt, seit
  0.87.0):** Die Karte wird von der Integration automatisch als
  Lovelace-Ressource ausgeliefert - kein Einfügen von Karten-Code durch den
  Nutzer, kein `card_version`, kein Posten von Karten-Code im Chat. Jede
  Änderung an der Karte bekommt einen normalen `manifest.json`-Versionsbump
  und wird lokal getestet (jsdom für Logik, Chromium/Playwright für Layout,
  dichter Breiten-Sweep 280-430 px; `NODE_PATH=/opt/node22/lib/node_modules`).
  Nach dem Update muss die Companion-App vollständig neu gestartet werden
  (Cache).
- **Nach Bestätigung der Umsetzung: Branch → Commit → Push → PR → CI-
  Verifikation → Merge (Squash) → Feature-Branch auf neuen `main`-Stand
  zurücksetzen komplett selbstständig durchführen, ohne vor dem Merge
  nochmal separat nachzufragen** (seit dieser Session ausdrücklich vom
  Nutzer gewünscht: "Zukünftig alle Änderungen auch immer direkt
  mergen."). Die unter dem ersten Punkt oben beschriebene
  Vorab-Zusammenfassung mit Bestätigung VOR der Umsetzung bleibt davon
  unberührt - die hier gemeinte Nachfrage ist ausschließlich der
  zusätzliche "soll ich jetzt mergen?"-Schritt NACH bereits erfolgter
  Bestätigung/Umsetzung, der damit entfällt.

## Dateistruktur (Kurzreferenz)

```
custom_components/ha_smart_ventilation/
├── __init__.py          # Setup/Unload, automatisches Anlegen + sofortiges
│                          Neuanlegen des globalen Eintrags bei Löschung
├── binary_sensor.py     # Kernlogik: Bewertung, Benachrichtigung, Geräte
├── config_flow.py       # Config-/Options-Flow für Räume + globale Optionen
├── const.py             # Alle CONF_*/DEFAULT_*-Konstanten
├── sensor.py            # Sensoren: absolute Luftfeuchtigkeit + Taupunkt (Raum + Außen), Raumstatus (Ampel)
├── dashboard.py         # Dashboard-Darstellung: Attribute für das Bubble-Card-Modul + Modul-Installation
├── bubble/climate_status.yaml  # mitgeliefertes Bubble-Card-Modul (wird nach /config/bubble_card/modules kopiert)
├── www/smart-climate-card.js  # JS-Dashboard-Karte (+ schlanker Editor)
├── diagnostics.py       # "Diagnose herunterladen" - Config + Live-Zustand
│                          referenzierter Sensoren, zur Ferndiagnose
├── strings.json / translations/{de,en}.json
brand/                   # Icons (Root UND custom_components/.../brand/ - beide nötig)
.github/release.yml               # Release-Notes-Kategorisierung
.github/workflows/auto-release.yml # Automatisches Tag+Release bei Versionsbump
README.md                # Kurze Einstiegsseite (HACS-Marketplace zeigt sie an), Schnellstart + Link-Tabelle
docs/                    # Ausführliche Nutzerdokumentation: einrichtung, logik, geraete-und-heizung,
                         # sensoren, dashboard, fehlersuche, entwicklung (je .md)
```

## Zentrales Architekturprinzip: `_effective()`

Praktisch jeder konfigurierbare Wert (Schwellenwerte, Sensoren,
Benachrichtigungsmethoden) folgt demselben Muster:

1. Raum-Override, falls im Raum explizit gesetzt
2. sonst globale Einstellung aus dem Eintrag "Smart Climate Optionen"
   (`CONF_IS_GLOBAL: True`, feste `unique_id` über `GLOBAL_SETTINGS_UNIQUE_ID`)
3. sonst fest einprogrammierter `DEFAULT_*`-Wert

Implementiert in `binary_sensor.py` als `self._effective(key, hardcoded_default)`
(für Skalare/Booleans) und `self._effective_list(key)` (für Listen - eine
leere Liste zählt dort anders als bei `_effective()` als "nicht gesetzt").

**Wichtig:** Diese Auflösung passiert **live bei jeder Neubewertung**, nicht
einmalig beim Speichern. Änderungen an den globalen Einstellungen wirken
sich also automatisch auf alle Räume ohne eigenen Override aus, ohne dass
der Raum neu gespeichert werden muss. Das gilt inzwischen auch für die
Benachrichtigungsmethoden (Sonos/App/Persistent) - ursprünglich wurde dafür
einmalig eine `CONF_NOTIFY_METHOD`-Liste beim Speichern berechnet und
gespeichert; das wurde bewusst auf Live-Auflösung umgestellt, siehe Git-Historie.

Die globalen Einstellungen selbst werden automatisch angelegt (`__init__.py`:
`async_setup` + `async_step_import` in `config_flow.py`) und bei Löschung
über `async_remove_entry` sofort neu erzeugt - der Eintrag soll laut
Anforderung immer existieren. Home Assistant erlaubt grundsätzlich das
Löschen jedes Eintrags; das kann nicht verhindert werden, nur die sofortige
Neuerstellung danach.

## Bekannte Stolperfallen / gelernte Lektionen

**1. `py_compile` prüft keine fehlenden Imports.** Ein Name, der nur in
einer Funktion referenziert, aber nirgends importiert wird, fällt bei
reiner Syntaxprüfung nicht auf (führte einmal zu einem Bug, der ALLE Räume
lahmgelegt hat: fehlende `DEFAULT_TEMP_THRESHOLD_OPEN` etc.). Nach jeder
Änderung an `binary_sensor.py` oder `config_flow.py` zusätzlich prüfen:

```python
import re
content = open("binary_sensor.py").read()  # oder config_flow.py
import_match = re.search(r"from \.const import \(\n(.*?)\n\)", content, re.DOTALL)
imported = set(re.findall(r"[A-Z][A-Z0-9_]*", import_match.group(1)))
all_used = set(re.findall(r"\b(CONF_[A-Z0-9_]+|DEFAULT_[A-Z0-9_]+|NOTIFY_METHOD_[A-Z0-9_]+|TTS_PLAYBACK_MODE_[A-Z0-9_]+|GLOBAL_[A-Z0-9_]+|DOMAIN)\b", content))
print("Fehlend:", sorted(all_used - imported))
```

**2. Sensor-Ausfall beim Neustart ≠ "nicht konfiguriert".** Ein
konfigurierter, aber gerade `unavailable`/`unknown` gemeldeter
Außensensor (typisch während Home Assistant startet/stoppt, wenn andere
Integrationen noch laden) darf **nicht** wie "gar kein Sensor konfiguriert"
behandelt werden. Für "gar nicht konfiguriert" ist eine **permissive**
Standardannahme richtig (z. B. "Lüften hilft vermutlich"); für
"konfiguriert, aber gerade keine Daten" muss es **konservativ** sein
(kein Öffnen auf dieser Basis, Frostschutz blockiert vorsorglich) - sonst
gibt's Fehlalarme bei jedem Neustart. Siehe `frost_block`,
`outdoor_cooler_enough`, `outdoor_drier_enough` in `binary_sensor.py`.

**3. `RestoreEntity` ist Pflicht.** Ohne Zustandswiederherstellung über
Neustarts hinweg startet die Entität immer bei "aus" und erkennt bei der
ersten Neubewertung fälschlich einen Zustandswechsel (samt
Benachrichtigung), obwohl sich nichts geändert hat.

*(Die Lektionen 4-7, 17, 29, 30, 32, 39 und 69 betrafen ausschließlich die seit 0.87.0 gelöschte Jinja-/Markdown-Karte und wurden in 1.22.3 entfernt; die Nummern bleiben unbesetzt. Die Hinweise in den übrigen Lektionen auf "Karte"/"Jinja" sind Historie.)*

**8. `{platzhalter}` in `strings.json`/`translations/*.json` niemals als
reinen Beispieltext in `description`/`data_description` schreiben - auch
nicht in einfachen Anführungszeichen escaped.** Home Assistants Frontend
rendert diese Texte über ICU MessageFormat (formatjs) - jedes `{wort}`
darin wird als echter, zu befüllender Platzhalter interpretiert, nicht
als Literal. Ohne übergebenen Wert zeigt die Oberfläche statt des Texts
einen Fehler wie `[formatjs Error: MISSING_VALUE] The intl string context
variable "raum" was not provided...`. Betroffen war z. B. die
Beschreibung der Benachrichtigungstexte, die `{raum}`/`{wert}`/
`{schwelle}` als Beispiel nennt.

Der ursprüngliche Fix (`'{raum}'` in einfachen Anführungszeichen, laut
ICU-Syntax reiner Text) behob zwar den formatjs-Fehler im Frontend, fiel
aber bei der ersten Einrichtung von `.github/workflows/validate.yml`
(hassfest) durch: hassfest hat eine eigene, unabhängige Regel
(`script/hassfest/translations.py`,
`RE_PLACEHOLDER_IN_SINGLE_QUOTES = re.compile(r"'{\w+}'")`), die genau
dieses `'{wort}'`-Muster als Fehler ablehnt ("the string should not
contain placeholders inside single quotes") - unabhängig davon, ob
tatsächlich `description_placeholders` übergeben werden. Ein rohes,
unescaped `{wort}` wäre für hassfest zwar erlaubt, würde aber wieder den
ursprünglichen formatjs-Fehler auslösen, da wir keine
`description_placeholders` übergeben (das sind reine Beispieltexte,
keine echten Config-Flow-Platzhalter).

**Endgültiger Fix:** ASCII-geschweifte Klammern in diesen
Beschreibungstexten komplett vermeiden und durch optisch ähnliche, aber
syntaktisch unauffällige Fullwidth-Klammern ersetzen: `｛raum｝` (U+FF5B/
FF5D) statt `{raum}` oder `'{raum}'`. Weder ICU MessageFormat noch
hassfests Regex reagieren auf diese Zeichen, sie sehen für Lesende aber
weiterhin fast identisch aus. Betrifft ausschließlich diese
Beschreibungstexte in `strings.json`/`translations/*.json` - die
eigentlichen, vom Nutzer editierbaren Benachrichtigungsvorlagen
(`DEFAULT_MSG_*` in `const.py`) sind reine Python-Strings und verwenden
`{raum}` etc. ganz normal unescaped für `str.format()`.

**Allgemeinere Lektion:** `validate.yml` (hassfest + HACS) existierte
lange nicht in diesem Repo - Änderungen an `manifest.json`, `hacs.json`
und `strings.json`/`translations/*.json` wurden vorher nie gegen die
tatsächlichen hassfest-/HACS-Schemas geprüft. Bekannte, dadurch erst
nachträglich aufgefallene Verstöße: `manifest.json`-Schlüssel müssen
nach `domain`/`name` strikt alphabetisch sortiert sein; `hacs.json`
erlaubt nur eine feste Schlüsselmenge (`content_in_root`, `country`,
`filename`, `hacs`, `hide_default_branch`, `homeassistant`,
`persistent_directory`, `render_readme`, `zip_release`, `name`) - ein
früher hinzugefügtes `domains`-Feld existiert dort schlicht nicht und
lässt die HACS-Validierung mit "extra keys not allowed" fehlschlagen;
eine Integration mit `async_setup` (siehe `__init__.py`) braucht ein
`CONFIG_SCHEMA` (hier `cv.config_entry_only_config_schema(DOMAIN)`,
da ausschließlich über den Config-Flow einrichtbar). Bei künftigen
Änderungen an diesen Dateien: `validate.yml`-Ergebnis auf `main`
abwarten/prüfen, nicht nur `py_compile`/den Import-Check.

**9. Nicht jede im Raum-Formular referenzierte Entität ist tatsächlich
an den HA-Bereich dieses Raums gebunden.** Beim Einführen der
Bereichs-basierten Sensor-Filterung (`config_flow.py`:
`_area_include_entities`) wurde die Filterung versehentlich auch auf
die **Anwesenheits-Entität** (`person`/`device_tracker`) bei den
Benachrichtigungszielen angewendet. Das ist konzeptionell falsch: eine
Person bzw. ihr Tracking-Gerät ist ortsungebunden und wird in HA so gut
wie nie einem Raum-Bereich zugeordnet - die Filterung lief in der Praxis
entweder ins Leere (Fallback auf unbeschränkt, harmlos) oder, schlimmer,
schränkte die Auswahl auf eine dort zufällig zugeordnete, aber völlig
falsche Entität ein, sodass die eigentlich gewünschte Person gar nicht
mehr wählbar war. Lektion: Vor dem Anwenden einer Bereichs-Filterung auf
ein Feld erst prüfen, ob die dahinterliegende Entität überhaupt sinnvoll
einem Raum zugeordnet sein kann (Sensoren/Lautsprecher/Aktoren: ja -
Personen/Geräte-Tracker: nein).

**10. Ein Architektur-Refactor macht bereits gespeicherte Config-Entry-Daten
nicht automatisch mit.** Die Umstellung von der historischen
`CONF_NOTIFY_METHOD`-Liste (einmalig beim Speichern berechnet) auf die
live über `_effective()` aufgelösten `CONF_MOBILE_ENABLED`/
`CONF_PERSISTENT_ENABLED`-Felder hat für Räume, die seitdem nie neu
gespeichert wurden, keinen der beiden neuen Schlüssel gesetzt - `_effective()`
fand dafür weder einen Raum- noch einen globalen Wert und fiel auf den
fest einprogrammierten Standard `False` zurück. Ergebnis: Räume mit
weiterhin korrekt konfiguriertem Benachrichtigungsziel (`mobile_targets`)
blieben stumm, ohne dass Config-Flow/Options-Flow oder die Anzeige einen
Hinweis darauf gaben - das alte Feld existierte im gespeicherten
Config-Entry einfach unverändert weiter, nur wird es vom neuen Code
nirgends mehr gelesen. Gefunden über eine vom Nutzer hochgeladene
Diagnose-Datei (`entry_data.notify_method` vorhanden, `mobile_enabled`
fehlend). Fix: `_migrate_legacy_notify_method()` in `__init__.py`, läuft
bei jedem `async_setup_entry` einmalig pro Eintrag (danach wirkungslos, da
`CONF_NOTIFY_METHOD` entfernt wird). Lektion: Bei jeder Umstellung von
einem "einmalig berechnet und gespeichert" - auf ein "live aufgelöst"-Muster
(oder allgemein bei jedem Feld-Rename/-Ersatz) explizit prüfen, ob
bestehende, nie neu gespeicherte Einträge dadurch stillschweigend in einen
anderen Zustand fallen - und wenn ja, eine Migration in `async_setup_entry`
ergänzen, nicht nur auf "wird beim nächsten Speichern schon aktualisiert"
hoffen.

**11. Ein einzelner Grund-Code darf nicht zwei unterschiedliche Ursachen
verdecken.** `frost_block` (siehe Lektion 2) blockiert absichtlich
gleichermaßen bei tatsächlich niedriger Außentemperatur UND bei
komplett fehlendem Messwert (Sensor `unavailable`/`unknown`) - beides
sollte weiterhin identisch vorsorglich schließen (das ist richtig so).
Der resultierende `reason`/`letzter_grund`-Wert war aber in beiden
Fällen identisch `"frost"`, wodurch Benachrichtigung und Dashboard eine
konkrete Frostgefahr meldeten ("die Außentemperatur liegt mit {wert}
auf/unter der Frostschutz-Grenze"), obwohl in Wahrheit gar kein
Messwert vorlag - irreführend, gerade weil dieser Fall typischerweise
durch einen Neustart ausgelöst wird (siehe Lektion 2) und die
Außentemperatur zu dem Zeitpunkt oft gar nicht niedrig ist. Erster Fix (0.34.0): `frost_sensor_missing` als eigene Variable neben
`frost_block` eingeführt, die zwei einzelnen Fälle in unterschiedliche
`reason`-Werte aufgeteilt (`"frost"` vs. `"frost_unavailable"`) und dafür
einen eigenen, ehrlichen Benachrichtigungstext
(`CONF_MSG_CLOSE_FROST_UNAVAILABLE`) sowie einen eigenen
Dashboard-Auslöser-Text ergänzt.

Nutzer-Feedback nach diesem ersten Fix: auch der eigene, "ehrliche" Text
war noch zu viel - ein Auslöser-Eintrag ("Frostschutz (Sensor n.
verfügbar)") in der Empfehlungs-Tabelle bei jedem Neustart wurde weiterhin
als störendes Rauschen empfunden, nicht als nützliche Information. Zweiter,
endgültiger Fix: `frost_sensor_missing` löst zwar weiterhin das
vorsorgliche Schließen aus (Sicherheit bleibt unverändert bestehen), aber
`_last_reason` wird für diesen Fall explizit auf `None` gesetzt statt auf
`"frost_unavailable"`, und die Benachrichtigung wird komplett unterdrückt
(`silent_frost_close` in `binary_sensor.py`) - dadurch verschwundene, jetzt
tote Textbausteine (`CONF_MSG_CLOSE_FROST_UNAVAILABLE`,
`msg_close_frost_unavailable` in `strings.json`/`translations/*.json`,
das zugehörige Optionsfeld) wurden komplett entfernt statt nur
unbenutzt liegen zu lassen. Lektion: Wann immer ein und dieselbe Aktion
(hier: schließen) aus einem "echten" Grund und einem "wir wissen es
nicht, spielen aber sicher"-Grund ausgelöst werden kann, muss die
konservative Sicherheitsmaßnahme selbst (hier: das Schließen)
unverändert bestehen bleiben - ob sie aber überhaupt eine sichtbare
Meldung/einen Tabelleneintrag verdient, ist eine **separate** Frage, die
der Nutzer entscheidet, nicht automatisch mit "ja, aber ehrlich
formuliert" zu beantworten ist.

**Nachtrag (0.35.1), erneutes Beispiel für Lektion 10:** Direkt nach dem
zweiten Fix meldete der Nutzer, der alte Auslöser-Text erscheine
weiterhin. Ursache: `letzter_grund="frost_unavailable"` war in genau
diesem Raum schon **vor** dem Update gespeichert worden, und
`_last_reason` wird ausschließlich innerhalb des
Zustandswechsel-Zweigs (`if new_state != self._attr_is_on:`) neu
berechnet. Bleibt der Sensor weiterhin dauerhaft nicht verfügbar, bleibt
der Raum durchgehend "aus" - es gibt also gar keinen neuen
Zustandswechsel, der den veralteten Wert überschreiben könnte. Bei jedem
Neustart stellt `RestoreEntity` (`async_added_to_hass`) den alten,
längst obsoleten Attributwert einfach unverändert wieder her. Fix:
Beim Wiederherstellen wird der Wert `"frost_unavailable"` explizit
ausgeschlossen (wie ein nicht vorhandenes Attribut behandelt, `_last_reason`
bleibt `None`). Lektion, die Lektion 10 präzisiert: Es reicht nicht, nur
Felder zu betrachten, die komplett fehlen können ("nie neu gespeichert,
seit der Rename passiert ist") - auch ein Wert, der schlicht **niemals
neu berechnet wird**, weil die zugehörige Bedingung (hier: ein
Zustandswechsel) einfach nicht eintritt, bleibt für immer auf dem
Stand vor dem Update stehen. Bei jedem entfernten `reason`-/Code-Wert
diesen Fall explizit prüfen: kann die Entität in einem Zustand
"stecken bleiben", in dem der alte Wert nie neu geschrieben wird?

**12. Frost-/Hitzeschutz brauchte eine Debounce-Zeit für das erzwungene
Schließen, nicht nur für das Blockieren des Öffnens (0.36.0).** Nutzer-
Meldung: der Frostschutz schließt "zu schnell" - Nachfrage ergab, dass die
tatsächliche Außentemperatur nachts noch weit von der Frostschutz-Grenze
entfernt war, ein Flackern nahe der Schwelle also ausgeschlossen werden
konnte. Wahrscheinlichste Ursache: ein einzelner unplausibler
Ausreißer-Messwert einer der (hier: drei kombinierten) Außentemperatur-
Quellen, auf den `frost_block`/`close_by_frost` bis dahin ungefiltert und
sofort reagierte - jeder einzelne Messwert unterhalb der Grenze reichte,
um eine bereits aktive Öffnen-Empfehlung samt Benachrichtigung zu beenden.
Die eigentliche Fehlerursache ließ sich nachträglich nicht mehr zweifelsfrei
belegen (weder das HA-Systemlog noch der Logbuch-Export enthielten den
fraglichen Zeitpunkt - Logbuch protokolliert bei `device_class: opening`
grundsätzlich keine "Schließen"-Ereignisse, nur "Öffnen"), das Debounce-
Konzept wurde aber unabhängig davon als sinnvolle generelle Absicherung
umgesetzt.

Fix: `_frost_cold_since` (Zeitstempel, analog zum bereits vorhandenen
Muster `_dehumidifier_low_power_since`/`_ac_low_power_since` für die
Einspeiseleistung) verfolgt, seit wann die Außentemperatur *ununterbrochen*
tatsächlich (nicht: fehlend) auf/unter der Frostschutz-Grenze liegt. Das
erzwungene Schließen (`close_by_frost`) greift für einen echten Messwert
erst, wenn das neue, konfigurierbare `CONF_FROST_DEBOUNCE_MINUTES`
(Standard 10 Minuten, 0 = deaktiviert, per `_effective()` raum- oder
global überschreibbar) erreicht ist. Bewusst **nicht** debounct: das reine
Blockieren einer neuen Öffnen-Empfehlung (`frost_block`, bleibt sofort
wirksam - konservativ zu bleiben ist risikofrei) und der Fall eines
fehlenden Sensors (`frost_sensor_missing`, bleibt ebenfalls sofort und
weiterhin stumm wirksam, siehe Lektion 11 - dort gibt es keinen Messwert,
der "anhalten" könnte). Lektion: Ein Debounce/Hysterese-Bedarf betrifft oft
nur eine von mehreren Verwendungen ein und derselben Bedingung
(hier: `frost_block`) - die konservative "Öffnen blockieren"-Seite einer
Sicherheitsbedingung braucht i. d. R. keine Verzögerung (das Risiko eines
zu späten Blockierens ist einseitig), während die aktive "bereits offenen
Zustand beenden"-Seite von einem einzelnen Ausreißer-Messwert unnötig
Fehlalarme auslösen kann - beide Seiten sollten daher nicht automatisch
denselben Debounce-Wert erben, sondern einzeln bewertet werden.

**Nachtrag (0.36.1), Korrektur der eigenen Lektion 12:** Nutzer-Meldung,
mehrere Räume seien nach einem HA-Neustart wieder "auf Frostschutz"
gegangen - mit Diagnose-Beleg (aktuelle Außentemperatur 13,8 °C, weit über
der Grenze, Auslöser trotzdem "Frostschutz" mit Zeitstempel exakt zur
Neustart-Zeit). Der ursprüngliche Fix (0.36.0) hatte den fehlenden-Sensor-
Fall bewusst OHNE Debounce gelassen ("dort gibt es keinen Messwert, der
anhalten könnte") - das war zu kurz gedacht: Man kann sehr wohl verfolgen,
seit wann ein Sensor ununterbrochen fehlt, genau wie bei einem echten
Messwert. Ein HA-Neustart ist zudem der typische Moment, in dem der
Außensensor kurzzeitig noch lädt (siehe Lektion 2) - also genau der Fall,
den der fehlende-Sensor-Zweig unverzögert durchließ und der (bei mehreren
Räumen mit demselben globalen Außensensor) gleich mehrere Räume auf einmal
betraf. Fix: `_frost_cold_since` zu `_frost_block_since` verallgemeinert -
verfolgt jetzt, seit wann `frost_block` (die Bedingung, die sowohl einen
echten niedrigen Messwert als auch einen fehlenden Sensor abdeckt)
ununterbrochen aktiv ist, statt zwei getrennte Fälle mit unterschiedlicher
Verzögerung zu behandeln. `frost_sensor_missing` wird weiterhin separat
ausgewertet, aber nur noch dafür, ob das schließlich erzwungene Schließen
einen Auslöser-Eintrag bekommt (echter Messwert) oder stumm bleibt
(fehlender Sensor) - nicht mehr dafür, ob überhaupt gewartet wird.
Lektion, die Lektion 12 präzisiert: "Es gibt hier keinen Wert, der
anhalten könnte" ist kein Grund, einen Debounce auszulassen - man kann
genauso gut verfolgen, wie lange ein *Zustand* (hier: "kein Wert
vorhanden") anhält, wie man einen *Messwert* verfolgt. Vor jeder
bewussten Asymmetrie zwischen zwei Fällen derselben Bedingung noch einmal
prüfen, ob die Begründung wirklich zwei unterschiedliche Risikoprofile
beschreibt - oder nur eine vermeidbare Vereinfachung ist.

**13. Ein "historischer Grund" ist nicht dasselbe wie ein "aktuell
gültiger Grund" - und die Dashboard-Karte hatte das lange durcheinander
geworfen (0.37.0).** Direkt im Anschluss an Lektion 12 meldete der Nutzer
(Raum Küche): Auslöser zeigte "Frostschutz" mit Zeitstempel exakt zum
letzten Neustart, obwohl die aktuelle Außentemperatur (14,3 °C) meilenweit
über der Frostschutz-Grenze lag - der Debounce-Fix allein hatte das
zugrundeliegende Anzeige-Problem also nicht gelöst, nur seine Häufigkeit
verringert. Ursache: `letzter_grund` wird ausschließlich beim tatsächlichen
Zustandswechsel geschrieben (siehe Lektionen 10/11) und bleibt danach exakt
so stehen, bis der nächste echte Wechsel passiert - unabhängig davon, ob
die ursprüngliche Ursache (hier: ein einzelner Ausreißer-Messwert oder eine
kurze Sensor-Nichtverfügbarkeit beim Neustart, siehe Lektion 12) längst
nicht mehr zutrifft. Für Temperatur/Luftfeuchtigkeit/CO2 wurde das bereits
in einem früheren Schritt behoben (Auslöser + Hervorhebung live aus den
angezeigten Werten/Schwellen berechnet, nicht aus `letzter_grund`) - für
Frost-/Hitzeschutz fehlte dafür aber bis dahin schlicht die Datenbasis: die
Frostschutz-/Hitzeschutz-Grenze war kein Dashboard-Attribut, die Karte
konnte "ist es aktuell wirklich kalt/heiß genug" also gar nicht selbst
nachrechnen und musste sich auf die (potenziell veraltete) Historie
verlassen. Fix: `schwelle_frostschutz`/`schwelle_hitzeschutz` als neue,
schlanke Attribute ergänzt (nur die beiden Zahlenwerte, kein zusätzlicher
Zustand) - die Karte prüft Frost/Hitze jetzt genauso live wie die anderen
drei Größen (aktuelle Außentemperatur gegen die neue Schwelle), in der
korrekten Priorität (Frost/Hitze vor Luftfeuchtigkeit/CO2/Temperatur, wie
in `binary_sensor.py`). `letzter_grund` bleibt nur noch Rückfallwert für
die zwei Fälle, die sich wirklich nicht aus angezeigten Werten
nachrechnen lassen (Winter-Höchstdauer, Sommer-Fall - dafür fehlen
Toleranz-Marge bzw. bisherige Öffnungsdauer als Attribut; das könnte man
grundsätzlich ebenso ergänzen, wurde hier aber als seltenerer Fall
zurückgestellt). Lektion: Bei jeder auf `letzter_grund` (oder allgemein
einem nur-bei-Zustandswechsel geschriebenen Attribut) basierenden
Anzeige zuerst fragen, ob eine **live** Neuberechnung aus bereits
vorhandenen oder leicht ergänzbaren Attributen möglich ist, bevor man
sich mit dem historischen Wert (und seiner unvermeidlichen Staleness)
abfindet - ein Debounce/Filter an der Quelle (wie in Lektion 12) macht
das Problem seltener, löst aber nicht das grundsätzliche Anzeige-Problem
"zeigt Vergangenheit, wo Gegenwart gemeint ist".

**14. `description_placeholders` mit echten `{platzhalter}` ist der
Normalfall - Lektion 8s Fullwidth-Klammer-Trick ist nur ein Workaround
für Text OHNE echte Platzhalterbefüllung (0.38.0).** Bei der Frage "wie
zeigt man im Raum-Formular den aktuell wirksamen globalen Wert an, an dem
man sich beim Setzen eines Overrides orientieren kann" wurde `data_description`
(HA-Hinweistext je Formularfeld) mit einem echten, pro Formularaufruf neu
berechneten `{global_<feldname>}`-Platzhalter kombiniert: `config_flow.py`
liest dafür bei jedem `async_show_form()` für den Raum-Schritt (sowohl
Config- als auch Options-Flow) über `_room_override_placeholders()` den
aktuellen Wert aus den globalen Einstellungen (bzw. dessen Standardwert)
für jedes per `_override_selector()` überschreibbare Feld aus und übergibt
ihn als `description_placeholders`. Anders als bei Lektion 8 muss hier
NICHT auf Fullwidth-Klammern (`｛｜｝`) ausgewichen werden - die dortige
Regel greift nur, wenn ein `{wort}` im Text steht, OHNE dass tatsächlich
ein passender Wert übergeben wird (reiner Beispieltext); hier wird der
Wert bei jedem Rendern des Formulars neu und korrekt befüllt, also ist
ein echtes, unescapetes `{global_temp_threshold_open}` genau richtig und
nötig (führt weder zu einem formatjs- noch zu einem hassfest-Fehler).
Wichtig: der aktuelle globale Wert wird NUR im Hinweistext angezeigt,
NICHT über `suggested_value` ins leere Feld vorbefüllt - das würde beim
Speichern ohne Änderung einen Override auf genau diesen Wert einfrieren
(dauerhaft losgelöst von künftigen Änderungen der globalen Einstellung),
statt wie gewollt "leer = folgt weiterhin live der globalen Einstellung"
zu bleiben (siehe `_override_selector()`).

**15. Über eine `{% for %}`-Schleife hinweg zählen/akkumulieren geht in
Home Assistants Jinja-Sandbox nur über `namespace()`, nicht über normales
`{% set %}` (0.39.0).** Für eine Übersichts-Tabelle am Kartenanfang
(Anzahl Räume je Icon-Status 🟢/🟠/🔴) mussten Werte aus JEDER
Schleifen-Iteration aufsummiert werden - ein normales `{% set count = ... %}`
scheidet dafür aus, weil (anders als bei `{% if %}`, siehe frühere
Erfahrung mit `match_icon`/`highlight_ok`) ein `{% for %}` in Jinja pro
Durchlauf einen eigenen Scope aufmacht; Änderungen darin gehen nach jeder
Iteration wieder verloren. Jinja2s `namespace()`-Objekt ist genau dafür
gedacht und wird von Home Assistants Sandbox ausdrücklich erlaubt (anders
als z. B. `list.append()`, siehe Lektion 4) - `{% set ns = namespace(...) %}`
vor der Schleife, darin `{% set ns.attr = ... %}` zum Fortschreiben.
Genutzt außerdem, um die einzelnen Raum-Blöcke selbst erst in `ns.rooms`
zu sammeln (statt sie direkt pro Iteration auszugeben) - nötig, weil die
Übersichts-Tabelle VOR der Raumliste erscheinen soll, ihre Werte (die
Zählung) aber erst NACH Durchlauf aller Räume feststehen; erst nach
`{% endfor %}` wird die endgültige Reihenfolge (Übersicht, dann
`ns.rooms`) ausgegeben.

Für die dabei ebenfalls neu angezeigte Versionsnummer wurde bewusst
NICHT die Version fest im Karten-Text hinterlegt (müsste bei jedem
Release manuell im Dashboard nachgezogen werden) und auch nicht separat
in `const.py` dupliziert (zweite Quelle der Wahrheit, könnte von
`manifest.json` abweichen) - stattdessen liest `__init__.py:async_setup()`
sie einmalig zur Laufzeit über Home Assistants eigene
`homeassistant.loader.async_get_integration(hass, DOMAIN)` aus (liefert
u. a. `.version`, direkt aus `manifest.json` geparst) und legt sie unter
einem neuen `hass.data[DOMAIN]`-Schlüssel (`VERSION_KEY`, analog zum
bereits bestehenden `GLOBAL_ENTRY_ID_KEY`-Muster) ab; `binary_sensor.py`
liest das nur noch synchron aus und exponiert es als
`integration_version`-Attribut (identisch für jeden Raum). `manifest.json`
bleibt dadurch die einzige Stelle, an der die Version tatsächlich steht.

**16. Nicht jeder "echte" Schließen-Grund ist gleich dringend - manche
dürfen ohne Benachrichtigung bleiben, ohne dafür "silent" wie in Lektion 11
zu sein (0.40.0).** Auf die Frage, ob es für CO2 einen "zu niedrig"-
Gefahrenfall gibt (analog zu Frost/Hitze bei der Temperatur): nein - ein
CO2-Wert unter der Schließen-Schwelle bedeutet nur "Luftqualität wieder
gut genug", kein Sicherheitsrisiko. Der Nutzer folgerte daraus: das
Schließen wegen CO2-Rückgang sollte dann auch nicht zwingend eine
Benachrichtigung erzeugen. Wichtiger Unterschied zu Lektion 11
(`silent_frost_close`): dort gab es GAR KEINEN echten Messwert (Sensor
fehlte), weshalb sowohl die Benachrichtigung als auch der `reason`/
`letzter_grund`-Wert selbst unterdrückt wurden (`_last_reason = None`),
um keine irreführende Anzeige zu erzeugen. Hier dagegen gibt es einen
echten, korrekten Messwert - `reason = "co2"` bleibt ehrlich gesetzt
(Diagnose/Dashboard funktionieren unverändert), nur die Benachrichtigung
selbst entfällt (`silent_co2_close` in `binary_sensor.py`, gesetzt bevor
`_attr_is_on` überschrieben wird, da die Prüfung `should_close and
self._attr_is_on` denselben - dann bereits veralteten - Zustand braucht
wie die vorausgehende `elif`-Kette). Lektion: "Silent" (keine Anzeige)
und "keine Benachrichtigung" sind zwei unabhängige Entscheidungen, die
aus unterschiedlichen Gründen getroffen werden - fehlender Messwert
(Lektion 11) rechtfertigt beides, ein echter, nur nicht dringender
Messwert rechtfertigt nur Letzteres.

**18. Die Web-Benachrichtigung hatte ein "clean notification"-Muster
(automatisches Auflösen, sobald sich eine Empfehlung erledigt hat)
längst über `persistent_notification.dismiss`, das App-Push aber nicht
(0.42.0).** Auf die Anforderung, dieselbe Klarheit auch für Push
sicherzustellen, ergaben sich zwei separate Auslöser, nicht nur einer:
(a) ein echter Zustandswechsel der Empfehlung selbst (spiegelbildlich
zum bereits bestehenden Verhalten der Web-Benachrichtigung) und (b) der
Fall, dass die Person das Fenster bereits von sich aus bedient hat,
während die zugrunde liegenden Werte sich noch gar nicht normalisiert
haben - hier bleibt `self._attr_is_on` unverändert (kein
Zustandswechsel), nur `_window_action_needed()` wechselt von "Aktion
nötig" zu "bereits erledigt". Fix: Home Assistants App-Benachrichtigung
unterstützt genau dafür einen `tag` im `data`-Feld von
`notify.send_message` - eine neue Nachricht mit demselben `tag` ersetzt
eine bereits angezeigte automatisch (praktisch z. B. bei "bitte öffnen"
→ "bitte schließen", ohne zwei Benachrichtigungen gleichzeitig stehen zu
lassen), und `message: "clear_notification"` mit demselben `tag` löst
sie ganz ohne Ersatz auf. `_mobile_notification_active` (nicht über
Neustarts hinweg wiederhergestellt, bewusst wie bereits `_last_notified_at`
- siehe Kommentar dort) verfolgt, ob aktuell überhaupt eine Push-
Benachrichtigung offen "aussteht"; `_maybe_clear_mobile_notification()`
prüft nach **jeder** Neubewertung (nicht nur bei einem Zustandswechsel,
da auch der Fensterkontakt selbst eine verfolgte, Neubewertungen
auslösende Entität ist) einheitlich `_window_action_needed(self._attr_is_on)`
und deckt damit beide Fälle (a) und (b) mit derselben Prüfung ab, statt
zwei getrennte Sonderfälle zu behandeln. Lektion: Wenn ein Kanal (hier:
Web-Benachrichtigung) bereits ein "löst sich automatisch auf"-Muster
implementiert, das ein anderer, strukturell ähnlicher Kanal (hier: Push)
noch nicht hat, prüfen, ob die Bedingung für "erledigt" beim zweiten
Kanal wirklich identisch mit einem Zustandswechsel ist, wie beim ersten
- hier war sie es nicht: die Fensterkontakt-Bedienung allein reicht
bereits aus, ganz ohne dass sich die eigentliche Empfehlung selbst
ändert.

**Nachtrag (0.43.0):** Direkt nach 0.42.0 fragte der Nutzer, ob dasselbe
auch für die persistente Web-Benachrichtigung gilt - Antwort: nein, war
es nicht. Fall (a) (echter Zustandswechsel) war für die Web-Benachrichtigung
schon immer über `persistent_notification.dismiss` in `_notify()` abgedeckt
gewesen (das bestand ja schon vor 0.42.0 und war gerade das Vorbild für den
Push-Fix) - aber Fall (b) (Fensterkontakt allein löst das Bedürfnis auf,
ohne dass sich `self._attr_is_on` ändert) wurde beim Push-Fix nur für den
Push-Kanal ergänzt, nicht für die Web-Benachrichtigung, obwohl dieselbe
Begründung identisch auch dort gilt. Fix: `_maybe_clear_mobile_notification()`
zu `_maybe_clear_notifications()` verallgemeinert - prüft weiterhin
einmalig `_window_action_needed(self._attr_is_on)`, löst bei Erfüllung
aber beide Kanäle auf, sofern jeweils eine eigene `_..._notification_active`-
Flag aktiv ist (`_mobile_notification_active`, neu:
`_persistent_notification_active`, von `_notify()` bei Create/Dismiss
gepflegt). `_mobile_notification_tag()` in `_notification_id()`
umbenannt, da der Bezeichner jetzt für beide Kanäle gemeinsam verwendet
wird (als `tag` bei Push, als `notification_id` bei der Web-
Benachrichtigung - beide nutzten ohnehin schon denselben String). Lektion,
die Lektion 18 präzisiert: Wird ein "löst sich automatisch auf"-Muster für
einen zweiten Kanal um einen neuen Auslösefall erweitert, der ohne
Zustandswechsel auskommt, gilt dieser neue Fall grundsätzlich für JEDEN
Kanal mit demselben Muster gleichermaßen, nicht nur für den Kanal, an dem
die Erweiterung gerade konkret bemerkt/angefragt wurde - beim Ergänzen
also sofort prüfen, ob ein struktur-identischer Nachbar-Kanal (hier: die
Web-Benachrichtigung, die dasselbe Grundmuster schon hatte) denselben
neuen Fall ebenfalls braucht, statt das erst auf explizite Nachfrage
nachzuholen.

**19. `luftentfeuchter_an`/`klimaanlage_an` zeigten nicht den echten
Gerätezustand, sondern nur "hat DIESE Integration das Gerät zuletzt
selbst geschaltet" (0.44.0).** Nutzer-Meldung: "die Klimaanlage ist aktiv
aber es wird nicht auf dem Dashboard angezeigt". Ursache: `_dehumidifier_state`/
`_ac_state` sind rein interne, für `_update_single_device()` gedachte
"zuletzt selbst kommandiert"-Tracker (Zweck: keine doppelten
turn_on/turn_off-Aufrufe, siehe `current is not True`/`current is not
False`-Prüfungen) - sie wurden aber 1:1 auch als Wert für die angezeigten
Attribute `luftentfeuchter_an`/`klimaanlage_an` verwendet. Schaltete der
Nutzer die Klimaanlage manuell oder eine andere Automation sie ein, blieb
`_ac_state` unverändert `False`/`None` (die Integration selbst hat ja
nichts geschaltet) - die Karte zeigte weiterhin ⚫, obwohl das Gerät
tatsächlich lief. Fix: neue Methode `_is_device_on(entity_id)` liest den
Zustand jetzt live direkt von der konfigurierten Geräte-Entität (analog
zum bereits bestehenden Live-Read-Muster für `luftentfeuchter_tank_fehler`,
siehe Nachtrag zu Lektion 7) - unabhängig davon, wer das Gerät geschaltet
hat. Da `climate`-Entitäten (Klimaanlage) kein binäres on/off-`state`-
Schema wie `switch`/`humidifier` haben, sondern echte Betriebsmodi
(`cool`/`heat`/`auto`/... vs. `off`), prüft die Methode dort auf
"Zustand ungleich `off`" statt auf "Zustand gleich `on`". Die internen
`_dehumidifier_state`/`_ac_state`-Tracker selbst bleiben unverändert für
die Steuerungslogik in `_update_single_device()` zuständig - nur die für
die Karte exponierten Attribute wurden auf Live-Lesen umgestellt.
Lektion: Ein intern für eine ganz andere Aufgabe (hier: Idempotenz beim
Schalten) gepflegter Zustands-Tracker beantwortet nicht automatisch die
Frage, die ein nach außen exponiertes Anzeige-Attribut mit ähnlichem
Namen eigentlich beantworten soll ("ist das Gerät an?" vs. "habe ICH es
zuletzt angeschaltet?") - bei jedem Attribut, das für ein Dashboard
gedacht ist, prüfen, ob es wirklich den live abfragbaren Ist-Zustand
widerspiegelt, nicht nur einen internen Kontrollfluss-Zwischenstand.

**20. Ein bewusst dokumentiertes Verhalten kann trotzdem ein Bug bleiben,
wenn es die Nutzer-Erwartung enttäuscht (0.45.0).** Beim Bearbeiten eines
bestehenden Raums (Options-Flow) sitzen das Feld "HA-Bereich" und die
davon abhängigen, gefilterten Sensor-/Geräte-Auswahllisten im selben,
einstufigen Formular - anders als beim Neuanlegen, wo der Bereich in
einem eigenen ersten Schritt gewählt wird (siehe `async_step_user` vs.
`async_step_room`). Home-Assistant-Formulare sind innerhalb eines
einzigen `async_show_form()`-Renderings nicht reaktiv: Auswahllisten
lassen sich nicht live neu berechnen, wenn der Nutzer nur ein anderes
Feld im selben, noch offenen Formular ändert. Der Code nutzte deshalb
bewusst den **gespeicherten** Bereich für die Filterung - mit einem
erklärenden Hinweistext direkt am Feld ("ändern wirkt sich erst beim
nächsten Öffnen dieses Formulars aus") und einem ausführlichen Absatz in
der README. Ein Nutzer meldete das Verhalten trotzdem als Problem
("erst muss ich die Konfiguration speichern und neu öffnen") - er hatte
den Hinweistext entweder nicht gelesen oder ihn zwar gelesen, aber als
unnötige Einschränkung statt als Erklärung wahrgenommen. Fix: Home
Assistant erlaubt zwar keine live-reaktiven Formulare, aber ein Submit
muss nicht zwingend sofort speichern - `async_step_room()` vergleicht
den gerade übermittelten Bereich (`submitted_area_id`) mit dem Bereich,
der die aktuell angezeigten Listen gefiltert hat
(`self._room_filter_area_id`, ein Instanzattribut, das über die Schritte
desselben Flows hinweg erhalten bleibt - analog zum bereits bestehenden
Muster `self._area_id` im Config-Flow). Weichen beide voneinander ab
(Bereich wurde gerade geändert), wird NICHT gespeichert, sondern
dasselbe Formular mit den bereits gemachten übrigen Eingaben und den neu
nach dem geänderten Bereich gefilterten Auswahllisten erneut angezeigt -
ein zweites, unverändertes Speichern übernimmt die Änderungen dann
tatsächlich. Für den häufigen Fall (kein Bereichswechsel) bleibt es beim
bisherigen einzigen Speichern ohne Zwischenschritt. Lektion: Eine im Code
und in der Doku sauber erklärte Einschränkung ist kein Ersatz dafür, sie
tatsächlich zu beheben, wenn eine Behebung möglich ist (hier: über einen
impliziten Submit-Zwischenschritt statt einer echten Live-Reaktivität,
die Home-Assistant-Formulare grundsätzlich nicht bieten) - "gut
dokumentiert" und "kein Bug mehr" sind zwei verschiedene Dinge.

**21. `should_close` musste in "Sicherheit" und "Komfort" aufgeteilt
werden, um eine raumweite Abschaltung nur des Komfort-Teils zu erlauben
(0.46.0).** Auf Nutzerwunsch: eine Schiebetür im Esszimmer, deren
Fensterkontakt den tatsächlichen Zustand nicht zuverlässig widerspiegelt,
sowie ein Raum (Flur OG), in dem eine Klimaanlage die Kühlung ohnehin
unabhängig vom Fenster übernimmt - in beiden Fällen ist eine "bitte
schließen"-Empfehlung nicht sinnvoll umsetzbar bzw. störend. Neue
Raum-Option `CONF_DISABLE_CLOSE_RECOMMENDATION` ("Schließempfehlung
deaktivieren"). Wichtig dabei: `should_close` war bis dahin eine flache
Oder-Verknüpfung aus sieben Einzelbedingungen
(`close_by_temp/humidity/co2/summer_outdoor/duration/frost/heat`) ohne
Unterscheidung zwischen "reiner Komfort" und "Sicherheit" - ein
pauschales `should_close and not disable_close_recommendation` hätte
also auch `close_by_frost`/`close_by_heat` mit abgeschaltet, was gegen
das in diesem Projekt durchgehend befolgte Prinzip verstoßen hätte, dass
Frost-/Hitzeschutz als Sicherheitsmechanismen NIE durch eine
Komfort-Einstellung deaktivierbar sein dürfen (siehe Lektionen 2, 11,
12). Fix: `should_close = close_by_frost or close_by_heat or (not
disable_close_recommendation and (close_by_temp or close_by_humidity or
close_by_co2 or close_by_summer_outdoor or close_by_duration))` - Frost-/
Hitzeschutz stehen jetzt explizit VOR der Klammer und bleiben so in
jedem Fall wirksam, nur die fünf reinen Komfort-Bedingungen (inkl.
Winter-Höchstdauer und Sommer-Fall - beides Energiespar-/Komfort-, keine
Sicherheits-Heuristiken) werden gemeinsam abgeschaltet. Öffnen-
Empfehlungen (`should_open`) sind von der neuen Option unberührt - nur
die "bereits offen, jetzt bitte schließen"-Seite entfällt. Lektion: Bevor
eine neue "Bedingung X abschalten"-Option eingeführt wird, die eine
bereits bestehende Oder-Verknüpfung mehrerer Einzelbedingungen betrifft,
erst prüfen, ob innerhalb dieser Verknüpfung Sicherheits- und reine
Komfort-Gründe vermischt sind - ein pauschales Ausklammern der GESAMTEN
Verknüpfung würde sonst versehentlich auch Sicherheitsmechanismen mit
abschalten, die von der Nutzerabsicht gar nicht gemeint waren.

**22. Eine neue Backend-Option wirkt sich nicht automatisch auf die
Dashboard-Karte aus, wenn diese ihre Werte komplett eigenständig live
berechnet (0.47.2).** Direkt nach Lektion 21 meldete der Nutzer (mit
Screenshot): Im Esszimmer wurde trotz aktivierter "Schließempfehlung
deaktivieren"-Option weiterhin ein CO2-Auslöser mit "Schließen"-Empfehlung
angezeigt (orange). Ursache: Die Dashboard-Karte berechnet Auslöser und
Empfehlung für Temperatur/Luftfeuchtigkeit/CO2 seit Lektion 13 bewusst
**komplett live** aus den angezeigten Messwerten/Schwellen, unabhängig vom
tatsächlichen `should_close` der Integration - genau das macht die Karte
robust gegenüber veralteten `letzter_grund`-Werten (siehe Lektion 13), hat
aber als Kehrseite: Sie wusste schlicht nichts von der neuen, rein im
Backend (`_evaluate()`) wirksamen `disable_close_recommendation`-Option und
berechnete den CO2-Komfort-Auslöser unverändert weiter. Ein Backend-Fix
allein (Lektion 21) reicht also nicht, wenn ein zweiter, unabhängiger
"Konsument" derselben Entscheidung (hier: die Karte) eigene, parallele
Logik hat. Fix: neues Attribut `schliessempfehlung_deaktiviert` (nur
gesetzt, wenn aktiv, analog zu `hat_fenster`) in `extra_state_attributes`
ergänzt; die Karte prüft es jetzt genauso wie die Integration selbst -
Frost-/Hitzeschutz (`frost_live`/`heat_live`) bleiben davon unberührt,
nur die Komfort-Auslöser (`comfort_close`, aus Temperatur/Feuchtigkeit/
CO2/Winter-Höchstdauer/Sommer-Fall zusammengesetzt) werden bei aktiver
Option auf `''` gesetzt - identisch zum Sicherheit/Komfort-Split im
Backend. Lektion: Wann immer eine neue Bedingung eingeführt wird, die
eine Empfehlung beeinflusst, UND die Dashboard-Karte dieselbe Art von
Empfehlung bereits unabhängig live nachrechnet (wie seit Lektion 13 für
Temperatur/Feuchtigkeit/CO2/Frost/Hitze der Fall), sofort mitprüfen, ob
die Karte diese neue Bedingung ebenfalls als Attribut braucht - sonst
klafft zwischen "was die Integration tatsächlich empfiehlt" und "was die
Karte anzeigt" eine Lücke, die dem Nutzer nur zufällig aus genau dem
Blickwinkel auffällt, aus dem er gerade die neue Option nutzt.

**23. Der Außenluft-Vergleich für Luftfeuchtigkeit (`outdoor_drier_enough`)
war nur ein Öffnen-Gate, kein fortlaufend geprüfter Zustand - anders als
beim strukturell identischen Temperatur-Fall (0.48.0).** Nutzer-Frage (mit
Screenshot, Raum Badezimmer): "warum soll das Fenster geöffnet werden,
obwohl die absolute Luftfeuchtigkeit draußen höher ist als drinnen?" -
angezeigt waren 11,9 g/m³ innen gegen 13,4 g/m³ außen, die Karte zeigte
trotzdem "Öffnen" mit Auslöser "Luftfeuchtigkeit". Ursache: `outdoor_drier_enough`
(siehe absolute-vs-relative-Feuchtigkeit-Vergleich, README) wird nur
einmalig beim Übergang von "aus" nach "an" geprüft (`open_by_humidity`,
Teil von `should_open`) - ist die Empfehlung erst einmal aktiv, bleibt sie
bestehen, bis eine der "echten" Schließbedingungen (`close_by_humidity`:
Innen-Luftfeuchtigkeit unter die Schließen-Schwelle) greift. Wird die
Außenluft NACH dem Öffnen absolut feuchter als die Innenluft (z. B. weil es
zu regnen beginnt), gibt es dafür keine Schließbedingung - die Empfehlung
bleibt fälschlich "Öffnen" bestehen, obwohl Lüften die Luftfeuchtigkeit
jetzt nur noch verschlimmern würde. Auffällig: Für Temperatur existiert
genau diese Absicherung bereits (`close_by_summer_outdoor`/`outdoor_warmer_again`
- schließt, wenn die Außentemperatur nach dem Öffnen wieder über die
Innentemperatur + Toleranz-Marge steigt), für Luftfeuchtigkeit fehlte das
strukturell identische Pendant einfach. Fix: neue Bedingung
`outdoor_humidity_confirmed_worse`/`close_by_humidity_outdoor_reversal`,
1:1 nach demselben Muster wie `close_by_summer_outdoor` (schließt nicht,
solange Temperatur oder CO2 noch Lüftungsbedarf anzeigen; reiner
Komfort-Grund, daher über `CONF_DISABLE_CLOSE_RECOMMENDATION` weiterhin
abschaltbar, siehe Lektion 21). Bewusst NUR bei vollständig vorliegenden
Innen-/Außenwerten aktiv, nicht schon bei fehlendem Sensor/Messwert -
anders als beim konservativen Öffnen-Gate (Lektion 2) ist ein fehlender
Wert hier kein Sicherheits-, sondern ein reiner Komfort-Fall, der ohne
positive Bestätigung nicht vorsorglich schließen soll. Neuer Grund-Code
`outdoor_wetter` (Nachricht `CONF_MSG_CLOSE_OUTDOOR_WETTER`, Werte als
absolute Luftfeuchtigkeit in g/m³ statt %, da genau dieser Vergleich die
Bedingung auslöst) - analog zu `outdoor_warmer` von der Dashboard-Karte
nur als Rückfallwert aus `letzter_grund` behandelt (nicht live
nachrechenbar, siehe Lektion 13), inkl. Hervorhebung der passenden
Außen-Zelle (hier: absolute Luftfeuchtigkeit außen, nicht die relative %-
Spalte, da diese die tatsächlich auslösende Größe ist). Lektion: Wird für
eine Größe (hier: Temperatur) ein "Außenluft-Vorteil ist nach dem Öffnen
wieder verschwunden"-Schließmechanismus eingeführt, prüfen, ob eine
strukturell identische zweite Größe (hier: Luftfeuchtigkeit, die genauso
einen einmaligen Außenluft-Vergleich als Öffnen-Gate nutzt) denselben
Mechanismus ebenfalls braucht - ein Öffnen-Gate, das nur beim Übergang
geprüft wird, ist implizit eine Momentaufnahme, die durch spätere
Änderungen der Außenbedingungen ungültig werden kann, ohne dass der Code
das von sich aus bemerkt.

**24. Der Luftentfeuchter lief bislang komplett unabhängig vom
Fenster-Status - auf Nutzer-Nachfrage ("gibt es da noch etwas zu
optimieren, z. B. Berücksichtigung absoluter Luftfeuchtigkeit?") wurde
daraus eine gezielte Pausier-Bedingung, kein genereller
Fenster-Kopplungs-Automatismus (0.49.0).** Auf die (rein informative)
Frage, welche Kriterien beim Ein-/Ausschalten des Luftentfeuchters
mitwirken, folgte die exploratorische Frage nach Optimierungspotenzial.
Erster eigener Vorschlag ("bei offenem Fenster grundsätzlich pausieren")
wäre zu grob gewesen: ein offenes Fenster allein sagt nichts darüber aus,
ob das Lüften die Entfeuchtung unterstützt oder ihr entgegenwirkt - das
hängt exakt von demselben absoluten Außen-/Innen-Luftfeuchtigkeits-
Vergleich ab, der bereits die Fenster-Öffnen-Empfehlung gattet
(`outdoor_drier_enough`, siehe Lektion 23). Der Nutzer korrigierte das
selbst treffend: "ist das Fenster offen und die Luft draußen trockener,
kann der Luftentfeuchter weiterlaufen" - das bereits vorhandene
`outdoor_drier_enough`-Flag ließ sich dafür 1:1 wiederverwenden (keine
doppelte Vergleichslogik nötig), kombiniert mit einem neuen
`_is_window_confirmed_open()`-Helper (bewusst NICHT der bereits
bestehende `_window_action_needed()` - der beantwortet eine andere Frage
für einen anderen Zweck und liefert bei fehlenden Daten absichtlich das
Gegenteil, `True`). Ergebnis: `dehumidifier_pause_open_window = window
offen UND NICHT outdoor_drier_enough` - pausiert bei bestätigt
feuchterer Außenluft ebenso wie bei fehlenden Werten (konservativ, wie
`outdoor_drier_enough` es für sein eigentliches Öffnen-Gate ohnehin
schon vorsieht), bleibt aber wie bisher komplett unbeeinflusst, sobald
entweder kein Fensterkontakt-Sensor oder gar kein
Außen-Luftfeuchtigkeitssensor konfiguriert ist. Lektion: Bei einer
exploratorischen "was könnte man optimieren"-Frage den ersten eigenen,
naheliegenden Vorschlag nicht overengineeren, aber auch nicht zu simpel
lassen - der Nutzer hat hier selbst den entscheidenden Verfeinerungs-
Schritt (welcher Vergleich genau?) beigesteuert; wichtig war, das
bereits vorhandene, für einen strukturell identischen Zweck (Fenster-
Öffnen-Gate) längst etablierte Flag wiederzuerkennen und direkt
wiederzuverwenden, statt eine zweite, eigene Vergleichslogik für den
Luftentfeuchter zu bauen.

**25. Eine zweite, vom Haupt-Sensor abgeleitete Entität führt eine
Reihenfolge-Abhängigkeit beim gleichzeitigen Hinzufügen ein, die leicht zu
übersehen ist (0.50.0).** Auf Nutzerwunsch: der Haupt-Sensor sollte
umbenannt werden (`"Lüften empfohlen ‹Raum›"` → `"‹Raum›
Lüftungsempfehlung"` - reiner `_attr_name`-Wechsel, die Entity-ID bereits
bestehender Räume bleibt dabei unverändert, da sie beim Anlegen einmalig
aus dem damaligen Namen abgeleitet und danach in der Entity-Registry
fixiert wird, nicht bei jedem Neustart neu generiert) und die
Duscherkennung sollte zusätzlich zum bestehenden `duschen_erkannt`-
Attribut eine eigene Entität `"‹Raum› Dusche aktiv"` bekommen - nur
vorhanden, wenn die Duscherkennung für den Raum aktiviert ist. Die neue
Entität (`SmartVentilationShowerBinarySensor`) hat bewusst keinen eigenen
Zustand, sondern liest live `room_sensor.showering` (neue Property) und
wird vom Haupt-Sensor bei jeder Neubewertung mit aktualisiert
(`self._shower_sensor.async_write_ha_state()`, Referenz über
`attach_shower_sensor()` nach dem Anlegen beider Entitäten gesetzt).
Stolperfalle dabei: `async_setup_entry()` übergibt beide Entitäten in
einem einzigen `async_add_entities([room_sensor, shower_sensor])`-Aufruf
- Home Assistant fügt Entitäten aus einem solchen Aufruf nicht garantiert
streng nacheinander hinzu, und der Haupt-Sensor ruft in seinem eigenen
`async_added_to_hass()` bereits synchron `await self._evaluate()` auf,
was sofort `self._shower_sensor.async_write_ha_state()` auslösen würde -
zu diesem Zeitpunkt könnte `shower_sensor.hass` je nach Ausführungsreihen-
folge noch `None` sein (Absturz). Fix: der Schreibaufruf beim Haupt-Sensor
wird mit `self._shower_sensor.hass is not None` abgesichert (überspringt
den allerersten Schreibversuch im Zweifelsfall einfach), UND der
Dusche-Sensor bekommt eine eigene `async_added_to_hass()`, die seinen
Zustand einmalig selbst schreibt, sobald er vollständig hinzugefügt ist -
so kommt der korrekte Startzustand über einen der beiden Wege in jedem
Fall zustande, unabhängig von der tatsächlichen Hinzufüge-Reihenfolge.
Bei diagnostics.py ergab sich eine zweite, verwandte Stolperfalle: die
bisherige Ein-Entität-pro-Raum-Annahme (`next(reg_entry.entity_id for
reg_entry in ...)`, nimmt einfach die erste gefundene Entität) trifft
jetzt für Räume mit aktivierter Duscherkennung nicht mehr zu - ohne Fix
hätte die Diagnose-Datei nicht-deterministisch mal den Haupt-, mal den
Dusche-Sensor als "die" Entität des Raums zeigen können. Fix: gezielt
über die feste `unique_id`-Namenskonvention (`..._lueften_empfohlen` vs.
`..._dusche_aktiv`) auseinandergehalten, statt sich auf Registrierungs-
Reihenfolge zu verlassen. Lektion: Sobald eine Integration von "genau
eine Entität pro Config-Entry" zu "möglicherweise mehrere" wechselt,
jede Stelle im Code prüfen, die bisher stillschweigend genau eine
Entität pro Eintrag angenommen hat (hier: sowohl die
Hinzufüge-Reihenfolge zwischen den Entitäten selbst als auch ein
komplett anderes Modul, das dieselbe Annahme über die Entity-Registry
traf) - eine solche Annahme muss nicht im selben Codepfad stehen wie die
Änderung, die sie bricht.

**26. Eine Bereichs-Filterung auf Auswahllisten (Lektion 9) darf den
bereits gespeicherten Wert eines Felds nie ausschließen - sonst wird ein
Raum permanent unspeicherbar, sobald sich die Bereichs-Zuordnung einer
Entität irgendwo in Home Assistant ändert (0.51.1).** Nutzer-Meldung:
"ich kann die Einstellungen im Esszimmer nicht speichern" - er wollte die
CO2-/Luftfeuchtigkeits-Sensoren entfernen, da diese dem HA-Bereich des
Raums nicht mehr zugeordnet waren, bekam aber `value must be one of
[...] at 'sensors.humidity_entity'`/`'sensors.co2_entity'` - für BEIDE
Felder, obwohl er nur etwas entfernen wollte. Zusätzlich, unabhängig
gemeldet: beim Ändern des HA-Bereichs im Raum-Formular musste er
"zweimal auf OK drücken", damit gespeichert wird. Beides hatte dieselbe
Ursache: `_area_include_entities()` (Lektion 9) berechnet die erlaubte
Auswahlliste für einen `EntitySelector` ausschließlich aus den aktuell
dem Bereich zugeordneten Entitäten passender Domain - der über
`_entity_marker()` als `default=` vorbelegte, bereits gespeicherte Wert
eines Felds wurde dabei nicht automatisch mit aufgenommen. Fällt eine
zuvor gültige Auswahl (z. B. durch eine nachträgliche Bereichs-Umsortierung
in Home Assistant selbst, oder einen geänderten Raum-Bereich) aus dieser
Liste heraus, validiert Home Assistants Data-Entry-Flow den vorbelegten
Schema-Default schon beim bloßen erneuten Anzeigen/Absenden des
Formulars gegen die neue, engere Liste - und zwar BEVOR die eigentliche
`async_step_room()`-Logik (inkl. der in Lektion 20 beschriebenen
"Bereich geändert, Formular neu anzeigen"-Prüfung) überhaupt zum Zug
kommt. Der zweite Bug (zweimal OK) war daher kein eigenständiges
Problem, sondern derselbe Absturz an einer anderen Stelle: der erste
Submit nach einem Bereichswechsel crashte hart statt wie in Lektion 20
vorgesehen sauber neu zu rendern, sobald irgendein bereits gesetztes
Feld durch den neuen Bereich aus der Auswahlliste fiel. Fix:
`_area_include_entities()` bekommt einen neuen, optionalen Parameter
`current_values` und nimmt diesen (String oder Liste) immer zusätzlich
in die erlaubte Liste auf - unabhängig davon, ob der Wert noch dem
Bereich zugeordnet ist. Alle Aufrufer übergeben jetzt den/die aktuellen
Wert(e) des jeweiligen Felds aus `defaults`; bei geteilten Include-Listen
(z. B. `sensor_include` für sowohl `CONF_HUMIDITY_ENTITY` als auch
`CONF_CO2_ENTITY`, `window_include` für sowohl `CONF_WINDOW_ENTITY` als
auch `CONF_DEHUMIDIFIER_TANK_FULL_ENTITY`) werden beide Werte als Liste
übergeben. Wichtige Nebenbedingung beim Fix: `area_entities is None`
(kein Bereich gewählt) liefert weiterhin bedingungslos `None` (keine
Einschränkung) zurück, unabhängig von `current_values` - eine erste,
zu grobe Fassung des Fixes prüfte stattdessen nur `not area_entities`
und hätte dadurch sowohl "kein Bereich gewählt" als auch "Bereich
gewählt, aber leer" (zwei laut Lektion 9 bewusst unterschiedliche Fälle)
gleichbehandelt und im ersten Fall fälschlich auf nur den aktuellen Wert
eingeschränkt, statt weiterhin alle Entitäten anzubieten - durch einen
lokalen Test dieser drei Fälle (kein Bereich / leerer Bereich mit
Altwert / leerer Bereich ohne Altwert) vor dem Commit gefunden und
korrigiert. Lektion: Eine Auswahlliste, die aus einem *aktuell*
berechneten Zustand (hier: Bereichs-Zuordnung) gebaut wird, muss den
bereits gespeicherten Wert eines Felds immer als gültige Option
mit-garantieren, auch wenn er nach der aktuellen Berechnung eigentlich
nicht mehr dazugehören würde - sonst wird aus einer reinen
UI-Komfortfunktion (weniger Auswahl-Rauschen) ein Datenverlust-Risiko:
ein Raum, dessen Konfiguration nur noch teilweise zur aktuellen
HA-Bereichs-Struktur passt, muss trotzdem weiterhin änderbar (und sei es
nur, um genau dieses veraltete Feld zu leeren) bleiben.

**27. Direkt nach Lektion 26 gemeldet: Ein geleertes EntitySelector-Feld
lässt sich zwar scheinbar erfolgreich speichern, der alte Wert ist aber
beim nächsten Öffnen wieder da (0.51.2).** Nachdem Lektion 26 das
"gar nicht speicherbar"-Problem behoben hatte, meldete der Nutzer den
nächsten Schritt desselben Vorgangs: "ich kann die Sensoren im Raum zwar
entfernen und auch die Einstellungen speichern, aber beim erneuten
Aufruf der Einstellungen sind diese wieder da" (Esszimmer,
CO2-/Luftfeuchtigkeits-Sensor). Ursache: `async_step_room()` im
Options-Flow merged bislang mit `new_data = {**current, **defaults}` -
"neue Eingaben überschreiben bestehende Werte". Das setzt voraus, dass
JEDES vom Formular abgedeckte Feld beim Absenden im `user_input` steckt,
und sei es als leerer/`None`-Wert - für Zahlen-/Text-Felder ohne festen
Schema-`default` (`_override_selector`, siehe Lektion 14) stimmt das
auch, und genau darauf verließ sich der bisherige Kommentar an dieser
Stelle ("Ein Feld, das jetzt leer gelassen wurde, entfernt eine zuvor
gesetzte Raum-Override wieder"). Für `EntitySelector`-Felder
(`_entity_marker(..., required=False)`) gilt das aber NICHT: Home
Assistants Formular lässt ein geleertes Entity-Feld beim Absenden
komplett weg, statt es als leer/`None` mitzuschicken - der Schlüssel
fehlt in `defaults` dann schlicht komplett. Der Merge behält in diesem
Fall den alten Wert aus `current` unverändert bei, da nur tatsächlich
vorhandene Schlüssel in `defaults` etwas überschreiben - "erfolgreich
gespeichert" täuschte also nur vor, weil der Options-Flow ohne
Fehlermeldung durchlief (der weggelassene Schlüssel ist ja gültig,
schließlich `required=False`), während im Hintergrund schlicht nichts
geändert wurde. Fix: neue Konstante `ROOM_OPTIONAL_ENTITY_KEYS` listet
alle acht über `_entity_marker(..., required=False)` erzeugten
Entity-Felder des Raum-Formulars (`CONF_SONOS_ENTITY`,
`CONF_HUMIDITY_ENTITY`, `CONF_CO2_ENTITY`, `CONF_WINDOW_ENTITY`,
`CONF_SHUTTER_ENTITY`, `CONF_DEHUMIDIFIER_ENTITY`,
`CONF_DEHUMIDIFIER_TANK_FULL_ENTITY`, `CONF_AC_ENTITY`) - direkt nach dem
bisherigen Merge wird für jeden dieser Schlüssel geprüft, ob `defaults`
dafür einen echten (truthy) Wert enthält; falls nicht (weggelassen ODER
explizit leer übermittelt - beide Fälle einheitlich behandelt), wird der
Schlüssel aus `new_data` entfernt, statt den alten Wert stehen zu
lassen. Die Neuanlage eines Raums (`ConfigFlow.async_step_room()`)
ist von diesem Bug nicht betroffen, da dort `data=defaults` direkt ohne
Merge mit einem bestehenden Eintrag verwendet wird - es gibt schlicht
nichts Altes, das stehen bleiben könnte. Lektion, die Lektion 10
präzisiert: Ein flacher `{**current, **defaults}`-Merge ist nur sicher,
wenn ALLE Formularfelder garantiert immer im `user_input` stecken - das
ist bei Home-Assistant-Selectoren nicht einheitlich der Fall
(Zahlen-/Text-Felder ja, `EntitySelector` nein); bei jedem neuen
optionalen Feldtyp explizit prüfen (nicht annehmen), ob ein geleertes
Feld als leerer Wert oder als fehlender Schlüssel übermittelt wird,
bevor man sich auf einen einfachen Merge verlässt.

**28. Lektionen 26/27 hatten den Merge im Options-Flow repariert - der
eigentliche Fehler saß aber schon eine Ebene tiefer, in der
Formular-Definition selbst (0.51.3).** Nutzer-Rückmeldung nach 0.51.2:
"die werte lassen sich immer noch nicht entfernen. merkwürdig ist auch,
dass nach entfernen der sensoren aus den feldern in den feldern
weiterhin der sensorname drinsteht" - das zweite Detail war der
entscheidende Hinweis: Das Feld zeigte den alten Sensornamen nicht nur
nach dem Speichern und erneuten Öffnen wieder an (das hätte noch zur
bisherigen Diagnose gepasst), sondern offenbar bereits beim bloßen
erneuten Anzeigen des Formulars. Ursache: `_entity_marker()` belegte ein
optionales EntitySelector-Feld mit einem aktuell gesetzten Wert bislang
über ein echtes `vol.Optional(key, default=value)` vor - genau das
Muster, vor dem `_override_selector()`s eigener Docstring seit jeher
warnt ("echt optional, kein erzwungener Standardwert"), hier aber nicht
befolgt. Ein `default=` in einer Voluptuous-Marker verankert `value` als
festen Schema-Fallback; Home Assistants Formular-Frontend behandelt ein
sichtbar geleertes Feld mit einem solchen Schema-Default nicht als "jetzt
leer", sondern fällt beim Rendern/Absenden auf genau diesen Fallback
zurück - das Feld ließ sich dadurch praktisch nie wirklich leeren, ganz
unabhängig davon, wie sauber der Merge in `async_step_room()` mit dem
übermittelten `user_input` umging. Die Lektionen 26 und 27 hatten damit
zwar zwei echte, für sich genommen valide Bugs behoben (Auswahllisten-
Filterung schloss den gespeicherten Wert aus; der Merge ignorierte
fehlende Schlüssel nicht korrekt) - aber der eigentliche, vom Nutzer
beobachtete Effekt ("Wert kommt immer wieder zurück") hatte seine
Ursache in einer dritten, bis dahin nicht untersuchten Stelle: der
Schema-Definition selbst, noch bevor überhaupt ein Submit stattfindet.
Fix: `_entity_marker()` verwendet für optionale Felder jetzt wie
`_override_selector()` ausschließlich `description={"suggested_value":
value}` statt `default=value` - der aktuelle Wert wird weiterhin zur
Vorbelegung angezeigt, aber ohne Schema-Fallback, auf den ein geleertes
Feld zurückspringen könnte. Die Lektion-27-Absicherung im Merge
(`ROOM_OPTIONAL_ENTITY_KEYS`) bleibt zusätzlich bestehen und schadet
nicht - unabhängig davon, ob ein geleertes Feld jetzt als leerer Wert
oder weiterhin als fehlender Schlüssel übermittelt wird, greift sie
in beiden Fällen korrekt. Lektion: Ein vom Nutzer nebenbei erwähntes
Detail ("das Feld zeigt den alten Wert schon beim Ansehen wieder an",
nicht erst nach einem erneuten Laden aus dem Speicher) kann die
tatsächliche Fehlerebene präziser eingrenzen als der zuerst gemeldete
Haupteffekt ("lässt sich nicht entfernen") - und ein bereits reparierter
Bug in einer Schicht (hier: Merge-Logik) beweist nicht, dass es nicht
noch einen zweiten, unabhängigen Bug in einer anderen Schicht (hier: der
Formular-Schema-Definition selbst) für denselben beobachteten Effekt
gibt. Bei jeder "Default vs. Suggested-Value"-Entscheidung für ein
optionales Home-Assistant-Formularfeld gilt seitdem durchgängig: nur
echte Pflichtfelder bekommen `default=`, alles andere ausschließlich
`suggested_value` - dieselbe Regel, die `_override_selector()` schon
immer befolgt hatte, aber bis 0.51.3 nicht konsequent auch auf
`_entity_marker()` übertragen wurde.

**31. Laufzeit-Tracking für Luftentfeuchter/Klimaanlage/Dusche - bewusst
innerhalb von `extra_state_attributes` statt in `_evaluate()` (0.52.0).**
Neue Dashboard-Spalte "Laufzeit" (seit wann das jeweilige Gerät
ununterbrochen läuft bzw. die Duscherkennung anschlägt). Für
Luftentfeuchter/Klimaanlage naheliegend wäre gewesen, den Zeitstempel wie
üblich in `_evaluate()` zu pflegen (siehe `_open_since`,
`_frost_block_since`) - das würde hier aber zu denselben Inkonsistenzen
führen, die Lektion 19 für `luftentfeuchter_an`/`klimaanlage_an` bereits
beheben musste: `_evaluate()` läuft nur bei einer Zustandsänderung einer
verfolgten Eingangs-Entität (Temperatur/Feuchtigkeit/CO2/Fenster/...),
NICHT bei einer Zustandsänderung der Geräte-Entität selbst (die wird
absichtlich nicht verfolgt, siehe `async_added_to_hass()`), Lektion 19
hat `_is_device_on()` deshalb als Live-Read direkt in
`extra_state_attributes` verankert. Ein separat in `_evaluate()`
gepflegter Laufzeit-Zeitstempel würde also potenziell veraltet neben
einem live-aktuellen `luftentfeuchter_an` stehen (z. B. Gerät gerade
manuell eingeschaltet, aber `_evaluate()` noch nicht erneut gelaufen -
"an" zeigt schon `true`, "seit wann" wäre noch `None`/veraltet). Fix:
`_dehumidifier_on_since`/`_ac_on_since` werden direkt neben dem
ohnehin schon vorhandenen `_is_device_on()`-Aufruf in
`extra_state_attributes` selbst gepflegt (Transition erkannt, sobald der
Live-Wert `True` wird; auf `None` zurückgesetzt, sobald er `False` ist) -
beide Werte bleiben dadurch untereinander und mit `luftentfeuchter_an`
zwangsläufig konsistent, da sie aus demselben Live-Read im selben Moment
stammen. Eine Zustandsmutation innerhalb einer Property ist unüblich,
hier aber unproblematisch: der Vorgang ist idempotent (wiederholtes Lesen
ohne echte Zustandsänderung des Geräts ändert nichts) und exakt das
Muster, das `_is_device_on()` an dieser Stelle bereits etabliert hat. Für
die Dusche gilt das nicht - `self._showering` wird bereits in
`_evaluate()` gesetzt (dort steht ohnehin schon der aktuelle
Feuchtigkeits-Messwert zur Verfügung), daher `_shower_on_since` direkt
dort neben `self._showering` gepflegt, keine Notwendigkeit für den
Property-Ansatz. Wie bei `_open_since` (Lektion 3) werden alle drei
Zeitstempel über `RestoreEntity` wiederhergestellt, damit nach einem
Neustart nicht fälschlich "0 Min" angezeigt wird, obwohl ein Gerät schon
länger lief - ein falsch wiederhergestellter Wert (Gerät zwischenzeitlich
tatsächlich aus) korrigiert sich beim nächsten Lesen von
`extra_state_attributes` bzw. der nächsten `_evaluate()` sofort selbst.
Lektion: Wenn ein Attribut aus einem bereits etablierten Live-Read
abgeleitet wird (hier: "seit wann" aus demselben `_is_device_on()`, der
auch "an" liefert), muss die Pflege an genau derselben Stelle erfolgen,
sonst kann leicht ein zweiter, unabhängiger Wert entstehen, der mit dem
ersten desynchronisiert - ein reines "wo pflegen wir sonst Zeitstempel"-
Muster (hier: `_evaluate()`) ist keine Garantie dafür, dass es für JEDEN
neuen Zeitstempel die richtige Stelle ist.

**33. `_is_device_on()` (Lektion 19) behandelte eine komplett aus dem
Zustandsautomaten verschwundene Geräte-Entität identisch zu einer bloß
vorübergehend nicht verfügbaren - beides ergab "aus", nicht "gar nicht
berücksichtigen" (0.52.1).** Nutzerwunsch: Wird der Integrationseintrag
der Klimaanlage deaktiviert (Entität dadurch komplett aus
`hass.states` entfernt, nicht nur `unavailable` gemeldet), soll die
Klimaanlage für diesen Raum vollständig unberücksichtigt bleiben - kein
Steuerversuch, keine Geräte-Tabellen-Zeile im Dashboard. Bisher lieferte
`self.hass.states.get(entity_id) is None` (Integrationseintrag
deaktiviert) und `state.state in ("unknown", "unavailable")` (Entität
registriert, Gerät nur kurz offline) in `_is_device_on()` beide `False`
zurück - für die reine "an"-Anzeige richtig (Lektion 19), aber
`extra_state_attributes` exponierte trotzdem weiterhin
`luftentfeuchter_an`/`klimaanlage_an` (nur als `False`) sowie den
zugehörigen `_grund`-Text, wodurch die Dashboard-Karte weiterhin eine
(inhaltlich müßige) Geräte-Zeile zeigte - und `_update_single_device()`
versuchte weiterhin, `turn_on`/`turn_off` gegen eine nicht mehr
existierende Entität aufzurufen (dank vorhandenem
`try/except HomeAssistantError` zwar folgenlos, aber unnötig). Fix:
neue Methode `_device_entity_missing(entity_id)` (`hass.states.get(...)
is None`) - bewusst als eigene, von `_is_device_on()` unabhängige
Prüfung, da beide Fälle unterschiedliche Antworten auf unterschiedliche
Fragen liefern müssen ("ist das Gerät an?" bleibt bei jeder
Nichtverfügbarkeit `False`; "soll das Gerät überhaupt berücksichtigt
werden?" nur bei tatsächlichem Verschwinden `False`). Eingesetzt an
zwei Stellen: (1) `extra_state_attributes` - die
Luftentfeuchter-/Klimaanlage-Blöcke werden komplett übersprungen (keine
Attribute gesetzt), sobald die jeweilige Entität fehlt, wodurch die
Geräte-Tabellen-Zeile automatisch verschwindet (sie hängt an
`a.luftentfeuchter_an is defined` bzw. `a.klimaanlage_an is defined`
im Karten-Template) - kein Karten-Update nötig, da die Karte diese
Bedingung strukturell schon immer korrekt abgefragt hat, nur die
Python-Seite lieferte bisher immer einen Wert. (2)
`_update_single_device()` - früher Rücksprung ohne Steuerversuch,
zusätzlich wird der interne Soll-Zustand-Tracker (`_dehumidifier_state`/
`_ac_state`) auf `None` zurückgesetzt, damit bei Rückkehr der Entität
(Integrationseintrag wieder aktiviert) keine veraltete Annahme über den
zuletzt kommandierten Zustand übernommen wird, sondern eine echte
Neusynchronisierung stattfindet. Bewusst symmetrisch für Luftentfeuchter
UND Klimaanlage umgesetzt, obwohl nur die Klimaanlage konkret gemeldet
wurde - beide teilen sich exakt denselben Code (`_is_device_on()`,
`_update_single_device()`), eine Asymmetrie zwischen ihnen wäre eine
willkürliche Lücke gewesen (vgl. Lektion 18/43: ein Fix für einen
strukturell identischen zweiten Kanal sofort mitziehen, nicht erst auf
explizite Nachfrage). Lektion: "Nicht verfügbar" und "Entität existiert
nicht mehr" sind zwei unterschiedliche Tatsachen, auch wenn eine
einzelne Prüfung (hier: `_is_device_on()`) für IHREN Zweck (reine
An/Aus-Anzeige) beide korrekt gleich behandeln durfte - ein zweiter,
strukturell andersartiger Verwendungszweck (hier: "soll überhaupt
etwas angezeigt/gesteuert werden") kann dieselbe Unterscheidung
brauchen, die die erste Prüfung bewusst verwischt hat, und verdient
dann eine eigene, zusätzliche Prüfung statt einer Anpassung der
bestehenden.

**34. Das Energiespar-Argument hinter `dehumidifier_pause_open_window`
(Lektion 24) gilt nicht mehr, sobald ohnehin überschüssige
Einspeiseleistung verfügbar ist (0.53.0).** Auf Nutzerwunsch: Der
Luftentfeuchter soll bei zu hoher Luftfeuchtigkeit auch bei offenem
Fenster starten, sofern genug Einspeiseleistung vorhanden ist. Die
bestehende Pausierung (Lektion 24) begründet sich rein energetisch -
gegen ständig nachströmende, nicht trockenere Außenluft anzuarbeiten
verschwendet sonst unnötig Strom. Ist aber ohnehin PV-Überschuss
vorhanden, der andernfalls ungenutzt bliebe (bzw. eingespeist würde),
entfällt genau dieses Argument - der Luftentfeuchter zu betreiben
kostet dann effektiv nichts zusätzlich. Fix: `dehumidifier_pause_open_window`
prüft jetzt zusätzlich `not (power_entity_configured and
self._check_power_ok())` - identischer Leistungs-Check wie beim
eigentlichen Einschalten in `_update_single_device()`. Wichtig dabei:
Die Ausnahme greift nur, wenn tatsächlich ein Leistungssensor
konfiguriert ist (`power_entity_configured`) - ohne Sensor bleibt die
Pausierung unverändert bestehen, da `_check_power_ok()` ohne
konfigurierten Sensor selbst immer `True` liefert (siehe seine eigene
Dokumentation, "ohne Leistungssensor immer erfüllt") - ein naives
`not self._check_power_ok()` ohne diese zusätzliche Prüfung hätte die
gesamte Lektion-24-Pausierung für alle Nutzer OHNE Leistungssensor
versehentlich abgeschaltet, obwohl die neue Ausnahme explizit nur für
den Fall "es ist tatsächlich Überschuss da" gedacht war, nicht für "es
gibt keine Information darüber". Lektion: Bei einer Bedingung, die eine
bestehende Sicherheits- oder Sparsamkeits-Maßnahme unter einer neuen
Voraussetzung aufhebt, immer explizit prüfen, ob diese Voraussetzung
selbst einen "harmlosen Standardwert" hat, der bei fehlender Konfiguration
greift (hier: `_check_power_ok() == True` ohne Sensor) - sonst wird aus
einer eng gemeinten Ausnahme ("nur wenn wir wirklich wissen, dass
Überschuss da ist") versehentlich eine viel zu breite ("immer, außer
wir wissen, dass es NICHT reicht").

**35. `hass.services.async_call(..., blocking=False)` lässt einen
Schema-Validierungsfehler NICHT im aufrufenden `try/except` landen - der
Fehler passiert in einem intern erzeugten, unbeobachteten Task und wird
erst beim Garbage Collector als "Task exception was never retrieved"
sichtbar (0.53.1).** Nutzer-Meldung: Log zeigt 2432 Vorkommnisse
derselben Fehlermeldung seit einem bestimmten Zeitpunkt, Traceback über
`_notify()` → `hass.services.async_call("notify", "send_message", ...)`
→ `probatio.error.MultipleInvalid: not a valid option at 'data'`
(Schema-Validierung lehnt das `data`-Feld komplett ab). Ursache: Die als
"App-Benachrichtigungsziel" konfigurierte notify-Entität ist offenbar
keine echte Companion-App-Entität (z. B. eine E-Mail- oder
Messenger-notify-Entität), die kein `data`-Feld unterstützt - diese
Integration übergibt dort aber immer `data: {"tag": ...}` fürs "clean
notification"-Muster (Lektion 18). Der eigentliche Konfigurationsfehler
beim Nutzer ist damit klar, aber das viel dringendere technische Problem
war der Umgang damit: Der Aufruf lief mit `blocking=False` (wie überall
sonst in dieser Integration für Geräte-Steuerbefehle üblich, siehe
`_set_device_state()`/`_set_shutter()`) - dabei validiert Home Assistant
das `service_data`-Schema nicht synchron im aufrufenden `await`, sondern
innerhalb eines intern erzeugten, von uns nicht referenzierten
`asyncio.Task`. Ein `try/except HomeAssistantError` um den `await` herum
(wie es `_set_device_state()`/`_set_shutter()` bereits für den Fall
"Service/Entity existiert nicht" korrekt einsetzen - DAS passiert
nämlich synchron, noch vor dem Erzeugen des Tasks) fängt einen
SCHEMA-Validierungsfehler deshalb nicht ab - er entkommt komplett am
eigenen Fehlerbehandlungscode vorbei und taucht erst an, wenn Python den
verwaisten Task aufräumt, mit generischer "Task exception was never
retrieved"-Meldung statt einer hilfreichen, raum-/entitätsbezogenen
Warnung - und das bei JEDER Neubewertung erneut, nicht nur einmalig.
Fix: neue Methode `_send_mobile_push()` bündelt beide bisherigen
`notify.send_message`-Aufrufstellen (`_notify()` fürs eigentliche
Senden, `_clear_mobile_notification()` fürs Auflösen - identisches
Muster, siehe Lektion 18/43) und ruft mit `blocking=True` auf, wodurch
ein Validierungsfehler jetzt synchron im `await` ankommt und vom
`except HomeAssistantError` abgefangen wird - stattdessen eine einzelne,
klare `_LOGGER.warning()` pro betroffenem Ziel ("unterstützt diese
notify-Entität ein `data`-Feld mit `tag`?"), die dem Nutzer sofort sagt,
was zu tun ist (richtige Companion-App-Entität auswählen), statt
2432 kryptische Tracebacks. Lektion: `blocking=False` plus
`try/except` ist kein allgemein sicheres Muster, um Fehler bei
`hass.services.async_call()` abzufangen - es fängt nur Fehler, die VOR
dem Erzeugen des Hintergrund-Tasks auftreten (Service-/Entity-Existenz),
nicht aber Fehler AUS der eigentlichen Service-Ausführung (Schema-
Validierung, Handler-Exceptions) - dafür ist zwingend `blocking=True`
nötig, mit dem entsprechenden (meist vernachlässigbaren) Laufzeit-
Overhead, das tatsächliche Warten auf den Abschluss des Service-Aufrufs.

**36. Die Auswahlliste für App-Benachrichtigungsziele filterte nur auf
die `notify`-Domain, nicht auf Companion-App-Entitäten speziell -
direkte Folge von Lektion 35 (0.53.2).** Nach dem Fix für die
Log-Flut (Lektion 35) fragte der Nutzer folgerichtig, ob die
Integration nicht von vornherein verhindern sollte, dass eine
ungeeignete notify-Entität überhaupt auswählbar ist. Bisher nutzten
beide betroffenen `EntitySelector`-Definitionen (Raum-Formular in
`_build_room_schema()` sowie die globalen Standard-Ziele in
`_build_global_edit_schema()`) nur `domain="notify"` - das umfasst
JEDE notify-Integration (E-Mail, Messenger, etc.), nicht nur die Home
Assistant Companion App, deren notify-Entitäten zuverlässig das für
das "Clean Notification"-Muster (Lektion 18) benötigte `data`-Feld mit
`tag` unterstützen. Fix: `EntitySelectorConfig` bekommt zusätzlich
`integration="mobile_app"` - schränkt die im Formular angebotene Liste
auf tatsächliche Companion-App-Ziele ein. Wichtige Abgrenzung zu den
Lektionen 26-28 (dort verursachte ein zu enger `include_entities`-Filter
handfeste Speicher-Bugs für bereits gespeicherte, jetzt aus der Liste
gefallene Werte): `domain`/`integration`-Filter bei `EntitySelector`
sind in Home Assistant reine Frontend-Hinweise für den Auswahldialog -
anders als `include_entities`/`exclude_entities` werden sie von der
Selector-eigenen Schema-Validierung beim Absenden NICHT durchgesetzt.
Ein bereits gespeichertes, nicht-Companion-App-Ziel (z. B. aus einer
Zeit vor diesem Fix, oder nachträglich per YAML gesetzt) bleibt daher
weiterhin gültig und speicherbar - nur die Auswahl NEUER Ziele über das
Formular wird eingeschränkt. Trotzdem kein Vollschutz: Weiterhin
möglich bleibt ein Companion-App-Ziel, das der Nutzer nachträglich
außerhalb dieser Integration löscht/umbenennt, oder eine zukünftige
Notify-Integration, die sich fälschlich als `mobile_app` meldet - Lektion 35s
Warnung beim tatsächlichen Sendeversuch bleibt deshalb bewusst als
zweite Absicherungsebene bestehen, nicht nur als Übergangslösung. Lektion:
Nicht jeder scheinbar strengere Selector-Filter (`domain`, `integration`,
`device_class`) hat dieselbe Durchsetzungsstärke wie `include_entities`/
`exclude_entities` - bevor ein neuer Filter als Fix für "falsche
Werte gar nicht erst anbieten" eingeführt wird, prüfen, ob er rein
UI-seitig wirkt (dann bleibt zusätzlich eine echte Validierung/Fehler-
behandlung nötig, wie hier durch Lektion 35 bereits vorhanden) oder ob
er tatsächlich in die Schema-Validierung eingreift (dann gilt die
Lektion-26-Vorsicht: den bereits gespeicherten Wert immer mit
einschließen).

**37. Die Ansage-Lautstärke wurde vor `tts.speak` gesetzt, aber nie wieder
zurückgesetzt - bewusst dokumentiert, aber ein Nutzer bemerkte es
trotzdem als Problem (0.54.0).** Nutzerfrage: "kann es sein dass die
Lautstärke bei Ausgabe über Lautsprecher nicht wieder zurückgesetzt wird
auf den ursprünglichen Wert?" - Antwort: ja, exakt so, und zwar seit
jeher bewusst so dokumentiert (`_play_tts()`-Docstring und README:
"danach nicht automatisch zurückgesetzt - die Lautsprecher bleiben auf
dieser Lautstärke stehen"). Strukturell verwandt mit Lektion 20 (ein
dokumentiertes Verhalten ist kein Beleg dafür, dass es nicht trotzdem
als Bug empfunden wird) - hier aber ohne vorherige Fehlinterpretation
einer Rückfrage, sondern eine direkte, zutreffende Vermutung des
Nutzers. Fix: `_get_current_volumes()` liest vor dem Setzen der
Ansage-Lautstärke den aktuellen `volume_level` jedes Lautsprechers aus
dem Zustandsautomaten (Lautsprecher ohne numerischen Wert, z. B. aktuell
aus, werden ausgelassen - für sie wird später auch nichts
zurückgesetzt). Die eigentliche Schwierigkeit war nicht das Merken des
Werts, sondern das Zurücksetzen **danach**: `tts.speak` liefert kein
plattformübergreifend zuverlässiges "Wiedergabe beendet"-Ereignis - genau
dieselbe Einschränkung, die den Docstring bereits davon abhält, das
Pausieren/Fortsetzen (siehe README, "Pausieren vs. Überlagern")
automatisch zu synchronisieren. Für die Lautstärke wurde hier trotzdem
eine pragmatische Lösung gewählt, statt es wie beim Pausieren ganz
offenzulassen: `_restore_tts_volume()` schätzt die Sprechdauer aus der
Nachrichtenlänge (rund 150 Wörter/Minute plus Pufferzeit für TTS-
Generierung/Netzwerk) und wartet entsprechend lange, bevor sie
zurücksetzt - als eigener, über `hass.async_create_task()` losgelöster
Hintergrund-Task, damit `_notify()`/`_evaluate()` nicht auf die
geschätzte Ansagedauer warten. Bewusst als Heuristik akzeptiert (keine
exakte Synchronisation nötig, ein paar Sekunden Abweichung bei sehr
langen Ansagen oder einem langsamen TTS-Dienst sind unkritisch) - anders
als z. B. bei Frostschutz (Lektion 2/11/12), wo Fehleinschätzungen
sicherheitsrelevant wären, geht es hier nur um Nutzerkomfort. Lektion:
Nicht jede "plattformübergreifend nicht zuverlässig lösbar"-Einschränkung
(hier: kein Wiedergabe-Ende-Ereignis) bedeutet automatisch "also gar
nicht lösbar" - wo für einen strukturell ähnlichen Fall (Pausieren)
bereits bewusst auf eine Lösung verzichtet wurde, kann für einen
anderen Fall (Lautstärke) trotzdem eine hinreichend gute Heuristik
(Zeitschätzung) angemessen sein, wenn die Konsequenz eines leicht
falschen Timings gering ist.

**38. `_room_override_placeholders()` (Lektion 14) deckte nur die
Zahlen-Overrides aus `_THRESHOLD_FIELDS` ab - die Tri-State-Bool-
Overrides (`_tri_state_bool_selector()`) und der Listen-Override
`mobile_targets` hatten nie einen "Aktuell global: X"-Hinweis bekommen,
und die Sprachausgabe-Lautstärke war überhaupt nicht raum-überschreibbar
(0.55.0).** Nutzer-Nachfrage direkt im Anschluss an Lektion 37 (drei
Punkte in einer Nachricht): (a) "im Bereich Benachrichtigungsmethoden
fehlt die Info was der aktuelle Standardwert ist, wenn ein Feld leer
gelassen wird - ist das auch woanders noch der Fall?", (b) "die
Lautstärke für Sprachausgabe kann noch nicht je Raum geändert werden",
(c) "bitte testweise alle Abschnitte standardmäßig eingeklappt
darstellen".

Zu (a): `_room_override_placeholders()` iterierte seit Lektion 14 nur
über `_THRESHOLD_FIELDS` (reine Zahlenwerte mit Einheit) - `mobile_enabled`/
`persistent_enabled` (`_tri_state_bool_selector()`) und `mobile_targets`
(eine Liste von Notify-Zielen) wurden dabei nie berücksichtigt, obwohl
ihre `data_description`-Texte im Formular exakt dasselbe "Leer = globale
Einstellung verwenden"-Muster verwenden wie die Zahlenfelder - nur ohne
den Zusatz, WAS diese globale Einstellung aktuell ist. Bei der gezielten
Suche nach weiteren Stellen mit derselben Lücke ("ist das auch woanders
noch der Fall?") fand sich eine dritte, strukturell identische Stelle im
Abschnitt "Parameter": `humidity_priority_over_duration` (ebenfalls
`_tri_state_bool_selector()`) hatte denselben Text-Baustein ohne
Ist-Wert-Angabe. Fix: `_room_override_placeholders()` erweitert um einen
zweiten Durchlauf für die drei Tri-State-Bool-Felder (`CONF_MOBILE_ENABLED`,
`CONF_PERSISTENT_ENABLED`, `CONF_HUMIDITY_PRIORITY_OVER_DURATION` - liefert
"Ja"/"Nein" als Text) sowie eine eigene Behandlung für `CONF_MOBILE_TARGETS`
(Liste der global hinterlegten `notify.*`-Entity-IDs, kommagetrennt, sonst
"keine"). Alle sechs betroffenen `data_description`-Texte in
`strings.json`/`translations/{de,en}.json` (je zweimal: Config- und
Options-Flow-Schritt "room") um "Aktuell global: ｛global_x｝" ergänzt -
mit echten, unescapten Platzhaltern wie bei den Zahlenfeldern (Lektion 14
gilt unverändert: Fullwidth-Klammern/Lektion 8 nur für Text OHNE echte
Platzhalterbefüllung, hier wird aber echt befüllt).

Zu (b): Der Codepfad unterstützte einen Raum-Override für
`CONF_TTS_VOLUME` bereits vollständig, ohne dass es hier eine eigene
Änderung dafür brauchte - `_play_tts()` liest die Lautstärke schon
immer über `self._effective(CONF_TTS_VOLUME, DEFAULT_TTS_VOLUME)`
(Raum-Override → global → Standardwert), und `CONF_TTS_VOLUME` steckte
schon lange in `_THRESHOLD_FIELDS` (dadurch bekam es schon vorher
automatisch einen `global_tts_volume`-Platzhalter, obwohl das Feld
selbst im Raum-Formular gar nicht existierte). Es fehlte ausschließlich
die UI: `_build_room_schema()` erzeugte nie einen `_override_selector()`
für dieses Feld. Exakt dasselbe Muster wie die bereits in CLAUDE.md
("Offene/mögliche nächste Schritte") vermerkte Lücke bei den
Benachrichtigungstexten ("Codepfad würde einen Raum-Override bereits
unterstützen, dafür fehlt nur die UI") - hier aber jetzt behoben statt nur
vermerkt. Fix: neues Feld im Abschnitt "Benachrichtigungsmethoden" (direkt
nach der Lautsprecher-Auswahl, da inhaltlich zusammengehörig), per
`_override_selector(CONF_TTS_VOLUME, defaults)` - dieselbe Handvoll
Zeilen wie bei jedem anderen der zwölf bestehenden Overrides, keine
Backend-Änderung nötig.

Zu (c): `section(..., {"collapsed": bool})` wird an sieben Stellen für
sechs verschiedene Abschnitte gesetzt (Raum: Benachrichtigungsmethoden/
Sensoren waren `False`, Parameter/Geräte bereits `True`; global:
Sensoren/Parameter waren `False`, Benachrichtigungstexte bereits `True`) -
auf Nutzerwunsch alle auf `True` gesetzt, ausdrücklich "testweise" (siehe
Wortlaut), also potenziell wieder rückgängig zu machen, falls sich das in
der echten Oberfläche nicht bewährt - keine strukturelle Änderung, rein
kosmetisch am Formular.

`manifest.json` 0.54.0 → 0.55.0 (Minor wegen des neuen Raum-Overrides für
die Sprachausgabe-Lautstärke - alle drei Punkte kamen gebündelt in einer
Nachricht, daher ein einzelner Bump für alle drei zusammen). Lektion: Wird
eine wiederkehrende Formular-Lücke (hier: fehlender "Aktuell global"-
Hinweis) für einen Feldtyp gefixt (Zahlenfelder, Lektion 14), aber ein
zweiter, strukturell ähnlicher Feldtyp (Tri-State-Bool, Listen) folgt
demselben "Leer = global"-Textmuster, ohne dass die ursprüngliche
Fix-Funktion ihn mit abdeckt - eine gezielte Nutzer-Nachfrage ("ist das
auch woanders noch der Fall?") ist der zuverlässigste Weg, solche Lücken
zu finden, weil sie nicht am Feldnamen, sondern am **Muster** der
Formularstruktur (hier: `_tri_state_bool_selector()`/Objekt-Listen vs.
`_override_selector()`) hängen.

**40. Eine Heizungs-Erweiterung sollte laut Nutzer-Vorgabe "wie empfohlen"
(minimal, analog zur Klimaanlage) umgesetzt werden, aber trotzdem mit
typischen HVAC-Parametern statt reinem Ein/Aus (0.56.0).** Ausgangsfrage
des Nutzers: eine Erweiterung der Integration ums Heizen, im Zusammenhang
damit auch eine Umbenennung zu "Smart Climate" - dazu vorab die Antwort,
dass Umbenennen (Domain-Wechsel) riskant/breaking ist (keine In-Place-
Migration in Home Assistant) und empfohlen wurde, das von der reinen
Heizungs-Funktion zu entkoppeln und zunächst nur Letztere unter dem
bestehenden Namen umzusetzen - vom Nutzer bestätigt. Für den Umfang der
Heizungs-Funktion selbst wurde dabei auch eine externe Referenz
herangezogen (ein vom Nutzer verlinktes, sehr umfangreiches Blueprint für
Heizungssteuerung) - dessen Funktionsumfang (native Thermostat-Kalibrierung
je Hersteller, PID-Ventilsteuerung, Geofencing/Proximity, Party-Modus,
Verkalkungsschutz, mehrere parallele Scheduler) wurde bewusst als zu breit
für die minimalistische Philosophie dieses Projekts eingeschätzt und nur
ein kleiner Teil (Gerät analog zur Klimaanlage, Fenster-Pausierung,
Wiederverwendung der Frostschutz-Logik-Muster, Comfort/Standby-Sollwerte)
zur Übernahme vorgeschlagen - der Nutzer bestätigte per Rückfrage die
kleinste der drei angebotenen Optionen ("Minimal: Heizung an/aus wie
Klimaanlage"), ergänzte aber explizit: "Es sollte aber typisch für das
Heizen HVAC Parameter wie Standby, Comfort, etc. geben" - die "minimale"
Umsetzung sollte also kein reines Ein/Aus sein, sondern von Anfang an zwei
feste Sollwerte kennen, wie bei Heizungen üblich.

Technische Entscheidung, die daraus folgte: `_update_heating()` nutzt
bewusst NICHT die bestehende `_update_single_device()`/`_set_device_state()`-
Abstraktion (turn_on/turn_off), die für Luftentfeuchter/Klimaanlage
gemeinsam verwendet wird - eine Heizung braucht `climate.set_temperature`
mit einem konkreten Zielwert, kein einfaches Ein/Aus. Comfort/Standby als
zwei feste, konfigurierbare Sollwerte (`CONF_HEATING_COMFORT_TEMP`/
`CONF_HEATING_STANDBY_TEMP`) statt eines einzelnen "Heizung an"-Sollwerts
plus separatem Ein/Aus - bewusst EIN neuer Schwellenwert
(`CONF_HEATING_THRESHOLD_TEMP`), nicht die Wiederverwendung von
`CONF_TEMP_THRESHOLD_CLOSE`, da die Heizungs-Schwelle typischerweise
deutlich unterhalb der Lüftungs-Schließen-Schwelle liegt und ein eigener,
unabhängiger Wert sein soll. `climate.set_temperature` wurde
`climate.set_preset_mode` vorgezogen, obwohl "Comfort"/"Standby" nach
Preset-Namen klingt - Preset-Modi sind zwischen climate-Integrationen
unterschiedlicher Hersteller nicht standardisiert (anders als
`temperature`, das praktisch jede climate-Entität mit `SUPPORT_TARGET_TEMPERATURE`
unterstützt), ein fester Sollwert ist daher die portablere Wahl. Bewusst
auf `climate.set_hvac_mode` verzichtet - die Heizung setzt voraus, dass
die Entität bereits im gewünschten Heiz-Betriebsmodus steht; das Ändern
des Betriebsmodus selbst hätte den Eingriff über reine Sollwert-Steuerung
hinaus erweitert (siehe README).

Zwei bereits etablierte Muster wurden bewusst wiederverwendet statt neu zu
erfinden: (1) Fenster-Pausierung über das bestehende
`_is_window_confirmed_open()` (aus Lektion 24, dort für die
Luftentfeuchter-Pausierung eingeführt) - gegen ein offenes Fenster zu
heizen verschwendet genauso Energie wie das dort behandelte Gegenstück.
(2) Live-Lese-Prinzip aus Lektion 19/33: das Attribut `heizung_an` liest
NICHT den internen `_heating_state`-Tracker (der dient wie bei
Luftentfeuchter/Klimaanlage nur der Idempotenz beim eigenen Schalten),
sondern vergleicht den aktuell am Gerät eingestellten Sollwert (`state.
attributes.temperature`, live von der climate-Entität gelesen) gegen
Comfort-/Standby-Sollwert - erkennt so auch eine Sollwert-Änderung durch
eine andere Automation oder den Nutzer direkt am Thermostat. Anders als
bei Luftentfeuchter/Klimaanlage (dort liefert der reine `state.state`-
Vergleich "an"/"aus" bereits das Live-Signal) gibt es für die Heizung kein
so einfaches Äquivalent - der `hvac_mode` einer climate-Entität sagt nichts
über Comfort/Standby aus, da diese Integration ihn nie ändert. Bewusst
KEINE Debounce/Hysterese-Zeitverzögerung wie beim Frostschutz (Lektion 12)
eingeführt - stattdessen eine reine Werte-Hysterese (Comfort unterhalb der
Schwelle, Standby erst ab Schwelle + Toleranz-Marge, dazwischen bleibt der
zuletzt gesetzte Sollwert unverändert), da hier kein Sicherheitsrisiko
durch einen einzelnen Ausreißer-Messwert vorliegt, sondern nur Komfort -
fehlt der Innentemperatur-Messwert, wird bewusst gar nichts geändert
(weder Comfort noch Standby), da ein falsches Timing hier anders als beim
Frostschutz nicht sicherheitsrelevant ist.

Die Dashboard-Karte bekam eine neue Geräte-Tabellen-Zeile "Heizung"
(`card_version` 20 → 21) nach demselben Muster wie Luftentfeuchter/
Klimaanlage, ergänzt um den aktuellen Sollwert in Klammern in der
"Grund"-Spalte (da "an"/"aus" hier weniger aussagekräftig ist als bei
einem echten Ein/Aus-Gerät). Lektion: Eine vom Nutzer als "minimal"
bezeichnete Umsetzung ist nicht automatisch die technisch einfachste
(reines Ein/Aus) - der Nutzer hat hier explizit nachgesteuert, dass
"minimal im Funktionsumfang" (kein Geofencing, keine Kalibrierung, kein
Party-Modus) nicht "minimal in der Bedienlogik" (kein simples Ein/Aus)
bedeuten sollte, weil Comfort/Standby-Sollwerte für eine Heizung als
Grundausstattung gelten, nicht als Zusatzfeature. Gleichzeitig ließen sich
für die eigentliche Umsetzung fast ausschließlich bereits etablierte
Muster (Fenster-Pausierung, Live-Lese-Prinzip, Raum-Override/global/
Standard-Auflösung über `_effective()`) wiederverwenden - der Umfang der
Aufgabe lag nicht im Erfinden neuer Konzepte, sondern im sorgfältigen
Übertragen bestehender auf einen strukturell neuen Anwendungsfall
(Sollwert-Steuerung statt Ein/Aus).

**41. Nutzer-Frage "muss ich die Heizung erst konfigurieren?" führte zur
Erkenntnis, dass zwei unabhängige Formularfelder dieselbe Entität doppelt
verlangten - Fix: Wiederverwendungs-Schalter PLUS Zusammenlegung der
beiden betroffenen Abschnitte (0.57.0).** Nachdem Lektion 40 die Heizung
eingeführt hatte, meldete der Nutzer, in der Geräte-Tabelle fehle die
Heizungs-Zeile - Antwort: `CONF_HEATING_ENTITY` ist ein separates Feld,
noch nicht konfiguriert. Der Nutzer wandte ein, es sei doch für jeden Raum
bereits eine `climate`-Entität als Innentemperatur-Quelle hinterlegt -
sollte die nicht automatisch nutzbar sein? Antwort: Nein, absichtlich
nicht - die Temperaturquelle wird nur passiv gelesen, die Heizung dagegen
aktiv gesteuert (`climate.set_temperature`); eine automatische
Wiederverwendung wäre eine stille Rechteausweitung auf eine Entität, die
der Nutzer nur zum Ablesen ausgewählt hatte (dasselbe Prinzip gilt schon
lange bei der Klimaanlage, `CONF_AC_ENTITY`). Der Nutzer fand das
nachvollziehbar, aber trotzdem unpraktisch: dieselbe Entität an zwei
Stellen im Formular auswählen zu müssen sei unsinnig, und schlug zwei
Änderungen zugleich vor: (a) die Abschnitte "Sensoren" und "Geräte" im
Raum-Formular zusammenlegen, UND (b) einen Schalter einführen, der die
Temperaturquelle direkt fürs Heizen wiederverwendet. Eine Rückfrage
(AskUserQuestion) klärte den Umfang, da beide Vorschläge unterschiedlich
riskant sind (ein reiner Schalter ist eine kleine, lokale Ergänzung; das
Zusammenlegen zweier Abschnitte berührt die gesamte Formular-Struktur
inkl. `strings.json`/`translations/*.json` und README) - der Nutzer
wollte ausdrücklich **beides**, den Wiederverwendungs-Schalter aber
bewusst nur für die Heizung, nicht für die Klimaanlage.

Technisch zwei getrennte Änderungen: (1) `SECTION_DEVICES` komplett
entfernt, seine Felder (Luftentfeuchter, Tankstatus-Sensor, Klimaanlage,
Heizung, Leistungsschwelle/-verzögerung) wandern in denselben
`vol.Schema`-Dict wie die bisherigen `SECTION_SENSORS`-Felder - technisch
nur ein Zusammenführen zweier Dicts vor dem `section()`-Aufruf, da Home-
Assistant-Formular-Sections rein UI-seitige Gruppierungen sind und beim
Speichern ohnehin zu einem flachen Dict zusammengeführt werden
(`_flatten_step_data`) - bereits gespeicherte Config-Entry-Daten sind
davon unberührt, keine Migration nötig. (2) Neue Option
`CONF_HEATING_USE_TEMP_SOURCE` (Checkbox, Standard aus) - aktiviert,
liefert ein neuer Helper `_get_heating_entity_id()` in `binary_sensor.py`
die bereits als `CONF_TEMP_SOURCE_ENTITY` gewählte Entität als
Heizungs-Ziel zurück, aber NUR, wenn diese tatsächlich aus der
`climate`-Domain kommt (`HEATING_DOMAINS`) - eine `sensor`-/`number`-/
`input_number`-Temperaturquelle liefert stattdessen `None` (wie "keine
Heizung konfiguriert" behandelt, bewusst permissiv statt ein
Formularfehler, da eine harte Validierung eine neue Fehlertext-
Infrastruktur gebraucht hätte, für einen Fall, der sich ohnehin von
selbst als "wirkungslos" zeigt). Alle bisherigen direkten Lesezugriffe
auf `CONF_HEATING_ENTITY` in `binary_sensor.py` (Attribut-Property,
Grund-Text-Block, `_update_heating()`) wurden durch Aufrufe dieses
Helpers ersetzt - `CONF_HEATING_ENTITY` selbst bleibt bei aktivem
Schalter im Formular sichtbar (Home-Assistant-Formulare können Felder
nicht abhängig von einer Checkbox ausblenden, siehe Muster bei
"Benachrichtigungsmethoden"), wird aber nicht mehr gelesen - deshalb im
Formular-Hinweistext ausdrücklich als "wird ignoriert, falls ... aktiviert
ist" markiert, damit ein Nutzer nicht denkt, eine zusätzliche eigene
Heizungs-Entität hätte weiterhin Wirkung.

Lektion: Eine als "Sicherheitsprinzip" erkannte Trennung (hier: passives
Lesen vs. aktives Steuern derselben Entitätsrolle) ist eine korrekte
Erklärung für das AKTUELLE Verhalten, aber keine automatische
Rechtfertigung dafür, dem Nutzer die doppelte Auswahl zuzumuten, wenn sich
beides mit einer expliziten Opt-in-Option (statt einer stillen Annahme)
vereinen lässt - das Sicherheitsprinzip (nie eine nur zum Lesen gewählte
Entität automatisch steuern) bleibt dabei vollständig gewahrt, da der
Nutzer die Wiederverwendung selbst UND bewusst aktivieren muss. Zusätzlich:
Bei einer AskUserQuestion mit mehreren Teilfragen kann der Nutzer
durchaus "alles" auf die Umfangsfrage antworten, aber bei einer der
Teilfragen (hier: soll der Mechanismus auch für die Klimaanlage gelten)
trotzdem selektiv einschränken - Antworten aus einer Mehrfachauswahl-
Rückfrage einzeln und nicht pauschal interpretieren.

**42. Anwesenheitsprüfung für die Heizung - bewusst NICHT dieselbe
`CONF_PRESENCE_ENTITY` wiederverwendet, die es für App-Benachrichtigungs-
ziele schon gibt, sondern ein eigenes, unabhängiges Feld (0.58.0).**
Nutzerwunsch: Die Heizung soll pro Raum auch danach gehen, ob überhaupt
jemand zuhause ist - vorgeschlagen wurde dafür, den Abschnitt
"Benachrichtigungsmethoden" umzubenennen und ein Personenfeld dort
einzubauen, sowie den Abschnitt "Sensoren & Geräte" davor zu verschieben.
Zwei Rückfragen klärten den Umfang vorab: Mehrfachauswahl (mehrere
Personen, "irgendjemand zuhause" reicht zum Heizen) statt nur einer
Entität, und ein permissiver Fallback bei unbekanntem/nicht verfügbarem
Anwesenheits-Zustand (weiterheizen, nicht pausieren) - beide vom Nutzer
mit der jeweils empfohlenen Option bestätigt.

Technische Entscheidung: Es gibt in diesem Projekt bereits eine
`CONF_PRESENCE_ENTITY` - aber die gehört zu einem einzelnen Eintrag in
`CONF_MOBILE_TARGETS` (App-Benachrichtigungsziele) und beantwortet eine
andere Frage ("soll GENAU DIESES Push-Ziel benachrichtigt werden") als
die neue Anforderung ("soll überhaupt geheizt werden"). Eine
Wiederverwendung hätte zwei konzeptionell unabhängige Entscheidungen
(wen benachrichtigen? wann heizen?) künstlich verkoppelt - ändert man an
einer Stelle die Personen-Auswahl, wäre unklar/überraschend, dass sich
dadurch auch die andere Bedingung mitändert. Neue, eigene Konstante
`CONF_HEATING_PRESENCE_ENTITIES` (Liste, Mehrfachauswahl wie
`CONF_SONOS_ENTITY`) - bewusst OHNE Bereichs-Filterung (Lektion 9: eine
Person/ihr Tracking-Gerät ist ortsungebunden). Neuer Helper
`_is_heating_presence_away()` liefert `True` nur, wenn mindestens eine
Entität konfiguriert ist UND ALLE davon exakt `state == "not_home"`
melden - ein fehlender/unbekannter Zustand einer einzelnen Entität
reicht, um `False` (weiterheizen) zurückzugeben, exakt wie vom Nutzer
gewählt. Eingebunden in `want_heating_comfort`/`want_heating_standby`
genau wie die bereits bestehende Fenster-Pausierung
(`window_confirmed_open`) - beide sind gleichrangige "Pausier"-Gründe,
mit derselben Priorität in der Grund-Text-Ausgabe (`_heating_reason`).
Kein neues Dashboard-Attribut nötig - der Pausier-Grund erscheint bereits
über das bestehende `heizung_grund`-Attribut (Dashboard-Karte unverändert,
kein `card_version`-Bump).

Zur UI-Umstrukturierung: Der Abschnitt "Benachrichtigungsmethoden" wurde
zu "Benachrichtigungen & Anwesenheit" umbenannt (die neue
Anwesenheits-Liste passt inhaltlich dorthin, nicht zu "Sensoren &
Geräte") und - wie vom Nutzer gewünscht - hinter "Sensoren & Geräte"
verschoben (Reihenfolge jetzt: Sensoren & Geräte → Benachrichtigungen &
Anwesenheit → Parameter). Technisch nur eine Frage der Position im
Python-`fields`-Dict (Home-Assistant-Formulare rendern Abschnitte in der
Dict-Einfügereihenfolge) - die JSON-`sections`-Struktur in
`strings.json`/`translations/*.json` selbst ist unabhängig von dieser
Reihenfolge (dort zählt nur der Section-Key, nicht die Position im
JSON-Dokument), musste also nur inhaltlich (Name, neues Feld), nicht
strukturell angepasst werden. Lektion: Ein bereits vorhandenes Feld mit
ähnlichem Namen und Domain (`CONF_PRESENCE_ENTITY`) ist kein Grund, es
für eine neue, semantisch andere Fragestellung wiederzuverwenden, auch
wenn beide dieselbe Entitätsart (`person`/`device_tracker`) betreffen -
entscheidend ist, ob die zugrunde liegende Entscheidung dieselbe ist
("wen benachrichtigen" vs. "wann heizen" sind zwei verschiedene
Entscheidungen, auch wenn beide auf Anwesenheit basieren).

**43. Anzeigenamen-Rename zu "Smart Climate" - bewusst NUR der Anzeigename,
nicht die technische Domain, mit eigener Migration für den Titel des
automatisch angelegten globalen Eintrags (0.59.0).** Nutzerwunsch (Teil
eines größeren, gebündelten Feature-Requests, siehe Lektion 44/45): "Der
Anzeigename der Integration soll überall Smart Climate lauten." Direkt vor
dieser Umsetzung stand bereits Lektion 40 (0.56.0), die von einem
vollständigen Domain-Wechsel zu "Smart Climate" explizit abgeraten hatte -
ein Domain-Rename (`ha_smart_ventilation` → `ha_smart_climate`) ist in Home
Assistant kein In-Place-Vorgang, sondern würde für jeden Nutzer alle
Entity-IDs/unique_ids ändern (Breaking Change, Dashboards/Automationen mit
den alten `binary_sensor.lueften_empfohlen_*`-IDs würden brechen) und einen
Neuinstall statt eines einfachen Updates erfordern. Per Rückfrage
(AskUserQuestion) bestätigte der Nutzer explizit die empfohlene, risikoarme
Auslegung: "Nur Anzeigename" - der `domain`-Wert in `manifest.json` sowie
alle Entity-IDs/unique_ids bleiben unverändert, geändert wird ausschließlich
sichtbarer Text (`manifest.json`/`hacs.json` `"name"`-Feld,
`strings.json`/`translations/*.json` Titel und `data_description`-Texte,
README.md, sowie der über `_apply_threshold_defaults()` beim automatischen
Anlegen gesetzte `CONF_ROOM_NAME`-Wert "- Smart Ventilation Optionen -" des
globalen Eintrags, jetzt "- Smart Climate Optionen -" über die neue
Konstante `GLOBAL_ROOM_NAME` in `const.py`).

Wichtige Ergänzung, die über eine reine Text-Suche-und-Ersetzen-Aktion
hinausging: Der Titel des globalen Eintrags wird - wie bei jedem
Config-Entry - nur EINMALIG bei `async_create_entry()` aus `CONF_ROOM_NAME`
gesetzt (siehe `async_step_import()` in `config_flow.py`); eine bereits
bestehende Installation hätte den alten Titel "- Smart Ventilation
Optionen -" dauerhaft behalten, exakt dieselbe Klasse Bug wie in Lektion 10
("ein Architektur-Refactor macht bereits gespeicherte Config-Entry-Daten
nicht automatisch mit"). Fix: neue Funktion
`_migrate_global_entry_title()` in `__init__.py`, 1:1 nach dem Muster von
`_migrate_legacy_notify_method()` - läuft bei jedem `async_setup_entry()`,
prüft ob `entry.data[CONF_ROOM_NAME]` noch exakt der alten,
`LEGACY_GLOBAL_ROOM_NAME`-Konstante entspricht, und ruft in diesem Fall
`hass.config_entries.async_update_entry(entry, title=GLOBAL_ROOM_NAME,
data=new_data)` auf - sowohl `data` (wirkt sich auf zukünftige, aus
`entry.data` gelesene Werte aus) als auch das separate `title`-Feld
(bestimmt die in der Oberfläche unter "Geräte & Dienste" angezeigte
Bezeichnung - ändert sich NICHT automatisch mit, wenn nur `data` aktualisiert
wird, da Home Assistant beide als unabhängige Felder eines Config-Entry
führt) müssen dafür explizit gesetzt werden. Nach der ersten Migration
wirkungslos (der Titel entspricht danach nicht mehr
`LEGACY_GLOBAL_ROOM_NAME`). GLOBAL_SETTINGS_UNIQUE_ID (und damit die
entry_id selbst) bleibt davon unberührt - es handelt sich um denselben
Eintrag, nur mit neuem Anzeigenamen, nicht um einen Neuanlegen-Vorgang.

Bewusst NICHT verändert: Python-interne Bezeichner wie Klassennamen
(`SmartVentilationBinarySensor`, `SmartVentilationShowerBinarySensor`) -
diese sind nirgends für den Nutzer sichtbar und tragen kein Risiko, anders
als der DOMAIN-Wert oder Entity-IDs; ein Rename hätte hier nur unnötigen
Diff-Umfang ohne jeden Nutzen erzeugt. Ebenso unverändert: alle
GitHub-Repo-/Dokumentations-URLs (`ludgerbeckmann/ha_smart_ventilation`) -
der Repo-Name selbst ist nicht Teil dieses Requests und eine
GitHub-Repo-Umbenennung ein separater, deutlich risikoreicherer Vorgang
(zwar behält GitHub alte URLs als Redirect, aber lokale Clones/CI-Badges/
HACS-Referenzen auf den Repo-Pfad wären betroffen). Lektion: "Nur der
Anzeigename" ist eine präzise, technisch umsetzbare Grenze, die sich
scharf von einem echten Domain-Rename abgrenzen lässt (Lektion 40 hatte
diese Grenze schon vorgezeichnet, hier wurde sie erstmals tatsächlich
gezogen) - innerhalb dieser Grenze bleibt aber trotzdem eine echte
Migration nötig, sobald irgendein Anzeigetext (hier: der Eintragstitel)
einmalig beim Anlegen aus einem zum Rename-Zeitpunkt bereits fest
gespeicherten Wert berechnet wurde, statt bei jedem Lesen live neu
gebildet zu werden - genau die in Lektion 10 etablierte Unterscheidung
zwischen "wird beim nächsten Speichern schon aktuell" (falsch) und
"braucht eine explizite Migration" (richtig).

**44. Heizungs-Zeitplan: "Zeitfenster erzwingt Modus" ersetzt die
Schwellenwert-Logik nur bei aktiviertem Schalter, mit einem dritten
Sollwert (Nacht) und getrennten Werktag-/Wochenende-Fenstern (0.60.0).**
Teil desselben gebündelten Feature-Requests wie Lektion 43/45. Nutzerwunsch:
"Es sollten Zeiten definiert werden können, wann zum Beispiel Standby,
Komfort oder Nachtmodus aktiv sein soll. Diese Zeiten im Punkt oder
Abschnitt Parameter verfügbar machen, auch bei Bedarf pro Raum anpassbar.
Ansonsten gilt die globale Einstellung." Drei Rückfragen (AskUserQuestion)
klärten den Umfang vorab: (1) Zeitfenster erzwingt den Sollwert unabhängig
von der Innentemperatur (nicht bloß als zusätzliche Bedingung neben der
Schwelle) - vom Nutzer bestätigt. (2) Die Granularität: kein einzelnes
Zeitfenster-Paar, sondern - abweichend von beiden angebotenen Optionen -
"zwei Zeitfenster aber unterschiedlich für Werktag und Wochenende", also
acht statt zwei Zeitfelder. (3) Der Rename-Umfang (siehe Lektion 43).

Zentrale Architektur-Entscheidung: `CONF_HEATING_SCHEDULE_ENABLED`
(Tri-State-Bool, raum-überschreibbar wie jede andere Einstellung, globaler
Standard `False`) entscheidet, WELCHE der beiden grundverschiedenen
Logiken in `_evaluate()` überhaupt läuft - bei `False` exakt die
unveränderte Lektion-40-Schwellenwert-Hysterese (volle
Rückwärtskompatibilität für alle bestehenden Installationen, die den
Zeitplan nicht aktivieren), bei `True` vollständig ersetzt durch
`_get_scheduled_heating_mode()` (reine Zeitfenster-Logik, Innentemperatur
komplett irrelevant). Kein Versuch, beide Logiken zu einer einzigen
Kaskade zu verschmelzen (z. B. "Zeitfenster ODER Schwelle") - das hätte
das vom Nutzer explizit gewählte "erzwingt" (Option 1) verwässert und
wäre nur schwer vorhersehbar gewesen, wenn beide Kriterien
unterschiedliche Modi verlangen. `_heating_state` (Idempotenz-Tracker für
`_update_heating()`) wurde dafür von `bool | None` (Comfort/Standby) auf
`str | None` (`"comfort"`/`"standby"`/`"night"`) erweitert - eine dritte
feste Sollwert-Stufe lässt sich mit einem einzelnen Bool nicht mehr
abbilden.

Pausier-Gründe (Fenster offen/niemand zuhause/Sommermodus aktiv, siehe
Lektion 45) haben in JEDEM Fall - Zeitplan aktiv oder nicht - höchste
Priorität und erzwingen sofort Standby; sie stehen bewusst VOR der
Verzweigung zwischen Zeitplan- und Schwellenwert-Logik, nicht als
Sonderfall innerhalb einer der beiden (identisches Muster zu Lektion 21:
Sicherheits-/Pausier-Gründe dürfen nie versehentlich mit einer
Komfort-Umschaltung mit-deaktiviert werden).

Acht statt zwei Zeitfelder (`CONF_HEATING_COMFORT_START/END_WEEKDAY/
WEEKEND`, `CONF_HEATING_NIGHT_START/END_WEEKDAY/WEEKEND`) brauchten einen
komplett neuen Selector-Typ - `selector.TimeSelector()`, Werte als
`"HH:MM:SS"`-String, weder Zahl noch Entity. Neue Helfer-Paare
`_time_selector()`/`_time_override_selector()` sowie eine eigene
`_TIME_FIELDS`-Registry, 1:1 nach dem bereits etablierten Muster von
`_threshold_selector()`/`_override_selector()`/`_THRESHOLD_FIELDS`
gespiegelt (inkl. Erweiterung von `_room_override_placeholders()` und
`_apply_threshold_defaults()` um diese neuen Felder, wie in Lektion 14/38
für jeden neuen überschreibbaren Feldtyp gefordert). Offene, nicht mit
einer echten Home-Assistant-Instanz verifizierte Annahme: Ob ein
geleertes `TimeSelector`-Feld beim Absenden als leerer Wert (wie
Zahlen-/Text-Felder) oder als fehlender Schlüssel (wie `EntitySelector`,
siehe Lektion 27) übermittelt wird, ließ sich in dieser Umgebung nicht
gegen eine echte Instanz testen - `_time_override_selector()` trägt dazu
einen expliziten Kommentar, der auf `ROOM_OPTIONAL_ENTITY_KEYS` als
Fallback-Fix verweist, falls sich Lektion 27 hier doch wiederholen sollte.

Mitternachts-Wraparound (`_time_in_window()`, z. B. Nacht-Fenster
22:00–06:00) über denselben simplen `start > end`-Vergleichs-Trick gelöst,
den viele Zeitfenster-Implementierungen nutzen - kein neues Konzept, aber
in dieser Integration erstmals gebraucht (alle bisherigen
Zeit-/Datumsvergleiche waren reine Dauer- oder Zeitpunkt-Vergleiche, keine
wiederkehrenden Tageszeit-Fenster). Bei sich überlappender (fehlerhafter)
Konfiguration hat das Nacht- vor dem Comfort-Fenster Vorrang - eine
bewusste, aber letztlich beliebige Tie-Break-Entscheidung, da die
Standard-Zeitfenster (siehe `DEFAULT_HEATING_*` in `const.py`) sich pro
Wochentyp ohnehin lückenlos zu 24 Stunden ergänzen und eine Überlappung
nur bei individueller Fehlkonfiguration auftreten sollte. Lektion: Eine
"erzwingt statt ergänzt"-Design-Entscheidung (Rückfrage 1) verlangt einen
eigenen Ein-/Ausschalter für die GESAMTE alternative Logik, nicht nur eine
zusätzliche Bedingung innerhalb der bestehenden - sonst lässt sich
rückwärtskompatibles Verhalten für Nutzer, die das neue Feature nicht
wollen, nicht mehr sauber garantieren.

**45. Sommermodus-Schalter: bewusst als generische Anfrage nach einem
Binärsensor gestartet, aber durch Rückfrage zu einer echten,
UI-schaltbaren `switch`-Entität mit automatischer, aber
überschreibbarer Vorhersage-Logik geworden (0.60.0).** Teil desselben
gebündelten Feature-Requests wie Lektion 43/44. Ursprüngliche
Formulierung: "eine Entität für den Sommermodus, ein Binärsensor, der
geschaltet werden kann" - ein technischer Widerspruch (`binary_sensor` ist
in Home Assistant grundsätzlich read-only, nicht durch den Nutzer
schaltbar). Rückfrage (AskUserQuestion) klärte das zugunsten der
naheliegenden Auflösung: eine echte `switch`-Entität. Direkt im Anschluss,
noch bevor Task 3 (Sommermodus) begonnen wurde, meldete sich der Nutzer
mit einer Präzisierung, die den ursprünglichen Plan ("rein manuell
bedienbarer Schalter") grundlegend änderte: "Der Switch soll aber
definitiv automatisch geschaltet werden. Es sollte da ja bei mir schon
Vorkehrungen in Home Assistant geben" - mitsamt einer eigenen, bereits
produktiv laufenden Template-Sensor-Konfiguration, die `weather.
get_forecasts` periodisch aufruft und das Ergebnis in mehreren
Template-Sensoren als Attribute/State ablegt.

Diese vom Nutzer mitgelieferte Konfiguration löste eine zunächst in einer
kurzen exploratorischen Antwort (siehe Session-Verlauf) selbst
aufgeworfene technische Sorge auf: eine direkte `weather.get_forecasts`-
Anbindung wäre der erste Sensor-Zugriff dieser Integration gewesen, der
nicht über einen einfachen `hass.states.get()`-Read funktioniert (Wetter-
Vorhersagen sind in Home Assistant ein Service-Aufruf mit
Response-Variable, kein Attribut/state einer Entität) - spürbar
aufwändiger als jede bestehende Sensor-Anbindung dieser Integration.
Da der Nutzer aber bereits selbst eine Template-Sensor-Brücke pflegt, die
das Vorhersage-Ergebnis in gewöhnliche state-/Attribut-Werte umwandelt,
entfällt diese Komplexität komplett - `CONF_SUMMER_MODE_FORECAST_ENTITY`
(global-only, wie `CONF_OUTDOOR_TEMP_ENTITY`) plus optionales
`CONF_SUMMER_MODE_FORECAST_ATTRIBUTE` (leer = state direkt lesen) lesen
eine beliebige, vom Nutzer selbst bereitgestellte `sensor`-/`weather`-
Entität genauso wie jeden anderen Sensor dieser Integration - exakt
dasselbe `CONF_TEMP_ATTRIBUTE`-Muster wie bei `CONF_TEMP_SOURCE_ENTITY`,
nur ein zweites Mal angewendet.

Die verbleibende Design-Frage war die Kombination "automatisch UND
weiterhin manuell bedienbar" - kein Widerspruch, aber ein Interaktions-
Problem: Wessen Wille gewinnt, wenn Automatik und Nutzer sich
widersprechen? Gelöst über dasselbe Idempotenz-Muster, das
`_update_single_device()` für Luftentfeuchter/Klimaanlage bereits
etabliert hatte (Lektion 19 u. a.): Die Automatik (`_update_summer_mode()`
in `binary_sensor.py`) schaltet den Schalter nur dann per
`switch.turn_on`/`switch.turn_off`-Serviceaufruf um, wenn sich ihre
Entscheidung (`want_summer_mode`, aus einem Schwellenwert-Vergleich mit
Toleranz-Marge-Hysterese) vom aktuellen LIVE-Zustand des Schalters
unterscheidet - in der Totzone der Hysterese sowie ohne verfügbaren
Vorhersagewert bleibt der Schalter unangetastet, gleich ob sein aktueller
Zustand zuletzt automatisch oder manuell gesetzt wurde. Ein manueller
Schaltvorgang des Nutzers "gewinnt" dadurch implizit, bis die Vorhersage
eine der beiden Grenzen tatsächlich über-/unterschreitet - keine explizite
"Override"-Markierung nötig, weil Automatik und manuelle Bedienung
DIESELBE Entität ohne zweite, private Zustandskopie teilen (anders als bei
Luftentfeuchter/Klimaanlage, wo Automatik und Gerät zwei getrennte,
externe Objekte sind - hier ist die switch-Entität selbst ein Erzeugnis
dieser Integration, es gibt nur einen Zustand).

Cross-Plattform-Referenz zwischen `binary_sensor.py` (trifft die
Entscheidung) und der neuen `switch.py`-Plattform (hält den Zustand) über
die Entity-Registry gelöst (`er.async_get(hass).async_get_entity_id(
"switch", DOMAIN, unique_id)`), nicht über einen direkten Python-
Objektverweis wie beim Dusche-Sensor (Lektion 25) - Lektion 25 hatte genau
diesen direkten Verweis als Quelle einer Reihenfolge-Abhängigkeit beim
gleichzeitigen `async_add_entities()` beider Entitäten identifiziert;
zwei unabhängige, per `async_setup_entry()` separat eingerichtete
Plattformen (bereits seit Lektion 25 als riskanter eingeschätzt als
zwei Entitäten derselben Plattform) machen das umso wichtiger. Der
etablierte, dominante Zugriffsweg dieser Integration auf JEDE fremde
Entität ist ohnehin ein normaler State-/Service-Zugriff über ihre
entity_id (wie bei Luftentfeuchter/Klimaanlage/Heizung/Fensterkontakt) -
die Sommermodus-switch-Entität wird hier bewusst genauso behandelt wie
ein "externes" Gerät, obwohl sie von derselben Integration erzeugt wird.

Lektion: Eine erste, in sich widersprüchliche Nutzeranforderung
("Binärsensor, der geschaltet werden kann") ist ein zuverlässiges Signal,
dass die eigentliche Absicht noch nicht vollständig erfasst ist - die
Rückfrage klärte den unmittelbaren Widerspruch, aber die tatsächlich
gewollte Interaktion (automatisch UND überschreibbar) wurde erst durch
eine zweite, unaufgeforderte Nutzer-Präzisierung sichtbar. Ebenso: Eine
selbst aufgeworfene technische Sorge (Komplexität einer Wetter-Service-
Anbindung) kann sich durch zusätzlichen Kontext vom Nutzer (hier: eine
bereits bestehende Brücken-Lösung) komplett auflösen, ohne dass die
Integration selbst komplexer werden muss - die richtige Reaktion ist dann,
die bereits etablierte, einfachste Zugriffsart (State-Read) unverändert
wiederzuverwenden, statt die ursprünglich befürchtete Komplexität
vorsorglich doch selbst zu bauen.

**46. Lektion 45s Sommermodus-Switch (pro Raum, von dieser Integration
selbst angelegt) wurde direkt im Anschluss durch zwei Nutzer-Korrekturen
auf eine grundlegend andere Architektur umgestellt - ein global gültiger,
bereits vorhandener Schalter, den diese Integration aktiv steuert
(0.61.0).** Nutzerfrage direkt nach Lektion 45: "Wo ist der Schalter für
die Umschaltung zwischen Sommer und Winter? Dieser soll ausschließlich in
den globalen Einstellungen definiert werden können." - bereits diese erste
Präzisierung widersprach der gerade erst umgesetzten Pro-Raum-Architektur
(je eine eigene switch-Entität "‹Raum› Sommermodus" pro Raum mit
konfigurierter Heizung). Ich begann daraufhin zunächst, eine neue, global
verortete, aber weiterhin von dieser Integration selbst erzeugte
Automatik-Entität zu bauen (Stufe 1) - der Nutzer korrigierte das sofort:
"Es geht darum, einen vorhandenen Switch in den globalen
Konfigurationseinstellungen zu hinterlegen, nicht selber einen Sensor
bereitzustellen, über den das von extern gesteuert werden kann." Ich
interpretierte das daraufhin als "rein passiv lesen" (Stufe 2, analog zu
`CONF_OUTDOOR_TEMP_ENTITY`) und fragte per Rückfrage, ob die bereits
gebaute Vorhersage-Automatik-Logik dafür entfernt werden solle - auch das
traf nicht zu: "Dieser Schalter soll von der Integration kontrolliert
werden. Somit muss die Logik auch erhalten bleiben." Erst diese dritte
Präzisierung ergab die tatsächlich gemeinte, konsistente Architektur
(Stufe 3): ein global konfigurierbarer `CONF_SUMMER_MODE_SWITCH_ENTITY`
(EntitySelector, domain `switch`) referenziert eine **bereits vorhandene**
Entität, die diese Integration **aktiv steuert** - exakt dasselbe Muster
wie `CONF_DEHUMIDIFIER_ENTITY`/`CONF_AC_ENTITY`/`CONF_HEATING_ENTITY`
(Entitäten, die gesteuert, nicht selbst angelegt werden), nur eben global
statt pro Raum. Die bereits gebaute Vorhersage+Schwelle+Hysterese-Logik aus
Lektion 45 blieb dabei vollständig erhalten (nur ihr Ziel wechselte von
"eigene Entität schreiben" zu "fremde Entität per Service-Aufruf
steuern") - `switch.py` (die selbst angelegte Entität) wurde komplett
gelöscht, `_update_summer_mode()` ruft stattdessen `switch.turn_on`/
`switch.turn_off` idempotent gegen die konfigurierte Fremd-Entität auf
(identisches "nur schreiben, wenn Ziel vom aktuellen Live-Zustand
abweicht"-Muster wie bei Luftentfeuchter/Klimaanlage/Heizung).

Eine bei der Umstellung auf global-only neu entstehende Gefahr, die bei
Lektion 45s Pro-Raum-Variante gar nicht existierte: Läuft die
Schwellenwert-/Marge-Prüfung weiterhin über das normale
`self._effective()` (Raum-Override → global → Standard), könnten
verschiedene Räume mit unterschiedlichen Overrides für denselben
gemeinsamen, jetzt raumübergreifenden Schalter unterschiedliche
Entscheidungen berechnen und sich gegenseitig überschreiben. Fix:
`CONF_SUMMER_MODE_THRESHOLD_TEMP`/`CONF_TEMP_MARGIN` werden für diese
Entscheidung bewusst NICHT über `_effective()`, sondern direkt über
`self._global_config().get(...)` gelesen - erzwingt für alle Räume
denselben Wert. Der zuvor existierende Raum-Override für die
Sommermodus-Schwelle (Formularfeld im Abschnitt "Parameter" des
Raum-Formulars) wurde konsequenterweise wieder entfernt. Da nun mehrere
Räume unabhängig voneinander denselben Schreibversuch gegen dieselbe
externe Entität auslösen können (jeder Raum wertet bei jeder eigenen
Neubewertung dieselbe globale Entscheidung erneut aus), ist ein
redundanter, aber dank Idempotenz-Prüfung harmloser Mehrfach-Schreibversuch
im selben Bewertungslauf explizit als unproblematisch dokumentiert, statt
z. B. künstlich nur "den ersten Raum" dafür zuständig zu machen.

Lektion: Eine Nutzer-Korrektur direkt im Anschluss an eine gerade erst
umgesetzte Funktion ist kein Zeichen für "knapp daneben", sondern kann
bedeuten, dass die zugrunde liegende Anforderung fundamental anders gemeint
war, als die erste Umsetzung sie verstanden hat - hier waren sogar zwei
aufeinanderfolgende Korrekturen nötig (erst "kein eigener Sensor", dann
"aber die Logik muss erhalten bleiben"), weil die erste Korrektur allein
noch zwei unterschiedliche Auflösungen zuließ (rein passiv lesen vs. aktiv
steuern) und meine eigene Zwischenannahme (passiv) genau die falsche traf.
Der zuverlässigste Weg, die tatsächlich gemeinte Architektur zu finden, war
hier nicht das Raten einer dritten eigenen Variante, sondern der Abgleich
mit einem bereits im Code etablierten, strukturell identischen Muster
(Luftentfeuchter/Klimaanlage/Heizung: vorhandene Entität aktiv steuern) -
sobald die Rückfrage-Antwort ("die Logik muss erhalten bleiben") dieses
Muster erkennbar machte, ergab sich der Rest der Umsetzung praktisch von
selbst, ohne weitere Rückfrage nötig zu haben.

**47. `_update_heating()`s Idempotenz-Prüfung verglich nur gegen den
eigenen "zuletzt kommandiert"-Tracker, nicht gegen den tatsächlichen
Live-Sollwert am Gerät - bei einer instabilen Funkverbindung blieb ein
nie angekommener Befehl dadurch unbemerkt für immer unwiederholt
(0.61.2).** Nutzer-Beobachtung (Dashboard-Screenshot, Badezimmer): Die
Geräte-Tabelle zeigte trotz aktivem globalem Sommerbetrieb-Schalter
weiterhin 🔴 "Heizung an", mit Grund-Text "pausiert: Sommermodus aktiv
(21.0 °C)" - der in Klammern angezeigte, live gelesene Sollwert
entsprach exakt dem Comfort-Wert, nicht dem bei Sommerbetrieb
eigentlich gewünschten Standby-Wert (17.0 °C). Der Nutzer lieferte dazu
selbst den entscheidenden Kontext: Das Heizungs-Stellventil in diesem
Raum ist über eine gerade instabile Funkverbindung angebunden.

Ursache: `heizung_an`/`heizung_modus`/`heizung_zieltemperatur` sind wie
bei Luftentfeuchter/Klimaanlage (Lektion 19/33) korrekt als Live-Read
vom Gerät umgesetzt - das ist nicht das Problem. Das eigentliche Problem
lag in `_update_heating()` selbst: Ein `climate.set_temperature`-Befehl
wurde nur gesendet, wenn sich `target_mode` gegenüber dem rein internen
`self._heating_state`-Tracker geändert hatte - unabhängig davon, ob das
Gerät den zuletzt gesendeten Befehl tatsächlich übernommen hatte.
`_set_heating_temperature()` läuft zwar bewusst mit `blocking=True`
(Lektion 35, um Schema-Validierungsfehler synchron abzufangen) - das
bestätigt aber nur, dass Home Assistants eigene Service-Verarbeitung
fehlerfrei durchlief, nicht, dass ein per Zigbee/Funk angebundenes Gerät
den Befehl auch physisch empfangen und umgesetzt hat. Kam der Befehl bei
instabiler Verbindung nie an, dachte die Integration trotzdem "erledigt"
(`self._heating_state` wurde bereits auf den neuen Modus gesetzt) und
wiederholte den Befehl bei keiner der folgenden Neubewertungen erneut -
das Gerät blieb dauerhaft auf dem alten Sollwert stehen, ohne dass ein
weiterer Versuch unternommen wurde.

Strukturell identisches Muster wie bei Lektion 46 (dort: der neue
globale Sommerbetrieb-Schalter verglich bewusst gegen den Live-Zustand
statt einen internen Tracker, gerade weil er auch manuell bedienbar
bleiben sollte) - hier ging es zwar nicht um manuelle Bedienung, aber um
denselben grundsätzlichen Fehler: ein rein intern gepflegter "das habe
ich doch schon erledigt"-Zustand ist kein Beleg dafür, dass die reale
Welt (das Gerät) diesen Zustand auch tatsächlich erreicht hat. Fix:
`_update_heating()` liest zusätzlich zum Tracker-Vergleich den aktuellen
Live-Sollwert (`_get_heating_target_temperature()`) und vergleicht ihn
(mit kleiner Toleranz von 0.05 °C gegen Rundungsdifferenzen) mit dem
gewünschten Wert - weicht er ab, wird der Befehl erneut geschickt, auch
wenn `target_mode` sich gegenüber `self._heating_state` nicht geändert
hat. Ist der Live-Sollwert gerade nicht lesbar (Entität kurz nicht
verfügbar), bleibt es bewusst beim reinen Tracker-Vergleich - sonst
würde bei jeder kurzen Nichtverfügbarkeit unnötig ein Befehl gegen eine
gerade nicht antwortende Entität wiederholt. Betrifft nur die Heizung -
`_update_single_device()` (Luftentfeuchter/Klimaanlage) hat denselben
rein-internen Tracker-Vergleich, wurde hier aber nicht mit angefasst, da
kein konkreter Fall dafür gemeldet wurde; sollte sich ein analoges
Symptom dort zeigen, gilt dieselbe Lektion.

Lektion: Ein Service-Aufruf mit `blocking=True`, der fehlerfrei
durchläuft, beweist nur, dass Home Assistant den Aufruf verarbeitet hat
- bei jeder Anbindung über ein unzuverlässiges Transportmedium (Funk,
Zigbee, WLAN-Geräte mit eigener Firmware) ist das keine Garantie, dass
das Zielgerät den Befehl auch tatsächlich übernommen hat. Eine
Idempotenz-Prüfung, die nur den eigenen zuletzt gesendeten Befehl
verfolgt (statt den tatsächlichen, live abfragbaren Zielzustand zu
vergleichen), kann einen einmal verschluckten Befehl für immer
unbemerkt lassen, statt ihn bei der nächsten Gelegenheit zu wiederholen
- wann immer ein Gerät live abfragbar ist (hier: `temperature`-Attribut
der climate-Entität), sollte genau dieser Wert die Grundlage für "muss
ich nochmal senden?" sein, nicht nur die eigene Erinnerung an den
letzten Sendeversuch.

**48. Formular-Umbau auf Nutzer-Nachfrage: Erinnerungsintervall gehört
inhaltlich zu den Benachrichtigungen, nicht zu den Schwellenwerten - und
der globale Abschnitt hieß dafür bereits zu eng (0.62.0).** Drei
Wünsche in einer Nachricht: (1) "Die Option Erinnerungsintervall in den
Abschnitt Benachrichtigungen… verschieben", (2) eine Frage, ob für
climate-Entitäten auch ein anderes Attribut als `current_temperature`
üblich ist, (3) "Den Schalter und das Auswahlfeld für die Heizung bitte
hoch verschieben unterhalb der Temperaturauswahldialoge". Bei (1) fehlte
zunächst die Zielsektion für die globalen Einstellungen - dort gibt es
keinen Abschnitt "Benachrichtigungen", nur "Sensoren"/"Parameter"/
"Benachrichtigungstexte" (SECTION_MESSAGES). Rückfrage klärte das: "Bennen
in den globalen Einstellungen den Abschnitt Benachrichtigungstexte in
Benachrichtigungen um und verschieben die Option dorthin" - passt inhaltlich
gut, da `msg_reminder` (der bei diesem Intervall verschickte Text) ohnehin
schon in diesem Abschnitt steht; das Erinnerungsintervall bekommt damit
seinen dazugehörigen Text als direkten Nachbarn, statt isoliert bei den
übrigen Lüftungs-Schwellenwerten zu stehen.

Technisch zwei getrennte, unabhängige Verschiebungen: Für den Raum wandert
`CONF_REMINDER_INTERVAL` von `SECTION_PARAMETERS` zu `SECTION_NOTIFY`
(direkt nach `persistent_marker`, vor den Heizungs-Anwesenheits-Entitäten) -
reine Positionsänderung im `fields`-Dict, der Marker selbst
(`_override_selector`) bleibt unverändert. Für die globalen Einstellungen
war es aufwändiger, weil `CONF_REMINDER_INTERVAL` dort bisher Teil der
gemeinsam mit einer Schleife erzeugten `_CORE_PARAMETER_KEYS`-Liste war
(18 Einträge, alle über `_threshold_selector()` in einem Durchlauf
erzeugt) - der Schlüssel wurde aus dieser Liste entfernt und bekam
stattdessen einen eigenen `_threshold_selector()`-Aufruf (analog zu
`volume_marker`/`power_marker`/`grace_marker`, die aus demselben Grund
schon lange einzeln erzeugt werden), damit er gezielt in
`SECTION_MESSAGES` statt in den generisch über `parameter_fields`
befüllten `SECTION_PARAMETERS` eingefügt werden konnte. Die
"Auf Standardwerte zurücksetzen"-Checkbox funktioniert dabei unverändert
weiter, ohne eigene Anpassung: Sie iteriert weiterhin über
`_THRESHOLD_FIELDS` (eine von `_CORE_PARAMETER_KEYS` unabhängige, für die
Reset-Logik zuständige Registry, die `CONF_REMINDER_INTERVAL` immer noch
enthält) - der Reset wirkt also unabhängig davon, in welchem Formular-
Abschnitt ein Feld gerade angezeigt wird.

Zu (2): `current_temperature` ist kein zufällig gewählter Default,
sondern ein von Home Assistants `ClimateEntity`-Basisklasse fest
vorgegebenes Attribut, das praktisch jede climate-Integration identisch
implementiert - anders als z. B. Gerätenamen oder Attribut-Einheiten gibt
es hier keine herstellerspezifische Varianz zu erwarten. Die frei
editierbare Auswahlliste (`custom_value=True`) ist entsprechend eher ein
Sicherheitsnetz für den seltenen Sonderfall als ein häufig benötigtes
Feature. Direkt im Anschluss schlug der Nutzer vor, das Auswahlfeld
"Temperatur-Attribut" wegen genau dieser Standardisierung komplett zu
entfernen ("da nicht benötigt") - davon wurde abgeraten: Ein bereits
gespeicherter, vom Standard abweichender Wert (z. B. für eine nicht ganz
standardkonforme Custom-Integration) würde beim Entfernen des Felds
stillschweigend ignoriert und stattdessen wieder der hart codierte
Standard verwendet - dieselbe Gefahrenklasse wie in Lektion 26 (eine
Auswahlmöglichkeit einzuschränken darf nie einen bereits gespeicherten,
funktionierenden Wert unerreichbar machen). Stattdessen vorgeschlagen und
noch offen: nur den vermutlich falschen dritten Vorschlagswert
`target_temperature` (kein offizielles HA-Climate-Attribut, der Sollwert
heißt dort `temperature`) aus der Liste zu entfernen - das schränkt keine
bereits funktionierende Konfiguration ein, sondern entfernt nur eine
vermutlich irreführende Option, die noch nie sinnvoll genutzt worden sein
kann.

Zu (3): Reine Positionsänderung innerhalb von `SECTION_SENSORS` im
Raum-Formular - `CONF_HEATING_USE_TEMP_SOURCE` (Checkbox) und
`CONF_HEATING_ENTITY` (EntitySelector) wandern von ihrer bisherigen
Position (nach der Klimaanlage, vor Leistungsschwelle/-verzögerung) direkt
hinter `CONF_TEMP_ATTRIBUTE` - passt inhaltlich besser, da beide Felder
sich unmittelbar auf die direkt darüber gewählte Innentemperatur-Quelle
beziehen (siehe `CONF_HEATING_USE_TEMP_SOURCE`s Funktionsweise). Keine
Auswirkung auf `strings.json`/`translations/*.json` (dieselben Labels,
nur andere Position im Python-`fields`-Dict) oder auf `heating_include`
(unverändert einmalig vorher berechnet, nur an der neuen Stelle
referenziert).

Lektion: Bei einer Bitte, ein Feld "in den Abschnitt X verschieben" nie
automatisch annehmen, dass der Zielabschnitt in JEDEM betroffenen
Formular (hier: Raum UND global) bereits unter demselben Namen und mit
derselben Funktion existiert - eine kurze Rückfrage deckte hier auf, dass
der globale Abschnitt “Benachrichtigungen” schlicht noch nicht existierte
(er hieß enger “Benachrichtigungstexte”) und selbst erst durch Umbenennung
und Erweiterung geschaffen werden musste. Außerdem, anknüpfend an
Lektion 26: Ein Vorschlag, ein ganzes Auswahlfeld zu entfernen, weil der
Standardwert "eigentlich immer passt", übersieht leicht, dass "eigentlich
immer" nicht "garantiert immer" bedeutet - die vorsichtigere Änderung
(nur eine einzelne, vermutlich falsche Option aus der Vorschlagsliste
entfernen) erreicht das gewünschte Aufräumen, ohne einen bereits
funktionierenden Sonderfall zu riskieren.

**49. Home Assistants "Erweiterter Modus" (`show_advanced_options`) wurde
mit Version 2026.6 komplett entfernt - ein eigener Formular-Abschnitt
"Erweitert" musste das als projektinterne Lösung ersetzen, mit einem
Stolperstein an einer Stelle, die mit dem eigentlichen Feld-Verschieben
nichts zu tun hatte (0.63.0).** Auf die Frage, wo in HA der erweiterte
Modus aktiviert wird (Nutzer fand die Option in seinem Profil nicht,
obwohl Admin), ergab eine Websuche: Der komplette Mechanismus (Profil-
Schalter, `show_advanced_options`, alles was er steuerte) wurde in
Version 2026.6 entfernt - schrittweise über ein Jahr abgebaut, weil ein
einzelner binärer Schalter zu viele unzusammenhängende Dinge bündelte.
`FlowHandler.show_advanced_options` existiert zwar noch (liefert während
der Übergangszeit bis 2027.6 unconditional `True`), taugt aber nicht mehr
für neue, gezielte "nur bei Bedarf sichtbar"-Logik. Der bereits zuvor
angedachte Plan (seltene Optionen hinter `show_advanced_options`
verstecken) war damit hinfällig - stattdessen wurde ein neuer,
projekteigener Formular-Abschnitt **"Erweitert"** (`SECTION_ADVANCED`)
sowohl im Raum- als auch im globalen Formular eingeführt, in den acht
selten geänderte Fein-Tuning-Felder verschoben wurden: Temperatur-
Attribut, Toleranz-Marge, Frostschutz-Debounce, Priorität bei
Winter-Höchstdauer, Dusch-Anstiegsschwelle, Leistungsschwelle/
-verzögerung (alle sechs sowohl Raum- als auch global-seitig), zusätzlich
global das Sommermodus-Vorhersage-Attribut. Bewusst NICHT verschoben (auf
expliziten Nutzerwunsch, nachdem der erste Vorschlag mehr Felder
enthielt): TTS-Wiedergabemodus und der komplette Heizungs-Zeitplan
(Umschalter + 8 Zeitfenster + Nachttemperatur) - beide blieben in ihren
angestammten Abschnitten.

Stolperstein: `_flatten_step_data()` führt die von Home Assistant
verschachtelt übermittelten Section-Dicts wieder zu einem flachen Dict
zusammen, iteriert dafür aber über eine hart codierte `section_keys`-Tupel
(bis dahin `SECTION_NOTIFY, SECTION_SENSORS, SECTION_PARAMETERS,
SECTION_MESSAGES`). Ein neuer Abschnitt bekommt dadurch nicht automatisch
denselben Merge - ohne `SECTION_ADVANCED` in dieses Tupel aufzunehmen,
wären alle acht neu verschobenen Felder beim Speichern schlicht
verschwunden (weder im `flat`-Dict noch damit im Config-Entry gelandet),
obwohl das Formular selbst syntaktisch korrekt gewesen wäre und keinen
Fehler geworfen hätte - ein Bug, der erst beim tatsächlichen Speichern
aufgefallen wäre, nicht beim bloßen Anzeigen des Formulars. Gefunden durch
gezieltes Durchsuchen nach jeder Stelle, die die bisherigen vier
`SECTION_*`-Konstanten als vollständige Aufzählung behandelt (`grep
"SECTION_"`), nicht nur durch das Anpassen der beiden Schema-Bau-Funktionen
selbst. Die etablierten, section-unabhängigen Helfer
(`_room_override_placeholders()`, `_apply_threshold_defaults()`, die
"Auf Standardwerte zurücksetzen"-Logik) blieben dagegen unverändert
korrekt, da sie ohnehin über `_THRESHOLD_FIELDS`/`_TIME_FIELDS` iterieren,
nicht über eine Section-Struktur.

Lektion: Ein neuer Formular-Abschnitt ist nicht nur an den zwei
offensichtlichen Stellen zu verdrahten (die beiden `_build_*_schema()`-
Funktionen, die ihn im UI erzeugen) - jede Stelle im Code, die die Menge
der existierenden Abschnitte als vollständige, hart codierte Aufzählung
behandelt (hier: eine einzelne `section_keys`-Tupel-Definition), muss den
neuen Abschnitt ebenfalls kennen, sonst werden dort verschachtelte Werte
beim Verarbeiten des `user_input` unbemerkt verworfen. Ein gezielter
`grep` nach dem Namens-Präfix der bestehenden Konstanten (hier
`SECTION_`) vor dem Abschluss einer solchen Änderung deckt solche
Stellen zuverlässiger auf als das Nachvollziehen des Kontrollflusses aus
dem Kopf.

**50. Heizungs-Presets (KNX & Co.) statt Sollwert - bewusst als Opt-out
(Standard an), nicht Opt-in, mit Laufzeit-Fähigkeitsprüfung als
Sicherheitsnetz (0.64.0).** Nutzerwunsch: "Da dies über KNX so gehandhabt
wird, bitte definitiv diese Presets anzeigen und auch steuern und nicht
direkt die Temperatur." - direkte Folge einer vorherigen Frage, warum ein
Home-Assistant-seitiges "Gebäudeschutz"-Preset in dieser Integration nicht
auftaucht (Antwort: `preset_mode` wird bewusst nie gelesen/gesetzt, siehe
Lektion 40 - Preset-Namen sind herstellerabhängig, ein reiner Zahlen-
Sollwert ist portabler). Drei Rückfragen klärten den Umfang: (1) Opt-in
oder Opt-out - der Nutzer wählte explizit **Opt-out** (Standard Ja, mit
Möglichkeit zum Abschalten), nicht das von mir empfohlene Opt-in (Standard
Nein). Das barg ein Rückwärtskompatibilitäts-Risiko, das im ursprünglichen
Vorschlag nicht vorgesehen war: Ein globaler Standard "Ja" hätte für JEDE
bestehende Installation ohne Preset-Unterstützung am Gerät sofort einen
`climate.set_preset_mode`-Aufruf gegen eine Entität ausgelöst, die das
gar nicht kann. Fix dafür: `_heating_preset_mode_effective()` prüft vor
jeder Verwendung zusätzlich zur Einstellung selbst, ob die konkrete
Heizungs-Entität `preset_mode` überhaupt unterstützt
(`ClimateEntityFeature.PRESET_MODE` in `supported_features`) - nur dann
greift der Opt-out-Standard tatsächlich; ohne Unterstützung bleibt es
automatisch bei der bisherigen Sollwert-Steuerung, ganz ohne dass eine
bestehende Installation etwas einstellen müsste. (2) Die Zuordnung der
vier Preset-Namen (Komfort/Standby/Nacht/Gebäudeschutz) zu den
herstellerabhängigen `preset_mode`-Strings - Kombination aus beidem: vier
Dropdown-Felder mit den tatsächlich von der gewählten Heizungs-Entität
gemeldeten `preset_modes`, automatisch vorbelegt per Schlüsselwort-Suche
(z. B. "eco"/"night"/"nacht" für die Nacht-Stufe), aber frei editierbar
(`custom_value=True`) für den Fall einer falschen Vermutung oder einer
gerade nicht erreichbaren Entität. (3) "Gebäudeschutz" (ein bei Home
Assistant/KNX gebräuchlicher vierter Zustand ohne eigenen Zahlen-Sollwert
in dieser Integration) sollte NICHT wie zunächst vorgeschlagen alle drei
bestehenden Pausier-Gründe (Fenster offen/Abwesenheit/Sommerbetrieb)
ersetzen, sondern ausschließlich "Fenster offen" - Abwesenheit und
Sommerbetrieb bleiben bewusst Standby. Ohne hinterlegten Preset-Namen für
einen einzelnen Zustand (z. B. Gebäudeschutz gar nicht konfiguriert) fällt
`_update_heating()` für GENAU diesen Aufruf auf die Sollwert-Steuerung
zurück (Gebäudeschutz nutzt dafür ersatzweise den Standby-Sollwert, da es
keinen eigenen gibt) - eine teilweise Konfiguration (z. B. nur
Gebäudeschutz als Preset, der Rest über Sollwerte) bleibt dadurch möglich.

Bei aktiver Preset-Steuerung wird auch die Anzeige (`heizung_modus`)
umgestellt: statt der bisherigen Näherung "welchem der drei Sollwerte
liegt der aktuelle Zahlen-Sollwert am nächsten" (Lektion 19/33/40) wird
direkt der live vom Gerät gemeldete `preset_mode` zurück auf einen unserer
vier Bezeichner gemappt - liefert ehrlich `None`, wenn das Gerät gerade
einen uns unbekannten Preset meldet, statt geraten zu werden. Lektion: Bei
einer expliziten Nutzer-Entscheidung gegen die empfohlene, rückwärts-
kompatiblere Variante (hier: Opt-out statt Opt-in) muss das Sicherheitsnetz
dafür an einer TIEFEREN Stelle eingebaut werden (hier: eine zur Laufzeit
geprüfte Geräte-Fähigkeit, nicht nur eine Konfigurationsoption) - die
Rückwärtskompatibilität für Installationen, die das neue Verhalten gar
nicht wollen/können, darf nicht allein von der (hier bewusst permissiv
gewählten) Standardeinstellung abhängen.

**Nachtrag (0.64.x):** Direkt im Anschluss meldete der Nutzer eine
scheinbar unabhängige Beobachtung (Heizung in einem Raum bleibt trotz
aktivem Sommerbetrieb auf Comfort-Sollwert stehen) und lieferte dazu ein
Home-Assistant-Log. Die Analyse deckte einen unabhängigen, aber
strukturell verwandten Bug auf - siehe Lektion 35, Nachtrag.

**35 (Nachtrag), 0.64.x: `except HomeAssistantError` fängt einen Schema-
Validierungsfehler von `hass.services.async_call()` NICHT ab - Lektion
35s eigentliches Ziel wurde dadurch trotz des `blocking=True`-Fixes
verfehlt, ohne dass das bis zu einem echten Log-Beleg auffiel.** Im vom
Nutzer hochgeladenen Log fand sich weiterhin exakt die in Lektion 35
beschriebene Fehlermeldung (`probatio.error.MultipleInvalid: not a valid
option at 'data'`) als **"Task exception was never retrieved"** - also
genau das Symptom, das der Lektion-35-Fix (blocking=True statt
blocking=False) beheben sollte. Ursache: Der Schema-Validierungsfehler
wird von `homeassistant/core.py` unverändert durchgereicht, ohne in eine
`HomeAssistantError`-Unterklasse gewrappt zu werden - er ist schlicht kein
`HomeAssistantError`. `except HomeAssistantError:` lief also seit Lektion
35 immer schon ins Leere für GENAU den Fehlerfall, den dieser Fix eigentlich
sollte abfangen können (Service-/Entity-Existenzfehler, die synchron VOR
der Schema-Validierung geprüft werden, fängt er weiterhin korrekt ab -
deshalb fiel das nicht früher auf). `blocking=True` war weiterhin richtig
und nötig (bringt den Fehler synchron in den `await`, verhindert den
unbeobachteten Task) - nur der Except-Typ war falsch. Fix: an allen drei
betroffenen Stellen (`_send_mobile_push()`, `_set_heating_temperature()`,
`_set_heating_preset_mode()` - alle drei mit `blocking=True` und jeweils
GENAU einem Service-Aufruf im try-Block) `except HomeAssistantError:` zu
`except Exception:` verbreitert. Bewusst nicht auf einen Import der
tatsächlichen Exception-Klasse (`probatio.error.MultipleInvalid`)
gesetzt - das wäre ein Zugriff auf eine interne Implementierungsdetail
von Home Assistants Service-Aufruf-Schicht, kein für Custom-Integrationen
vorgesehener, stabiler Import. Ein derart breiter Except-Typ ist hier
vertretbar, weil der try-Block ausschließlich den einen Service-Aufruf
enthält - er kann keine andere, eigene Fehlerursache verschleiern. Die
übrigen, mit `blocking=False` laufenden Service-Aufrufe (Luftentfeuchter/
Klimaanlage/Sommermodus-Schalter/Fenstersperre/TTS-Pause) sind von
diesem konkreten Fix bewusst unberührt geblieben - dort passiert eine
Schema-Validierung ohnehin in einem unbeobachteten Hintergrund-Task, egal
welcher Except-Typ verwendet wird (unveränderter, akzeptierter
Lektion-35-Rest-Risiko). Lektion: Ein Fix, der einen Fehler erfolgreich
"synchron macht" (hier: `blocking=True`), ist nur die halbe Miete, wenn
der dafür verwendete Except-Typ nie gegen die tatsächliche Exception-Klasse
verifiziert wurde - eine als erledigt dokumentierte Lektion kann ihr
eigentliches Ziel verfehlt haben, ohne dass Tests (hier: `py_compile`,
Import-Checks) das aufdecken können, weil der Code syntaktisch korrekt
bleibt und nur zur Laufzeit, mit dem echten Fehlerfall, sichtbar wird -
ein vom Nutzer bereitgestelltes Home-Assistant-Log war hier das einzige
Mittel, das zuverlässig aufzudecken.

**51. Lektion 42s Anwesenheits-Pausierung für die Heizung war als
gleichrangiger Pausier-Grund neben Fenster/Sommerbetrieb umgesetzt - der
Nutzer präzisierte nachträglich, dass sie ausschließlich den Comfort-Modus
verhindern, aber Standby/Nacht/Gebäudeschutz unangetastet lassen soll
(0.64.1).** Nutzer-Nachfrage "sicherheitshalber": "Das soll nur
verhindern, dass die Heizung nicht in den Komfortmodus schaltet. Alle
anderen Modi sowie Standby, Gebäudeschutz oder Eco-Nachtbetrieb sollen
natürlich weiterhin ganz normal ablaufen." Der bisherige Code
(`heating_target_mode`-Berechnung in `_evaluate()`) behandelte
`heating_presence_away` bislang exakt wie `heating_summer_mode_active` -
beide erzwangen sofort "standby", unabhängig davon, was Zeitplan oder
Schwellenwert-Logik eigentlich ergeben hätten. Das überschrieb z. B. einen
per Zeitplan aktiven Nacht-Modus fälschlich mit Standby, sobald zusätzlich
niemand zuhause war - genau das wollte der Nutzer nicht.

Fix: Die Anwesenheitsprüfung wandert hinter die eigentliche
Zielmodus-Ermittlung (Fenster/Sommerbetrieb/Zeitplan/Schwellenwert) und
degradiert das Ergebnis nur noch NACHTRÄGLICH von "comfort" auf "standby"
(`heating_presence_blocked_comfort = heating_presence_away and
heating_target_mode == "comfort"`) - jeder andere bereits ermittelte
Zielmodus bleibt unverändert. Fenster/Sommerbetrieb bleiben bewusst
unverändert als echte, dem eigentlichen Ziel übergeordnete Pausen (sie
erzwingen ihr Ergebnis unabhängig vom sonst gewollten Modus - anders als
Abwesenheit, die nur einen einzelnen, bereits eintretenden Fall
korrigiert). Der `_heating_reason`-Text wurde entsprechend nur noch für
den tatsächlich eingetretenen Fall (Comfort wurde verhindert) gesetzt,
nicht mehr für jede Abwesenheit unabhängig vom eigentlichen Zielmodus -
sonst hätte die Anzeige weiterhin "pausiert: niemand zuhause" suggeriert,
obwohl in Wahrheit z. B. ein Zeitfenster den Nacht-Modus unverändert
durchgesetzt hätte (dieselbe Art Fehler wie in Lektion 11/13: ein
Grund-Text darf keine Ursache behaupten, die den tatsächlichen Ausgang gar
nicht beeinflusst hat). README (Abschnitt "Sensoren & Geräte" sowie
"Pausen im Detail") entsprechend präzisiert: Abwesenheit dort explizit als
eigener, von den beiden echten Pausen (Fenster, Sommerbetrieb) getrennter
Absatz beschrieben, nicht mehr als dritte gleichrangige Pause. Lektion:
Bei einer als "Pausier-Grund" eingeführten Bedingung, die künftig für
mehrere strukturell ähnliche Fälle wiederverwendet wird (hier: Fenster/
Sommerbetrieb als Vorbild für die neue Anwesenheit), nicht automatisch
annehmen, dass "gleiche Code-Stelle" auch "gleiche Priorität/gleiche
Wirkung" bedeutet - eine spätere Nutzer-Präzisierung kann ergeben, dass
die neue Bedingung nur einen EINZELNEN, bereits woanders ermittelten
Fall korrigieren soll, nicht das gesamte Ergebnis unabhängig überschreiben
darf.

**52. Auf Nutzerwunsch: Die vier globalen Preset-Namen-Felder (Lektion 50)
waren reine Freitextfelder ohne jede Vorbelegung - anders als das
Raum-Formular (dort echte, vom Gerät gemeldete Presets als Dropdown)
fehlte den globalen Einstellungen jede Hilfestellung beim Ausfüllen
(0.64.1).** Nutzer-Feedback: "Die Preset-Namen in den globalen
Einstellungen sind gar nicht vorausgefüllt. Kann man da eventuell auch
eine Dropdown-Liste machen, wie bei dem Attribut für die Climate-Entität?"
- Verweis auf das bereits bestehende Muster bei `CONF_TEMP_ATTRIBUTE`
(fester Kandidaten-Katalog `COMMON_TEMP_ATTRIBUTES` als `SelectSelector`
mit `custom_value=True`, siehe Abschnitt "Erweitert"). Für die globalen
Preset-Felder gibt es - anders als im Raum-Formular - keine einzelne
Heizungs-Entität, deren `preset_modes` sich live auslesen ließen (jeder
Raum kann eine andere Entität haben, siehe `_heating_preset_selector()`s
ursprünglicher Kommentar dazu) - der bisherige reine `TextSelector()` war
daher eine bewusste, aber für den Nutzer unbequeme Entscheidung.

Fix: Neue Konstante `COMMON_HEATING_PRESET_MODES` in `const.py` - bewusst
NUR die acht offiziellen `PRESET_*`-Werte aus
`homeassistant.components.climate.const` (comfort/eco/home/sleep/away/
boost/activity/none), nicht als Import (keine Abhängigkeit von internem
HA-Modulnamen, siehe Lektion 40), sondern als reine String-Literale.
Explizit KEINE zusätzlichen, unverifizierten Vermutungen für
herstellerspezifische Namen (z. B. ein geratenes "building_protection")
ergänzt - genau die Art Fehler, die Lektion 48 bereits für
`COMMON_TEMP_ATTRIBUTES`s drittem Vorschlagswert (`target_temperature`)
kritisiert hatte. `_heating_preset_selector()` (bisher nur für das
Raum-Formular gedacht, `available_presets` kam dort immer von einer realen
Geräte-Abfrage) wird jetzt für BEIDE Formulare verwendet - die globale
Aufrufstelle übergibt `COMMON_HEATING_PRESET_MODES` statt der Live-Liste;
die Funktion selbst brauchte dafür keine Codeänderung, nur eine
präzisierte Docstring (zwei Aufrufer mit unterschiedlicher Herkunft der
Liste - einmal ein zuverlässiger Live-Wert vom Gerät, einmal nur ein
Hinweis ohne Garantie). Die bereits bestehende Schlüsselwort-Rate-Logik
(`_HEATING_PRESET_GUESS_KEYWORDS`) griff dadurch ohne weitere Änderung
automatisch auch global: "comfort" wird für das Comfort-Feld vorbelegt,
"eco" für das Nacht-Feld (da "eco" als Keyword für Nacht bereits seit
Lektion 50 hinterlegt ist) - für Standby und Gebäudeschutz bleibt es ohne
Vorschlag, da kein Kandidat aus der 8er-Liste zu deren Schlüsselwörtern
passt (ehrlich, statt einen falschen Vorschlag zu erzwingen). Wie beim
Raum-Formular bleibt das Feld über `custom_value=True` weiterhin frei
editierbar, falls die tatsächliche Entität einen anderen (insbesondere
herstellerspezifischen, z. B. KNX-eigenen) Namen meldet. Lektion: Ein
bereits etabliertes "Dropdown mit Vorschlägen, aber frei editierbar"-Muster
(hier: `COMMON_TEMP_ATTRIBUTES`) lässt sich oft direkt auf ein zweites,
strukturell ähnliches Feld übertragen, ohne dass eine neue Auswahl-Logik
gebaut werden müsste - wichtig ist dabei, wie Lektion 48 bereits zeigte,
den Kandidaten-Katalog auf tatsächlich verifizierte Werte zu beschränken,
statt die Vorschlagsliste durch unbelegte Vermutungen selbst unzuverlässig
zu machen.

**53. Überschreibbare Dropdowns für Zahlenfelder: erstmals für zwei
konkrete Felder umgesetzt, mit Rückfrage zum Umfang statt sofortiger
Ausweitung auf alle ~19 Schwellenwerte (0.65.0).** Nutzerwunsch (aus den
globalen Einstellungen heraus): "Kann man da nicht mehrere der
Eingabefenster umstellen auf überschreibbare Dropdown-Menüs?" - konkret
genannt: Erinnerungsintervall (Vorschläge 0/20/40/60 Minuten) und
Mindesteinspeiseleistung (500/1000/1500/2000 Watt), mit dem offenen
Zusatz "das wäre bei weiteren Feldern womöglich auch eine Option". Zwei
Rückfragen klärten den Umfang vor der Umsetzung (feste Arbeitsanweisung,
siehe oben): (1) Auch die entsprechenden RAUM-Override-Felder umstellen,
nicht nur die globalen - Nutzer wählte die empfohlene Variante
"Global + Raum-Override" für ein konsistentes Bedienbild. (2) Weitere
Felder sofort mit umsetzen oder erstmal bei den zwei genannten bleiben -
Nutzer wählte "weitere Felder, ich nenne sie dir" (noch offen, siehe
"Offene/mögliche nächste Schritte" unten).

Technisch besonders: Anders als bei `_heating_preset_selector()`/
`COMMON_TEMP_ATTRIBUTES` (beide reine Text-Werte) speichern
`CONF_REMINDER_INTERVAL`/`CONF_MIN_SURPLUS_POWER` echte Zahlen (int bzw.
float), die downstream in Vergleichen mit Sensor-Messwerten verwendet
werden. `selector.SelectSelector` liefert aber - auch mit
`custom_value=True` für einen frei eingegebenen numerischen Wert - IMMER
einen String zurück, nie eine Zahl (anders als `NumberSelector`, das
selbst schon `float` liefert). Ein naiver Umstieg hätte den gespeicherten
Wert stillschweigend von Zahl auf String verändert - unauffällig beim
Speichern selbst (kein Fehler), aber mit Absturzpotenzial beim nächsten
Vergleich mit einem echten Sensor-Wert (`str >= float` wirft
`TypeError`). Fix: `vol.All(selector.SelectSelector(...),
vol.Coerce(int|float))` als Schema-Wert - `vol.All` verkettet mehrere
Validatoren, der `SelectSelector` validiert/normalisiert zuerst, danach
wandelt `vol.Coerce()` den validierten String zurück in den tatsächlich
benötigten Zahlentyp. Lokal (ohne echte Home-Assistant-Instanz) mit einer
schlanken Nachbildung von `SelectSelector` gegen `voluptuous` verifiziert,
dass sowohl ein aus der Vorschlagsliste gewähltes ("20") als auch ein frei
eingegebener Wert ("45", oder mit Nachkommastelle für die
Leistungsschwelle) korrekt zum erwarteten Zahlentyp wird - dieses Muster
kombiniert also, anders als Lektion 52, ECHTE numerische Coercion mit dem
Dropdown-Muster, nicht nur reine String-Werte.

Beide bereits bestehenden Aufrufstellen je Feld (global über
`_threshold_selector()`, Raum-Override über `_override_selector()`)
teilen sich jetzt einen neuen, gemeinsamen Helper
(`_numeric_field_selector()`), der anhand einer neuen
`_THRESHOLD_DROPDOWN_OPTIONS`-Registry entscheidet, ob ein Feld ein
Dropdown (mit Coercion) oder weiterhin den bisherigen `NumberSelector`
bekommt - beide Aufrufer-Funktionen selbst (Marker-Erzeugung,
`suggested_value`- vs. `default=`-Logik) blieben unverändert, nur die
Selector-Erzeugung wurde ausgelagert. Dadurch wirkt sich eine künftige
Erweiterung der Registry automatisch auf beide Ebenen (global + Raum)
gleichzeitig aus, ohne eine der beiden Funktionen erneut anfassen zu
müssen. Bewusst NICHT für alle ~19 `_THRESHOLD_FIELDS`-Einträge auf einmal
umgesetzt, obwohl der Umbau technisch trivial skaliert hätte - die
Rückfrage ergab, dass der Nutzer die übrigen Felder selbst benennen
möchte (unterschiedliche Felder brauchen unterschiedliche, sinnvolle
Vorschlagswerte, die sich nicht pauschal aus min/max/step ableiten
lassen). Wie bei `_heating_preset_selector()` (Lektion 50) nicht gegen
eine echte Instanz verifizierbar, ob ein geleertes Dropdown-Feld beim
Absenden als leerer Wert oder wie ein `EntitySelector` als fehlender
Schlüssel übermittelt wird (siehe `ROOM_OPTIONAL_ENTITY_KEYS`,
Lektion 27) - folgt hier bewusst derselben, bereits bei den
Preset-Feldern getroffenen Annahme. Lektion: Ein bereits etabliertes
"Dropdown mit Vorschlägen, aber frei editierbar"-Muster lässt sich nicht
blind auf jedes Feld übertragen - bei Textfeldern (Lektion 50/52) liefert
der Selector bereits den richtigen Typ, bei Zahlenfeldern braucht es
zusätzlich eine explizite Rückwandlung (`vol.Coerce`), da `SelectSelector`
grundsätzlich nur Strings zurückgibt; dieser Unterschied fällt weder beim
Anzeigen des Formulars noch beim Speichern selbst auf, sondern erst bei
der nächsten Verwendung des gespeicherten Werts in einer Zahlen-Operation.

**54. Die beiden "Sommer-Fall"-Auslöser (`outdoor_warmer`/`outdoor_wetter`)
waren seit Lektion 13 bewusst als "nicht live nachrechenbar" eingestuft -
bei genauerem Hinsehen stimmte das nur noch für einen der beiden, und für
den anderen fehlte lediglich EIN Attribut (0.66.0).** Nutzer-Nachfrage zu
einem konkreten Fall (Zimmer Ida): Auslöser "Außen wärmer" mit Zeitstempel
09:12, obwohl die aktuell angezeigte Außentemperatur (18,3 °C) längst
wieder unter der Innentemperatur (21,4 °C) lag - ich erklärte das
zunächst korrekt als erwartetes, dokumentiertes Verhalten des historischen
`letzter_grund`-Rückfallwerts (Lektion 13). Die Nutzer-Reaktion darauf:
"Die Karte soll von dem farblichen Status her aber immer den aktuellen
Stand widerspiegeln" - eine grundsätzliche Anforderung, die über die
bloße Erklärung hinausging und mich veranlasste, die Lektion-13-Annahme
("nicht live nachrechenbar") noch einmal zu überprüfen, statt sie
unhinterfragt hinzunehmen.

Ergebnis der Prüfung: Für `outdoor_wetter` ("Außenluft inzwischen
feuchter") waren alle nötigen Werte (`absolute_luftfeuchtigkeit`,
`aussen_absolute_luftfeuchtigkeit`) bereits als Attribute vorhanden -
die Karte hatte sie schon immer nur für die reine Werte-Anzeige genutzt,
nie für die Live-Berechnung des Auslösers selbst. Reiner Karten-Fix, kein
Backend nötig. Für `outdoor_warmer` ("Außen wärmer") fehlte dagegen
tatsächlich nur EIN einzelnes Attribut, die Toleranz-Marge
(`CONF_TEMP_MARGIN`) - Innen-/Außentemperatur waren längst vorhanden.
Neues, schlankes Attribut `schwelle_temperatur_marge` (1:1 nach dem
Muster von `schwelle_frostschutz`/`schwelle_hitzeschutz` aus Lektion 13),
danach konnte die Karte `aussentemperatur >= innentemperatur + marge`
genauso selbst nachrechnen wie Frost-/Hitzeschutz. Nur die
Winter-Höchstdauer (`duration`) bleibt jetzt noch als historischer
Rückfallwert übrig - dafür fehlen weiterhin drei Attribute (Winter-
Schwelle, Höchstdauer, Prioritäts-Flag), auf Nutzerwunsch ausdrücklich
zurückgestellt ("reicht erstmal"), nicht in diesem Schritt mit erledigt.

Technisch: `close_fallback` in der Karte wechselte von "grund_code, falls
in [duration, outdoor_warmer, outdoor_wetter]" zu "outdoor_warmer_live,
sonst outdoor_wetter_live, sonst grund_code falls duration" - die beiden
neuen Live-Variablen ersetzen den historischen Rückfallwert für ihre
beiden Fälle komplett, nicht nur als zusätzliche Bedingung daneben.
Dadurch greift automatisch auch das bereits bestehende "Totzone
neutral"-Prinzip (Lektion 29): Trifft aktuell kein Live-Grund mehr zu,
wird die Karte 🟢 - unabhängig vom Fensterzustand -, genau das vom
Nutzer beobachtete Ida-Verhalten korrigierend. Bewusst KEIN Fallback auf
den historischen Wert, falls `schwelle_temperatur_marge` bei einer älteren
Integration-Version (Karte schon aktualisiert, Backend noch nicht) fehlt
- dieser Übergangsfall zeigt dann übergangsweise neutral statt eines
falschen Werts, analog zu `frost_live`/`heat_live`, die genauso nur bei
vorhandener Schwelle greifen. Lokal mit sechs Szenarien gegengetestet
(Jinja-Sandbox, `StrictUndefined`): aktuell wieder kühler/trockener außen
→ 🟢 neutral (Ida-Fall korrigiert), tatsächlich weiterhin wärmer/feuchter
außen bei offenem (Mismatch, 🔴) und geschlossenem (Match, 🟢 "endgültig
gelöst", Lektion 30) Fenster, sowie fehlendes `schwelle_temperatur_marge`-
Attribut (kein Crash, fällt auf neutral zurück). Lektion: Eine als
"strukturell identisch, beide nicht live nachrechenbar" zusammengefasste
Gruppe von zwei Fällen (Lektion 13) kann sich bei erneuter Prüfung als
uneinheitlich herausstellen - der eine brauchte in Wahrheit gar keine
neue Datenbasis (nur ungenutzte, längst vorhandene Attribute), der andere
nur ein einziges zusätzliches, schlankes Attribut nach bereits etabliertem
Muster. Eine pauschale frühere Einschätzung ("das ist halt einer von X
strukturell gleichen, aufwändigen Sonderfällen") verdient bei konkretem
Anlass eine erneute Einzelprüfung, statt automatisch für alle X Fälle
gleich viel Aufwand anzunehmen.

**55. Lektion 53s Rückfrage-Antwort ("weitere Felder, ich nenne sie dir")
brachte zwei neue numerische Dropdown-Felder, ein bisher komplettes
Freitextfeld (Vorhersage-Attribut) sowie eine reine Abschnitts-
Verschiebung - drei strukturell unterschiedliche Änderungen in einer
Nachricht, zusätzlich zur Erkenntnis, dass eine Verschiebung zwischen
Formular-Abschnitten auch `strings.json` betrifft, nicht nur die
Python-Schema-Definition (0.67.0).** Nutzerwunsch, vier Punkte: (1)
Wiedergabelautstärke für Sprachausgabe (`CONF_TTS_VOLUME`) als Dropdown,
(2) Vorhersageattribut (`CONF_SUMMER_MODE_FORECAST_ATTRIBUTE`) ebenfalls
als Dropdown, dabei "alle Angaben erweitern" (eine großzügige
Vorschlagsliste, nicht nur 1-2 Einträge), (3) "die vier Felder für die
Preset-Line" als Dropdown, (4) die (an anderer Stelle "Heizungssollwert"
genannten) vier Felder in den Abschnitt "Erweitert" verschieben.

Zunächst zu klären war, ob (3) dieselben vier Felder wie (4) meint oder
andere: Die vier Preset-NAMEN-Felder (Komfort/Standby/Nacht/Gebäudeschutz,
Lektion 50/52) sind schon länger echte Dropdowns - für sie gäbe es nichts
umzustellen. Die vier Heizungs-SOLLWERT-Felder (Schwelle/Comfort/Standby/
Nacht) dagegen waren bis dahin reine `NumberSelector`-Spinner. Da (3) und
(4) denselben Wortlaut "vier Felder" mit unterschiedlichem Namen für
denselben Themenkomplex ("Preset-Zustände" vs. "Heizungssollwert")
verwenden, wurden beide Anweisungen auf dieselben vier Sollwert-Felder
bezogen - zwei unabhängige Änderungen (Eingabetyp UND Abschnitt) auf
dieselbe Feldgruppe, keine widersprüchliche doppelte Umsetzung.

Für (2) wurde bewusst NICHT versucht, die exakte, vom Nutzer selbst
gewählte Attribut-Namenskonvention seines eigenen Template-Sensor-
Bridge-Aufbaus (siehe Lektion 45) zu erraten - das wäre exakt die Art
unverifizierter Vermutung, die Lektion 48/52 bereits als Risiko markiert
hatte. Stattdessen `COMMON_SUMMER_MODE_FORECAST_ATTRIBUTES`: die zwölf
offiziell in Home Assistants `WeatherEntity`-Basisklasse dokumentierten
Standard-Attribute JEDER `weather.`-Entität (`temperature`, `templow`,
`dew_point`, `humidity`, `pressure`, `wind_speed`, `wind_bearing`,
`wind_gust_speed`, `visibility`, `uv_index`, `cloud_coverage`, `ozone`) -
eine echte, verifizierte und zugleich großzügige ("alle Angaben
erweitern") Liste, ohne selbst erfundene Namen. Für den Sonderfall eines
eigenen Template-Sensors bleibt das Feld über `custom_value=True`
weiterhin frei editierbar.

Für (1)/Sollwert-Dropdowns (Erinnerungsintervall/Leistung aus Lektion 53
als Vorbild): `_THRESHOLD_DROPDOWN_OPTIONS` einfach um fünf weitere
Einträge ergänzt (`CONF_TTS_VOLUME`, die vier Heizungs-Sollwertfelder) -
`_numeric_field_selector()` griff dafür ohne jede weitere Codeänderung,
exakt wie in Lektion 53 vorgesehen (Registry-Erweiterung wirkt automatisch
auf beide Ebenen, global UND Raum-Override).

Für (4)/Abschnitts-Verschiebung ergab sich ein eigener Stolperstein,
strukturell verwandt mit Lektion 49 (neuer Formular-Abschnitt, aber hier
umgekehrt: ein bereits bestehendes Feld wandert zwischen zwei bereits
bestehenden Abschnitten): Die Verschiebung in `config_flow.py` (welchem
`fields[SECTION_...]`-Dict ein Marker zugeordnet wird) betrifft nur, WO
ein Feld im UI erscheint - `strings.json`/`translations/*.json` speichern
Label (`data`) und Hinweistext (`data_description`) aber pro Formular-
SCHRITT UND -ABSCHNITT verschachtelt (`sections.parameters.data.<key>` vs.
`sections.advanced.data.<key>`), nicht global pro Schlüsselname. Ohne die
vier Einträge dort ebenfalls von `sections.parameters` nach
`sections.advanced` zu verschieben (an drei Stellen: Config-Flow-Schritt
"room", Options-Flow-Schritt "room", Options-Flow-Schritt "global"; je
zweimal `data`/`data_description`), hätte das Feld im UI keinen Namen/
Hinweistext mehr gehabt, obwohl der Python-Code selbst fehlerfrei
gewesen wäre - derselbe "sieht beim bloßen Anzeigen des Formulars nicht
nach einem Fehler aus, fällt erst beim tatsächlichen Rendern/Speichern
auf"-Charakter wie in Lektion 49. Per Skript (statt manueller Textsuche)
umgesetzt, um alle drei Stellen zuverlässig und identisch zu treffen, mit
anschließendem automatisiertem Abgleich der Feld-Anzahl je Abschnitt
zwischen `config_flow.py` und `strings.json` (Lektion 50s bereits
etabliertes Verifikationsmuster) sowie erneuter Struktur-Parität zu
`de.json`/`en.json`. Lektion: Eine Verschiebung zwischen zwei UI-
Abschnitten ist nicht nur eine Python-Schema-Frage ("welchem Dict-Eintrag
gehört der Marker jetzt an") - überall dort, wo eine Integration Label/
Text PRO ABSCHNITT (nicht pro Feldname global) ablegt, gehört die
Verschiebung in `strings.json` untrennbar zur selben Änderung, sonst
bleibt sie unvollständig, ohne dass `py_compile` oder der Import-Check
das aufdecken könnten.

**56. `_update_single_device()` (Luftentfeuchter/Klimaanlage) hatte exakt
die von Lektion 47 bereits vorhergesagte Lücke - dort für die Heizung
behoben, hier bewusst offen gelassen, bis ein konkreter Fall auftrat
(0.67.1).** Nutzer-Meldung: "Der Luftentfeuchter ist nach dem Duschen
auch nicht angegangen." Untersuchung ergab zunächst, dass die
Duscherkennung (`_showering`) dafür nicht die Ursache sein kann - sie
gatet ausschließlich die Öffnen-Empfehlung wegen Luftfeuchtigkeit
(`open_by_humidity`), nicht die vom Luftentfeuchter unabhängig davon
berechnete `want_on`-Bedingung. Der eigentliche Fund lag stattdessen in
`_update_single_device()` selbst: Die Idempotenz-Prüfung verglich seit
jeher ausschließlich gegen den rein internen `_dehumidifier_state`/
`_ac_state`-Tracker (`current is not True`/`current is not False`) - nie
gegen den tatsächlichen Live-Zustand des Geräts. Ein `turn_on`-Befehl mit
`blocking=False`, der Home Assistant zwar erfolgreich übergeben wurde,
aber das Gerät bei einer instabilen Funk-/Zigbee-Anbindung nie
tatsächlich erreicht/umgesetzt hat, setzte den Tracker trotzdem bereits
auf "an" - keine der folgenden Neubewertungen wiederholte den Befehl
danach jemals, das Gerät blieb dauerhaft aus.

Exakt das Muster, das Lektion 47 für `_update_heating()` bereits behoben
hatte, mit der dort ausdrücklich offen gelassenen Warnung: "Betrifft nur
die Heizung - `_update_single_device()` ... hat denselben rein-internen
Tracker-Vergleich, wurde hier aber nicht mit angefasst, da kein konkreter
Fall dafür gemeldet wurde; sollte sich ein analoges Symptom dort zeigen,
gilt dieselbe Lektion." Genau dieser Fall trat jetzt ein. Fix: neuer
Helper `_get_device_live_state(entity_id) -> bool | None` - wie das
bereits bestehende `_is_device_on()` (Lektion 19/33, für die
Dashboard-Anzeige gedacht), aber bewusst NICHT identisch: `_is_device_on()`
fasst `unavailable`/`unknown` und "wirklich aus" beide zu `False`
zusammen (für die reine An/Aus-Anzeige unproblematisch), hier muss
"wissen wir nicht" von "ist aus" aber unterscheidbar bleiben, sonst würde
bei jeder kurzen Nichtverfügbarkeit unnötig ein Befehl gegen eine gerade
nicht antwortende Entität wiederholt - deshalb `None` als dritter,
eigener Rückgabewert. `_update_single_device()` gilt ein Zustand jetzt
nur noch als bereits erledigt, wenn sowohl der Tracker als auch (soweit
lesbar) der Live-Zustand übereinstimmen (`off_confirmed = current is
False and live_state is not True`, `on_confirmed = current is True and
live_state is not False`) - weicht der Live-Zustand ab, wird der Befehl
erneut gesendet, auch wenn der Tracker "schon erledigt" behauptet. Bei
nicht lesbarem Live-Zustand bleibt es beim reinen Tracker-Vergleich wie
bisher. Bewusst symmetrisch für Luftentfeuchter UND Klimaanlage
umgesetzt, obwohl nur der Luftentfeuchter konkret gemeldet wurde - beide
teilen sich exakt dieselbe Funktion (vgl. Lektion 33: eine Asymmetrie
zwischen ihnen wäre eine willkürliche Lücke). Lektion: Eine in einer
früheren Lektion bewusst dokumentierte, aber noch nicht behobene Lücke in
einer zweiten, strukturell identischen Stelle ("kein konkreter Fall dafür
gemeldet") ist keine abgeschlossene Entscheidung, sondern eine
Prognose - ein späterer, konkreter Bug-Report an genau dieser Stelle
bestätigt sie dann nur noch, statt eine neue Ursache erst wieder von
Grund auf suchen zu müssen; die frühere Lektion beim Diagnostizieren
eines neuen, aber strukturell verwandten Symptoms zuerst gezielt danach
zu durchsuchen (hier: Lektion 47s eigene Warnung), ist schneller als eine
komplette Neu-Analyse.

**57. Ein App-Push wurde stillschweigend übersprungen, weil die zugehörige
Anwesenheits-Entität kurz nicht "home" meldete - protokolliert nur auf
Debug-Ebene, dadurch aus dem normalen Log nicht erkennbar; die Diagnose-
Datei kannte diesen Fall bislang ebenfalls nicht (0.67.3).** Nutzer-
Meldung: "Ich habe den Eindruck, dass ich aktuell auch keine Push-
Benachrichtigungen mehr erhalte." Betraf alle Räume, keine Log-Einträge
zu `ha_smart_ventilation` im System-Log. Ausschlussverfahren: Dashboard
zeigte "App-Benachrichtigung" korrekt 🟢 mit gültigem Ziel
(`notify.iphone_ludger`); ein manueller `notify.send_message`-Testaufruf
mit identischer Payload (inkl. `data.tag`) kam auf dem Gerät an - schloss
damit Companion App, Zustellpfad und das `tag`-Feld (Lektion 35) als
Ursache aus. Die Zeitstempel der Dashboard-Karte (Fenster-Zeile vs.
Empfehlungs-Zeile) zeigten zudem, dass das Fenster zum Zeitpunkt der
Empfehlungsänderung noch NICHT im gewünschten Zustand war -
`_window_action_needed()` hätte also ausgelöst. Damit blieb nur eine
Erklärung: `_notify()` wurde zwar aufgerufen, aber der eigentliche
Sendeversuch pro Ziel prüft zusätzlich `_is_present(presence_entity)`
(jedes App-Benachrichtigungsziel kann optional eine Anwesenheits-Entität
haben, siehe Lektion "mobile_targets") - meldete diese zum fraglichen
Zeitpunkt (auch nur kurz, z. B. durch einen GPS-/Netzwerk-Ausrutscher)
nicht "home", wird der Versand für dieses Ziel übersprungen. Der Haken:
Dieser Überspring-Fall wird nur mit `_LOGGER.debug()` protokolliert, nicht
mit `.warning()` wie die übrigen Fehlerfälle in `_notify()`/
`_send_mobile_push()` - Debug-Logs sind in Home Assistant standardmäßig
unsichtbar, ohne dass für diese Integration explizit Debug-Logging
aktiviert wurde. Ein Nutzer, der nur das normale Log durchsucht, findet
für diesen Fall also nichts, ganz anders als bei einem echten Fehler.

Direkt im Anschluss die naheliegende Nutzer-Frage: "Kann man solche
Probleme nicht über das Diagnose-Log analysieren?" - Antwort: bis dahin
nein. `diagnostics.py` liefert für die globalen Einstellungen nur die
rohe (bereinigte) Konfiguration - `CONF_PRESENCE_ENTITY` steht dabei
sogar in `TO_REDACT` (aus Datenschutzgründen unkenntlich gemacht) - ohne
jede Live-Zustands-Momentaufnahme, wie sie für die Raum-Sensoren
(Temperatur, Fensterkontakt etc.) längst existiert. Genau der Fall, der
hier tagelang nur über Chat-Rückfragen und Screenshots eingegrenzt werden
konnte, wäre aus einer heruntergeladenen Diagnose-Datei bis dahin gar
nicht ablesbar gewesen. Fix: neue Funktion `_presence_snapshot()` in
`diagnostics.py` - anders als das bereits bestehende `_snapshot()`
(gedacht für unbedenkliche Sensor-Attribute) liefert sie bewusst NUR
`state` und `last_changed`, weder die Entity-ID selbst noch ihre
Attribute (bei `person`-/`device_tracker`-Entitäten können Attribute
GPS-Koordinaten enthalten) - dasselbe Datenschutz-Niveau wie die
bestehende Redaction, nur eben mit sichtbarem Live-Zustand statt
komplettem Verschweigen. Für jedes App-Benachrichtigungsziel mit
hinterlegter Anwesenheits-Entität landet jetzt ein solcher
Zustands-Snapshot unter `mobile_target_presence` in der Diagnose der
globalen Einstellungen. Lektion: Ein Übersprung-/Skip-Zweig, der
funktional korrekt und absichtlich leise sein soll (hier: kein Push an
eine gerade abwesende Person - sinnvolles Verhalten, keine Fehlermeldung
wert), braucht trotzdem einen Weg, ihn nachträglich zu diagnostizieren,
wenn er unerwartet zuschlägt (z. B. durch einen kurzen Sensor-Ausrutscher)
- eine Debug-Log-Zeile allein reicht dafür nicht, wenn schon eine
Diagnose-Downloadfunktion existiert, die genau für "Flacker-/
Benachrichtigungsprobleme nachvollziehen" gedacht ist (siehe deren eigene
Docstring) - dann gehört jeder neue "leise Sonderfall" konsequent auch
dort ergänzt, nicht nur ins Log.

**58. "Außen wärmer"/"Außen feuchter" verglichen bislang gegen die
aktuelle Live-Innentemperatur/-Innenfeuchtigkeit statt gegen den
Normalbereich selbst - bei einer noch gar nicht kritischen Innentemperatur
löste das unnötig eine Schließempfehlung aus, sobald die Außenluft die
Innenluft nur knapp überstieg (0.69.0).** Nutzer-Meldung (Screenshot,
Hauswirtschaftsraum): Empfehlung "Schließen"/"Außen wärmer" bei Innen
19,2 °C/Außen 20,8 °C, obwohl die Öffnen-Schwelle des Raums erst bei
23 °C liegt - die Innentemperatur war zu diesem Zeitpunkt also gar nicht
im kritischen Bereich, nur die Außentemperatur lag knapp über der
Innentemperatur + Toleranz-Marge (Standard 1,0 °C), was `outdoor_warmer_again`
(Lektion 23) bis dahin allein auslöste. Auf meinen erklärenden ersten
Rückfrage-Vorschlag, den Vergleich statt gegen die Innentemperatur gegen
die statische Schließen-Schwelle zu verankern, wies der Nutzer selbst per
Gegenbeispiel auf eine Regression hin (eine tatsächlich heiße
Innentemperatur, z. B. 25 °C, hätte mit einer nur wenig über der
Schließen-Schwelle liegenden Außentemperatur fälschlich schon geschlossen,
obwohl weiterhin sinnvoll gelüftet werden könnte) - der Nutzer schlug
stattdessen die tatsächlich korrekte Alternative vor: Verankerung an der
Öffnen-Schwelle selbst, umgedeutet als obere "Normalbereich"-Grenze -
per drei AskUserQuestion-Rückfragen bestätigt (Formel, Übertragung auf
den strukturell identischen Luftfeuchtigkeits-Fall, sowie zusätzlich die
Umbenennung der Formular-Labels).

Fix: `outdoor_warmer_again` (`_evaluate()`) von `outdoor_temp >= indoor_temp
+ margin` auf `outdoor_temp >= temp_open` vereinfacht - `indoor_temp`/
`margin` werden für diesen Vergleich nicht mehr gebraucht (beide bleiben an
anderer Stelle im Backend unverändert in Verwendung, z. B.
`outdoor_cooler_enough`, Sommermodus-Schwelle, Heizungs-Hysterese). Analog
`outdoor_humidity_confirmed_worse`: Vergleich wechselt von
`_absolute_humidity(indoor_temp, humidity)` (Live-Innenwert) auf
`_absolute_humidity(indoor_temp, hum_open)` (Feuchtigkeits-Öffnen-Schwelle,
über die aktuelle Innentemperatur in absolute Luftfeuchtigkeit
umgerechnet) - `humidity is not None` bleibt bewusst als reines Scope-Gate
erhalten (Mechanismus nur für Räume mit konfiguriertem
Innen-Feuchtigkeitssensor), fließt aber nicht mehr in den Vergleich selbst
ein. Neues Karten-Attribut `schwelle_absolute_feuchtigkeit_oeffnen` nötig,
weil die Dashboard-Karte die dafür erforderliche Magnus-Formel-Umrechnung
selbst nicht nachrechnen kann (anders als bei Temperatur, wo
`schwelle_temperatur_oeffnen` bereits unconditional exponiert war und die
Karte den Vergleich direkt übernehmen konnte) - `outdoor_warmer_live`/
`outdoor_wetter_live` im Karten-Template entsprechend vereinfacht/ergänzt
(`card_version` 28 → 29). Das bisherige `schwelle_temperatur_marge`-Attribut
wurde durch die Vereinfachung kartenseitig komplett tot (einziger
Verwender war `outdoor_warmer_live`) und ersatzlos entfernt (Lektion-11-
Prinzip: ein wirklich totes Attribut wird entfernt, nicht nur unbenutzt
liegen gelassen) - `CONF_TEMP_MARGIN`/`margin` selbst bleiben davon
unberührt.

Auf ausdrücklichen Nutzerwunsch zusätzlich die Formular-Labels der
Öffnen-/Schließen-Schwellenfelder umbenannt (`strings.json`/
`translations/{de,en}.json`, Temperatur/Luftfeuchtigkeit/CO2, jeweils
Config-Flow-Raum, Options-Flow-Raum UND Options-Flow-global): von
"Temperatur-Schwelle zum Öffnen"/"...zum Schließen" zu
"Normalbereich-Obergrenze (Temperatur, öffnet ab hier)"/
"Normalbereich-Untergrenze (..., schließt ab hier)" - CO2 wurde bewusst
einheitlich mitgezogen, obwohl es dort (anders als bei Temperatur/
Luftfeuchtigkeit) keinen Außenluft-Umkehr-Mechanismus gibt: Das
Öffnen-/Schließen-Schwellenpaar bildet für alle drei Größen strukturell
identisch eine "Normalbereich"-Totzone (Lektion 29), nur die CO2-Grenzen
selbst (`CONF_CO2_THRESHOLD_OPEN`/`_CLOSE`) und ihre `data_description`-
Platzhaltertexte blieben unverändert. Lektion: Eine erste, naheliegende
Vereinfachungs-Idee für ein Problem ("gegen die bereits vorhandene
Schließen-Schwelle verankern") kann eine neue Regression einführen, die
sich erst über ein konkretes Gegenbeispiel zeigt - der Nutzer selbst fand
hier die korrekte Alternative (Verankerung an der jeweils anderen, weiter
entfernten Schwelle), nachdem die erste Idee mit ihrer Schwachstelle
konfrontiert wurde, statt dass ich sie selbst hätte finden müssen. Ebenso:
Eine als "nicht live nachrechenbar" eingestufte Karten-Bedingung (hier
`outdoor_wetter`, siehe Lektion 54) kann sich bei einer erneuten
Formel-Änderung im Backend als plötzlich doch nachrechenbar erweisen,
wenn die neue Formel bereits vorhandene oder mit wenig Aufwand ergänzbare
Attribute verwendet (hier: die Öffnen-Schwelle selbst, statt eines nur
zur Laufzeit bekannten Live-Werts) - bei jeder Formeländerung im Backend
lohnt sich ein erneuter Blick darauf, ob die zugehörige Karten-Bedingung
davon ebenfalls profitieren kann.

**59. Messwerte wurden bislang ungerundet in der Entscheidungslogik
verglichen, aber gerundet angezeigt - dieselbe Art Inkonsistenz wie
Lektion 58, nur zwischen Rohwert und Anzeige statt zwischen zwei
Formel-Varianten (0.70.0).** Nutzer-Meldung (Screenshot, Flur KG): Der
Luftentfeuchter lief trotz angezeigter 55 % Luftfeuchtigkeit (Normalbereich
55-60 %, Schließen-Schwelle also erreicht) unverändert weiter, Grund-Text
"im Sollbereich, hält letzten Zustand". Kein Bug in der Hysterese selbst -
`humidity_needs_close = humidity <= hum_close` verglich weiterhin korrekt
gegen den tatsächlichen Rohmesswert (z. B. 55,4 %), der aber für die
Kartenanzeige längst auf "55 %" gerundet wurde (`| round(0)`). Die Karte
suggerierte damit "Schwelle erreicht", während die Entscheidungslogik
intern noch mit einem Wert arbeitete, der die Schwelle knapp verfehlte -
irritierend, weil Anzeige und tatsächlicher Vergleichswert unterschiedliche
Präzision hatten, nicht weil die Logik selbst falsch gewesen wäre.

Fix: `_get_float_state()` bekommt einen optionalen `decimals`-Parameter,
der den Wert direkt beim Einlesen rundet - angewendet an JEDER Stelle, die
Luftfeuchtigkeit/Außenluftfeuchtigkeit/CO2 liest (`decimals=0`, identisch
zur Kartenanzeige `round(0)`) sowie Außentemperatur (`decimals=1`).
`_get_indoor_temperature()` rundet jetzt intern fest auf 1 Nachkommastelle
(Innentemperatur wird nirgends mit anderer Präzision gebraucht, daher kein
Parameter nötig). Betrifft sowohl `_evaluate()` (Entscheidungslogik -
Öffnen/Schließen-Schwellen, Frost-/Hitzeschutz, Luftentfeuchter-/
Klimaanlagen-/Heizungssteuerung, absolute Luftfeuchtigkeit) als auch
`extra_state_attributes` (Anzeige, vorher schon separat gerundet - jetzt
bereits beim Einlesen, nicht mehr nur beim Anzeigen) und
`_measurement_context()` (Platzhalter `{wert}`/`{schwelle}` in
Benachrichtigungstexten). Bewusst NICHT angefasst: die Leistungsschwelle
(`CONF_POWER_ENTITY`, andere Größenordnung/Einheit, kein Bezug zu diesem
Problem) und die konfigurierten Schwellenwerte selbst (nur die Messwerte
werden gerundet, nicht die Grenzen). Auswirkung auf Frost-/Hitzeschutz
minimal (max. 0,05 °C Rundungsdifferenz, irrelevant gegenüber der
bestehenden Debounce-Absicherung) und auf die Duscherkennung gering (der
Anstieg wird über mehrere Minuten gemittelt, eine einzelne
Rundungsdifferenz von ±0,5 % fällt darin nicht ins Gewicht). Lektion:
Wann immer ein Wert für die Anzeige gerundet wird, aber an anderer Stelle
(hier: Entscheidungslogik) weiterhin ungerundet verwendet wird, ist eine
knapp-an-der-Schwelle-Situation für Nutzer unerklärlich, obwohl beide
Stellen für sich genommen korrekt arbeiten - die Rundung gehört an die
Quelle (beim Einlesen), nicht separat an jede einzelne Verwendungsstelle,
damit Anzeige und Entscheidung nie auseinanderlaufen können.

**60. Ein roher Zahlenwert als `suggested_value` für ein Dropdown-Feld
(Lektion 53) führte zu einem 'expected str'-Validierungsfehler beim
Öffnen/Speichern eines Raum-Formulars - zusätzlich stand die Push-/
persistente-Benachrichtigung-Konfiguration in den globalen Einstellungen
seit jeher im falschen Abschnitt (0.70.1).** Nutzer-Meldung (Screenshot,
Raum-Formular Badezimmer): Fehlerbanner "expected str at
'notify.reminder_interval_minutes'" und "expected str at
'advanced.min_surplus_power_watts'" beim Öffnen des Options-Flows. Ursache:
`_threshold_selector()`/`_override_selector()` befüllten `description=
{"suggested_value": current}` für JEDES Schwellenwert-Feld mit dem
gespeicherten Rohwert (int/float) - für die reguläre `NumberSelector`-
Variante korrekt, aber für die beiden auf `SelectSelector` umgestellten
Dropdown-Felder (Erinnerungsintervall, Mindest-Einspeiseleistung, siehe
Lektion 53) falsch: `SelectSelector` verlangt beim Validieren zwingend
einen String (auch die Optionsliste selbst besteht aus Strings, siehe
`_numeric_field_selector()`) - ein roher Zahlenwert wird von Home
Assistants interner Schema-Validierung beim Verarbeiten des zuletzt
gezeigten Formulars abgelehnt, mit exakt dieser generischen
voluptuous-Fehlermeldung statt einer hilfreichen Formularfehleranzeige.
Lokal mit einer schlanken `SelectSelector`-Simulation gegen `voluptuous`
reproduziert (roher `1500.0`-Wert schlägt fehl) und der Fix verifiziert
(String `"1500"` validiert und coerced korrekt zurück zu `1500.0`) - ohne
echte Home-Assistant-Instanz, aber mit demselben Fehlertext wie im
Screenshot. Fix: neue Funktion `_dropdown_suggested_value(key, value)` -
für die beiden Dropdown-Felder wird der Wert vor dem Einsetzen in
`suggested_value` in einen String umgewandelt (ganze Zahlen, die als
float gespeichert sind, ohne `.0`, damit sie optisch zu den ganzzahlig
formatierten Vorschlagswerten passen); für alle anderen (`NumberSelector`)
Felder unverändert. Betrifft `_threshold_selector()` (globale
Einstellungen) UND `_override_selector()` (Raum-Override) gleichermaßen.

Direkt im selben Screenshot fiel zusätzlich auf, dass die globalen
Einstellungen `CONF_MOBILE_ENABLED`/`CONF_MOBILE_TARGETS`/
`CONF_PERSISTENT_ENABLED` im Abschnitt "Sensoren & Geräte" standen, obwohl
sie inhaltlich zu "Benachrichtigungen" gehören - im Raum-Formular waren
diese drei Felder schon lange korrekt im Abschnitt "Benachrichtigungen &
Anwesenheit" (siehe Lektion 42/48) verortet, nur die globale Fassung hatte
diese Umstellung nie mitgemacht. Fix (auf Nutzerwunsch): die drei
Feld-Definitionen in `_build_global_edit_schema()` vom `SECTION_SENSORS`-
in das `SECTION_MESSAGES`-Dict verschoben, inklusive der zugehörigen
`data`/`data_description`-Einträge in `strings.json`/
`translations/{de,en}.json` (dort pro Abschnitt gespeichert, siehe
Lektion 55 - eine reine Python-Verschiebung allein hätte die Labels im
falschen Abschnitt zurückgelassen) sowie der entsprechenden README-
Bullet-Punkte. Per Skript statt manueller Bearbeitung umgesetzt (wie schon
in Lektion 55), um alle drei JSON-Dateien identisch und mit minimalem Diff
zu treffen. Lektion: Ein neu eingeführter Feldtyp (hier: `SelectSelector`
statt `NumberSelector` für Dropdown-Felder, Lektion 53) kann eine bereits
bestehende, für den alten Feldtyp korrekte Hilfsfunktion (hier: die
`suggested_value`-Befüllung) unbemerkt brechen, wenn diese Hilfsfunktion
nicht selbst auch auf den neuen Feldtyp geprüft wird - der Fehler zeigt
sich dann nicht beim Schreiben des neuen Codes, sondern erst beim
nächsten Öffnen eines Formulars, das ein bereits gespeichertes Ergebnis
dieses neuen Feldtyps anzeigen soll. Außerdem, anknüpfend an Lektion 48:
Eine Abschnitts-Fehlplatzierung kann über mehrere Versionen unbemerkt
bleiben, wenn eine strukturell identische zweite Stelle (hier: das
Raum-Formular) bereits korrekt ist - das täuscht nicht automatisch
Konsistenz vor, wenn die globale und die Raum-Fassung eines Formulars
unabhängig gepflegt werden.

**61. Lektion 30s "Fenster steht schon richtig, Werte aber noch außerhalb
der Norm"-Problematik trat erneut auf, diesmal bei den beiden Außenluft-
Umkehr-Mechanismen selbst - der zu breite Hysterese-Schutz blockierte sie,
obwohl die andere Größe gar keinen aktiven Grund zum Offenbleiben hatte;
außerdem zeigte die Karte bei mehreren gleichzeitig erfüllten Öffnen-
Gründen bislang nur den ranghöchsten an, und die Normalbereich-Grenzwerte
selbst waren inklusiv statt exklusiv definiert (0.71.0).** Nutzer-Meldung
(Screenshot, Wohnzimmer): Öffnen-Empfehlung mit Auslöser "Luftfeuchtigkeit"
bei Innen 60 %/Außen 72 % relativ, aber Innen 11.8 g/m³/Außen 12.3 g/m³
absolut - die Außenluft war damit bereits wieder feuchter als die
Innenluft, Lüften hätte die Lage also verschlimmert statt verbessert. Der
dafür zuständige Mechanismus (`close_by_humidity_outdoor_reversal`,
Lektion 23) hätte greifen müssen, wurde aber durch `temp_still_needed`
blockiert - nicht weil Temperatur (22.2 °C) tatsächlich noch ein aktiver
Öffnen-Grund war (`open_by_temp` war `False`, die Schwelle lag bei
23.0 °C), sondern weil die Innentemperatur nur noch nicht bis zur eigenen
Schließen-Schwelle (21.0 °C) gefallen war - exakt dieselbe Verwechslung
von "Hysterese-Totzone" und "aktiver Grund", die Lektion 30 bereits für
die Kartenanzeige gelöst hatte, hier aber im BACKEND selbst, für zwei
strukturell andere Mechanismen. Gleichzeitig war CO2 (1224 ppm) bereits
über der eigenen Öffnen-Schwelle (1000 ppm) - die Gesamt-Empfehlung
"Öffnen" war also inhaltlich weiterhin richtig, nur der angezeigte Grund
falsch: Die Karte zeigte nur EINEN Auslöser (Prioritätsreihenfolge
Temperatur > Luftfeuchtigkeit > CO2), obwohl mehrere Öffnen-Gründe
gleichzeitig zutrafen.

Fix 1 (Backend, `binary_sensor.py`): `close_by_summer_outdoor`/
`close_by_humidity_outdoor_reversal` prüfen jetzt `not open_by_humidity`/
`not open_by_co2` bzw. `not open_by_temp`/`not open_by_co2` - die
schmalere, "erfüllt AKTUELL selbst noch eine eigene Öffnen-Bedingung"-
Prüfung - statt der breiteren `*_still_needed`-Hysterese, die für die drei
PRIMÄREN Schließgründe (Temperatur/Luftfeuchtigkeit/CO2 selbst) weiterhin
unverändert richtig bleibt (dort soll die Hysterese ja genau verhindern,
dass die jeweils EIGENE Schließ-Bedingung vorzeitig flackert - ein völlig
anderer Zweck als das Blockieren eines FREMDEN Außenluft-Mechanismus).

Fix 2 (Karte, README.md): `open_reasons`, eine Liste aller aktuell
gleichzeitig erfüllten Öffnen-Bedingungen (Prioritätsreihenfolge Temperatur
→ Luftfeuchtigkeit → CO2 nur noch für die Anzeige-Reihenfolge, nicht mehr
als Auswahl), ersetzt den bisherigen `live_grund_open`-Einzelwert-Ternary.
Die Auslöser-Zelle zeigt jetzt alle zutreffenden Labels kommagetrennt
(`room_ns.open_label`, über `namespace()` und eine verschachtelte
`{% for %}`-Schleife aufgebaut - Lektion 15), und JEDE zugehörige
Werte-Zelle wird hervorgehoben (`highlight_temp`/`highlight_hum`/
`highlight_co2_cell`, je `code in open_reasons` statt `highlight_code ==
code`), nicht mehr nur die des ranghöchsten Grunds. Betrifft
ausschließlich die OFFENE Seite (`s.state == 'on'`) - die Schließen-Seite
bleibt bei genau einem Grund, da dort strukturell nur eine der drei
PRIMÄREN Bedingungen gleichzeitig "gewinnen" kann (Frost/Hitze haben
ohnehin Vorrang, danach genau eine Komfort-Bedingung über `comfort_close`).

Fix 3 (Nutzer-Anschlussfrage, Backend UND Karte): "liegt 60 % nicht
außerdem noch im Normalbereich, sodass grundsätzlich erst ab 61 % die
Empfehlung greifen dürfte?" - die bisherigen Vergleiche waren inklusiv
(`>=`/`<=`), der Schwellenwert selbst galt also schon als Auslöser. Auf
Bestätigung umgestellt auf strikt (`>`/`<`) für alle sechs
Normalbereich-Vergleiche (Temperatur/Luftfeuchtigkeit/CO2 × Öffnen/
Schließen) - der Schwellenwert selbst zählt jetzt noch zum Normalbereich,
"öffnet/schließt ab hier" (Lektion 58) meint "sobald überschritten", nicht
"bei exaktem Erreichen". Konsequent auch auf die beiden Außenluft-Anker
angewendet, die denselben "Normalbereich-Obergrenze"-Wert referenzieren
(`outdoor_warmer_again`/`outdoor_wetter_live` gegen die Temperatur-
Öffnen-Schwelle, `outdoor_humidity_confirmed_worse`/`outdoor_wetter_live`
gegen die über die Feuchtigkeits-Öffnen-Schwelle umgerechnete absolute
Luftfeuchtigkeit) - bewusst NICHT auf Frost-/Hitzeschutz übertragen
(`frost_block`/`heat_block`/`frost_live`/`heat_live` bleiben `<=`/`>=`):
das sind Sicherheitsmechanismen mit einem einzelnen Schwellenwert, keine
zweiseitigen "Normalbereich"-Paare, und lagen außerhalb der vom Nutzer
gestellten Frage. Änderung musste in BEIDEN Dateien identisch erfolgen
(`binary_sensor.py` für die tatsächliche Entscheidung, README-Kartenvorlage
für deren Live-Nachrechnung, siehe Lektion 22/58/59) - lokal mit sieben
Szenarien gegengetestet (Jinja-Sandbox, `StrictUndefined`): Mehrfach-
Auslöser (Luftfeuchtigkeit + CO2, beide hervorgehoben), Grenzwert exakt
auf allen drei Öffnen-Schwellen (kein Auslöser mehr), Grenzwert exakt auf
der Feuchtigkeits-Schließen-Schwelle, Außentemperatur exakt auf der
Öffnen-Schwelle (kein `outdoor_warmer` mehr), Einzel-Auslöser-Regression,
Neutral-Fall, sowie ein fensterloser Raum.

Lektion: Ein bereits behobener Bug (Lektion 30, dort in der KARTE) kann in
einer strukturell verwandten, aber unabhängigen Form im BACKEND selbst
erneut auftreten - dieselbe Verwechslung ("Hysterese-Totzone einer eigenen
Bedingung" vs. "aktiver Grund einer ANDEREN Bedingung, die etwas blockiert")
ist nicht auf eine einzige Code-Schicht beschränkt, nur weil sie dort einmal
gefunden und gefixt wurde. Außerdem: Eine "zeige den EINEN gewinnenden
Grund"-Priorisierung (ursprünglich für die Schließen-Seite eingeführt, wo
strukturell wirklich nur einer gewinnen kann) überträgt sich nicht
automatisch korrekt auf die Öffnen-Seite, wenn dort mehrere Gründe
GLEICHZEITIG und unabhängig voneinander gültig sein können, ohne dass
einer den anderen ausschließt - eine einzelne, plausibel wirkende Anzeige
kann dadurch technisch korrekt, aber inhaltlich irreführend sein (zeigt
"Luftfeuchtigkeit", obwohl gerade DIESER Grund gegenstandslos ist und nur
CO2 den tatsächlich weiterhin gültigen Grund liefert). Schließlich: Eine
inklusive Schwellenwert-Definition ("ab hier" im Sinne von "einschließlich
diesem Wert") ist eine plausible, aber nicht zwingende Lesart derselben
Formular-Beschriftung - eine gezielte Nutzer-Nachfrage zu einem konkreten
Grenzfall (60 % bei einer 60 %-Schwelle) deckte auf, dass die tatsächlich
gewollte Lesart die andere war, und die Änderung musste konsequent auf
alle strukturell identischen Vergleiche desselben Konzepts (nicht nur den
einen ursprünglich gemeldeten Fall) übertragen werden, mit einer bewussten,
begründeten Ausnahme für die Sicherheits-Kategorie (Frost/Hitze).

**62. Zwei gebündelte, unabhängige Features in einer Nachricht: Sprachausgabe-
Nachtruhe (Zeitfenster-Stummschaltung) und eine echte Benachrichtigung bei
vollem Wassertank - beide nach bereits etablierten Mustern zusammengesetzt,
mit einer eigenen Klarstellung je Feature vorab (0.72.0).** Zwei
Nutzeranfragen in unmittelbarer Folge, beide mit eigener Vorab-Rückfrage
(AskUserQuestion) zum Scope, bevor umgesetzt wurde (feste
Arbeitsanweisung siehe oben):

Zu "Nachtruhe für die Sprachausgabe, nachts": drei Rückfragen klärten (1)
ein einziges Zeitfenster für alle Wochentage (kein Werktag-/Wochenende-
Split wie beim Heizungs-Zeitplan, Lektion 44 - hier nicht angefragt), (2)
global + Raum-Override (konsistent mit fast jeder anderen Einstellung),
(3) ein eigener Ein-/Ausschalter mit Standard aus (wie
`CONF_HEATING_SCHEDULE_ENABLED`), nicht implizit über gesetzte Zeiten aktiv.
Technisch fast vollständige Wiederverwendung von Lektion 44s Infrastruktur:
`_time_selector()`/`_time_override_selector()`, `_TIME_FIELDS`-Registry
(inkl. der generischen Helfer `_room_override_placeholders()`/
`_apply_threshold_defaults()`), `_time_in_window()` (Mitternachts-
Wraparound). Ein struktureller Haken dabei: `_TIME_FIELDS` diente bis dahin
GLEICHZEITIG als generische Registry für die Helfer UND als Grundlage für
zwei Schleifen, die ALLE ihre Schlüssel automatisch in denselben
Formular-Abschnitt (Heizungs-Zeitplan, "Parameter") einsortierten - die
beiden neuen Nachtruhe-Zeitfelder gehören aber inhaltlich zu
"Benachrichtigungen", direkt neben der TTS-Lautstärke. Fix: neue,
schmalere `_HEATING_TIME_FIELD_KEYS`-Tupel (die ursprünglichen acht
Heizungs-Felder) ersetzt `_TIME_FIELDS` in genau diesen beiden
Platzierungs-Schleifen; die generischen Helfer iterieren weiterhin über
das volle, jetzt zehn Einträge umfassende `_TIME_FIELDS`, unverändert
korrekt. Die Sprachausgabe-Unterdrückung selbst sitzt als einzelne
Prüfung (`_is_tts_quiet_hours_active()`) direkt vor dem `_play_tts()`-
Aufruf in `_notify()` - bewusst NUR dort: App-Push und persistente
Benachrichtigung bleiben unverändert (Lektion 16: "silent" für einen
Kanal bedeutet nicht automatisch "silent" für alle).

Zu "Benachrichtigungsfunktion für den Wassertank, bei Bedarf aktiviert,
gleiche Benachrichtigungsmethoden wie der Raum, globalen Text ergänzen":
eine Rückfrage klärte, ob sich die Benachrichtigung wie die
Lüftungsempfehlung automatisch wieder auflösen soll, sobald der Tank
wieder leer ist (Nutzer: ja, konsistent zum bestehenden "Clean
Notification"-Muster, Lektion 18/43). Neue Opt-in-Checkbox
`CONF_DEHUMIDIFIER_TANK_NOTIFICATION_ENABLED` (Standard aus, nur pro Raum -
keine globale Einstellung, analog zur Duscherkennung, Lektion 25: an die
bereits raumspezifische Tank-Sensor-Auswahl gekoppelt) sowie ein neuer,
ausschließlich globaler Benachrichtigungstext `CONF_MSG_TANK_FULL`
(Abschnitt "Benachrichtigungen", Platzhalter nur `{raum}` - kein
`{wert}`/`{schwelle}`, da der Tankstatus rein binär ist).

Zwei technische Besonderheiten, die über eine reine Wiederverwendung
hinausgingen: (1) Der Tankstatus-Sensor wurde bislang bewusst NICHT
verfolgt (`async_track_state_change_event`) - Lektion 19/31 hatte
Geräte-Entitäten absichtlich nur live in `extra_state_attributes` gelesen,
nie für eine `_evaluate()`-Auslösung. Für eine ZEITNAHE Benachrichtigung
reicht das nicht - der Sensor wird jetzt zusätzlich verfolgt, aber NUR wenn
die Tank-Benachrichtigung für den Raum aktiviert ist, um bei
nicht-aktivierten Räumen keine unnötige zusätzliche Neubewertung
einzuführen. (2) `_send_mobile_push()` verwendete für den `tag` im
`data`-Feld bislang unveränderlich `self._notification_id()` (fest pro
Config-Entry) - eine Tank-Benachrichtigung mit demselben Tag hätte auf dem
Gerät die gerade angezeigte Lüftungsempfehlung überschrieben (oder
umgekehrt), da beide dieselbe notification_id/denselben tag teilen würden.
Fix: `_send_mobile_push()` bekommt einen optionalen `tag`-Parameter
(Standard weiterhin `self._notification_id()`, für Rückwärtskompatibilität
der bestehenden zwei Aufrufer), die Tank-Benachrichtigung übergibt einen
eigenen, zweiten Bezeichner (`_tank_notification_id()`, `f"{self.
_notification_id()}_tank"`) - beide Benachrichtigungen können dadurch
unabhängig voneinander angezeigt/aufgelöst werden, obwohl sie sich
denselben Kanal (dieselbe notify-Entität) teilen. Die eigentliche
Tank-Zustandsprüfung (`_check_tank_full()`) läuft als eigener, von der
should_open/should_close-Verzweigung komplett unabhängiger Schritt ganz am
Anfang von `_evaluate()`s Entscheidungsteil - unabhängig davon, was die
Lüftungsempfehlung in diesem Durchlauf tut, wird der Tank-Status immer
geprüft. `_tank_full_state` wird wie `_dehumidifier_state`/`_ac_state`
über `RestoreEntity` aus dem bereits bestehenden `luftentfeuchter_tank_
fehler`-Attribut wiederhergestellt, um nach jedem Neustart keine erneute
Benachrichtigung auszulösen, solange der Tank ununterbrochen voll bleibt.

Kein Dashboard-Karten-Update für beide Features nötig (reine
Verhaltensänderungen ohne neues Anzeige-Attribut). Lektion: Eine bereits
etablierte generische Registry (`_TIME_FIELDS`), die bislang zufällig nur
für EINEN thematischen Zweck (Heizungs-Zeitplan) verwendet wurde, kann bei
ihrer zweiten, strukturell andersartigen Verwendung (Nachtruhe, anderer
Formular-Abschnitt) eine bis dahin unsichtbare Kopplung offenbaren -
zwischen "diese Registry wird für generische Helfer gebraucht" und "die
Reihenfolge/Menge dieser Registry bestimmt automatisch eine bestimmte
Formular-Platzierung". Beide Rollen sollten spätestens dann in getrennte
Konstanten aufgeteilt werden, sobald ein neues Feld nur die erste Rolle,
nicht aber die zweite teilen soll. Ebenso: Ein fest verdrahteter
Benachrichtigungs-`tag`/`notification_id` (hier: `_notification_id()`) ist
nur so lange unproblematisch, wie es genau EINE Sache pro Raum gibt, die
ihn braucht - sobald ein zweiter, unabhängiger Benachrichtigungs-Anlass für
denselben Raum hinzukommt, muss er einen eigenen, unterscheidbaren
Bezeichner bekommen, sonst überschreiben oder löschen sich beide
gegenseitig auf dem Zielgerät.

**63. Auf die exploratorische Frage nach einer eigenen JS-Custom-Card
stellte sich heraus, dass der eigentliche Gewinn (weniger/robustere
Karten-Attribute) unabhängig von JS vs. Jinja bereits mit Bordmitteln
erreichbar war (0.73.0).** Nutzerfrage: "Wäre es eine Überlegung, das
Dashboard als eigene Custom Card zu bauen?" - Antwort: grundsätzlich ja
(würde alle Jinja-Sandbox-Einschränkungen los), aber der Haupt-Trade-off
(anderer Tech-Stack, kein lokales Testen gegen echtes HA-Rendering) ist
erheblich. Nachfrage des Nutzers, ob eine JS-Karte auch viele der
speziell für die Karte eingerichteten Sensor-Attribute überflüssig machen
würde - Antwort: nur teilweise, denn eine JS-Karte hat genau denselben
State-/Attribute-Zugriff wie die Jinja-Karte, keinen Zugriff auf
`_evaluate()` selbst. Der eigentliche Hebel liegt woanders: Statt
Rohwerte/Schwellen zu exponieren, damit die Karte den Vergleich selbst
"live" nachrechnet (ursprünglich nötig, weil `extra_state_attributes`
als eigene Property zu einem anderen Zeitpunkt als `_evaluate()`
ausgewertet wird und dessen lokale Variablen nicht kennt, siehe Lektion 13),
kann das Backend die ohnehin schon live berechneten Booleans direkt als
fertige Liste/Wert exponieren - unabhängig von JS vs. Jinja. Nutzer
bestätigte darauf "Hört sich sinnvoll an, bitte umsetzen".

Umsetzung: Neue Methode `_live_reasons()` in `binary_sensor.py` - bewusst
NICHT die tatsächlichen `should_open`/`should_close`-Booleans aus
`_evaluate()` wiederverwendet (diese sind zusätzlich vom aktuellen
`self._attr_is_on`, Außenluft-Gates und Hysterese abhängig, siehe
Lektion 61s Unterscheidung zwischen "Hysterese-Totzone einer eigenen
Bedingung" und "aktiver Grund einer anderen Bedingung") - sondern eine
eigene, bewusst zustandsunabhängige Neuimplementierung exakt der
Vergleichslogik, die bis dahin in der Jinja-Vorlage stand (reines "liegt
der Messwert gerade außerhalb des Normalbereichs" ohne Berücksichtigung
von Außenluft-Vergleich/aktuellem Zustand) - für 100 % Verhaltensparität
mit der bisherigen Karte, nicht für eine Vereinheitlichung mit der
tatsächlichen Empfehlungslogik (die bewusst strenger ist, siehe Lektion 13:
die Karte prüft unabhängig von der eigentlichen Empfehlung, ob der
Fensterzustand zum reinen Messwert passt). Neue Attribute `offene_gruende`
(Liste, mehrere Öffnen-Gründe gleichzeitig möglich, siehe Lektion 61) und
`schliessgrund_live` (einzelner Wert, inkl. `CONF_DISABLE_CLOSE_RECOMMENDATION`-
Berücksichtigung) ersetzen in der Karte die gesamte, ca. 25-zeilige
Live-Neuberechnung aus `schwelle_frostschutz`/`schwelle_hitzeschutz`/
`schwelle_absolute_feuchtigkeit_oeffnen` + diversen `_needs_open`/
`_needs_close`-Vergleichen - diese drei Attribute wurden dadurch komplett
überflüssig und entfernt (nur diese drei; `schwelle_temperatur_oeffnen`/
`_schliessen`, `schwelle_feuchtigkeit_oeffnen`/`_schliessen`,
`schwelle_co2_oeffnen`/`_schliessen` bleiben bestehen, da sie zusätzlich
für die angezeigte "Normalbereich"-Spalte der Werte-Tabelle gebraucht
werden, nicht nur für die Live-Neuberechnung). Da `_live_reasons()`
`CONF_DISABLE_CLOSE_RECOMMENDATION` bereits intern mitprüft (identisch
zur bisherigen Karten-Variable `no_close_rec`), wurde
auch das dafür ursprünglich nur für die Karte gedachte Attribut
`schliessempfehlung_deaktiviert` als jetzt echt totes Attribut entfernt
(Lektion 11-Prinzip: nicht nur unbenutzt liegen lassen). `letzter_grund`
bleibt unverändert als Rückfallwert nur noch für die Winter-Höchstdauer
(`duration`) bestehen - dieser eine verbleibende Fall (siehe Lektion 54)
wurde bei diesem Umbau bewusst nicht mit angegangen. Lokal mit sechs
Szenarien gegengetestet (Jinja-Sandbox, `StrictUndefined`, siehe Lektion 7):
mehrere gleichzeitige Öffnen-Gründe, `outdoor_wetter` "endgültig gelöst"
(Lektion 30), fensterloser Raum mit gelöstem Feuchtigkeits-Schließen-Grund
(Lektion 39), Frostschutz-Mismatch, neutraler Totzone-Fall (Lektion 29),
sowie ein Übergangsfall mit fehlenden neuen Attributen (simuliert eine
Karte, die schon aktualisiert ist, während das Backend es noch nicht ist -
kein Crash, fällt auf neutral zurück, identisch zum bereits etablierten
Muster bei `frost_live`/`heat_live` in Lektion 58). Lektion: Eine
exploratorische Überlegung ("sollten wir X grundsätzlich anders bauen?")
kann sich als unnötig herausstellen, sobald man die tatsächliche Ursache
des empfundenen Problems (hier: zu viele Karten-Attribute) von der zuerst
vorgeschlagenen Lösung (JS-Custom-Card) trennt - der eigentliche Gewinn
lag in einer Verschiebung VON "Rohwert exponieren, Konsument rechnet
nach" ZU "Ergebnis exponieren", nicht im verwendeten Templating-System.

**64. Die Laufzeit-Spalte der Geräte-Tabelle sprang beim Ausschalten
sofort auf "–" zurück - die Info "wie lange lief es zuletzt" ging
verloren, statt nur die laufende Zeit zu ersetzen (0.74.0).** Nutzerwunsch:
"Im Dashboard in der Gerätetabelle soll die Spalte Laufzeit die aktuelle
Laufzeit bzw. die letzte Laufzeit darstellen." Bisher wurde `_on_since`
(Lektion 31/32) beim Aus-Übergang einfach auf `None` zurückgesetzt, ohne
die bis dahin gelaufene Dauer irgendwo festzuhalten - die Karte zeigte
dadurch "–" für jedes gerade ausgeschaltete Gerät, unabhängig davon, wie
kurz zuvor es noch gelaufen war.

Fix: Beim jeweiligen Aus-Übergang (genau an der Stelle, an der `_on_since`
bisher nur auf `None` gesetzt wurde) wird die abgelaufene Dauer zusätzlich
einmalig in Minuten in einen neuen Tracker geschrieben
(`_dehumidifier_last_runtime_minutes`/`_ac_last_runtime_minutes`/
`_heating_last_runtime_minutes`/`_shower_last_runtime_minutes`) und als
neues Attribut exponiert (`luftentfeuchter_letzte_laufzeit` usw.) - bleibt
bis zum nächsten abgeschlossenen Lauf unverändert stehen, übersteht per
`RestoreEntity` auch einen Neustart (analog zur bereits bestehenden
`_seit`-Wiederherstellung). Bewusst symmetrisch auf alle vier Geräte-Zeilen
angewendet (Luftentfeuchter/Klimaanlage/Heizung/Dusche), obwohl nur
allgemein von "der Gerätetabelle" gesprochen wurde - alle vier teilen sich
exakt dasselbe Laufzeit-Spalten-Muster (vgl. Lektion 33/56: eine Asymmetrie
zwischen strukturell identischen Fällen wäre eine willkürliche Lücke).

Die Dashboard-Karte prüft in der Laufzeit-Berechnung jeder der vier Zeilen
jetzt zusätzlich `elif a.<gerät>_letzte_laufzeit is defined` - liegt kein
laufender Wert vor (Gerät aus), aber ein abgeschlossener, wird dieser mit
derselben Stunden/Minuten-Formatierung angezeigt wie die laufende Zeit;
liegt gar keiner vor (noch nie gelaufen), bleibt es bei "–". Bewusst
KEINE zusätzliche Kennzeichnung ("läuft" vs. "letzter Lauf") ergänzt - das
An/Aus-Icon in derselben Zeile (🔴/⚫ bzw. 🟢/⚫) macht diese Unterscheidung
bereits eindeutig. Lokal mit einem zusätzlichen Szenario gegengetestet
(Jinja-Sandbox, `StrictUndefined`): live laufendes Gerät (Minuten seit
`_seit`), ausgeschaltetes Gerät mit über 60 Minuten letzter Laufzeit
(Stunden/Minuten-Format), nie gelaufenes Gerät ("–"). Lektion: Ein beim
Zurücksetzen eines Zustands-Trackers (hier: `_on_since` auf `None`)
verworfener Zwischenwert (die gerade abgelaufene Dauer) ist oft genau der
Wert, den eine Anzeige als "letzter bekannter Stand" noch gebrauchen kann -
bevor ein Tracker beim Übergang in den "inaktiv"-Zustand einfach gelöscht
wird, lohnt sich die Frage, ob der davor gültige Wert nicht in einen
zweiten, persistenten Tracker überführt werden sollte, statt ihn ersatzlos
zu verwerfen.

**65. Die beiden Außenluft-Umkehr-Schließgründe (Lektion 61s Fix 1) konnten
direkt nach dem Öffnen in eine Dauerschleife geraten - Öffnen-Gate und
Schließen-Auslöser verglichen dieselbe physikalische Frage gegen zwei
unterschiedliche Referenzwerte (0.74.1).** Nutzer-Meldung (Badezimmer):
Sprachansage "bitte öffnen" (Luftfeuchtigkeit), direkt gefolgt von "bitte
schließen" (Außenluft feuchter) - und auf Nachfrage bestätigt, dass sich
das ohne aktivierte Erinnerung ständig wiederholt, in beide Richtungen
(mal "schließen" wiederholt bei offenem Fenster, mal "öffnen" wiederholt
bei geschlossenem). Ursache: `outdoor_drier_enough` (Öffnen-Gate für
`open_by_humidity`, siehe Lektion 24) vergleicht die Außenluft gegen den
aktuellen LIVE-Innenwert; `outdoor_humidity_confirmed_worse` (Schließen-
Auslöser "Außen feuchter", seit Lektion 58 bewusst auf die Öffnen-Schwelle
verankert, um einen anderen, damals gemeldeten Bug zu beheben) vergleicht
dieselbe Außenluft dagegen gegen die FESTE Öffnen-Schwelle. Direkt beim
Öffnen (Live-Innenwert liegt nur knapp über der Schwelle) liegen beide
Referenzwerte dicht beieinander - fällt die absolute Außenluftfeuchtigkeit
in die schmale Lücke dazwischen (drockener als der Live-Wert, aber
feuchter als die Schwelle), öffnet die Integration zunächst korrekt,
schließt bei der nächsten Neubewertung aber sofort wieder - und öffnet
danach ebenso sofort wieder, solange die Innenfeuchtigkeit weiterhin über
der Öffnen-Schwelle liegt und die Außenluft in dieser Lücke verharrt: eine
Dauerschleife aus ECHTEN Zustandswechseln, jeder davon löst regulär eine
neue Sprachansage aus - nicht die (hier deaktivierte)
`CONF_REMINDER_INTERVAL`-Erinnerung, die mit dem beobachteten Verhalten
nichts zu tun hatte. Strukturell identisch bei Temperatur
(`outdoor_cooler_enough` vs. `outdoor_warmer_again`), auch wenn hier nur
für Luftfeuchtigkeit konkret gemeldet.

Fix: Beide Schließen-Auslöser bekommen eine zusätzliche Bedingung - sie
dürfen nur greifen, wenn die Außenluft nicht AUCH schon nach dem
Live-Maßstab des jeweiligen Öffnen-Gates unvorteilhaft ist:
`close_by_summer_outdoor` zusätzlich `and not outdoor_cooler_enough`,
`close_by_humidity_outdoor_reversal` zusätzlich `and not
outdoor_drier_enough`. Verschärft beide Bedingungen nur (reine
UND-Verknüpfung mit einer weiteren Bedingung), kann also keine neuen
Fehlalarme einführen - verhindert aber zuverlässig, dass der Schließen-
Auslöser unmittelbar nach einem Öffnen feuert, dessen eigenes Gate die
Außenluft gerade erst (wenn auch nur knapp) als vorteilhaft bewertet hat.
Bewusst NICHT die Karte angepasst - `_live_reasons()` (Lektion 63) bildet
für beide Außenluft-Auslöser ohnehin schon bewusst eine vereinfachte,
nicht 1:1 backend-identische Vergleichslogik nach (ohne die in Lektion 61
eingeführten Cross-Exclusions `not open_by_temp`/`not open_by_co2` -
dieselbe Asymmetrie besteht dort also strukturell bereits und wurde bei
Lektion 61 ebenfalls bewusst nicht auf die Karte übertragen).

Lektion: Zwei Bedingungen, die dieselbe physikalische Frage beantworten
sollen ("hilft die Außenluft gerade?"), aber an unterschiedlichen Stellen
im Code mit unterschiedlichen Referenzwerten formuliert sind (hier: Live-
Wert vs. feste Schwelle - beide für sich genommen aus guten, historisch
gewachsenen Gründen, siehe Lektion 24 bzw. 58), können in der Übergangs-
zone zwischen beiden Referenzwerten widersprüchliche Ergebnisse liefern -
und zwar nicht nur einmalig, sondern als sich selbst erhaltende
Oszillation, sobald jede Seite der Schleife die jeweils andere Seite
erneut auslöst. Bei der Einführung eines neuen, bewusst anders
verankerten Vergleichs (wie in Lektion 58) immer auch prüfen, ob ein
bereits bestehender, verwandter Vergleich (hier: das entsprechende
Öffnen-Gate) noch den alten Referenzwert nutzt - eine Inkonsistenz
zwischen beiden fällt oft erst auf, wenn die Werte tatsächlich in die
schmale Übergangszone fallen, nicht beim ursprünglichen Fix selbst.

**66. `notify.send_message` kennt kein `data`-Feld - bis 0.79.0 scheiterte
dadurch JEDER App-Push, ohne dass es je aufgefallen war (0.79.1).**
Nutzer-Meldung über mehrere Sessions: "Ich bekomme generell keine
Push-Mitteilung dieser Integration", obwohl andere Benachrichtigungen
ankommen und ein manueller `notify.send_message`-Test (Lektion 57)
funktionierte - der Test enthielt aber vermutlich kein `data`. Der Fehler
war von außen nicht eingrenzbar, weil der Sendepfad an mehreren Stellen
still ausfiel (Push wirksam deaktiviert: kein Log; Person nicht `home`: nur
Debug; Sendefehler: Warnung ohne Exception-Text). Deshalb wurde in 0.79.0
zuerst Beobachtbarkeit gebaut: Attribut `push_verlauf` (letzte 8 Einträge),
Skip-Gründe auf Info-Level, echte Exception im Log und ein Entity-Dienst
`send_test_push`. Dessen erster Aufruf auf der echten Instanz lieferte
sofort die Ursache: `MultipleInvalid: not a valid option at 'data'` für
alle Ziele. Der Entity-Dienst `notify.send_message` akzeptiert (Stand 2026)
nur `message` und `title` (bestätigt in der HA-Doku); `tag`/
`clear_notification` der Companion-App - und damit das gesamte "Clean
Notification"-Muster aus Lektion 18/43 - gibt es nur über den klassischen
Dienst `notify.mobile_app_<gerät>`. Lektion 35/36 hatten das Symptom
(Schema-Fehler bei `data`) bereits gesehen, aber als "ungeeignete notify-
Entität ausgewählt" fehldiagnostiziert und nur den Fehlerumgang gehärtet
(Except-Typ, `blocking=True`, Selector-Filter `integration="mobile_app"`),
nicht den Sendeweg selbst hinterfragt.

Fix: `_send_mobile_push()` ermittelt über `_mobile_app_service_name()` den
Dienst `notify.mobile_app_<slug>` (Kandidaten: Gerätename aus dem
Geräteregister, dann Objektteil der Entity-ID; nur wenn der Dienst wirklich
registriert ist) und ruft ihn mit `data.tag` auf. Ohne solchen Dienst geht
die Nachricht über `notify.send_message` ohne `data` raus (kommt an, aber
kein Ersetzen/Auflösen); ein `clear_notification` wird in diesem Fall NICHT
gesendet, da es sonst als Klartext-Nachricht erschiene. Der genutzte Weg
steht im `push_verlauf`. Nicht gegen eine echte Instanz verifizierbar war
die Zuordnung Entität -> Dienstname (Stub-Tests + Debug-Test-Dienst).
Lektion: Ein Fehler, der trotz mehrfacher "Härtung" derselben Fehlerklasse
wiederkehrt (hier Lektion 35, 36, 57), ist ein Signal, die ANNAHME zu
prüfen, nicht den Fehlerumgang - und wer einen stillen Ausfallpfad
vermutet, sollte zuerst Beobachtbarkeit (Verlauf, Test-Auslöser mit echter
Fehlermeldung) bauen statt weiter zu raten; der Test-Dienst hat hier in
einem einzigen Aufruf geleistet, was Wochen der Ferndiagnose nicht schafften.

**67. Die Karte zeigte Öffnen-Auslöser, die das Backend gar nicht wertete, und CO2 öffnete auch bei zu warmer Außenluft (0.80.0).**
Nutzer-Frage (Screenshot, Wohnzimmer: innen 22,5 °C/außen 24,4 °C, Feuchte
64 %/65 % relativ, aber 12,8 vs. 14,4 g/m³ absolut, CO2 1077 ppm): Karte
zeigte "Öffnen, Auslöser Luftfeuchtigkeit, CO2". Tatsächlich zählte im
Backend nur CO2 (`outdoor_drier_enough` blockierte die Feuchtigkeit) - die
Karte-Liste `offene_gruende` (`_live_reasons()`, Lektion 63) war ein reiner
Messwert-Vergleich ohne Außenluft-Gates und damit inkonsistent zum Backend
(Lektion 22 in neuer Form). Fix 1: `_live_reasons()` wendet dieselben Gates
an (Temperatur: `outdoor_cooler_enough`, Feuchtigkeit: `outdoor_drier_enough`;
ohne konfigurierten Außensensor permissiv, mit Sensor ohne Wert
konservativ wie im Backend). Fix 2 (Abwägung Luftqualität vs. Wärme):
`_co2_blocked_by_warm_outdoor()` - CO2 öffnet nicht, solange die
Außentemperatur über der Temperatur-Öffnen-Schwelle liegt, außer der Wert
liegt über dem 1,5-Fachen der CO2-Schwelle (`CO2_WARM_OUTDOOR_OVERRIDE_FACTOR`,
fest). Ohne Außentemperaturwert kein Block (Luftqualität soll nicht von
einem Sensorausfall abhängen - bewusst anders als bei Temperatur/Feuchte).
Da `open_by_co2` dadurch bei warmer Außenluft `False` wird, greift
`close_by_summer_outdoor` wieder; Öffnen-Gate und Schließen-Auslöser nutzen
dieselbe Grenze (`temp_open`), keine Schleife. Lektion: Eine Karten-Liste,
die "Gründe" anzeigt, muss dieselben Gates wie die Entscheidungslogik
anwenden, sonst zeigt sie Gründe, die nie wirksam waren.

**68. JS-Karten-Tabellen: Kopfzeilen gleich groß, keine Silbentrennung, `nowrap` für kurze Spalten (0.80.1).**
Nutzer-Feedback (Handy-Screenshot): Kopfzeilen kleiner als Datenzeilen,
Wörter mitten im Wort getrennt ("Hei-zung", "Tempera-tur"), Uhrzeit bricht
als "18:4 / 8". Ursache war meine frühere Notlösung gegen Überlauf
(`overflow-wrap: anywhere` + `hyphens: auto` + kleine Kopfzeilen), die bei
`table-layout: auto` jede Spalte gleichermaßen zerlegt. Fix: Kopfzeilen 0,92 em
wie die Daten (fett, keine Großschreibung), `hyphens: none`, `white-space:
nowrap` für Kopfzeilen und kurze Zellen (Klasse `.nw`: Zeiten, Werte mit
Einheit, Zustände, Gerätenamen); Platz bekommen so die Textspalten
(Auslöser/Grund). Lange Entity-IDs brechen über `<wbr>` nach `.`/`_`
(`breakable()`). Ein `@media (max-width: 340px)` lockert `nowrap` als
Überlauf-Sicherung. Geprüft in Chromium (Playwright) bei 300-430 px ohne
Überlauf. Lektion: Ein Notfall-Umbruch (`anywhere`) darf nie der Normalfall
für kurze Spalten sein - kurze Inhalte gehören auf `nowrap`, damit der
Browser den Restplatz an die langen Spalten verteilt.

**70. Push-/Web-Benachrichtigungen zeigten nur die feste Überschrift "Lüften" - der Raum stand nur im Nachrichtentext (0.80.2).**
Nutzer-Feedback: In der Benachrichtigung sei nur die Überschrift "Lüften" zu
sehen, sinnvoll wäre zumindest der Raumname; auf Vorschlag "‹Überschrift› –
‹Raum›" wünschte der Nutzer die umgekehrte Reihenfolge (Raum zuerst). Die
Nachrichtentexte enthalten `{raum}` längst, die Titel (Lüften, Wassertank,
Fenster schließen, Test-Push) waren aber feste Strings - in der Push-Vorschau
sieht man oft nur den Titel. Fix: `_notification_title(base)` liefert
"‹Raum› – ‹Überschrift›" und wird an allen sieben Stellen benutzt (Push und
`persistent_notification.create`, je Lüften/Wassertank/Fenster-Konflikt, dazu
der Test-Push). Der `tag`/`notification_id` bleibt unverändert, Ersetzen und
Auflösen funktionieren wie zuvor. Sprachausgabe hat keinen Titel. Bewusst
keine Einstellung für die Titel angelegt. Lektion: Wenn ein Text pro Anlass
(Raum) mehrfach vorkommen kann, gehört das unterscheidende Merkmal (Raum) in
das, was der Nutzer zuerst sieht (Titel/Vorschau), nicht nur in den Fließtext.

**71. JS-Karte: lange Texte mit "…" kürzen, ohne Spaltenbreiten anzufassen (0.80.3).**
Nutzerwunsch (iPhone-Screenshot): bei zu langen Texten automatisch "…"
statt Umbruch; ausdrücklich Wörter NICHT kürzen/umbenennen und die
Markdown-Karte unverändert lassen ("Auslaufmodell"). Der Nutzer stellte
nach Neuladen der App fest, dass das Layout schon passte (die vorherigen
Screenshots zeigten die alte, im Companion-App-Cache gehaltene Karte) -
die Kürzung sollte trotzdem als Absicherung kommen und auf dem
vorhandenen Screenshot KEINE Änderung bewirken. Deshalb: CSS `line-clamp`
mit 4 Zeilen (ein vierzeiliger "pausiert: ..."-Grund bleibt vollständig
sichtbar; erst darüber greift "…"), nur auf den Textspalten
(Auslöser, Grund, Ziele) über einen inneren `div.clamp` in der Zelle.
Bewusst KEIN `max-width:0`/`table-layout:fixed`-Trick (der hätte die
Spaltenverteilung der `auto`-Tabellen verändert); die `td`s bleiben
unverändert. Tippen klappt auf (`.expanded`), Zustand in `_expandedCells`
(Set, Schlüssel `Raum|Spalte`), damit er das komplette Neuzeichnen bei
jedem hass-Update übersteht; ein einziger delegierter click-Listener auf
`_content`. Der volle Text steht zusätzlich im `title` (Tooltip am
Desktop), aus dem bereits escapten HTML per Tag-Entfernung gewonnen.
Geprüft in Chromium (300-430 px kein Überlauf, `sh > h` bei langem Text,
Auf-/Zuklappen) und jsdom (Zustand übersteht Neuzeichnen, Raumname mit
Anführungszeichen). Lektion: Vor dem Umbau nach einem Screenshot prüfen,
ob er den aktuellen Stand zeigt (Companion-App lädt die Karte aus dem
Cache, die Versionsanzeige in der Übersicht verrät es), und Schwellen für
neue "Kürzungs"-Funktionen so wählen, dass bereits akzeptable Darstellungen
nicht verändert werden.

**72. JS-Karte: Auslöser UND Freigabe gleich hervorheben (0.80.4).**
Nutzer-Rückfrage (Screenshot, Wohnzimmer: 61 % > 60 %, aber außen absolut
trockener 11,7 gegen 12 g/m³): Sollte nicht auch der absolute Wert als Auslöser
farbig sein? Fachlich ist er nur die Freigabe (`outdoor_drier_enough`), nicht
die Schwelle - der Nutzer wollte Auslöser und Freigabe trotzdem identisch
dargestellt haben, damit man sieht, WARUM geöffnet werden darf. Umsetzung nur
in der JS-Karte: bei Öffnen-Grund "humidity" werden abs. Innen- und
Außenwert wie der Auslöser eingefärbt (nur wenn beide Werte vorliegen);
"Außen feuchter" (Schließen) bleibt unverändert nur die Außenzelle. Temperatur
unverändert (Vergleich dort ohnehin direkt sichtbar). Markdown-Karte
unverändert (Auslaufmodell). Lektion: Ein Auslöser und eine Freigabe sind
technisch verschieden, für den Nutzer aber beides "der Grund" - die Anzeige
sollte beide zeigen, wenn erst beide zusammen die Empfehlung erklären.

**73. Duscherkennung: Fehlalarm 2 Minuten nach Start, plus Diagnose-Protokoll (0.80.5).**
Nutzer-Meldung: Die Dusche wurde aktiv, obwohl niemand geduscht hatte. Auf
Rückfrage nach Verlaufsdaten lieferte der Nutzer Screenshots: "Dusche aktiv"
wechselte um 23:48:29 von "Nicht verfügbar" auf "Trocken" (Start/Neuladen der
Integration), um 23:50:39 "Nass" (2 min 10 s später), um 23:58:29 wieder
"Trocken". Die Feuchte hatte gerade einen Tiefpunkt (52 %) und stieg bei
offenem Fenster (Außenluft, starke Schwankungen 52-63 %) in ca. 2 min auf 61 %
(> 4 %/min). Ursache: Der rollierende Verlauf ist nach einem Start leer, und
`_update_shower_detection()` bewertete schon ab 1 min Verlauf - ein normaler
Ausschlag aus einem Tiefpunkt sah wie Duschen aus. Fix: `SHOWER_MIN_HISTORY_
MINUTES = 3` (erst ab 3 min Verlauf bewerten). Verzögert im Normalbetrieb
nichts, weil der Verlauf dort voll ist (der Nutzer hatte 3 min zunächst als
"zu spät" für 5-7 min Duschen empfunden; 2 min hätten den Fall nicht
verhindert, er trat bei 2:10 auf). Zusätzlich Beobachtbarkeit statt Raten:
Attribut `dusche_verlauf` (letzte 6 Start-/Ende-Einträge mit Rate, Dauer,
Fensterzustand, Minuten nach Start, letzten Messwerten) und `last_changed` im
`_snapshot()` der Diagnose. Getestet mit Stub-Modulen (Neustart-Fall, echte
Dusche, normale Schwankung, Protokoll). Lektion: Ein Verlauf-basierter
Detektor braucht nach jedem Start eine Warm-up-Zeit; und ein Fehlalarm lässt
sich nur mit dem Zustand VOR dem Ereignis diagnostizieren - eine
Diagnose-Momentaufnahme allein reicht dafür nicht, das Ereignis selbst muss
protokolliert werden (wie schon `push_verlauf`, Lektion 66).

**74. JS-Karte: Klick auf Werte/Geräte öffnet die Detailansicht (more-info), plus Mindestanstieg bei der Duscherkennung (0.81.0).**
Zwei Nutzerwünsche gebündelt. (1) Auf die Frage nach Optimierung der
Duscherkennung anhand echter Verlaufsdaten (24-h-Diagramm: Grundrauschen
+-3 bis 5, Spitzen bis ca. 9 Punkte; Dusche +40 Punkte in ~10 min) stellte
sich heraus, dass der zuvor vorgeschlagene Mindestanstieg von 4 Punkten
wirkungslos gewesen wäre (bei 3 min Warm-up verlangt die Rate von 1,5 %/min
ohnehin schon 4,5 Punkte). Sinnvoll ist ein Mindestanstieg von 8 Punkten
(`SHOWER_MIN_RISE_POINTS`) über dem Rauschen. Lektion: Eine zusätzliche
Absicherung vor dem Einbau gegen die vorhandene Bedingung rechnen - ist sie
davon schon mit abgedeckt, ist sie nur toter Code. (2) Klickbare Werte: die
Karte löst das Standard-Ereignis `hass-more-info` (`detail.entityId`,
`bubbles`/`composed`) aus. Dafür braucht sie Entity-IDs: neues Attribut
`entitaeten` (Dict, nur konfigurierte Entitäten) statt vieler Einzelattribute;
`temperatur_quelle`/`fensterkontakt_entity` bleiben für die Markdown-Karte.
Ein Klick auf eine Entität in einer gekürzten Zelle (Lektion 71) öffnet nur
more-info und klappt nicht zusätzlich auf. Markdown-Karte unverändert (kann
das nicht, Auslaufmodell). Sichtbarer Hinweis: gepunktete Unterstreichung
(auf dem Handy gibt es kein Hover). Getestet mit jsdom (Ereignis,
Entity-IDs, kein Aufklappen, fehlendes Attribut), Chromium (kein Überlauf
300-430 px) und Stub-Tests (Attribut, Mindestanstieg).

**75. Höchstlaufzeit für Luftentfeuchter/Klimaanlage nach Einspeiseleistung getrennt (0.82.0).**
Nutzerwunsch: die Höchstlaufzeit soll nach hoher und geringer
Einspeiseleistung (Schwellenwert) unterscheidbar sein. Bis dahin galt sie nur
bei zu geringer Leistung (bzw. ohne Leistungssensor); bei ausreichendem
Überschuss gab es keine Begrenzung (Lektion 34-Muster). Rückfrage klärte:
(1) die bestehende Mindesteinspeiseleistung ist die Grenze (kein neues
Schwellenfeld) - der Hinweis, dass bei "gering" das Gerät ohnehin nur während
der Karenzzeit laufen kann, hielt den Nutzer nicht von dieser Wahl ab; (2) die
Ruhezeit bleibt ein gemeinsames Feld. Umsetzung: neues Feld
`CONF_DEVICE_MAX_RUNTIME_HIGH_SURPLUS_MINUTES` (Standard 0 = unbegrenzt =
bisheriges Verhalten, keine Migration nötig); das bestehende
`CONF_DEVICE_MAX_RUNTIME_MINUTES` gilt jetzt "bei geringer Einspeiseleistung"
(Label umbenannt, Schlüssel unverändert, damit gespeicherte Werte gültig
bleiben). In `_update_single_device()` wählt `power_entity_configured and
power_ok` den Wert; die bisherige Bedingung `not (power_entity_configured and
power_ok)` in der Zwangsabschalt-Prüfung entfiel, weil die Auswahl jetzt vorher
geschieht. Neuer Eintrag in `_THRESHOLD_FIELDS` (damit Raum-Override,
"Aktuell global"-Platzhalter und Reset automatisch mitlaufen), Marker in
Raum- und globalem Formular, Übersetzungen (je 3 Stellen x data/data_description
in strings.json/de/en, per Skript). Getestet mit Stub-Modulen (8 Szenarien:
ohne Sensor, hohe/geringe Leistung, hoch nicht gesetzt = unbegrenzt, globale
Werte, Ruhezeit gesetzt). Lektion: Eine Bedingung, die bisher "Aus" (keine
Begrenzung) für einen Zustand war, wird durch einen eigenen Wert mit Standard 0
rückwärtskompatibel erweiterbar; beim Umbenennen eines Labels den
Konfigurationsschlüssel stabil lassen.

**76. JS-Karte: Außenwerte einmal oben statt pro Raum (0.83.0).**
Nutzeridee: Die Außenklimawerte sind für alle Räume gleich, also ganz nach
oben unter die globale Statuszeile. Rückfrage: Die Spalte "Außen" in den
Raum-Messwert-Tabellen entfällt (Empfehlung des Assistenten, vom Nutzer
gewählt) - dadurch geht die raumbezogene Hervorhebung der Außenzelle bei
"Außen wärmer/feuchter", Frost und Hitze verloren (der Auslöser steht weiter in
der Empfehlungs-Zeile), die Raumtabelle wird schmaler. Layout auf Nutzerwunsch:
Tabelle mit Bezeichnung links und Messwert rechts (drei Zeilen: Temperatur,
Luftfeuchtigkeit, Abs. Luftfeuchtigkeit); der Nutzer sprach von "dreispaltig",
beschrieb aber zwei Spalten - umgesetzt als drei Zeilen x zwei Spalten. Werte:
jeweils vom ersten Raum mit Wert (Außensensoren sind global, Räume könnten sie
technisch überschreiben - dann gilt der erste). Entity-IDs kommen aus
`entitaeten` (0.81.0), nur Temperatur/Luftfeuchtigkeit sind antippbar (die
absolute Luftfeuchtigkeit ist berechnet, keine eigene Entität). Nur die
JS-Karte (Markdown-Karte unverändert), kein Backend-Umbau. Getestet mit jsdom
(Tabelle, Werte, Klick, keine Außen-Spalte mehr, keine Tabelle ohne Werte) und
Chromium (300-430 px kein Überlauf). Lektion: Wenn eine Anzeige-Verlagerung
etwas entfernt, das zusätzlich eine Nebenfunktion hatte (hier: Hervorhebung
der Außenzelle), diese Nebenfunktion vorab benennen und den Nutzer
entscheiden lassen, statt sie stillschweigend zu verlieren.

**77. JS-Karte: Tabellenüberschriften vereinfacht (0.83.1).**
Nutzerwunsch: In den Raum-Messwert-Tabellen die Überschrift "Innen" entfernen
(klar, dass der Innenwert gemeint ist), "Messwert" bleibt; in der Außentabelle
die beiden Titelzellen zu einer mit "Außen-Messwerte" zusammenfassen. Die
Nachricht kam per Sprachdiktat ("der Messwert in gemeint" = "innen"): meine
erste Lesart (Überschrift "Messwert" entfernen) war falsch, eine zweite
Rückfrage brachte die richtige Fassung - Umsetzung: Kopfzeile
`<th colspan=2>Messwert</th><th>Normalbereich</th>` (Messwert über Bezeichnung und
Wert, analog zur Außentabelle mit einer Titelzelle über beide Spalten).
Lektion: Bei diktierten Nachrichten Wörter, die als Fachbegriff keinen Sinn
ergeben ("in"), zuerst als Verhörer lesen (hier "Innen") und die Umsetzung mit
der Lesart bestätigen lassen, bevor eine Überschrift entfernt wird.

**78. JS-Karte: Bezeichnungen statt Werte klickbar, keine Unterstreichung, Sommermodus anklickbar (0.84.0).**
Nutzerfeedback zu Lektion 74: die Unterstreichung wirkt störend, und in Home
Assistant klickt man üblicherweise den Sensornamen, nicht den Wert. Umsetzung:
`ent()` umschließt jetzt die Bezeichnung ("Temperatur", "Luftfeuchtigkeit",
"CO2" in Raum- und Außentabelle, die Kopfzellen "Fenster"/"Empfehlung", die
Gerätenamen); Werte, Zustände (z. B. Heizmodus "Gebäudeschutz") und die
Zellen "geöffnet"/"Öffnen" sind nicht mehr klickbar; CSS nur noch
`cursor: pointer`. "Abs. Luftfeuchtigkeit" bleibt ohne Klick (berechnet, keine
Entität). Neuer Eintrag `sommermodus` in `entitaeten` (globaler Schalter,
`_effective(CONF_SUMMER_MODE_SWITCH_ENTITY)`); in der Statuszeile ist der WERT
unter "Modus" klickbar, nicht die Kopfzelle (ausdrücklicher Nutzerwunsch, weicht
von der Namensregel ab: der Wert "Sommer/Winter" ist dort der Sensorname).
Nutzeridee (offen, noch nicht umgesetzt): die absolute Luftfeuchtigkeit als
eigenen `sensor` bereitzustellen (dann auch anklickbar/aufzeichenbar).
Getestet mit jsdom (Bezeichnungen klickbar, Werte nicht, keine Unterstreichung,
Modus-Wert) und Chromium (kein Überlauf). Lektion: Bei einer Interaktion, die
etwas Bekanntes nachbildet (Home Assistant: Name anklicken), zuerst dessen
Konvention übernehmen, statt eine eigene Darstellung (unterstrichene Werte)
zu erfinden.

**79. Absolute Luftfeuchtigkeit als eigene `sensor`-Entitäten; der globale Eintrag bekommt erstmals eine Plattform (0.85.0).**
Nutzerwunsch: Die absolute Luftfeuchtigkeit soll ein eigener, anklickbarer Sensor sein (statt nur ein Attribut). Neue `sensor.py`: je Raum mit Feuchtesensor `<Raum> Absolute Luftfeuchtigkeit`, einmal `Außen Absolute Luftfeuchtigkeit` am globalen Eintrag - der bis dahin plattformlos war (`GLOBAL_PLATFORMS = ["sensor"]`, eigenes `async_forward_entry_setups`/`async_unload_platforms`, hass.data erst nach erfolgreichem Unload entfernen). Die Sensoren rechnen selbst (`SmartVentilationBinarySensor._absolute_humidity`, Eingaben wie in der Entscheidungslogik gerundet: Feuchte 0, Temperatur 1 Nachkommastelle), ohne Objektverweis auf den Binärsensor (Lektion 25/45). Der Raum-Sensor abonniert Temperatur-/Feuchte-Entität; der Außen-Sensor liest die global gewählten Entitäten, abonniert sie und pollt zusätzlich alle 5 Minuten, damit eine geänderte globale Auswahl ohne Reload greift (Abo wird bei geänderter Quelle neu gesetzt). Die Karte bekommt die Entity-IDs über `entitaeten` (Entity-Registry-Lookup per fester unique_id-Konvention, `_sensor_entity_id()`). Begleitend besprochen: Thermal-Comfort-Sensoren - absolute Luftfeuchtigkeit ist relevant, Taupunkt wäre nützlich (Oberflächen-/Schimmelvergleich, gleiche Formel), der Rest (Enthalpie, gefühlte Indizes) nicht; Taupunkt-Sensor bislang NICHT umgesetzt (Nutzerentscheidung offen). Lektion: Eine Erklärung, die nur in einem Zwischenschritt statt in der Antwort steht, kommt beim Nutzer nicht an - Erklärungen immer in den Antworttext.

**80. Taupunkt-Sensoren (Raum + Außen) als Ergänzung zu Lektion 79 (0.86.0).**
Nutzer bestätigte den Vorschlag ("ja") nach der Erklärung, was der Taupunkt ist (Temperatur, bei der Luft gesättigt ist; nur von der absoluten Feuchte abhängig, damit innen/außen und mit Oberflächentemperaturen vergleichbar). `sensor.py`: `RoomDewPointSensor`/`OutdoorDewPointSensor` erben per `_DewPointMixin` von den Absolute-Luftfeuchtigkeit-Klassen und überschreiben nur `_compute()`, Einheit (°C, `device_class: temperature`), Name und unique_id-Suffix (`taupunkt`/`aussen_taupunkt`) - Quellen, Abonnement und Polling bleiben identisch. `binary_sensor.py`: `_dew_point()` (Magnus, gleiche Konstanten wie `_absolute_humidity`; `None` bei 0 % Feuchte, da `log(0)` undefiniert ist) plus Attribute `taupunkt`/`aussen_taupunkt` und Einträge in `entitaeten` (Registry-Lookup wie bei der abs. Luftfeuchtigkeit). Karte: eigene Zeile "Taupunkt" (Wert + "–" als Normalbereich) in Raum- und Außen-Tabelle, Bezeichnung klickbar. Bestehende unique_ids der abs.-Sensoren sind unverändert (Test). Keine Änderung an der Lüftungslogik - reine Anzeige/Verfügbarkeit. Lektion: Bei einer zweiten, strukturell identischen Sensorart die vorhandene Klasse per kleinem Mixin wiederverwenden (nur Berechnung/Einheit/Namen überschreiben), statt Abonnement-/Poll-Logik zu kopieren.

**81. JS-Karte: Standard-Schriftgröße, Außen-Kacheln und Editor-Option für Räume mit Handlungsbedarf (0.86.1).**
Nutzerfrage: nutzt die Karte dieselbe Schrift wie die Standardkacheln? Schriftart ja (von `ha-card` geerbt, keine eigene), Größe nicht: Tabellenzellen `0,92 em`, Benachrichtigungs-Summary `0,9 em` - auf `1 em` angehoben (Raumname/Statuszeile unverändert). Der Nutzer verlangte außerdem die Außen-Messwerte (jetzt vier Zeilen) platzsparender: umgesetzt als CSS-Grid `repeat(auto-fit, minmax(150px, 1fr))` mit vier Kacheln (Bezeichnung klein, Wert fett) - Handy 2 x 2, breit eine Zeile, sehr schmal eine Spalte; vorab per echtem Chromium-Screenshot (Dunkelmodus, 380/900 px) gezeigt und bestätigt. Neue Editor-Option `expand_attention_rooms` (Standard true, nur die Abweichung false wird gespeichert): steuert nur den STANDARD für 🟠/🔴-Räume; `setConfig()` leert `_roomOpenState`, wenn die Option umgeschaltet wird, sonst hielte der gemerkte Zustand den alten Standard bis zum nächsten Statuswechsel fest. Layout-Regression durch die größere Schrift: bei Kartenbreite 310-330 px lief die Empfehlungs-Tabelle 5-25 px über (nowrap-Spalten); Fix: Zellen-Padding 6 -> 5 px seitlich und die `.nw`-Lockerung von `max-width: 340px` auf `380px` (Viewport) - Chromium-Sweep 280-430 px ohne Überlauf. Lektion: Eine globale Schriftvergrößerung verschiebt die Überlauf-Grenzen von nowrap-Spalten - danach einen dichten Breiten-Sweep (alle 10 px, nicht nur die üblichen Handybreiten) laufen lassen, weil erst dort der Grenzbereich sichtbar wird.

**82. Markdown-Karte entfernt - README, Karten-Attribute und Arbeitsanweisungen aufgeräumt (0.87.0).**
Der Nutzer hat die Markdown-Karte (Jinja, "Auslaufmodell") endgültig gelöscht und fragte, ob dadurch Sensor-Attribute überflüssig werden. Analyse: von 62 Attributen las die JS-Karte 54; von den übrigen 8 bleiben `empfehlung_aktiv_seit`/`letzter_grund` (RestoreEntity, Lektion 3/11; `letzter_grund` auch für die Winter-Höchstdauer in `_live_reasons()`) und die drei Diagnose-Protokolle `dusche_verlauf`/`push_verlauf`/`letzte_benachrichtigung`. Entfernt: `temperatur_attribut`, `schwelle_heizung` (niemand las sie) sowie `fensterkontakt_entity` und `temperatur_quelle` - beide waren nur für die Markdown-Karte gedacht (Lektion 74); die JS-Karte liest das Fenster und die Innentemperatur jetzt über `entitaeten.fenster`/`entitaeten.innentemperatur`. Breaking nur für eigene Automationen/Templates, die diese vier Attribute nutzen. README: YAML-Vorlage, Karten-Version, Jinja-/style-Erkenntnisse und Markdown-Hinweise entfernt; die inhaltliche Beschreibung der Karte (Farblogik, Reihenfolge, Icons, Live-Berechnung) bleibt, jetzt unter "Dashboard-Karte" bzw. "Einrichtung und Bedienung der Karte". Die Lektionen 4-7, 13-17, 22, 29-32, 39, 54, 58 (Kartenteil), 61 (Kartenteil), 63-65, 67, 69 betreffen die entfernte Jinja-/Markdown-Karte und bleiben nur als Historie stehen (die Arbeitsanweisung "card_version/YAML im Chat posten" gilt nicht mehr). Lektion: Beim Entfernen eines Konsumenten (hier: der Markdown-Karte) zuerst alle Attribute daraufhin prüfen, wer sie noch liest - RestoreEntity, Diagnose und Live-Berechnung zählen als Leser, nicht nur die Karte; und einen Ausweichpfad der verbleibenden Karte (hier: `fensterkontakt_entity` statt `entitaeten.fenster`) vor dem Entfernen des Attributs umstellen.

**83. JS-Karte: Außen-Kacheln 2 oder 4, fehlende Messwerte orange, gerader Farbstreifen (0.88.0).**
Nutzerfeedback zu Lektion 81 (Screenshot): `repeat(auto-fit, minmax(150px, 1fr))` erzeugte bei ca. 450 px Kartenbreite eine 3+1-Anordnung - die freigegebene Zusage war aber "2 x 2 auf dem Handy, vier in einer Zeile bei breiter Karte". Fix: explizit `repeat(2, minmax(0, 1fr))` und `@container (min-width: 620px)` mit vier Spalten (`container-type: inline-size` auf `.outdoor-box`; Container-Breite statt Viewport, ohne Container-Query-Unterstützung bleibt es sicher bei 2). Lektion: Ein `auto-fit`/`minmax`-Raster liefert je nach Breite beliebige Spaltenzahlen - wenn nur bestimmte Anordnungen gewollt sind, die Spaltenzahl explizit festlegen und per Sweep (11 Breiten, 280-900 px) prüfen, dass genau 2 oder 4 Kacheln je Zeile stehen. Außerdem: Bezeichnungen der Außen-Kacheln `0,85 em` -> `1 em` (gleiche Größe wie die Bezeichnungen der Raumtabellen, im Sweep per computed style verglichen). Fehlende Messwerte: `tempMissing/humMissing/co2Missing` (Attribut vorhanden, aber null; die Innentemperatur ist immer vorhanden) heben nur einen sonst GRÜNEN Raum auf orange (`if (hasMissing && matchIcon === "🟢")`), rot bleibt rot; fehlender Wert = oranges "–" (`hl-orange`); abgeleitete Werte (abs. Luftfeuchtigkeit, Taupunkt) bleiben bewusst neutral. Außen: konfigurierter Sensor ohne Wert zeigt nur in der Kachel ein oranges "–" (Entity-ID aus `entitaeten` gemerkt, auch ohne Wert), die Räume bleiben unberührt (ein globaler Ausfall würde sonst alle Räume orange färben) - vom Nutzer per "ok" bestätigt. Farbstreifen (0.88.0 zunächst falsch gelesen, in 0.88.1 korrigiert): Der Nutzer wollte NICHT den Rahmen eckig, sondern nur den Streifen ohne Bogen an den Enden - der Raumrahmen behält `border-radius: 10px`. Der Streifen ist jetzt ein `details.room::before` (4 px breit, `position: absolute; left: -1px; top/bottom: 0; border-radius: 0`, Farbe je Status-Klasse, `padding-left` 9 px hält den Inhalt an gleicher Stelle) statt einer dicken `border-left`, die an runden Ecken spitz zuläuft. Lektion: Bei "ohne Bogen" erst klären, WAS keinen Bogen haben soll (Rahmen oder nur die Farbleiste) - eine dicke einseitige Border verjüngt sich an Rundungen, eine eigene Leiste (Pseudo-Element) nicht.

**84. Duschdauer-Ansage (nur Sprachausgabe) und Benachrichtigungs-Tabelle mit Icon in der Namenszelle (0.89.0).**
Nutzerwunsch: Sprachansage, wenn die Duschdauer einen Schwellenwert überschreitet - nur mit aktivierten media_player-Lautsprechern des Raums; dazu die Spalte "Status" der Benachrichtigungs-Tabelle auflösen und das Icon vor die Methode setzen. Auf die Frage nach üblichen Duschdauern (Vorschläge sahen "willkürlich" aus) wurde begründet (5-10 min typisch, >15 lang; gemessene Dauer ist die Feuchte-Erhöhung, also etwas länger) und das Dropdown auf 0 (aus)/8/10/12/15/20 gesetzt, frei editierbar. Umsetzung: `CONF_SHOWER_MAX_DURATION` (`_THRESHOLD_FIELDS` + `_THRESHOLD_DROPDOWN_OPTIONS`, global + Raum-Override, Standard 0 = aus, keine Migration nötig), globaler Text `CONF_MSG_SHOWER_LONG` (Platzhalter `{raum}`, `{wert}`, `{schwelle}`), `_check_shower_too_long()` direkt nach der Duschzustands-Pflege in `_evaluate()`, Muster von `_notify_tank_full()` (Lautsprecher + TTS-Entität, Nachtruhe, Licht-aus). Einmal pro Dusche über `_shower_long_announced` (beim Ende der Dusche zurückgesetzt); eine durch Nachtruhe/Licht unterdrückte Ansage gilt trotzdem als erledigt, sonst würde sie mitten in der Dusche nachgeholt; nach einem Neustart mit wiederhergestellter laufender Dusche vorsorglich schon "erledigt" (keine Doppelansage). Bewusst KEIN App-Push/keine persistente Benachrichtigung (Nutzerwunsch: nur media_player). Strings pro Abschnitt (Raum: `notify`, global: `messages`) per Skript in strings/de/en ergänzt (Lektion 55/60). Karte: Tabelle "Benachrichtigung | Ziel(e)", Icon + Name in einer `nw`-Zelle; Chromium-Sweep 280-440 px (alle 10 px) + 500/600/640/900 mit aufgeklappter Benachrichtigungs-Tabelle ohne Überlauf, jsdom-Test `test-notify.js`. Lektion: Wenn ein Nutzer Vorschlagswerte als "willkürlich" empfindet, ist das ein Signal, den Bezug (hier: typische reale Werte, Kalibrierung an der eigenen Messung) offenzulegen statt nur Zahlen zu nennen.

**85. Zu lange Formular-Beschriftungen und Umbruch der Benachrichtigungs-Tabelle (0.89.1).**
Nutzer-Feedback (Screenshot Options-Flow): Die Beschriftung "Höchstlaufzeit Luftentfeuchter/Klimaanlage bei hoher Einspeiseleistung" (70 Zeichen) bricht im Home-Assistant-Feld auf zwei Zeilen um und überlappt dort mit dem Feldwert - im Code nicht lösbar, nur durch kürzere Labels. Umsetzung: alle Feldbeschriftungen (`data` in `strings.json`/`translations/{de,en}.json`) auf höchstens 40 Zeichen gekürzt, der Zusatz steht im Hinweistext (`data_description`); Schlüssel unverändert, gespeicherte Werte nicht betroffen. 92 Felder geprüft, 10 waren über 45 Zeichen. Per Skript in allen Abschnitten (Config-Flow-Raum, Options-Flow-Raum, global) und Sprachen gleich angewendet, danach Prüfung: Struktur der drei Dateien identisch, `strings.json` == `de.json`, kein Label über 40, keine `'{wort}'`-Muster (Lektion 8). Die sechs Grenzwert-Felder hießen "Normalbereich-Obergrenze (Temperatur, öffnet ab hier)" (Lektion 58, vom Nutzer so gewünscht) und heißen jetzt "Obergrenze Temperatur (öffnen)"/"Untergrenze ... (schließen)" - der Nutzer wollte ausdrücklich "öffnen/schließen" statt "öffnet/schließt"; "Normalbereich" steht jetzt im Hinweistext. Weitere Umbenennungen u. a.: "Abschaltverzögerung (wenig Einspeisung)", "Mindest-Einspeiseleistung", "Persistente Benachrichtigung", "Fenster-Gerät-Konflikt melden", "Luftfeuchtigkeit/CO2 haben Vorrang". README-Verweise auf die alten Namen nachgezogen. Karte: In der Benachrichtigungs-Tabelle hatte die linke Zelle `nowrap` und nahm den ganzen Platz, die Ziele-Spalte wurde gequetscht. Jetzt darf der Methodenname an Leerzeichen/Bindestrichen umbrechen (Icon per `&nbsp;` am ersten Wort); zusätzlich `overflow-wrap: normal` nur für die erste Spalte dieser Tabelle, denn die globale Regel `overflow-wrap: anywhere` (Lektion 68) hatte bei 320 px mitten im Wort getrennt ("Benachrichtigun/g") - erst der Screenshot zeigte das, der Sweep meldete "kein Überlauf". Lektion: Ein Überlauf-Sweep prüft nur die Geometrie, nicht ob Wörter mitten im Wort brechen - bei Layout-Änderungen an Tabellen zusätzlich einen Screenshot bei 320 px ansehen. Und: Ein von der Home-Assistant-Oberfläche vorgegebenes Feld-Label lässt sich nicht umbrechen/kürzen, es muss von vornherein kurz sein. Hassfest-Stolperfalle beim Skript-Umbau der Texte: Wo ein Hinweistext neu angelegt wurde (die sechs globalen Grenzwert-Felder hatten keinen), blieb das Leerzeichen des Prefix-Zusatzes am Ende stehen - Hassfest lehnt führende/abschließende Leerzeichen in Strings ab ("the string should not contain leading or trailing spaces"); Skript-Änderungen an den JSON-Texten immer mit einem strip()-Durchlauf und einer Prüfung auf Leerzeichen an den Rändern abschließen (der eigene Test prüfte Länge/Struktur, nicht Leerzeichen - PR #160, erster Push rot).

**86. JS-Karte: Heizungs-Grund mit "Sollstellung:" vor der Temperatur (0.89.2).**
Nutzer-Rückmeldung (Foto): In der Grund-Spalte der Heizung stand "pausiert:
Fenster offen (7.0 °C)" - unklar, was die Zahl bedeutet. Gewünscht: "Sollstellung"
mit Doppelpunkt davor; auf Rückfrage bewusst ausgeschrieben, nicht "Soll:".
Nur Karte (`heizung_zieltemperatur` unverändert, kein Backend-Umbau); ohne
Zieltemperatur bleibt die Klammer weg. jsdom-Test (`test-heating.js`) und
Chromium-Sweep 280-900 px mit der Heizungszeile ohne Überlauf. Lektion: Eine
nackte Zahl in Klammern braucht eine Bezeichnung - bei einem Zusatzwert im
Text immer benennen, was er misst.

**87. JS-Karte: Hängeeinzug in der Benachrichtigungs-Tabelle und Farbstreifen als Hintergrund-Ebene (0.89.3).**
Zwei Nutzerwünsche (Fotos): (1) Bricht "Persistente Benachrichtigung" um, stand
die zweite Zeile unter dem Icon - gewünscht: unter "Persistente". Umsetzung: Icon
und Name sind getrennte Flex-Kinder (`.nrow > .ni + span`, `display: flex`,
`align-items: baseline`), der Name bricht in seiner eigenen Box um; das Festleerzeichen
entfällt (Test `test-notify.js` prüft die Struktur statt `&nbsp;`). (2) Der Farbstreifen
(Lektion 83, `::before`) lief sichtbar durch die runden Ecken. Jetzt eine
Hintergrund-Ebene (`linear-gradient(var(--stripe), var(--stripe)) left top / 4px 100% no-repeat
border-box`, linker Rahmen transparent, Farbe je Status über `--stripe`) - der
Hintergrund wird von `border-radius` beschnitten, der Streifen endet also in den Ecken.
Chromium-Sweep 280-900 px ohne Überlauf, Screenshots (Hell/Dunkel, 320 px) angesehen.
Lektion: Ein Pseudo-Element mit `position: absolute` ragt über die Rundung hinaus,
eine Hintergrund-Ebene wird dagegen von `border-radius` beschnitten; und Screenshot-
Skripte schreiben relativ zum Arbeitsverzeichnis - vor dem Ansehen den Zeitstempel
der PNG prüfen (ich sah zuerst ein veraltetes Bild).

**88. JS-Karte: Empfehlungs-Tabelle umgebaut - Zeilen statt Spalten, Bezeichnung wie Wert eingefärbt (0.89.4).**
Nutzerwunsch (Screenshot Flur OG): Die Begriffe "Fenster" und "Empfehlung" stehen
untereinander in der ersten Spalte, die Spalten heißen "Status" und "Uhrzeit", die
Kopfzelle der ersten Spalte bleibt leer - der Auslöser ergibt sich aus der
Werte-Tabelle darunter, in der die Bezeichnung (Temperatur/Luftfeuchtigkeit/CO2/Abs.
Luftfeuchtigkeit) wie der Wert eingefärbt wird (`wrapLabel`, gleiche Farbklasse wie die
Wert-Zelle; ein fehlender Messwert färbt auch die Bezeichnung orange). Zuerst als
Vorschau (Screenshot aus einer Kopie) gezeigt; meine erste Lesart "Kopfzelle zeigt den
Auslöser" war falsch - erst die Rückfrage brachte "leer lassen". Die eigene
Auslöser-Spalte entfällt, damit auch `grundLabel`/`openLabel`. Nebenwirkung, die vorab
benannt wurde: Gründe ohne eigene Messwert-Zeile (Frost, Hitze, Außen wärmer/feuchter,
Winter-Höchstdauer) wären sonst nirgends mehr sichtbar - sie stehen als Text unter dem
Status ("Schließen / Frostschutz"). Die Zeile "Empfehlung" bleibt ohne Auslöser sichtbar
("–"/"–"), früher entfiel sie. jsdom-Test `test-emptable.js`, Chromium-Sweep 280-900 px.
Lektion: Wer eine Spalte entfernt, muss prüfen, welche Information nur dort stand
(hier: Gründe ohne Messwert-Zeile), und sie an anderer Stelle erhalten oder den
Nutzer vorab entscheiden lassen.

**89. JS-Karte: Vorsatz "pausiert: " in der Geräte-Tabelle weggelassen (0.89.5).**
Nutzerwunsch (Screenshot): Bei der Heizung ("pausiert: Sommerbetrieb aktiv
(Sollstellung: 19.0 °C)") ist der Vorsatz überflüssig, der Zustand ergibt sich
aus dem Status-Icon. Auf die Rückfrage wurde die Änderung auf Luftentfeuchter und
Klimaanlage ausgedehnt (gleicher Code). Nur die Karte: `deviceReason()` schneidet
einen führenden Vorsatz "pausiert: " ab und setzt den Rest mit Großbuchstaben an
("niemand zuhause (kein Comfort)" -> "Niemand zuhause (kein Comfort)"); Grund-Texte
ohne Vorsatz bleiben unverändert, der Text wird weiter escaped. Die Attribute
`luftentfeuchter_grund`/`klimaanlage_grund`/`heizung_grund` bleiben unverändert (Automationen,
Diagnose). README-Stelle zu den Grund-Texten nachgezogen, dabei auch die seit 0.89.2
veraltete Klammer "(21.0 °C)" -> "(Sollstellung: 21.0 °C)". Lektion: Bei einer Änderung
an einer Stelle, die in mehreren strukturell gleichen Zeilen vorkommt (hier drei
Geräte), vor dem Umsetzen fragen oder gleich alle prüfen; und beim Nachziehen der README
den ganzen Absatz lesen - ein älterer Anzeige-Fix (0.89.2) war dort nicht nachgezogen.

**90. JS-Karte: Benachrichtigungs-Ziele untereinander statt kommagetrennt, Überschrift "Ziele" (0.89.6).**
Nutzerwunsch (Screenshot): Mehrere Ziele jeweils in einer eigenen Zeile ohne Komma
(`notify.iphone_ludger, notify.ipad_` / `ludger` brach mitten im Namen um), und "Ziel(e)" ->
"Ziele". Umsetzung: jedes Ziel ein eigener `div.tgt` (Abstand 4 px, einzeln antippbar
über `ent()`), gilt für Sprachausgabe-Lautsprecher und App-Ziele gleichermaßen; die
4-Zeilen-Kürzung (Lektion 71) bleibt. Zuerst mit `<br>` versucht - im Screenshot bei 320 px
wurde die Ziele-Spalte zu schmal (Namen brachen mehrfach, das zweite Ziel wurde
abgeschnitten), weil die Spaltenbreite der auto-Tabelle vorher vom langen kommagetrennten
Text bestimmt wurde. Fix: `width: 62%` für die zweite Spalte, die Methodennamen brechen
dafür an Leerzeichen um. Bei 280 px bleibt es bei 4 Zeilen mit "…" (Antippen klappt auf).
Lektion: Wer den Inhalt einer auto-Tabellenspalte verkürzt (Komma-Liste -> Zeilen), ändert
ihre Breitenverteilung - danach bei 280/320/380 px im Screenshot prüfen, nicht nur im Sweep.

**91. Formular-Gliederung vereinheitlicht: Raum- und globales Formular haben dieselben Abschnitte (0.90.0).**
Nutzerwunsch: Die Menüoptionen neu strukturieren, sodass jede Einstellung in
beiden Formularen im gleichen Abschnitt steht. Die alte Gliederung (Raum: Sensoren & Geräte / Benachrichtigungen & Anwesenheit / Parameter / Erweitert; global:
Sensoren / Parameter / Benachrichtigungen / Erweitert) hatte Felder in
unterschiedlichen Abschnitten je Formular und "Erweitert"/"Parameter" als
Sammelbecken. Neu (wichtiges zuerst): Sensoren, Fenster & Lüften,
Luftentfeuchter/Klima & Dusche, Heizung, Heizungs-Zeitplan, Benachrichtigungen
(+ nur global: Benachrichtigungstexte) - Konstanten `SECTION_SENSORS`,
`SECTION_VENTILATION`, `SECTION_DEVICES`, `SECTION_HEATING`,
`SECTION_HEATING_SCHEDULE`, `SECTION_NOTIFY`, `SECTION_MESSAGES`;
`SECTION_PARAMETERS`/`SECTION_ADVANCED` entfielen. Schlüssel der Felder
blieben unverändert, daher keine Migration. Entscheidungen des Nutzers:
Dusche bekommt keinen eigenen Abschnitt (gehört zu den Geräten), der
Heizungs-Zeitplan schon, Tank-Benachrichtigung und Fenster-Gerät-Konflikt
bleiben bei den Geräten, die Toleranz-Marge bleibt bei "Fenster & Lüften"
(Hinweistext nennt, dass sie auch Heizung und Sommermodus betrifft), die
Anwesenheit für die Heizung steht bei "Heizung". Vereinheitlicht wurde auch
die Bezeichnung von `humidity_priority_over_duration` ("Luftfeuchtigkeit/CO2
haben Vorrang"). Umsetzung: `config_flow.py` per Skript aus Zeilenbereichen
der alten Builder neu zusammengesetzt, `strings.json`/`translations/{de,en}.json`
per Skript (Labels/Hinweise pro Abschnitt, Lektion 55) neu sortiert und alle
Querverweise in den Hinweistexten ("oben"/"unten"/"im Abschnitt X") auf die
neue Gliederung angepasst - diese Verweise sind die eigentliche Fehlerquelle
bei einem solchen Umbau, nicht die Schema-Definition. Verifikation statt Sichtprüfung:
Die beiden Builder mit gestubbten HA-Modulen ausgeführt und je Abschnitt
die Schlüsselliste gegen `strings.json` verglichen (Raum 65 Felder in 6,
global 70 Felder in 7 Abschnitten, keine Dubletten, `strings.json` == `de.json`, en-Struktur
identisch, kein Label über 40 Zeichen, keine Leerzeichen an den Rändern -
Lektion 85). Lektion: Bei einer Umgliederung von Formularen zuerst eine
vollständige Feld-zu-Abschnitt-Tabelle je Formular festlegen (vom Nutzer
bestätigt), dann automatisiert gegen Code und Übersetzungen prüfen; und
jeden Text durchsuchen, der auf Position oder Abschnitt verweist.

**92. Fenster-Uhrzeit der Karte nach einem Neustart: aus der Verlaufsdatenbank statt aus `last_changed` (0.90.1).**
Nutzerfrage (Screenshots Flur OG): Die Fenster-Zeile der Karte zeigt nach einem Neustart "–" statt der Öffnungszeit. Ursache: Die Karte nutzte `last_changed` des Fensterkontakts, das nach dem Neustart (Zustand "Nicht verfügbar", danach wieder "Geöffnet") auf den Neustart-Zeitpunkt springt; der "Massen-Reset"-Filter (>= 3 Räume, gleiche Minute) blendete diese falsche Zeit aus, die echte (gestern 23:05) war aber verloren. Mein erster Vorschlag war, den Zeitpunkt selbst zu speichern (RestoreEntity); der Nutzer fragte, ob er sich nicht direkt aus dem Fenstersensor auslesen lässt - die Historie des Sensors in der Verlaufsdatenbank enthält ihn. Vorteil gegenüber dem Selbst-Speichern: gilt sofort nach dem Update, nicht erst nach dem nächsten echten Wechsel. Umsetzung: `_async_lookup_window_since()` liest per `recorder.history.state_changes_during_period` (im Recorder-Executor, `descending`, `limit` 500, 30 Tage) die Zustände; `_window_since_from_history()` (reine Funktion) nimmt den ersten on/off-Eintrag mit dem aktuellen Zustand nach dem letzten Gegenteil und überspringt "unavailable/unknown". Läuft einmal je Fensterzustand im Hintergrund (`ConfigEntry.async_create_background_task`), damit eine langsame Datenbank die erste Neubewertung nicht aufhält; spätere echte Wechsel (auch über "nicht verfügbar" hinweg, wenn der Zustand danach vom bekannten abweicht) übernimmt `_handle_state_change` direkt aus `last_changed`; ein zwischenzeitlich veralteter Hintergrund-Lookup wird verworfen. Neues Attribut `fenster_seit` (nur wenn bekannt); die Karte nutzt es, sonst den alten Weg inkl. Massen-Reset-Filter (der nur noch Räume ohne Attribut zählt). Manifest: `after_dependencies: ["recorder"]` (Hassfest verlangt die Deklaration; Schlüssel alphabetisch). Grenzen: Recorder nicht geladen/Entität ausgeschlossen/kein Wechsel in 30 Tagen -> kein Attribut; ein Wechsel, während HA aus ist, bleibt unbekannt; die Datenbank schreibt mit einigen Sekunden Verzögerung (dann fehlt der neueste Eintrag und der Lookup liefert None). Der Recorder-Aufruf wurde gegen die Signatur von 2024.3 (im Container per pip geladen) und mit Stub-Tests geprüft, nicht gegen eine echte Instanz - Aufrufe mit Keyword-Argumenten und `except Exception` als Absicherung. Lektion: Wenn ein "seit wann"-Wert nach Neustarts falsch ist, zuerst prüfen, ob die Information schon irgendwo dauerhaft liegt (hier: Recorder), bevor man eine zweite, eigene Speicherung baut; und eine Quelle, die auch fehlen kann, braucht einen definierten Rückfall (hier: altes Verhalten der Karte).

**93. Abschaltung wegen geringer Einspeisung hing am internen Tracker - ein nicht mehr zugeordnetes Gerät lief 19 Stunden weiter (0.91.0).**
Nutzerfrage (Screenshot Flur KG): Der Luftentfeuchter lief 18 h 57 Min, obwohl die Einspeiseleistung unter der Schwelle lag; die Karte zeigte sogar "Einspeiseleistung zu gering". Ursache in `_update_single_device()`: Der Karenz-Timer für die Leistungs-Abschaltung startete nur bei `current is True` (interner Tracker "habe ich zuletzt eingeschaltet"). Ist der Tracker `None`/`False` (Gerät von Hand/anderer Automation eingeschaltet, oder Tracker nach `_device_entity_missing` beim Neustart zurückgesetzt), lief das Gerät bis zur Untergrenze der Luftfeuchtigkeit weiter, weil nur `want_off` es dann abschaltete. Das ist die dritte Variante von Lektion 47/56 (interner Tracker statt Live-Zustand). Fix: Maßgeblich ist `device_running = live_state is True or (current is True and live_state is None)`; der Timer wird bei live ausgeschaltetem Gerät verworfen (sonst würde ein veralteter Zeitstempel ein später extern eingeschaltetes Gerät sofort abschalten). Der Nutzer entschied ausdrücklich: immer abschalten, auch bei von Hand eingeschaltetem Gerät. Bewusst als Ableitung aus dem Code umgesetzt (nicht gegen die echte Instanz reproduziert); Stub-Test mit 9 Szenarien (Tracker None/False/True, Karenz, genug Einspeisung, Gerät aus, nicht lesbar).
Zusätzlich auf Nutzerwunsch (Karte): Räume mit laufendem Luftentfeuchter/laufender Klimaanlage werden 🟠 (rot bleibt rot, nur Grün wird angehoben, Heizung zählt nicht); Spalte "Grund" der Gerätetabelle heißt "Status/Grund"; die Zeile "Dusche" zeigt die letzte Startzeit (neues Attribut `dusche_letzter_start`, RestoreEntity, bleibt nach dem Ende stehen - `dusche_seit` gibt es nur während der Dusche); Benachrichtigungs-Tabelle: "App-Benachrichtigung" -> "Push-Benachrichtigung" (nur Anzeigetext, Formularfelder unverändert). Lektion: Bei jeder Bedingung "Gerät läuft -> ..." prüfen, ob sie den Live-Zustand oder nur den eigenen Tracker meint; eine Anzeige ("Einspeiseleistung zu gering"), die live rechnet, neben einer Steuerung, die am Tracker hängt, ist ein Hinweis auf genau diese Lücke. Die dort offen vermerkte Idee "extreme Luftfeuchtigkeit" wurde mit Lektion 94 umgesetzt.

**94. Extreme Luftfeuchtigkeit: Luftentfeuchter läuft auch bei zu geringer Einspeisung (0.92.0).**
Nutzer-Idee im Anschluss an Lektion 93 (Screenshot Badezimmer: 85 % Luftfeuchtigkeit, Entfeuchter aus, "Einspeiseleistung zu gering"): ab einem extrem hohen Wert soll der Luftentfeuchter immer laufen. Vorab entschieden (Vorschläge des Assistenten vom Nutzer übernommen): Standardwert 80 % (0 = aus), und die extreme Luftfeuchtigkeit hebt die Pause bei offenem Fenster NICHT auf (bei feuchterer Außenluft bringt der Entfeuchter dort nichts). Neues Feld `CONF_DEHUMIDIFIER_EXTREME_HUMIDITY` (`_THRESHOLD_FIELDS` + Dropdown 0/70/75/80/85/90, global + Raum-Override, Abschnitt "Luftentfeuchter, Klima & Dusche" direkt nach der Mindest-Einspeiseleistung; Texte in strings/de/en je 3 Stellen, per Skript). Backend: `_is_extreme_humidity()` (Luftfeuchtigkeit >= Schwelle, gleiche Rundung wie die Entscheidungslogik); `_update_single_device()` bekommt `power_override` (nur für den Luftentfeuchter gesetzt): `power_ok = real_power_ok or power_override` gilt fürs Einschalten und für die Karenz-Abschaltung; die Höchstlaufzeit-Auswahl (hoch/gering) nutzt bewusst weiter `real_power_ok`, damit die Höchstlaufzeit "bei geringer Einspeiseleistung" als Schutz wirksam bleibt (Ruhezeit danach blockiert das Wiedereinschalten wie bisher). Die Ein-Bedingung `humidity_needs_open` (Obergrenze des Normalbereichs) bleibt Voraussetzung; `dehumidifier_pause_open_window` prüft weiter die echte Einspeisung. Grund-Text bei Wirksamkeit: "extreme Luftfeuchtigkeit (läuft trotz geringer Einspeiseleistung)" (nur, wenn der Grund sonst "Luftfeuchtigkeit über Schwelle" wäre, damit Ruhezeit/Pause-Texte nicht überschrieben werden). Klimaanlage unberührt. Stub-Test mit 11 Szenarien (Standard 80, Grenze genau 80, 0 = aus, Schwelle 90, Karenz, Höchstlaufzeit, want_off). Verhaltensänderung für Bestandsnutzer mit Leistungssensor: bei >= 80 % läuft der Entfeuchter jetzt auch ohne Überschuss (Abschalten über Schwelle 0 möglich). Lektion: Eine Ausnahme von einer Energie-Sparbedingung (hier: Einspeisung) sollte die übrigen Schutzmechanismen (Höchstlaufzeit, Pausen) nicht stillschweigend mit aufheben - deshalb die Leistungsbedingung gezielt an den Stellen überschreiben, an denen sie wirkt, und die Höchstlaufzeit weiter nach der echten Einspeisung wählen.

**95. JS-Karte: ausführliche Begründung als eigene Zeile der Empfehlungs-Tabelle (0.92.1).**
Nutzerwunsch: Die Begründung stand bisher nur für Gründe ohne eigene Messwert-Zeile (Frost, Hitze, Außen wärmer/feuchter, Winter-Höchstdauer) als Zusatz unter dem Status in der Zeile "Empfehlung"; sie soll eine eigene Zeile über die gesamte Tabelle werden, ausführlicher, und nur sichtbar, wenn ein Eintrag vorliegt. Vorab bestätigt: die Zeile erscheint für ALLE aktuellen Gründe (auch Temperatur/Luftfeuchtigkeit/CO2), mehrere Öffnen-Gründe stehen untereinander. Umsetzung nur in der Karte: `reasonSentence(code, isOpen)` baut je Grund einen Satz mit Werten/Grenzen aus vorhandenen Attributen (kein neues Backend-Attribut; Frost-/Hitzeschutz-Grenzen sind seit 0.73.0 nicht mehr Attribute, daher dort keine Zahl; Winter-Höchstdauer ohne Zahl, weil `empfehlung_aktiv_seit` im Zustand "aus" fehlt); `<tr class="reason-row"><td colspan="3">`, normaler Umbruch an Leerzeichen (`overflow-wrap: normal` nur für diese Zeile, die globale Regel `anywhere` aus Lektion 68 würde sonst mitten im Wort trennen). Der Zusatz unter dem Status (`extraReason`) entfällt. Räume ohne Fenster haben die Empfehlungs-Tabelle nicht und damit keine Begründungs-Zeile (unverändert). Fehlende Zahlen werden weggelassen, nie als "null"/"NaN" angezeigt (`numTxt`). Tests: jsdom `test-reason.js` (13 Prüfungen, Mehrfachgründe, fehlende Werte, ohne Fenster), angepasster `test-emptable.js`; Chromium-Sweep 280-900 px ohne Überlauf, 320-px-Screenshot angesehen. Lektion: Wird ein Anzeige-Zusatz zu einer eigenen Zeile, die Zahlen nennt, vorab prüfen, welche Zahlen die Karte überhaupt als Attribut hat - fehlende nicht erfinden, sondern den Satz ohne Zahl formulieren.

**96. Geräte-Entitäten werden für die Anzeige verfolgt - die Karte zeigte den Luftentfeuchter erst bis zu 5 Minuten verzögert (0.92.2).**
Nutzer-Meldung (Screenshot Flur KG): Der Luftentfeuchter (Entität `humidifier.`) läuft, die Karte zeigt ⚫; kurz darauf zeigte sie ihn doch als an - der Nutzer wünschte, den Zustand direkt live zu zeigen, da die Entität in Home Assistant ohnehin verfügbar ist. Ursache: `luftentfeuchter_an` wird zwar live von der Geräte-Entität gelesen (Lektion 19), steht aber erst im Sensorzustand, wenn dieser neu geschrieben wird - bei `_evaluate()` (verfolgte Sensoren oder der 5-Minuten-Tick). Lektion 31 hatte Geräte-Entitäten bewusst nicht verfolgt. Zusätzlich wird direkt nach dem eigenen `turn_on` (blocking=False) sofort geschrieben, wenn das Gerät noch "aus" meldet. Fix: `_device_entities_to_track()` (Luftentfeuchter, Tankstatus-Sensor, Klimaanlage, Heizung; ohne Dubletten) wird mit einem eigenen `async_track_state_change_event` verfolgt, `_handle_device_state_change()` schreibt nur `async_write_ha_state()` - keine Neubewertung, die Lüftungslogik bleibt unberührt. Dadurch erscheinen auch Laufzeit und Heizungs-Sollwert ohne Verzögerung. Der Wassertank-Sensor wird zusätzlich auch ohne aktivierte Tank-Benachrichtigung für die Anzeige verfolgt. Stub-Test (alle Geräte, keine Dubletten, ohne Geräte, Schreiben bei Änderung). Nicht an der echten Instanz geprüft. Lektion: Ein live gelesenes Attribut ist nur so aktuell wie der letzte Zustandsschreibvorgang - wer eine fremde Entität live anzeigt, muss auch deren Änderungen als Auslöser fürs Schreiben verfolgen, nicht nur die Eingangsgrößen der Logik.

**97. JS-Karte: Texte in Klammern der Spalte "Status/Grund" in eigener Zeile (0.92.3).**
Nutzerfrage (Foto): "Sommerbetrieb aktiv (Sollstellung: 17.0 °C)" bricht mitten in der Klammer um ("17.0" / "°C)") - ob der Wert in Klammern generell in eine eigene Zeile könne. Vorab bestätigt: generell für alle vier Gerätezeilen und jede Klammer; die Begründungs-Zeile der Empfehlungs-Tabelle und die Benachrichtigungs-Tabelle bleiben unverändert. Umsetzung nur in der Karte: `parenBreak(html)` ersetzt `\s*\(` durch `" <br>("` (das Leerzeichen bleibt vor dem `<br>`, damit Tooltip und Textkopie weiter "Text (Klammer)" lesen), angewendet in `deviceReason()` (Luftentfeuchter, Klimaanlage, Heizung-Grund), beim Anhängen der Heizungs-Sollstellung und beim Dusche-Zusatz "(Start hh:mm)" - ein Grund mit zwei Klammern ("Niemand zuhause (kein Comfort)" + Sollstellung) bekommt zwei Zeilen. Wird nach `esc()` angewendet, also nur auf bereits escapten Text (keine neue Injektionsfläche). Die Attribute (`*_grund`) und die 4-Zeilen-Kürzung (Lektion 71) bleiben unverändert; bei sehr schmaler Karte (280 px) kann ein langer Grund mit zwei Klammern gekürzt werden (Antippen klappt auf). jsdom `test-parens.js` (eine/zwei Klammern, Text ohne Klammer unverändert, Tooltip, Dusche), Chromium-Sweep 280-900 px ohne Überlauf, 320-px-Screenshot angesehen. Lektion: Ein Zusatz in Klammern ist semantisch ein eigener Wert (hier: Sollwert, Hinweis) - ihn an einer einzigen zentralen Stelle (`deviceReason()`) in eine eigene Zeile zu setzen, ist robuster als jede Stelle, die einen Zusatz anhängt, einzeln anzupassen.

**98. JS-Karte: Statuszeilen für laufenden Luftentfeuchter und laufende Klimaanlage in der ersten Tabelle (0.92.4).**
Nutzerwunsch (Fotos Flur KG/OG): Ist der Luftentfeuchter aktiv, soll in der ersten Tabelle (wie beim Lüften "Fenster"/"Empfehlung") eine Statuszeile stehen; auf die Rückfrage ausgedehnt auf die Klimaanlage, keine zusätzliche Begründungs-Zeile. Umsetzung nur in der Karte: `deviceStatusRow()` liefert je Gerät mit `*_an === true` eine Zeile (Bezeichnung über `ent()`, Status "Aktiv", Uhrzeit aus `*_seit` per `shortTimeStr`, sonst "–"); die Tabelle entsteht jetzt auch bei Räumen ohne Fenster, aber nur solange ein Gerät läuft (dann ohne Fenster/Empfehlung); bei Räumen mit Fenster stehen die Geräte-Zeilen nach "Empfehlung" und der Begründungs-Zeile. Raumfarbe (🟠) und Gerätetabelle unverändert. jsdom `test-devrows.js` (8 Prüfungen), Chromium-Sweep 280-900 px ohne Überlauf, 320-px-Screenshot angesehen. Lektion: Ein Tabellenkopf, der bisher an eine Bedingung (Fenster vorhanden) gekoppelt war, muss bei einer neuen Zeilenart (Geräte) neu bedacht werden - sonst fehlt sie in genau den Räumen, die der Nutzer zeigt (hier: ohne Fenster); und im Test prüfen, wie die Karte "kein Fenster" erkennt (`hat_fenster === false`, nicht fehlendes Attribut).

**99. Sprachausgabe-Wiederholung beim Einschalten des Lichts (0.93.0).**
Nutzerfrage zur Wassertank-Ansage: ob die Ansage kommt, wenn für den Raum Lautsprecher plus Licht hinterlegt sind und das Licht angeht. Bis dahin war das Licht (`CONF_TTS_LIGHT_ENTITY`) nur ein Filter - eine bei "Licht aus" unterdrückte Ansage wurde nie nachgeholt. Vorab bestätigt (Varianten 2 und 3): bei JEDEM Wechsel aus -> an wird erneut angesagt, solange der Tank voll ist und solange eine Lüftungsempfehlung noch offen ist; zusätzlich ein Mindestabstand von 5 Minuten (`_LIGHT_REPEAT_COOLDOWN`), keine eigene Einstellung (wer es nicht will, entfernt das Licht). Umsetzung (`binary_sensor.py`): Licht wird nur mit Lautsprechern verfolgt (`_handle_light_change`, nur old_state "off" -> new_state "on", ein Wechsel aus unavailable/unknown zählt nicht, sonst Ansage nach jedem Neustart); `_repeat_announcements_on_light()` baut EINE Ansage (Wassertank zuerst, dann Empfehlung), weil zwei aufeinanderfolgende `tts.speak`-Aufrufe auf demselben Lautsprecher sich abbrechen können; Cooldown wird nur nach einer tatsächlich gesprochenen Ansage gesetzt und nicht wiederhergestellt; Nachtruhe unterdrückt wie sonst. `_pending_recommendation_message()`: Öffnen = Empfehlung an und `_window_action_needed(True)`; Schließen nur mit Fensterkontakt, Fenster bestätigt offen UND `last_changed` des Fensters nicht NACH `_last_state_change_at` (sonst hat die Person es eigenständig geöffnet, `_last_reason` wäre veraltet, Lektion 13) und nicht für still bleibende Gründe (CO2, `None`). Der Tank-Text kam aus `_notify_tank_full()` und steht jetzt in `_tank_full_message()`. Hinweistext des Felds in strings/de/en (je 2 Stellen + global) ergänzt. Stub-Test `test_light_repeat.py` (21 Prüfungen). Nicht an der echten Instanz geprüft. Lektion: Ein Wert, der bei einem Ereignis gesetzt wird (`_last_reason`), ist später nicht mehr "die aktuelle Empfehlung" - bei jedem Wiederholen alter Entscheidungen prüfen, ob die Voraussetzung noch gilt (hier: Fenster-`last_changed` gegen den Zeitpunkt der Empfehlung).

**100. Sprachausgabe: Anlass im `push_verlauf` und großzügigere Wartezeit für die Lautstärke-Rückstellung (0.93.1).**
Nutzer-Meldung (Büro): Mehrfach Sprachausgabe trotz ausgeschaltetem Erinnerungsintervall, und das letzte Wort ("... Prozent") kam in der ursprünglichen Lautstärke. Rückfrage: das Licht war dauerhaft an (also nicht die Licht-Wiederholung aus Lektion 99), und es ging inhaltlich um Luftfeuchtigkeit (ein Prozentwert in der Ansage), nicht um den Luftentfeuchter - wahrscheinlich also echte Wechsel der Empfehlung, die Ursache ist NICHT bestätigt. Weil die Sprachausgabe nirgends protokolliert war (der `push_verlauf` kannte nur Push), lässt sich der Anlass nachträglich nicht erkennen: `_play_tts()` bekommt einen Parameter `source` und schreibt jede Ansage mit Anlass und Text in den `push_verlauf` (Empfehlung Öffnen/Schließen mit Grund, Erinnerung, Licht an, Wassertank, Duschdauer, Fenster-Gerät-Konflikt); Größe des Verlaufs 8 -> 12, damit Ansagen die Push-Einträge nicht verdrängen. Lautstärke: `_restore_tts_volume()` schätzte `Wörter / 2,5 + 1,5 s`; Zahlen und "%" werden ausgesprochen (länger als ihre Wortzahl), dazu kommen Latenzen von TTS-Dienst und Lautsprecher - die Lautstärke sprang vor dem Satzende zurück. Jetzt `max(4 s, Zeichen / 12) + 5 s` (Satz mit 100 Zeichen: ca. 13 statt 8 s). Eine zu späte Rückstellung ist harmlos, eine zu frühe nicht. Stub-Test `test_tts_log.py`, alle anderen Stub-Tests auch unter Python 3.14 (rc2) grün. Lektion: Ein Kanal ohne Protokoll ist nicht diagnostizierbar - jede Ausgabe, die den Nutzer erreicht, braucht einen nachvollziehbaren Eintrag mit Anlass (wie schon bei Push, Lektion 66); und bei geschätzten Wartezeiten nach der teureren Fehlerrichtung rechnen.

**101. Duscherkennung: schnelleres Ende über Feuchte-Plateau und Temperatur, abgestimmt auf einen gesättigten Feuchtesensor (0.93.2).**
Nutzerfrage: Die Erkennung merkt zu spät, dass die Dusche aus ist; ob der Sensor schuld sei und ob man über die Temperatur etwas erkennen könne. Analyse: Die Rate wurde über ein 10-Minuten-Fenster gerechnet (`oldest` im Fenster) - der Anstieg steckt nach dem Ausschalten noch im Fenster, das Ende kam erst, wenn er herausgerutscht war; zusätzlich gibt es bei unverändertem Messwert keinen Zustands-Event, bewertet wurde dann nur im 5-Minuten-Tick. Vorab bestätigt: Ende, wenn die Feuchte nicht mehr steigt (kein neuer Höchstwert / unter dem Höchstwert), plus Minuten-Bewertung während der Dusche. Dann die entscheidende Information des Nutzers: Der Feuchtesensor zeigt beim Duschen und danach 99 % - er sättigt, Plateau/Absinken sind nicht erkennbar (der erste Plan hätte dort entweder nie oder, bei "kein neuer Höchstwert", mitten in der Dusche gegriffen). Umgesetzt deshalb: Feuchte-Kriterien nur bei nicht gesättigtem Sensor (Höchstwert < 97 %; 3 min ohne neuen Höchstwert - 3 statt der angekündigten 2, damit ein kurzes Plateau mitten in der Dusche sie nicht beendet - oder 2 Punkte darunter); Temperatur-Kriterium (Idee des Nutzers) nur, wenn die Temperatur während der Dusche um >= 0,3 °C gestiegen ist (Ausgangswert = ältester Wert im Fenster), Ende bei 0,3 °C unter dem Höchstwert; Fallback ohne nutzbares Signal: altes Fensterverhalten. `_update_shower_state()` (aus `_evaluate()` ausgelagert, testbar) verwirft nach einem Ende den Feuchte-/Temperaturverlauf, sonst würde das Fenster die Dusche sofort wieder "erkennen"; `_sync_shower_tick()` startet während der Dusche eine 60-Sekunden-Bewertung. Protokoll `dusche_verlauf` nennt den Ende-Grund. Stub-Test `test_shower_end.py` (gesättigt mit Temperaturabfall, Plateau, Absinken, kurzes Plateau, Fallback, kein Neustart nach dem Ende, Tick). Nicht an der echten Instanz geprüft; Werte (3 min, 2 Punkte, 0,3 °C, 97 %) sind aus der Annahme eines typischen Duschverlaufs gewählt - anhand eines echten `dusche_verlauf` nachjustieren. Lektion: Ein Endkriterium, das auf "Messwert ändert sich nicht mehr" beruht, versagt bei einem sättigenden Sensor - vor dem Einbau die tatsächliche Wertebene des Sensors (Obergrenze, Auflösung, Meldeverhalten) klären und ein zweites, unabhängiges Signal (hier Temperatur) bereithalten; und eine Auswertung, die nur an Sensor-Events hängt, braucht während des relevanten Zustands einen eigenen Takt.

**102. Karte lud gelegentlich nicht ("Custom element doesn't exist: smart-climate-card") - Kartendatei jetzt mit Cache-Headern (0.93.3).**
Nutzer-Meldung (Screenshot, mehrfach): Die Karte zeigt den Fehler besonders nach längerer Nichtnutzung der App, oft hilft erst ein App-Neustart; der Nutzer ist teils per VPN verbunden. Die Karte wird per `add_extra_js_url` als Zusatzmodul geladen und lief bisher mit `cache_headers=False`, wurde also bei jedem App-Start neu übers Netz geholt. Ableitung (nicht an der Instanz geprüft): Schlägt dieses einmalige Laden fehl (Funkloch, VPN-Wechsel, Rückkehr aus dem Hintergrund), wiederholt das Frontend es nicht, bis die App neu startet. Fix: `cache_headers=True` - die URL trägt `?v=<Version>`, ändert sich also mit jedem Update, daher ist langes Cachen sicher. Erwartung: seltener, kein Garant (erstes Laden nach einem Update oder bei leerem Cache kann weiter scheitern). Bewusst nicht umgesetzt: Minifizieren (48 KB, wenig Nutzen mit Cache, schlechter lesbarer Quelltext) und programmatischer Lovelace-Ressourcen-Eintrag (hängt von Home-Assistant-Interna ab). Lektion: Eine Ressource, die bei jedem Start neu übers Netz geladen wird, ist bei schlechter Verbindung fehleranfällig - bei versionierter URL immer cachen. Beobachtung ein bis zwei Wochen; tritt es weiter auf, den Ressourcen-Eintrag erneut prüfen.

**103. Raumstatus (Ampel 🟢/🟠/🔴) als Sensor - die Logik wanderte aus der Karte ins Backend (0.94.0).**
Nutzerfrage: Ob sich der Raumzustand (grün/orange/rot) als Sensor abbilden lässt, antippbar mit Raumdetails; der Nutzer hatte an einen Binärsensor gedacht, der aber nur zwei Zustände kennt. Vereinbart: ein Sensor mit festen Zuständen (`ok`/`hinweis`/`handlungsbedarf`, `device_class: enum`, übersetzt über `entity.sensor.raumstatus.state` in strings/de/en), dessen Symbol je Zustand wechselt (`icon`-Property); die Farbe liefert nur das Dashboard (Standard-Kachel kennt keine Farbe je Zustand - Mushroom/`card-mod` nötig, nicht gegen das Dashboard des Nutzers geprüft). Die Berechnung stand bisher nur in der Karte (`matchIcon`); sie ist 1:1 nach `SmartVentilationBinarySensor._compute_room_status()` gewandert (Eingaben: bereits berechnete Attribute `attrs`, `offene_gruende`/`schliessgrund_live`, Fensterkontakt) und steht als Attribut `raumstatus`/`raumstatus_gruende` am Raum-Binärsensor - Karte und Sensor lesen nur noch das Ergebnis (eine Quelle, kein Auseinanderlaufen, vgl. Lektion 22). Der Sensor (`RoomStatusSensor` in `sensor.py`, je Raum, auch ohne Feuchtesensor) rechnet nichts selbst: Der Binärsensor legt das Ergebnis in `hass.data[DOMAIN][ROOM_STATUS_KEY][entry_id]` ab und meldet eine ÄNDERUNG per Dispatcher (`ROOM_STATUS_SIGNAL`) - kein Objektverweis zwischen den Plattformen (Lektion 25/45) und keine Registry-Suche beim Abonnieren; beim Hinzufügen übernimmt der Sensor den abgelegten Wert (Reihenfolge der Plattformen ist nicht garantiert). Gesendet wird nur bei geänderter Nutzlast, weil `extra_state_attributes` bei jedem Schreiben neu berechnet wird (der Dispatcher-Aufruf steht bewusst in der Property, nicht in einem überschriebenen `_async_write_ha_state`, das keine stabile Schnittstelle ist). Verifikation statt Sichtprüfung: 2240 Szenarien (Zustand, Öffnen-/Schließen-Gründe, Fenster fehlt/offen/zu/unavailable, ohne Fenster, fehlende Messwerte, Gerät läuft) - Backend-Ergebnis und die bisherige Karten-Logik (aus dem Stand 0.93.x nachgebaut) stimmen in allen überein (`test_room_status.py` + `test-status-equiv.js`), dazu jsdom-Fixtures der Karte (`raumstatus` ergänzt) und ein Stub-Test des Sensors. Die Hervorhebung der einzelnen Werte (orange/grün) in der Karte bleibt unverändert dort berechnet. Lektion: Eine in der Anzeige-Schicht gewachsene Entscheidung (hier die Ampel) lässt sich sicher ins Backend verlagern, wenn man sie vorher als Szenario-Raster gegen die alte Logik prüft - das Raster findet Abweichungen, die einzelne Beispielfälle übersehen; und ein Zwischenspeicher mit Änderungs-Signal ist robuster als ein gegenseitiger Objektverweis zweier Plattformen.

**104. Karte als Lovelace-Ressource eintragen, weil `add_extra_js_url` allein unzuverlässig lud (0.94.1).**
Nutzer-Meldung (mehrfach, Screenshots): "Custom element doesn't exist: smart-climate-card", nur durch hartes Beenden der iOS-Companion-App behebbar, Herunterziehen hilft nicht; betrifft auch die Karte der Integration Filament Manager, nicht aber per HACS registrierte Drittkarten. Die Cache-Header aus 0.93.3 halfen nicht - meine damalige Vermutung (fehlgeschlagenes Laden bei VPN/Funkloch) war eine Hypothese ohne Beleg. Neuer Hinweis aus der Community (nur über Suchtreffer, Ursache nicht bestätigt): Seit etwa HA 2026.8 laden in Integrationen gebündelte Karten über `extra_module_url` unzuverlässig, Ressourcen-Einträge funktionieren. Umsetzung: `_async_ensure_lovelace_resource()` in `__init__.py` läuft per `async_at_started` und legt im Storage-Modus `{"res_type": "module", "url": "/ha_smart_ventilation/smart-climate-card.js?v=<Version>"}` an bzw. aktualisiert das `?v=`; ein Nutzer-Eintrag für denselben Pfad ohne `?v=` bleibt unberührt, YAML-Modus wird übersprungen; `add_extra_js_url` bleibt zusätzlich (gleiche URL, Modul wird nur einmal ausgewertet). Die Sammlung wird defensiv gesucht (`hass.data["lovelace"]` als Dict oder Objekt mit `resources`), weil das keine dokumentierte API ist; jeder Fehler wird nur als Warnung geloggt. Die Karte schützt `customElements.define` und `window.customCards` gegen Doppelregistrierung. **Bewusst kein automatisches Entfernen** (Nutzerentscheidung): Ein Löschen der Karte im Dashboard entfernt die globale Ressource nicht, ein HACS-Deinstallieren kann die Integration nicht abfangen, und ein Entfernen beim Löschen des Eintrags wäre bei Neuladen/Reconfigure riskant; die README erklärt das manuelle Entfernen. Nicht an der echten Instanz geprüft (lokal nur Stub-Tests gegen die Signaturen von HA 2024.3) - ob der Fehler damit verschwindet, muss der Nutzer nach HA-Neustart und vollständigem App-Neustart beobachten. Lektion: Bei einem nicht reproduzierbaren Frontend-Fehler Hypothesen als solche kennzeichnen und erst Belege sammeln, bevor man "behebt"; und wenn ein Muster bei anderen Karten funktioniert (HACS-Ressourcen), dessen tatsächlichen Mechanismus nachbilden statt eine Variante davon zu tunen.

**105. Sprachausgabe nennt keine Messwerte mehr - eigene, fest eingebaute Sprachtexte neben den einstellbaren Push-Texten (0.95.0).**
Nutzerwunsch: In Durchsagen über media_player sollen keine Werte stehen, sondern allgemeine Sätze ("Fenster öffnen, weil die Luftfeuchtigkeit zu hoch ist"); Push und dauerhafte Benachrichtigung behalten Werte. Bis dahin baute `_build_message()` einen einzigen Text für alle drei Kanäle. Nach Vorab-Abstimmung (Rückfrage): Sprachtexte fest eingebaut (`DEFAULT_TTS_MSG_*` in `const.py`, nur `{raum}`), nicht einstellbar - die Alternative wären zwölf zusätzliche Felder in drei Übersetzungsdateien gewesen; die Duschdauer-Ansage behält auf Nutzerwunsch die Minuten. Umsetzung: neue Methode `_speech_message(should_ventilate, reason)` (gleiche Zuordnung Grund -> Text wie `_build_message()`, zwölf Anlässe inkl. Erinnerung); `_notify()` übergibt sie an `_play_tts()`, `_pending_recommendation_message()` (nur Sprachausgabe, Licht-Wiederholung) nutzt sie ebenfalls; Push und persistente Benachrichtigung bleiben bei `_build_message()`. Konsequenz für Bestandsnutzer: eigene Anpassungen der Texte in den globalen Einstellungen wirken nur noch auf Push/Web, nicht mehr auf die Sprache (README, Beschreibung des Abschnitts "Benachrichtigungstexte" in strings/de/en). Die wegen Zahlen zu früh zurückgesetzte Lautstärke (Lektion 100) sollte dadurch seltener auftreten, weil die Sätze kürzer sind und keine langsam gesprochenen Zahlen enthalten - ob sie ganz verschwindet, zeigt der Betrieb; `_restore_tts_volume()` blieb unverändert. Beim Anlegen fiel ein bestehender Fehler auf (NICHT behoben, Rückfrage an den Nutzer): `_notify(True, "reminder")` landet in `_build_message()` wegen `if should_ventilate:` im ersten Zweig, der Zweig `reason == "reminder"` ist dadurch unerreichbar - die Erinnerung per Push/Web nutzt den Öffnen-Temperaturtext statt `CONF_MSG_REMINDER`. Der neue `_speech_message()` prüft `reminder` zuerst und spricht den vorgesehenen Erinnerungstext. Tests: Stub-Test `test_speech.py` (alle Anlässe ohne Werte/Platzhalter, Licht-Wiederholung, `_notify` mit Sprache allgemein und Push/Persistent mit Werten); bestehende Stub-Tests unverändert grün. Lektion: Wenn ein Text für mehrere Kanäle gedacht ist, aber die Kanäle unterschiedliche Anforderungen haben (gesprochen kurz und allgemein, geschrieben mit Zahlen), ist ein zweiter, fester Text je Kanal einfacher und sicherer als der Versuch, Werte aus einem einstellbaren Text wieder herauszurechnen; und beim Nachbauen einer Zuordnung ("Grund -> Text") die ursprüngliche Logik mitlesen - sonst übernimmt man entweder einen alten Fehler mit oder verdeckt ihn.

**106. Erinnerung per Push/Web nutzte nie den Erinnerungstext (0.95.1).**
Beim Anlegen der Sprachtexte (Lektion 105) aufgefallen: `_notify(True, "reminder")` ruft `_build_message()` mit `should_ventilate=True` auf; die Prüfung `if should_ventilate:` stand vor `elif reason == "reminder":`, der Erinnerungs-Zweig war unerreichbar. Push und persistente Benachrichtigung sendeten bei jeder Erinnerung den Öffnen-Text (Temperatur-Standardtext, auch bei Luftfeuchtigkeit/CO2), `msg_reminder` wurde nie verwendet. Fix: `reason == "reminder"` wird zuerst geprüft; der Wert-Kontext nutzt weiter `_last_reason`. Sprachausgabe war seit 0.95.0 nicht betroffen. Stub-Test mit eigenem und Standard-Erinnerungstext für drei Gründe sowie Regression für Öffnen/Schließen. Lektion: Bei einer if/elif-Kette, deren Zweige sich über zwei Parameter unterscheiden (hier `should_ventilate` und `reason`), prüfen, ob ein später stehender Zweig von einem früheren verdeckt wird - ein Sonderfall gehört vor die allgemeinere Bedingung.

**107. Optionaler eigener Temperatursensor für die Duscherkennung (0.96.0).**
Nutzerwunsch: Ein eigener Temperatursensor soll für die Duscherkennung wählbar sein, weil er empfindlicher reagieren könnte als der Raumtemperatursensor (die Temperatur wird seit 0.93.2 für Anstieg und Ende der Dusche genutzt). Vorab bestätigt: Ersatz (kein zweiter paralleler Sensor), Schwellen unverändert (Anpassung später anhand des Betriebs, der Nutzer kann die Empfindlichkeit nicht beurteilen). Neues Raum-Feld `CONF_SHOWER_TEMPERATURE_ENTITY` (EntitySelector, `TEMP_SOURCE_DOMAINS`, optional, im Abschnitt "Luftentfeuchter, Klima & Dusche" direkt nach der Duscherkennung; in `ROOM_OPTIONAL_ENTITY_KEYS`, Lektion 27/28). `_get_shower_temperature(indoor_temp)` liefert den eigenen Sensor, sonst die Raumtemperatur; `_get_indoor_temperature()` bekam dafür einen optionalen `entity_id`-Parameter (gleiche Lese-/Rundungslogik). Ist ein eigener Sensor gesetzt, aber ohne Wert, gibt es bewusst KEINEN Rückfall auf die Raumtemperatur (zwei Quellen mit unterschiedlicher Empfindlichkeit würden sich im Verlauf `_temp_samples` mischen und Anstieg/Ende verfälschen). Der Sensor wird nur bei aktivierter Duscherkennung verfolgt; `dusche_verlauf` nennt ihn beim Start, die Diagnose zeigt ihn als `shower_temperature`. Strings in zwei Abschnitten je Datei (Config- und Options-Raum, Lektion 55). Stub-Test (ohne/mit Sensor, Ausfall, Protokoll); nicht an der echten Instanz geprüft. Lektion: Wird eine Quelle für einen Teilzweck ersetzbar gemacht, den Rückfall bei Ausfall bewusst entscheiden - ein stiller Wechsel auf die andere Quelle vermischt Messreihen.

**108. Heizungs-Zeitplan nur mit Startzeiten, Standby als eigenes Profil, plus manuelle Übersteuerung (0.97.0).**
Nutzer-Beobachtung (Gruppenmonitor + Attribute, 00:10 Uhr): Ein von Hand gesetzter Preset sprang sofort zurück, `heizung_grund` war "Zeitfenster: Nacht". Zwei Wünsche: (1) im Zeitplan fehlt Standby, und Endzeiten sind überflüssig, weil das Ende dadurch entsteht, dass ein anderes Profil startet; ein Profil ohne Startzeit soll nicht greifen; (2) die manuelle Steuerung soll möglich sein. Umsetzung (1): sechs Startzeit-Felder (`heating_{comfort,standby,night}_start_{weekday,weekend}`), die vier Endzeit-Felder entfielen (bestehende gespeicherte Werte bleiben ungelesen liegen, keine Migration). `_get_scheduled_heating_mode()` nimmt das Profil mit der zuletzt erreichten Startzeit des heutigen Tages, vor der ersten Startzeit das letzte Profil des VORTAGS (mit dessen Wochentyp, sonst gilt Samstag früh die falsche Liste), sonst Umlauf; keine Startzeit = `None` (Zeitplan ändert nichts). Stolperstein: Die globalen Zeitfelder wurden beim Speichern immer mit Standardwerten aufgefüllt (`_apply_threshold_defaults`) und waren immer vorbelegt - ein leeres Profil wäre nie möglich gewesen. Deshalb getrennte Konstanten: `_TIME_FIELDS` nur noch für die Sprachausgabe-Nachtruhe (immer gefüllt), `_HEATING_TIME_FIELD_KEYS` ohne Auffüllen; Standardwerte (Comfort 06:00/08:00, Nacht 22:00/23:00, Standby leer) nur beim Anlegen des globalen Eintrags (`_INITIAL_HEATING_START_TIMES`). Der globale Speichern-Schritt ersetzt die Daten komplett, ein geleertes Feld verschwindet also tatsächlich; im Raum-Formular bleibt unverifiziert, ob ein geleertes TimeSelector-Feld als leerer Wert oder als fehlender Schlüssel ankommt (siehe Lektion 27/44). Verhaltensänderung: Lücken zwischen zwei früheren Fenstern waren Standby, jetzt gilt das vorherige Profil weiter (README nennt es).
Umsetzung (2), `_resolve_heating_override()`: Das Gerät muss den zuletzt von der Integration kommandierten Wert vorher live bestätigt haben (`_heating_confirmed`, in `_update_heating()` nach jedem Befehl auf False), erst dann gilt eine spätere Abweichung als Handeingriff - sonst würde ein nie angekommener Funkbefehl (Lektion 47) als "manuell" hingenommen und nie wiederholt. Ende: Regel-Zielmodus wechselt gegenüber dem Zeitpunkt des Eingriffs (`_heating_override_baseline`), Fenster offen/Sommerbetrieb (Sicherheits-/Pausenlogik hat immer Vorrang, Lektion 21), das Gerät erreicht von selbst den Regelwert, oder 24 h (`HEATING_MANUAL_OVERRIDE_MAX_HOURS`, Sicherheitsnetz bei nur einem Profil). Während der Übersteuerung wird `heating_target_mode = None` an `_update_heating()` gegeben (kein Befehl). Zustand per RestoreEntity über `heizung_uebersteuerung_seit`/`_basis`. Entscheidungen: immer an, keine eigene Einstellung (Formular nicht noch länger machen); Anwesenheit (kein Comfort) hebt eine bewusste manuelle Wahl nicht auf; die Erkennung läuft bei der nächsten Neubewertung (die Geräte-Entität wird nur für die Anzeige verfolgt, Lektion 96), vor `_update_heating()`, sodass kein Zurücksetzen dazwischenkommt. Text im Grund: "Zeitplan: Comfort/Standby/Nacht" statt "Zeitfenster: …". Getestet mit einem ast-basierten Stub-Test (Zeitplan über Mitternacht, Werktag/Wochenende, Standby-Profil, nur ein Profil, keine Startzeit; Handeingriff, unbestätigter Befehl, Regelwechsel, 24 h, Totzone, Sollwert-Pfad), nicht an der echten Instanz. Lektion: Eine "Fenster mit Start und Ende"-Konfiguration ist fehleranfälliger als "Profil mit Startzeit" (Lücken, Überlappung, Prioritätsregeln); und wer eine Automatik von Hand übersteuerbar macht, muss einen Handeingriff von einem nie angekommenen eigenen Befehl unterscheiden können - dafür braucht es eine vorherige Live-Bestätigung.

**109. Raum-Dialog der JS-Karte statt eines Pop-ups je Raum (0.98.0).**
Nutzerfrage: Tippen auf den Raumnamen im Dashboard soll die Karten-Infos dieses Raums zeigen; Pop-ups je Raum waren dem Nutzer wegen der Performance auf dem Fire HD zu teuer (jede Karteninstanz zeichnet sich bei jeder hass-Änderung neu, auch im geschlossenen Pop-up). Gewählt (von drei Wegen, Rückfrage vorab): ein eigener Dialog in der Karte. `fire-dom-event` als Tipp-Aktion sendet das Ereignis `ll-custom` mit der Aktions-Konfiguration als `detail`; die als Lovelace-Ressource global geladene Kartendatei hört einmal auf `window` (Guard `window.__smartClimateRoomDialog`) und baut bei `detail.smart_climate_room` erst dann Overlay + `smart-climate-card` mit `entities: [id]` und der neuen Option `compact_room: true` (nur der Raum, immer aufgeklappt, ohne Übersicht/Außenwerte). Der Raum wird über Raumname/Slug (Umlaute transliteriert wie in HA) oder Entity-ID gefunden, sonst Hinweis "Raum nicht gefunden". `hass` kommt aus `document.querySelector("home-assistant").hass`, ein 2-Sekunden-Takt übernimmt neue Zustände, solange der Dialog offen ist; beim Schließen (Kreuz, Hintergrund, Esc) werden Takt, Tastatur-Listener und Overlay entfernt. Stolperstein: Das Overlay hängt im `<home-assistant>`-Element (nicht im `body`), sonst erreicht `hass-more-info` (Tippen auf eine Bezeichnung) die HA-Dialogverwaltung nicht. Getestet in echtem Chromium (Playwright, 280-900 px: Öffnen, ein Raum, aufgeklappt, kein Überlauf, more-info, Esc/Hintergrund/Kreuz, Slug "buro" findet "Büro", Entity-ID, unbekannter Raum, Ersetzen, Live-Update, ohne home-assistant-Element, fremde `ll-custom`-Ereignisse) - nicht an der echten Instanz; ob die Bubble Card `fire-dom-event` durchreicht, ist offen. Lektion: Wenn viele gleichartige Pop-ups Performance kosten, liegt es meist daran, dass ihr Inhalt dauerhaft lebt - ein einziger, erst beim Tippen erzeugter Dialog ist billiger als ein vorgebautes Pop-up je Raum.

**110. Dynamischer Heizungs-Auslöser pro Raum (0.99.0).**
Nutzerwunsch: Der Heizungszeitplan soll an Ereignisse koppelbar sein (Homeoffice per Licht, Schlafzimmer per Person). Vorab bestätigt: Auslöser ERSETZT den Zeitplan, "Person zuhause" = Comfort, nur EIN Auslöser je Raum (entweder oder), Verzögerungen (Einschalten 5 min, Nachlauf 15 min). Neue reine Raum-Felder (`CONF_HEATING_TRIGGER_ENTITY/_PROFILE/_ON_DELAY_MINUTES/_HOLD_MINUTES`, Abschnitt "Heizungs-Zeitplan", Entität in `ROOM_OPTIONAL_ENTITY_KEYS`). `_heating_trigger_engaged()` verfolgt Aktiv-seit/zuletzt-aktiv, plant per `async_call_later` eine Neubewertung zum Ablauf der Verzögerung (der 5-Minuten-Takt wäre zu grob) und bleibt bei unknown/unavailable inaktiv. Rangfolge in `_evaluate()`: Fenster/Sommer > manuelle Übersteuerung > Auslöser > Zeitplan > Schwelle; Anwesenheit stuft Comfort weiter auf Standby. Die Entität wird nur verfolgt, wenn eine Heizung konfiguriert ist (echte Neubewertung, nicht nur Anzeige, vgl. Lektion 96). Nicht über Neustarts wiederhergestellt. Stub-Test (Verzögerung, Nachlauf, Neustart der Verzögerung, unavailable, 0-Werte), nicht an der echten Instanz. Lektion: Eine zeitverzögerte Bedingung braucht einen eigenen Timer zum Ablauf der Verzögerung, sonst wirkt sie nur so genau wie der gröbste vorhandene Takt.

**111. Bubble-Card-Modul `climate_status` kommt mit der Integration, die Einstellungen stehen in "Dashboard-Darstellung" (1.0.0).**
Nutzerwunsch: Die Bubble-Card-Moduleinstellungen sollen zentral per Oberfläche pflegbar sein, und die Integration soll das Modul selbst aktualisieren. Recherche vorab: Bubble Card Tools (Clooos) legt Module als einzelne YAML-Dateien unter `/config/bubble_card/modules` ab (Quelle der Wahrheit nach Migration, Alt-Daten bleiben für Rollback); das Dateiformat ist dasselbe wie beim "Import from YAML" (Schlüssel = Modul-ID, darunter `name`, `version`, `creator`, `supported`, `description`, `code`, `editor`, `is_global`) - vom Nutzer per Screenshot der echten Datei bestätigt. Nicht dokumentiert: ob Bubble Card geänderte Dateien ohne Neuladen übernimmt und ob Bubble Card Tools Fremdschreiben duldet - deshalb ausdrücklich als Test gebaut (Nutzer prüft nach dem Update, ob das Modul im Editor `v3.0` zeigt). Umsetzung: (1) `dashboard.py` mit `build_dashboard_attributes()` (Einstellungen -> fertige CSS-Werte/Schlüsselwörter, ungültige Werte fallen auf Standard/Grenzen, Farbwähler [r,g,b] -> `rgb()`/`rgba()`, nicht gesetzte Farben fehlen komplett) und `install_module_file()` (läuft im Executor; schreibt nur, wenn `bubble_card/modules` existiert und die vorhandene `version:` kleiner ist oder fehlt/unlesbar; sichert die alte Fassung einmalig außerhalb von `modules/`; atomar über `.tmp` + `replace`). Läuft als Hintergrund-Task aus `async_setup`, jeder Fehler nur als Warnung. (2) Neuer Abschnitt `SECTION_DASHBOARD` im globalen Formular (23 Felder: Hintergrund/Balken an/aus, Seiten, zwei Wechselwerte, Maße, 11 optionale Farben mit `ColorRGBSelector`, nur `suggested_value`, Lektion 28) - `SECTION_DASHBOARD` musste in `_flatten_step_data()` (Lektion 49) und in alle drei Übersetzungsdateien (pro Abschnitt, Lektion 55). (3) `DashboardSettingsSensor` (`sensor.smart_climate_darstellung`, Diagnose, Zustand = Modulversion, Attribute = Einstellungen) am globalen Eintrag; `_async_update_listener` sendet bei Änderung `DASHBOARD_SIGNAL` (der globale Eintrag lädt nicht neu). Der Sensor liest `entry.data` direkt (immer aktuell). (4) Modul v3.0 (`bubble/climate_status.yaml`): alle Parameter aus dem Sensor mit den bisherigen v2.6-Werten als Rückfall, ein `Object.keys(d).map(...)`-Block erzeugt die `--sc-*`-Variablen; Balken-Seiten über eine Mask-Funktion mit Slot (gleiche Seite -> Rollladenbalken daneben, `calc(k * var(--sc-bar-thickness))`), Wechselwerte als Auswahl `humidity|co2|dewpoint|off` je Slot (löst auch die Reihenfolge), Sommerbetrieb-Schalter aus dem Attribut `sommerbetrieb_schalter` (global) statt festem Entity-Namen, Sonderfall `--sc-extra-size-flur` entfallen (war identisch). Bewusst nicht einstellbar: Reihenfolge von mehr als zwei Wechselwerten (Animation ist an feste Phasen gebunden), Deckkraft des Hintergrunds, die getönten Zahlenfarben, die Rollladen-Entität (abgeleitet bzw. `cover_entity`, mit der Altlast `climate.buro` -> `cover.rollo_buro`). Tests: Node-Auswertung des Modul-Templates (`new Function` über das YAML-`code`, fünf Szenarien: ohne Sensor, gesetzte Werte, gleiche Seite + Sommer an, ein/kein Wechselwert), Python-Test für Attribute, Version (Label == YAML), Formularfelder == Übersetzungen, Installation (kein Ordner, neu, aktuell, älter + Backup, neuere Nutzerversion, unlesbar); nicht in einer echten Bubble Card gerendert. Lektion: Eine Datei, die ein fremdes System verwaltet, nur nach vorherigem Format-Beleg (hier: echte Datei des Nutzers) und mit Versionsvergleich überschreiben, die alte Fassung sichern und den Mechanismus als Test kennzeichnen; und Einstellungen, die ein Frontend-Modul braucht, als fertige Anzeigewerte in Attributen bereitstellen, damit das Modul keine Umrechnung kennen muss.

**112. Der Raum-Dialog (Lektion 109) wurde nie gezeichnet - er hing im Shadow-DOM von `<home-assistant>` (1.0.1).**
Nutzer-Meldung: Die Tipp-Aktion `fire-dom-event` (an einer Überschrift-Karte) öffnet nichts. Eingrenzung per Browser-Konsole am Rechner: `customElements.get('smart-climate-card')` lieferte die Klasse (Karte geladen), `window.__smartClimateRoomDialog` war `true` (Listener vorhanden, also Version >= 0.98.0), ein von Hand gesendetes `ll-custom` ergab `true` (nicht abgebrochen), aber kein Fenster. Ursache: `openRoomDialog()` hängte das Overlay per `appendChild` an das Element `<home-assistant>`; das ist ein Lit-Element mit eigenem Shadow-DOM ohne `<slot>`, Kinder im Light-DOM werden daher nie gerendert - es gab weder Fehler noch Anzeige. Mein Chromium-Test (Lektion 109) hatte `<home-assistant>` als einfaches Element ohne Shadow-DOM nachgebaut und deshalb grün gemeldet. Fix: Overlay in `document.body`. Folge: `hass-more-info` (Tippen auf eine Bezeichnung) erreicht die Dialogverwaltung von Home Assistant (hängt am `<home-assistant>`-Element) nicht mehr durch Bubbling - der Dialog leitet es per `new CustomEvent("hass-more-info", {detail, bubbles, composed})` an `root` weiter und schließt sich dabei (ob er offen bleiben und darüber liegen könnte, hängt davon ab, wie Home Assistant seine Dialoge zeichnet - nicht geprüft). Test jetzt mit einem `<home-assistant>`, das ein Shadow-DOM ohne Slot hat, dazu Prüfung auf echte Sichtbarkeit (`isVisible()` + `elementFromPoint`); gegen den alten Code getestet: schlägt fehl. Lektion: Ein Test-Double muss die Eigenschaft des Originals nachbilden, auf die der Code sich verlässt (hier: Shadow-DOM ohne Slot) - ein einfaches Platzhalter-Element beweist nur, dass der Code gegen den Platzhalter funktioniert; und bei "kein Fehler, aber nichts zu sehen" zuerst prüfen, ob das Element überhaupt gerendert wird, bevor man Listener und Logik verdächtigt.

**113. Farbeinstellungen der Dashboard-Darstellung entfernt - Modul nutzt feste HA-Theme-Variablen (1.1.0, Modul v3.1).**
Nutzer-Rückfrage zu den elf Farbfeldern (Screenshot): Ein leeres `ColorRGBSelector`-Feld zeigt das schwarze Farbfeld des Browsers, was wie "Schwarz" aussieht, obwohl der Standard gilt; ein Farbrechteck oder Styles lassen sich in HA-Formularen nicht einbauen (Hinweistexte sind gefiltert, Emoji-Quadrate nur grobe Näherung), ein Vorbelegen mit dem Standard würde ihn beim Speichern einfrieren und ist bei Theme-Variablen (`var(--state-climate-heat-color, ...)`) gar nicht als RGB darstellbar. Entscheidung des Nutzers: Farbfelder weglassen, Farben "so weit wie möglich" aus HA-Farben festlegen. Umsetzung: `CONF_DASH_COLOR_*`, `_dash_color_marker`, `_COLOR_ATTRS`/`_css_color` und alle `farbe_*`-Attribute entfernt (strings/de/en je 22 Zeilen), Modul v3.1 setzt `--sc-border-*`, `--sc-temp-*`, `--sc-cover-bar` fest auf `--state-climate-*-color`/`--warning-color`/`--error-color`/`--disabled-color`/`--state-cover-open-color` (Rückfall = bisherige Farbe), die getönten Hintergründe per `color-mix(... 20 %/25 %, transparent)`. Alte gespeicherte Farbwerte bleiben ungelesen in der Konfiguration, keine Migration. Offene Annahme: die Variablen sind im Theme des Nutzers gesetzt (nicht geprüft). Lektion: Ein Eingabefeld, dessen "leer"-Zustand sich im Formular nicht erkennbar darstellen lässt, ist schlechter als keine Einstellung - vor einem Feld prüfen, ob sein Leerzustand für den Nutzer lesbar ist.

**114. Fenster-Button der Bubble-Card rot bei Handlungsbedarf (1.2.0, Modul v3.2).**
Nutzerwunsch: Das vorhandene blaue Fenster-Symbol soll die Lüftungsempfehlung anzeigen (Form offen/zu, rot bei Handlungsbedarf), die Header-Symbole "!"/Dreieck könnten danach weg. Das YAML zeigte: das Symbol ist der 2. Sub-Button der Bubble-Card (`binary_sensor.<raum>_fenster_status_1`), sichtbar nur bei geöffnetem Fenster; Farben je Sub-Button kommen aus dem Nutzer-Modul `subbutton_typfarben`. Umsetzung im Modul: `.bubble-sub-button-N` (N = `climate_status.window_button`, Standard 2) bekommt bei `sensor.<raum>_raumstatus == handlungsbedarf` Fehlerfarbe-Hintergrund und Textfarbe; sonst keine Regel. Die Form (offen/zu) kann das Modul nicht ändern - sie folgt dem Fensterkontakt; damit der Button auch bei geschlossenem Fenster und Empfehlung "Öffnen" erscheint, muss die `visibility` der Karte um eine Oder-Bedingung auf den Raumstatus erweitert werden (README). Gelb/Orange für "Hinweis" entfällt bewusst (Kollision mit dem Lichtsymbol, Nutzer wählte "nur Rot"). Nicht in einer echten Bubble Card geprüft: ob die Klasse `.bubble-sub-button-N` und `!important` gegen `subbutton_typfarben` gewinnen. Lektion: Vor einem Entwurf für "das Symbol im Header" das tatsächliche Dashboard-YAML ansehen - das gemeinte Element war ein Sub-Button der Karte, kein Header-Badge.

**115. Fenster-Button: Raumstatus als Ring (zuerst dunkleres Blau + hellgelbes Symbol, ab 1.2.2/Modul v3.4 nur noch Ring).**
Nutzer: Der rote Fenster-Button bei Handlungsbedarf funktionierte (zuerst über sein Modul `subbutton_typfarben`); für "Hinweis" sollte das Symbol anders gefärbt werden. Kontrastrechnung gegen sein echtes Blau (`#1E88E5`, aus seinem Modul, weißes Symbol 3,7:1): Warnfarbe `#FFA600` nur 1,9:1, Amber 2,3:1, Hellgelb `#FFEB3B` 3,0:1; erst dunkleres Blau `#1565C0` + Hellgelb erreicht 4,7:1 (Vorschaubild mit allen Varianten, Nutzer wählte Variante E). Umsetzung in `climate_status`: bei `hinweis` Fläche `#1565C0` und Symbol `#FFEB3B`, bei `handlungsbedarf` Fläche `#E53935` (wie in seinem Modul) und weißes Symbol, sonst keine Regel; feste Hex-Werte, passend zur festen Palette seines Moduls. Wichtig: Sein Modul setzt die Farben mit `!important` über `.bubble-sub-button-N.background-on`; damit meine Regel gewinnt, verwendet sie die Button-Klasse dreifach (`.bN.bN.bN`, auch mit `.background-on`-Varianten) - höhere Spezifität statt Modulreihenfolge. Sein Modul bestimmt die Farbe nach Entity-ID-Muster (`fenster` -> Blau) und ermittelt die Entität je Button aus `this.config.sub_button` (main + bottom) - die Zuordnung folgt also der Entität, nur der CSS-Selektor braucht die Nummer. Das bestätigt, dass `this.config.sub_button` in Vorlagen verfügbar ist; die Button-Position wird deshalb automatisch gefunden: `entitaeten.fenster` des Raum-Binärsensors wird in `main` + `bottom` gesucht (Index + 1 = Klassennummer, gleiche Zählung wie in seinem Modul); `climate_status.window_button` ist nur noch Rückfall, der Standardwert 2 entfiel - ohne Fenster-Entität oder Treffer und ohne `window_button` gibt es keine Regel (sonst würde in Räumen ohne Fenster, die Status `hinweis` haben, ein fremder Button gefärbt). Node-Test `test-winbtn.js` mit neun Fällen (Position 1/2, bottom, ok, ohne Fenster, Rückfall, Auto schlägt `window_button`, keine Config). Nicht in einer echten Bubble Card geprüft (Node-Test des Templates). Lektion: Eine Farbregel, die mit einem fremden Modul `!important` konkurriert, über Spezifität (nicht Reihenfolge) absichern; und vor Farbvorschlägen den Kontrast gegen die tatsächlichen Hex-Werte rechnen, nicht gegen eine Schätzung aus dem Screenshot.

Nachtrag (1.2.2, Modul v3.4): Der Nutzer wollte den Fensterzustand (blau offen, nicht blau zu) behalten und den Raumstatus zusätzlich über den äußeren Rand zeigen, ohne dass das Symbol größer wird. Vorschauen in Chromium (sechs Ringvarianten, fünf Verläufe; auf Blau mischen sich Orange/Rot bei Verläufen zu Oliv/Violett, bei Grau nicht) - Wahl: Variante A, 3-px-Ring nach innen. Umsetzung: `box-shadow: inset 0 0 0 3px <Farbe> !important` (Hinweis `var(--warning-color, #FFA600)`, Handlungsbedarf `#E53935`), kein Eingriff in Fläche oder Symbolfarbe, die Größe ändert sich nicht (box-shadow wirkt nicht aufs Layout; inset wird auch von einem `overflow: hidden` des Containers nicht angeschnitten). Die Regel `background-color` (dunkleres Blau/Rot) und die Symbolfarbe aus v3.3 entfielen; die Positionssuche und die dreifache Klasse bleiben. Der Eintrag `subbutton2` mit Rot-Bedingung im Nutzer-Modul ist damit nicht mehr nötig. Test `test-winbtn.js` angepasst (Ring statt Fläche). Nicht in einer echten Bubble Card geprüft. Lektion: Beim Wechsel der Darstellung (Fläche -> Ring) die in der Vorrunde eingeführten Regeln vollständig entfernen, nicht nur ergänzen - sonst überlagern sich alte und neue Signale.

**116. Raum-Dialog der JS-Karte im Home-Assistant-Stil, kompakt, nicht einklappbar (1.3.0).**
Nutzer (Screenshots des funktionierenden Dialogs): Der Inhalt ließ sich einklappen (Pfeil an der Raumüberschrift), was in einem Einzelraum-Dialog sinnlos ist, und das Design sollte mehr nach Home Assistant aussehen. Vorschlag mit Bildvorschau (Chromium, ohne Code): ein Rahmen statt vier, Abschnitte mit kleinen Überschriften, Zeilen (Symbol, Name, Zweitzeile, Wert) statt Tabellen, Status als Chip, Normalbereich als Balken, MDI-Symbole statt Emoji. Der Nutzer fragte, ob es auf eine iPhone-Seite ohne Scrollen passt: die erste Vorschau (440 px breit, ca. 1050 px hoch) nicht, eine kompakte Fassung (393 pt, ca. 630 pt) ja - gemessen im Chromium-Test (Panel-Höhe 619-666 px bei 393 px). Umfang auf Nutzerwunsch: **nur der Dialog** (`compact_room`), die normale Raumansicht bleibt bei den Tabellen. Umsetzung: `crCompactRoom(ctx)` (Modulfunktion in `smart-climate-card.js`) baut die Ansicht aus denselben in `_render()` berechneten Werten (`reasonSentence(code, isOpen, withLabel)` liefert den Begründungstext ohne Label, `absOpenGate` wurde aus dem Zeilen-Block herausgezogen); die Raumschleife verzweigt bei `compact` (`entries.push` + `continue`) und erzeugt kein `<details class="room">` mehr. Fenster offen = `--info-color`, zu = grau; Empfehlung/Messwerte nach `highlightClass` (grün/orange/rot, sonst grün im Normalbereich); Geräte laufend = blau, Heizung nach Modus (Komfort/Nacht/Gebäudeschutz/Standby); Wassertank nur als "Tank voll" im Zweittext des Luftentfeuchters (bisher eigene Zeile); Benachrichtigungen als `details.cr-notify` mit demselben `data-notify-room`-Zustand wie die normale Karte; Begründung auf zwei Zeilen gekürzt, Tippen klappt auf (`data-cell`, `_expandedCells`). Dialog: Kreuz absolut oben rechts statt eigener Leiste (spart eine Zeile), nur der innere Bereich scrollt, Radius 24 px. Ein Balken zeigt nur den Bereich, wenn Schwellen numerisch sind (konfigurierter Sensor ohne Wert -> "–", kein "NaN"; im ersten Entwurf fiel das erst im Screenshot auf). Test `test-compact.js` (Chromium, 120 Prüfungen: Breiten 280-900 px, kein Einklappen, Abschnitte/Balken/Chip, Benachrichtigungen auf/zu und Zustand überlebt Neuzeichnen, Begründung aufklappen, more-info schließt Dialog, Raum ohne Fenster/Geräte, Fenster zu + Gerät läuft + Tank voll, CO2 mit/ohne Wert, Regression der normalen Karte); `ha-icon` ist im Test ein Platzhalter-Kreis (die echten MDI-Symbole werden nur in Home Assistant gezeichnet - Aussehen der Symbole nicht gesehen). Testfalle: Playwright wandelt `undefined` in verschachtelten Objekten zu `null` - ein Attribut, das fehlen soll, in der Seite per `delete` entfernen, sonst gilt `has(attrs, key)` weiter. Lektion: Eine Layout-Vorschau auf Wunsch immer auch in der echten Zielbreite und -höhe messen (393 pt, ca. 700 pt nutzbar), nicht nur "sieht gut aus" - die erste, hübschere Fassung passte nicht auf den Bildschirm.

**117. Raum-Dialog als Bottom-Sheet: Dashboard-Farbe, Scroll-Sperre, Wegwischen (1.3.1).**
Nutzerfragen (Screenshots): Das Popup hatte einen anderen Farbton als das Dashboard, die Hauptseite scrollte beim Wischen mit, und es sollte mehr wie ein Bubble-Card-Popup wirken, inkl. Wegwischen. Ursachen: Das Panel nutzte `--ha-card-background` (Kartenfarbe) statt `--primary-background-color`; der Dialog sperrte die Seite nicht. Umsetzung nur im Dialog der Karte: Panel in `--primary-background-color`, Hintergrund `blur(6px)` + 40 % Abdunklung, Bottom-Sheet (unten angedockt, oben rund, Griff, Slide-up; ab 700 px mittig), `overflow: hidden` auf `html`/`body` solange offen (beim Schließen auf den alten Wert zurück), `overscroll-behavior: contain`, `touchmove` außerhalb des Panels abgefangen. Wegwischen per Touch-Ereignissen: am Griff/Kreuz immer, im Inhalt nur bei `scrollTop === 0`; über 110 px oder schnell (>40 px in <250 ms) schließt, sonst Rückfederung. Test `test-swipe.js` (Chromium mit Touch, 320/393/900 px). Nicht an der echten Instanz/Bubble Card geprüft. Lektion: Wer einen Dialog selbst in `body` hängt, muss Seiten-Scrollen und Gesten selbst sperren/behandeln, das nimmt kein Framework ab.

**118. Raum-Dialog immer unten anliegend, Scroll-Sperre auf Dokumentebene, Fenster-Ring 5 px (1.3.2, Modul v3.5).**
Nutzer (Screenshot): Der Dialog schwebte mit Rand und ohne Griff - der Screenshot zeigte noch 1.3.0, die Integration war nicht auf 1.3.1 aktualisiert (Hinweis: nach dem HACS-Update HA neu starten und die App beenden; die Versionsanzeige der Karte verrät den Stand). Davor hatte der Nutzer gemeldet, dass unter dem Dialog weiter gescrollt werden kann und das Popup auch auf breiten Schirmen unten anliegen soll. Ursachen im Code (1.3.1): Bottom-Sheet nur unter 700 px, darüber mittig (meine Annahme, falsch); `overflow: hidden` auf `html`/`body` erreicht Home Assistants inneren Scroll-Container nicht. Fix: die Mittig-Variante entfällt, das Panel liegt auf jeder Breite unten an (max. 600 px, horizontal zentriert); solange der Dialog offen ist, fangen Dokument-Listener `wheel`/`touchstart`/`touchmove` (capture, nicht passiv) ab - erlaubt nur im Inhalt des Dialogs, solange dort in die Richtung noch gescrollt werden kann (`canScroll`), sonst `preventDefault`; beim Schließen werden sie wieder entfernt. Zusätzlich Modul `climate_status` v3.5: der Raumstatus-Ring am Fenster-Button ist 5 statt 3 px breit (`box-shadow: inset 0 0 0 5px`, Größe unverändert), Test `test-winbtn.js`/`test_dashboard.py` angepasst. Test `test-swipe.js` (Mausrad und Touch auf dem Overlay werden abgefangen, Panel unten bei 320/393/900/1200 px, Wegwischen). Nicht an der echten Instanz geprüft. Lektion: Ein Screenshot sagt nicht, welche Version er zeigt - vor der Fehlersuche den installierten Stand klären; und `overflow` auf `body` sperrt in Home Assistant die Seite nicht, weil dort ein innerer Container scrollt.

**119. Fenster-Signal der Bubble-Card als Dropdown mit zwölf Varianten (1.4.0, Modul v3.6).**
Nutzer wählte nach einer Vorschau mit allen Varianten "J" (dünner Ring + Innenschein) und wollte die Auswahl als Dropdown in den Integrationseinstellungen. Umsetzung: zwei globale Felder im Abschnitt "Dashboard-Darstellung" (`dash_window_signal`: Aus/A-K, Standard `j`; `dash_window_ring_width`: 1-5 px, Standard 2), als Attribute `fenster_signal`/`fenster_signal_breite` am Darstellungs-Sensor; das Modul baut daraus je Variante `box-shadow` (A-H, J) bzw. `background-image` (I, K), Farben fest (Hinweis `--warning-color`, Handlungsbedarf `#E53935`); die dreifache Klasse gegen `subbutton_typfarben` bleibt. Der bisherige 5-px-Ring (A mit 5 px) ist nicht mehr Standard, per A + Ringbreite 5 wählbar. Nicht in einer echten Bubble Card geprüft; Verläufe (I, K) überschreiben das Hintergrundbild des Buttons, außen liegende Varianten können vom Container abgeschnitten werden. Lektion: Gibt es mehrere gleichwertige Darstellungen und kann der Nutzer sie nur real beurteilen, lieber eine Auswahl mit Vorschau-Namen anbieten als eine Variante fest zu verdrahten; Einstellung und Modulversion gemeinsam anheben.

**120. Anzeigedauern statt Wechselintervall, relative Luftfeuchtigkeit als Wechselwert (1.5.0, Modul v3.7).**
Nutzer (Screenshots der Wechselwert-Auswahl): relative Luftfeuchtigkeit soll in die Liste, und "Wechselintervall" war unklar - gewünscht sind getrennte Anzeigedauern. Das alte Feld war die Gesamtdauer eines Durchlaufs, die Anteile (Temperatur ca. 65 %) steckten fest in den Keyframes. Umsetzung: `dash_temp_time` (1-30 s, Standard 8) und `dash_extra_time` (1-15 s, Standard 2, gilt für beide Wechselwerte); `dash_cycle` entfällt (gespeicherter Wert bleibt ungelesen). Das Modul erzeugt die Keyframes jetzt per JS aus den Attributen `anzeigedauer_temperatur`/`anzeigedauer_wechselwerte` und setzt `--sc-cycle` je Karte aus Temperatur + Anzahl Wechselwerte x Dauer (bei einem Wechselwert kürzer, Anzeigedauern bleiben gleich). Neuer Wechselwert `relative` (Text "xx %", rot/hot über der Feuchte-Öffnen-Schwelle). Lektion: Feste Prozentanteile in Keyframes lassen sich nicht über eine einzige Dauer einstellen - bei einstellbaren Anteilen die Keyframes aus Sekundenwerten erzeugen.

**121. Fenster-Signal: Balken-Varianten L/M/N (1.6.0, Modul v3.8).**
Nutzerwunsch: Varianten im Schema der Heizungs-/Rollladenbalken, also Balken links/rechts im Fenster-Rechteck. Meine erste Warnung, die Balken würden an den runden Ecken anders auslaufen als im Raumrahmen, war falsch: Ein Streifen als `background-image` (`linear-gradient(c, c) left top / Wpx 100% no-repeat`) wird wie bei den Raum-Balken von der Rundung beschnitten (Innenkante gerade). Umsetzung: L (links), M (rechts), N (beide) im Dropdown, Breite aus dem Feld "Ring-/Balkenbreite" (vorher "Ringbreite"); sie nutzen wie I/K das Hintergrundbild, liegen also nur über der Fensterfläche. Nur Status, keine Füllhöhe. Lektion: Eine Einschränkung nicht behaupten, bevor man sie gegen die vorhandene Lösung (hier: Maske im Raumrahmen) gedacht hat - der Nutzer fragte zu Recht nach.

**122. Balken-Varianten L/M/N funktionierten nicht - ungültiges CSS (1.6.1, Modul v3.9).**
Nutzer: "die balken funktionieren nicht". Ursache: In 1.6.0 stand die Kurzschreibweise `linear-gradient(...) left top / 3px 100% no-repeat` in der Eigenschaft `background-image`; dort sind nur Bilder erlaubt, der Browser verwarf die ganze Regel. Fix: `background-image` nur mit dem Verlauf, Position/Größe/Wiederholung als eigene Eigenschaften (`background-position`, `background-size`, `background-repeat`, alle `!important`) - keine Kurzschreibweise `background:`, die die Fensterfläche (background-color) zurücksetzen würde. Mein Node-Test hatte nur den ausgegebenen Text verglichen, nicht die CSS-Gültigkeit - jetzt zusätzlich Prüfung der Eigenschaftswerte (nur ein Bild in `background-image`). Lektion: Ein Test, der erzeugten CSS-Text mit einem erwarteten Text vergleicht, beweist nicht, dass das CSS gültig ist - Eigenschaften und Werte gegen die Syntax prüfen (idealerweise in einem echten Browser per `CSS.supports`/`getComputedStyle`).

**123. Fenster-Signal: Hälften/Balken/Ecke, zwei Abschnitte und Vorschaubilder im Einstellungsdialog (1.7.0, Modul v4.0).**
Nutzerwunsch: weitere Darstellungen, u. a. "obere Hälfte eingefärbt", dazu eine Vorschau direkt beim Dropdown und eine klare Trennung, was zur Bubble Card und was zum Fenster-Button gehört. Ein Link/neuer Tab wurde verworfen (iPhone-Companion-App, Gefahr, den Dialog zu verlassen); Bilder in der Auswahlliste selbst sind in Home Assistant nicht möglich. Umsetzung: neue Varianten O (obere Hälfte), P (untere), Q (linke), R (rechte), S/T (Balken oben/unten, Breite = "Ring-/Balkenbreite"), U (Ecke oben rechts), alle deckend per `background-image` + `-position` + `-size` + `-repeat` einzeln (Lektion 122); Abschnitt aufgeteilt in `dashboard` ("Dashboard: Bubble-Card") und neu `dashboard_button` ("Dashboard: Fenster-Button") - `SECTION_DASHBOARD_BUTTON` in `_flatten_step_data()` (Lektion 49) und in alle drei Übersetzungsdateien (Lektion 55); gespeicherte Werte unverändert. Vorschaubilder `www/fenster-signal.png` (Varianten A-U mit Buchstaben, Hinweis-Farbe) und `www/bubble-card-vorschau.png` (schematisch, ausdrücklich kein Screenshot) werden als statische Pfade `/ha_smart_ventilation/<name>` ausgeliefert und per Markdown-Bild in der Abschnittsbeschreibung eingebunden. Offen/ungeprüft: ob Home Assistant Bilder in Abschnittsbeschreibungen im Options-Flow darstellt (insbesondere in der iOS-App); wenn nicht, Bilder und Beschreibung wieder entfernen und die Vorschau in der README lassen. Lektion: Eine Vorschau im Einstellungsdialog ist nur als Text oder Markdown-Bild in Beschreibungen möglich; bevor man davon abhängt, am echten Gerät prüfen, ob sie gerendert wird.

**124. Fenster-Signal: Variante V (Balken an allen vier Seiten) und Breite bis 12 px (1.8.0, Modul v4.1).**
Nutzerwunsch: Balken an allen vier Seiten als weitere Variante, und 5 px als Maximum der "Ring-/Balkenbreite" sei zu wenig. Umsetzung: V = vier Streifen als `background-image` mit einzelnen `-position`/`-size`/`-repeat`-Eigenschaften (Lektion 122); Maximum 1-12 px im Formular (`_dash_number`) UND in `build_dashboard_attributes` (`_num`-Begrenzung) - beide Stellen gemeinsam anheben, sonst wird ein höherer Formularwert still gekappt. Hinweistexte (strings/de/en), README, Vorschaubild (22 Varianten) nachgezogen. Der Chromium-Test zählt die Verläufe je Variante (V = 4). Bei 12 px verdecken vier Balken einen großen Teil der Fensterfläche (gewollt). Offen: ob die Vorschaubilder im Einstellungsdialog auf dem iPhone erscheinen; sonst aus den Beschreibungen entfernen und nur in der README lassen. Lektion: Wird ein Wertebereich im Formular geändert, alle Stellen suchen, die ihn erneut begrenzen (Backend-Clamp, Hinweistext, README).

**125. Markdown-Bilder in Abschnittsbeschreibungen werden nicht dargestellt - Vorschaubilder wieder entfernt (1.8.1).**
Nutzer (Screenshot, iPhone und PC): In "Dashboard: Bubble-Card" erscheint statt des Bildes der Rohtext `![Vorschau ...](/ha_smart_ventilation/...png)`. Die Beschreibungen der Config-/Options-Flow-Abschnitte (`sections.<name>.description`) rendern kein Markdown-Bild. Fix: Bild-Markdown aus strings/de/en entfernt, die statische Auslieferung der PNGs (`PREVIEW_IMAGES`) entfernt, die Bilder bleiben in `www/` und werden in der README genannt. Lektion 123 hatte das als offen markiert - Annahmen über das Rendering von Flow-Beschreibungen vor dem Einbau am echten Gerät prüfen (einmalige Test-Version) statt gleich mehrere Dateien darauf aufzubauen.

**126. Freie-Tage-Sensor für die Heizung: Comfort-Verbot wie die Anwesenheit (1.9.0).**
Nutzerwunsch: Ein Arbeitstag-/Ferien-Binärsensor in den globalen Einstellungen, mit wählbarem Zustand (an oder aus = frei), damit bestimmte Räume statt Comfort nur Standby heizen; pro Raum wählbar, ob der Sensor berücksichtigt wird. Vorab bestätigt: nur Comfort -> Standby (Nacht/Standby/Gebäudeschutz unverändert, manuelle Übersteuerung bleibt), Zustand global, unbekannt/nicht verfügbar = normal heizen, gilt auch für Zeitplan und Auslöser. Neue Felder: global `heating_free_day_entity` (binary_sensor/input_boolean/schedule), `heating_free_day_state` (on/off, Standard on), `heating_free_day_enabled` (Standard aus); Raum `heating_free_day_enabled` (Tri-State, leer = global, mit "Aktuell global"-Platzhalter - Eintrag in `_room_override_placeholders()` UND in der Tri-State-Umwandlung `"true"/"false"` -> bool, Lektion 38). `_is_heating_free_day()` wird in `_evaluate()` direkt NACH der Anwesenheit angewandt (`heating_free_day_blocked_comfort`); ist Comfort schon durch die Anwesenheit herabgestuft, bleibt deren Grund-Text. Neuer Grund "pausiert: freier Tag (kein Comfort)" und Attribut `heizung_freier_tag`; die Karte braucht nichts (zeigt `heizung_grund`). Der Sensor wird nicht gesondert verfolgt - die Wirkung folgt der nächsten Neubewertung (5-Minuten-Tick), freie Tage ändern sich selten. Tests: Stub-Test der Entscheidung (11 Fälle inkl. Arbeitstag-Sensor, unavailable, fehlende Entität, Raum-Override), Form-Builder mit gestubbten HA-Modulen (Felder in beiden Formularen), Strings-Parität. Offen (Nutzerbeobachtung): Fenster offen und Sommerbetrieb könnten bei KNX-Heizungen direkt auf KNX-Ebene gesteuert werden (Frostschutz bei offenem Fenster, Heizung aus im Sommer) statt in dieser Integration - noch nicht entschieden, kein Umbau. Lektion: Ein neues Tri-State-Raumfeld braucht vier Stellen (Formularfeld, Platzhalter-Liste, String-Umwandlung, Übersetzungen) - bei einem neuen Feld alle Verwender des Vorbilds (`CONF_HEATING_SCHEDULE_ENABLED`) per `grep` abklappern.

**127. Heizungs- und Rollladenbalken: Ecken einbeziehen (1.10.0, Modul v4.2).**
Nutzer (Screenshot): Der Ventilbalken ist bei kleinen Werten kaum erkennbar, weil die Füllung anteilig über die ganze Kachelhöhe läuft und bei wenig Öffnung komplett in der unteren Rundung liegt. Gewünscht: Sobald das Ventil offen ist, ist die Rundung unten dunkel, der Wert füllt danach die gerade Kante, bei 100 % bis ganz oben; später auch für den Rollladenbalken (von oben). Standard aus (Nutzerwunsch). Neue globale Felder: `dash_heat_corners`, `dash_cover_corners` (Standard aus), `dash_heat_radius` (px, Standard 14, 0-40, gilt für beide). Der Eckenradius lässt sich im Modul nicht auslesen (die Kachel erbt `border-radius`), daher eine Einstellung. Technik: statt `p%` steht der Stopp im Verlauf als `calc(R + (100% - 2R) * v/100)` (R = Radius + 2 px Außenabstand des Pseudo-Elements), 100 % und 0 % als feste Werte; Verlaufsstopps dürfen `calc` mit Prozent und Länge mischen. Ohne den neuen Schalter bleibt der alte Verlauf identisch (inkl. Minimum 8 % beim Heizen). Test `test-corners.js` in echtem Chromium (Pixel-Proben am Streifen bei Ventil zu/0/1/50/100 %, ohne `command_value`, alter Stand ohne Attribut, Rollladen offen/99/50/zu); die ersten Rollladen-Erwartungen lagen genau auf der Grenze (Probe y=40, Grenze y=40) - Probepunkte immer klar neben die erwartete Grenze setzen. Nicht in einer echten Bubble Card geprüft. Lektion: Prozentangaben in Verläufen beziehen sich auf die ganze Box inklusive der Rundungen - soll ein Wert nur auf die gerade Strecke wirken, braucht es calc mit dem Radius.

**128. Ferien-/Werktagssensor war verkehrt herum gebaut, Auslöser-Feld ohne Bereichsfilter, Anwesenheit zeigte alle device_tracker (1.11.0).**
Nutzer: Der Sensor aus 1.9.0 sollte bei Ferien = an Comfort normal lassen und bei Ferien = aus nur Standby heizen (Werktag-Sensor umgekehrt); ich hatte "Sensorzustand = freier Tag -> Comfort sperren" gebaut. Fix: `_is_heating_comfort_blocked_by_sensor()` sperrt Comfort, wenn der Zustand vom "Comfort erlaubt"-Wert (`heating_free_day_state`, Schlüssel unverändert) abweicht; unbekannt/fehlend bleibt permissiv. Gespeicherte Werte werden dadurch umgekehrt gelesen (README/Labels nennen es), Attribut jetzt `heizung_comfort_gesperrt`. Außerdem: Auslöser-Entität bekommt einen Bereichsfilter (`TRIGGER_AREA_DOMAINS`, Personen immer zusätzlich wählbar, gespeicherter Wert immer enthalten, Lektion 9/26), `device_tracker` entfällt als Auslöser-Domain; Anwesenheitsfelder (Heizung und Push-Ziele) nur noch `person`, gespeicherte device_tracker bleiben gültig (Lektion 36). Lektion: Bei einer Sensor-Richtung ("an = ...") die Nutzerformulierung als Wahrheitstabelle (Ferien 1/0, Werktag 1/0) vorab bestätigen lassen; und ein Filter, der für ein Feld gelten soll, bei allen strukturell gleichen Feldern desselben Formulars prüfen.

**129. Eigener Raum-Dialog ersetzt das more-info der Raum-Sensoren; Heizung mit "seit wann" (1.12.0).**
Nutzerfrage: Warum steht eine Heizung gerade auf Standby und seit wann; in der Bubble Card (Climate-Kachel, Tipp öffnet das Thermostat-Fenster der KNX-Entität) soll das per Tipp sichtbar sein. Das Standard-Fenster einer fremden Entität ist nicht erweiterbar. Lösung: Die Karte (global als Lovelace-Ressource geladen) fängt `hass-more-info` in der Capture-Phase am Fenster ab (`scInterceptMoreInfo`): gilt es einem Binärsensor mit Attributen `raum` und `integration_version`, öffnet sie den Raum-Dialog und unterdrückt das Standard-Fenster; Ereignisse mit `detail.scBypass` oder aus dem Dialog selbst gehen durch (Link "Standardansicht", Bezeichnungen im Dialog, Fallback-Knopf). Die Bubble-Kachel behält `climate.<raum>` als Hauptentität (Temperatur, `climate_status`-Modul) und bekommt nur `tap_action: more-info` mit `entity: binary_sensor.<raum>_lueftungsempfehlung`. Der Dialog bettet Home Assistants Thermostat-Karte über `loadCardHelpers().createCardElement` ein (Features `climate-hvac-modes`/`climate-preset-modes` mit den Listen der Entität; bei Fehler ein Knopf zum Standard-Fenster) - ich hatte zuerst empfohlen, den runden Regler nicht einzubetten, das war zu pauschal, die Thermostat-Karte ist ein öffentlicher Kartentyp. Backend: `heizung_soll_modus` (gewollter Modus, nicht Gerätezustand), `heizung_modus_seit` (Wechsel des gewollten Modus, in `_evaluate()` nach der Übersteuerungs-Auflösung; bei Übersteuerung bleibt der letzte Wert; RestoreEntity) und `heizung_verhindert` (`anwesenheit`/`ferien`). Karte: `heatingInfo()` für die Heizungszeile im Dialog und die Spalte "Status/Grund". Nicht an der echten Instanz geprüft: ob die Bubble Card bei `more-info` mit fremder Entität dasselbe Ereignis auslöst (sonst Sub-Button mit unserem Sensor), und die Feature-Syntax der Thermostat-Karte in der installierten HA-Version. `test-room-dialog.js` (alt) sucht noch `h3` und ist seit 1.3.0 veraltet; maßgeblich sind `test-compact.js`, `test-swipe.js`, `test-heatinfo.js`. Lektion: Wo ein fremdes Fenster nicht erweiterbar ist, kann man das auslösende Standard-Ereignis abfangen - dann braucht es einen definierten Durchgang (hier `scBypass`), sonst sperrt man sich selbst aus dem Original aus; und eine eigene Zeitangabe ("seit") gehört zum gewollten Zustand, nicht zum live gelesenen Gerätezustand.

**130. Eingebettete Thermostat-Karte blieb im Dialog leer - eigene Bedienelemente (1.12.1).**
Nutzer (Screenshot): Der Raum-Dialog zeigte statt des Thermostats nur einen leeren, ca. 390 pt hohen Kartenrahmen (Name + Menü, kein Regler), und "Standardansicht"/Kreuz lagen verdeckt dahinter. Ursache der leeren Karte nicht geklärt (mein Test hatte `createCardElement` durch einen Platzhalter ersetzt, Lektion 112 in neuer Form). Fix: die Karte entfällt, `scBuildThermostat()` baut Ist-Temperatur/Zustand, Sollwert mit -/+ (Schritt/Min/Max der Entität, Entprellung 700 ms, sofortige Anzeige), Chips für `hvac_modes`/`preset_modes` und ruft die climate-Dienste über `root.hass.callService`; ohne Heizung kein Block, bei "unavailable" nur ein Hinweis. Kopfzeile (Standardansicht/Kreuz) ist eine eigene Zeile unter dem Griff statt eines absolut positionierten Overlays. Test `test-heatinfo.js` (Dienstaufrufe gegen `callService`-Attrappe, Kappung, Debounce, Kreuz per `elementFromPoint` klickbar), `test-thermo-layout.js` (Überlauf 280-900 px + Screenshot). Lektion: Eine fremde Komponente, die man nur im Test durch einen Platzhalter ersetzt hat, ist ungeprüft - lieber selbst bauen, was man testen kann, oder an der echten Instanz einmal vorab prüfen; und Overlay-Bedienelemente (Kreuz) nie absolut über scrollenden Inhalt legen.

**131. Nutzungserkennung: lernende Heizzeiten aus Licht und Personen, bewusst einfache Statistik statt Machine Learning (1.13.0).**
Nutzerfrage: ob sich Machine Learning für Presets/Temperaturen je Raumtyp und eine automatische Nutzungserkennung (Kinderzimmer nicht heizen, während niemand da ist) integrieren lässt. Empfehlung des Assistenten: echtes ML ist überdimensioniert (Datenmenge, Hardware, Nachvollziehbarkeit bei einer Heizung); drei Stufen (1 Raumtyp-Vorbelegung, 2 gelernte Nutzung, 3 ML). Der Nutzer wählte Stufe 2 mit Licht plus Personen-Anwesenheit (Präsenzsensoren später); Stufe 1 (Raumtyp) ist NICHT umgesetzt. Vorab bestätigt (Zusammenfassung vor der Umsetzung): Nacht-Profil des Zeitplans bleibt bestehen, Ferientage zählen wie Wochenende, Vorschlagsmodus als Standard.
Umsetzung: `learning.py` (reine Auswertung ohne HA-Abhängigkeit, daher einzeln testbar): je Tag ein 24-Zeichen-String ("1" genutzt, "0" beobachtet/nicht genutzt, "-" nicht beobachtet) plus Tagestyp "wd"/"we"; "1" bleibt innerhalb einer Stunde bestehen; Auswertung je Tagestyp und Stunde mit Schwelle (global 40 %), Mindest-Lernzeit (14 Tage gesamt) und mindestens 2 Vergleichstagen der Stunde, sonst `None` (Rückfall auf Zeitplan/Schwelle). Rückwirkendes Laden aus dem Recorder (`backfill_days`, 10-Minuten-Abtastung über 28 Tage, Personen als "home" gewertet, wenn unbekannt; Stunden vor dem ersten bekannten Signalzustand bleiben "-"; überschreibt keine live beobachteten Stunden) läuft im Hintergrund, solange weniger als 14 Tage vorliegen. Persistenz im eigenen `Store` je Raum (`.storage`, verzögert gespeichert), nicht in Attributen. Beobachtung in `_evaluate()` (`_observe_usage()`, Signale und Personen werden dafür verfolgt); das Gelernte ist in der Heizungs-Kaskade zwischen Auslöser und Zeitplan eingehängt (`_get_learned_heating_mode()`), Anwesenheit/Ferien-Sensor stufen Comfort danach wie bisher herab. Felder: Raum `usage_entities` (Mehrfachauswahl, Bereichsfilter, in `ROOM_OPTIONAL_ENTITY_KEYS`), `usage_learning_enabled` (Tri-State, global Boolean); nur global `usage_threshold_percent`, `usage_min_days`. Dienst `reset_usage_learning`. Karte: `heatingInfo().learned` (Raum-Dialog und Geräte-Tabelle). Tests (Scratchpad): `test_learning.py` (Lernen, Backfill, Merge, Prune), `test_usage_logic.py` (Methoden per ast gegen Stubs: Beobachtung, Schalter, Nacht-Vorrang, Tagestyp). Nicht an der echten Instanz geprüft: Recorder-Nachladen (Signatur nur nach HA 2024.3), und ob ein geleertes Mehrfach-Entity-Feld als fehlender Schlüssel ankommt (durch `ROOM_OPTIONAL_ENTITY_KEYS` abgesichert). Offen: Vorheizen anhand gelernter Aufheizdauer, Raumtyp-Vorbelegung (Stufe 1), Präsenzsensoren als eigene Signalart. Lektion: Eine als "Machine Learning" angefragte Funktion ist oft mit einer transparenten Zähl-Statistik (je Tagestyp und Stunde) vollständig erfüllt - sie lässt sich gegen ein Szenario testen, im Dashboard erklären ("7 von 10 Werktagen") und ohne Trainingsphase betreiben; und ein neuer Entscheidungs-Zweig in einer Kaskade braucht Vorrang-Regeln, die vorab mit dem Nutzer besprochen sind (hier: Nacht-Profil, Ferientage).

**132. Raumtypen mit anpassbarer Vorbelegung der Heizungswerte (1.14.0).**
Nutzer wählte nach Lektion 131 Stufe 1 (Raumtyp-Vorbelegung) und wollte die Werte in den globalen Einstellungen anpassen können. Vorab bestätigt (zwei Zusammenfassungen): sechs Typen (Wohnzimmer, Schlafzimmer, Kinderzimmer, Büro, Küche, Bad), vorbelegt werden nur Comfort-/Standby-/Nacht-Temperatur und die sechs Zeitplan-Startzeiten, Rangfolge Raum-Override > Raumtyp > global > Standard, Typ-Anpassungen bleiben bei Updates der Richtwerte erhalten. Umsetzung: `ROOM_TYPE_DEFAULTS` (Richtwerte) und `room_type_value(profiles, typ, key)` in `const.py` (gemeinsam von Entscheidungslogik und Formular genutzt); `_effective()` bekommt die Raumtyp-Ebene zwischen Raum-Override und global, nur für die neun Schlüssel in `ROOM_TYPE_KEYS`. Wichtig: Mit gesetztem Raumtyp sind die Startzeiten VOLLSTÄNDIG die des Typs - ein vom Typ nicht genanntes Profil heißt "nicht genutzt" und fällt nicht auf globale Startzeiten durch (sonst würden z. B. die globalen Comfort-Zeiten in ein Büro-Profil ohne Wochenend-Comfort hineinwirken). Anpassungen liegen im globalen Eintrag unter `room_type_profiles` ({Typ: {Schlüssel: Wert}}, nur Abweichungen; ein leerer String bei einer Startzeit = "Profil nicht genutzt"). Bedienung: 6 Typen x 9 Werte wären 54 Felder, daher im globalen Formular ein Abschnitt "Raumtypen" mit Dropdown "Raumtyp bearbeiten" (nicht gespeichert, `CONF_ROOM_TYPE_EDIT`); nach dem Speichern öffnet `async_step_room_type()` ein Folgeformular nur für diesen Typ, vorbelegt über `suggested_value` (nie `default`, Lektion 28), Speichern vergleicht gegen den Standard des Typs und speichert nur Abweichungen (sonst würde unverändertes Speichern jeden Wert einfrieren, Lektion 14), Checkbox setzt den Typ zurück. Stolperstein: Das globale Speichern ersetzt `data` komplett - `room_type_profiles` steht in keinem Formularfeld und muss daher explizit aus `current` übernommen werden (sonst gingen alle Anpassungen bei jedem globalen Speichern verloren); neuer Abschnitt in `_flatten_step_data()` (Lektion 49) und Strings pro Abschnitt/Schritt (Lektion 55). Raum-Feld `room_type` (SelectSelector, Option "none" = kein Typ, in `ROOM_OPTIONAL_ENTITY_KEYS` gegen Wiederkehr eines geleerten Werts, Lektion 27/28); der "Aktuell global"-Hinweis zeigt bei gesetztem Typ "Raumtyp X: Wert". Abweichung von der ersten Tabelle: beim Bad ist wegen eines Slots je Profil nur EIN Comfort-Start möglich (Morgen-Comfort, danach Standby, abends Nacht) - der vorgeschlagene zweite Comfort am Nachmittag ist mit "Profil mit Startzeit" nicht abbildbar (Lektion 108). Tests (Scratchpad): `test_room_type.py` (Auflösung per ast), `test_flow_roomtype.py` (Formular-Builder und Folgeformular mit gestubbten HA-Modulen und echtem voluptuous: Felder, Strings-Parität aller drei Formulare, Speichern nur von Abweichungen, Reset, Erhalt der Profile beim globalen Speichern, Platzhalter). Nicht an der echten Instanz geprüft: ob ein geleertes TimeSelector-Feld als fehlender Schlüssel ankommt (beide Fälle werden gleich als "leer" behandelt). Lektion: Eine Konfiguration, die der Nutzer anpassen können soll, aber zu viele Felder für ein Formular hätte, lässt sich als Auswahl plus Folgeformular lösen; und bei jedem Formular, das beim Speichern `data` ersetzt, alle Schlüssel prüfen, die in keinem Feld stehen.

**133. Raum-Dialog: Layout-Korrekturen und Normalbereich-Farben (1.14.1).**
Nutzer (Screenshot): Die erste Zeile verschwand unter der iPhone-Statusleiste, das Schließen-Kreuz fiel nicht auf, die vier Presets passten nicht in eine Zeile; dazu Wunsch nach Farben nach Normalbereich. Umsetzung nur in `www/smart-climate-card.js`: Panel-Höhe über `env(safe-area-inset-top)` begrenzt, Kreuz 44 px rund mit Hintergrund, "Standardansicht" als Link-Knopf, Preset-Chips `flex: 1 1 auto` ohne Umbruch (bei mehr als vier `wrap`). Farben im Dialog über `colorFor()` (Temperatur blau/grün/rot, Luftfeuchtigkeit orange/grün/blau, CO2 grün/grün/rot), ersetzt dort die Fenster-Hervorhebung der drei Messzeilen; normale Karte und Empfehlungszeile unverändert. Überschriftskarte: `tap_action: more-info` mit dem Raum-Sensor statt `fire-dom-event` (läuft über das Abfangen aus 1.12.0; ob der visuelle Editor das akzeptiert, nicht geprüft). Lektion: Chips mit `flex: 1 1 0` und kleinem Padding schneiden lange Wörter ab - `flex: 1 1 auto` mit `clamp()`-Schrift und einem Breiten-Sweep 280-900 px prüfen.

**134. README in Kurz-Einstiegsseite und `docs/` aufgeteilt (1.14.2).**
Nutzerfrage anhand des Screenshots der neuen HA-Marketplace-Seite: HACS zeigt die komplette `README.md` (2140 Zeilen) als Detailseite. Nach Vorab-Zusammenfassung und Bestätigung ("ok"): `README.md` ist jetzt nur noch Schaufenster (Funktionsüberblick, Installation, Schnellstart, Link-Tabelle, ca. 80 Zeilen); der übrige Text liegt unverändert (nur Überschriften-Ebenen im Dashboard-Teil um eine Stufe angehoben) in `docs/` (`einrichtung`, `logik`, `geraete-und-heizung`, `sensoren` inkl. "Entitäten pro Raum", `dashboard`, `fehlersuche`, `entwicklung`). Querverweise im Text ("siehe 'Logik im Detail'") sind Links auf die jeweilige Datei; per Skript geprüft, dass kein relativer Link ins Leere zeigt. Zwei offene Rückfragen (Dateizahl, Screenshot-Platzhalter) blieben unbeantwortet, umgesetzt wurden die sieben Dateien und KEIN Screenshot. Die Marketplace-Kopfzeile ("Get recommendations for opening and closing windows...") stammt vermutlich aus der GitHub-Repo-Beschreibung (About) und muss dort von Hand geändert werden. Lektion: Eine README ist bei HACS die Produktseite - Nutzer-Detaildoku gehört nach `docs/`, und bei neuen Doku-Abschnitten die passende Datei wählen statt die README wieder anwachsen zu lassen.

**135. Raum-Dialog: Name in die Kopfzeile, Heizungssteuerung in den Abschnitt "Raumklima" (1.14.3).**
Nutzer (Screenshot): Raumname gehört in die Zeile mit dem X, die Ist-Temperatur stand dreimal im Dialog, und die Heizungssteuerung soll zu den Messwerten. Vorab-Zusammenfassung mit drei Fragen (Standardansicht-Knopf, Reihenfolge, Position der Steuerung); die Antwort "ok" nahm meine Empfehlungen an: runder ↗-Knopf neben dem Kreuz, Raumklima vor Lüften, Steuerung am Ende des Abschnitts. Umsetzung nur in `www/smart-climate-card.js`: Die Karte (`compact_room`, vom Dialog mit `_headerSink = true` markiert) lässt das `.cr-top` weg und legt Name/Status in `card._compactHeader`, der Dialog zeichnet daraus Titel und Chip in seiner Leiste (`syncHeader()`, nach jedem `card.hass = ...`). Weil die Karte bei jedem hass-Update per `innerHTML` komplett neu zeichnet, würde ein darin eingebautes Thermostat jedes Mal zerstört; deshalb liegt es als dauerhaftes Element (`card._thermoEl`) beim Dialog und die Karte setzt es nach jedem Neuzeichnen in den Platzhalter `.cr-thermo-slot` zurück. Das Thermostat zeigt nur noch "Heizung Soll" und den Zustand, die Ist-Temperatur steht in der Zeile "Temperatur". Tests angepasst (`test-compact`, `test-heatinfo`; `test-swipe`/`test-thermo-layout` unverändert grün), Screenshot bei 393 px angesehen. Lektion: Ein Element mit eigenem Zustand und Listenern gehört nicht in HTML, das bei jedem Update komplett neu gesetzt wird - es muss dauerhaft außerhalb leben und nur wieder eingehängt werden.

**136. Heizungsart und Vorheizzeit, dazu gelernte Aufheizrate (1.15.0).**
Nutzerfrage: Fußbodenheizung (Erdgeschoss, "ziemlich träge") und Heizkörper
(Obergeschoss) verhalten sich verschieden - bei der Nutzungserkennung/dem
Zeitplan berücksichtigen. Vorher beschriebene Lücke (Lektion 131, "Vorheizen"
offen): Comfort begann erst zur Startzeit. Vorab bestätigt: nur pro Raum
(nicht im Raumtyp), beide Stufen auf einmal. Die zuerst vorgeschlagenen
Vorbelegungen 30/180 Min. nannte der Nutzer zu hoch - jetzt 20 Min.
(Heizkörper)/120 Min. (Fußbodenheizung). Umsetzung: Raumfelder `heating_type`
(SelectSelector, "none" = keine Angabe, in `ROOM_OPTIONAL_ENTITY_KEYS`),
`heating_preheat_minutes` (NumberSelector mit `suggested_value`, leer/0 =
Vorbelegung; ebenfalls in `ROOM_OPTIONAL_ENTITY_KEYS`, daher kann 0 nicht
"kein Vorheizen" bedeuten - dafür die Heizungsart leer lassen; bewusst kein
Dropdown wie geplant, weil ein geleertes `SelectSelector`+`vol.Coerce(int)`
bei "" abstürzen würde), `heating_preheat_auto` (Standard an). Wirkung:
`_preheat_lead_minutes()` (gelernt, sonst fest), `_get_scheduled_heating_mode(at)`
bewertet den Zeitplan auch für "jetzt + Vorlauf"; nur ein dortiges Comfort
wird vorgezogen (`_get_scheduled_heating_mode_with_preheat()`, im gelernten
Pfad analog über `is_used()` der Zielstunde). `_track_heating_run()` misst
Läufe (Start bei Comfort und Ist < Soll - 0,5 K, Ende bei Soll - 0,2 K oder
Wechsel auf Standby/Nacht; Fenster offen/Übersteuerung/None verwirft den Lauf),
`HeatingRates` in `learning.py` hält den Median der letzten 10 Läufe (ab 2)
in einem eigenen Store `{DOMAIN}_heatrate_<entry_id>` (nur mit Heizungsart,
unabhängig von der Nutzungserkennung); Dienst `reset_usage_learning` setzt ihn
ebenfalls zurück. Attribute `heizung_vorheizzeit`, `heizung_aufheizrate`; die
Karte braucht nichts (`heizung_grund`). Tests (Scratchpad): `test_preheat.py`
(Logik per ast gegen Stubs: Zeitplan-Vorlauf, Standby nicht vorgezogen,
Tagesgrenze, automatische Zeit, Laufmessung inkl. Verwerfen), angepasste
`test_usage_logic.py`/`test_heating_schedule_override.py` (Harness kennt die
neuen Attribute/`datetime`). Nicht an der echten Instanz geprüft; offen: ob
die Messung bei trägen Fußbodenheizungen (Nachlauf nach dem Sollwert) zu
kurze Läufe ergibt - Läufe unter 30 Min. werden verworfen, die Rate ist dann
eine Untergrenze. Lektion: Eine Test-Harness, die Methoden per `ast`
herausschneidet, kennt neue Attribute/Annotationen nicht - nach jeder
Signaturänderung (hier `at: datetime | None`) die bestehenden Harness-Tests
laufen lassen, bevor man den Code für "fertig" hält.

**137. Handeingriffe am Thermostat als Lernsignal, Lernen standardmäßig aktiv (1.16.0).**
Nutzerfrage: lernt das System, wenn das Thermostat nachmittags öfter von
Hand auf Comfort gestellt wird? Antwort: bis dahin nein (nur Licht/Personen,
Lektion 131, und das Anwenden war standardmäßig aus - "Gelernte Zeiten
verwenden" = Nein; der Nutzer verstand das als "muss man erst aktivieren" und
wollte es standardmäßig aktiv). Der Nutzer präzisierte die Gewichtung:
Comfort von Hand ist ein Signal, aber es wird oft nicht passend
zurückgestellt; eine bewusste Absenkung (Eco) ist ebenfalls ein Signal. Vorab
bestätigt: Comfort von Hand = schwaches Signal nur für die Stunde des
Eingriffs; Absenkung von Hand = starkes Veto für die Stunde und alle
Folgestunden, solange die Übersteuerung besteht (`VETO = "v"` im Tagesstring
von `learning.py`, zählt als nicht genutzt, wird von passiven Signalen und dem
Recorder-Nachlauf nicht überschrieben; `mark_manual()` lässt die zuletzt
getroffene bewusste Entscheidung einer Stunde gelten); Schwelle unverändert
40 %; auch ohne Licht-/Personen-Signale lernt jeder Raum mit Heizung
(`_usage_learning_available()`, der Store wird dafür auch ohne Signale
angelegt, der Recorder-Nachlauf nur mit Signalen). Erkennung: in
`_resolve_heating_override()` beim Erkennen des Eingriffs
`_classify_manual_heating_mode()` (Gerät meldet live genau Comfort ->
"used"; genau Standby/Nacht/Gebäudeschutz -> "unused"; sonst kein Signal,
es wird nicht geraten); bei "unused" wird jede Neubewertung während der
Übersteuerung die aktuelle Stunde nachmarkiert. Standard: `DEFAULT_USAGE_LEARNING_ENABLED = True`.
Stolperstein (Lektion 10): Das globale Formular speichert den früheren
Standard Nein immer mit ab - ein geänderter DEFAULT_*-Wert erreicht
bestehende Einträge nicht. `_migrate_usage_learning_default()` in `__init__.py`
hebt ein globales Nein einmalig auf Ja; der Marker
`usage_learning_default_migrated` muss beim globalen Speichern im Formular
explizit erhalten bleiben (wie `room_type_profiles`, Lektion 132), sonst
würde ein bewusst gesetztes Nein beim nächsten Start erneut überschrieben.
Ein Nein im Raum-Override bleibt unberührt. Grenzen: Die Integration sieht
nicht, wer den Sollwert geändert hat (andere Automationen zählen mit);
Handeingriffe lernen nur live (Recorder liefert keine Sollwerte); das Veto
der laufenden Übersteuerung geht bei einem Neustart verloren
(`_manual_usage_signal` wird nicht wiederhergestellt). Tests (Scratchpad):
`test_manual_usage.py` (Zeichen/Veto-Logik, Lernen nur aus Handeingriffen,
Klassifizierung, Erkennung mit Markierung der Stunde und Folgestunden,
Ende durch Fenster, nicht zuordenbarer Wert, Migration inkl. erhaltenem Nein),
angepasste Harness-Tests. Nicht an der echten Instanz geprüft. Lektion: Eine
Änderung eines Standardwerts erreicht bestehende Einträge nur dann, wenn der
alte Wert nicht explizit mitgespeichert wurde - bei Formularfeldern mit
`default=` wurde er das immer, deshalb Migration mit Marker; und ein
Lernsignal, dessen Ende unbekannt ist (Comfort von Hand), darf nur den
bekannten Zeitpunkt zählen, nicht die Folgezeit.

**138. Globales Heizungssystem "Preset-System (KNX)" blendet irrelevante Felder aus (1.17.0).**
Nutzer (reine KNX-Installation): Ist- und Sollwerte sowie Preset-Namen kommen vom Raumregler, viele Felder (Temperaturen, Heizschwelle, Preset-Namen) sind sinnlos. Entscheidung: nur global (`heating_system`, "setpoint" Standard / "preset"), kein Raum-Override. Echte KNX-Attribute (Screenshot `climate.kuche`): `preset_modes` comfort/standby/economy/building_protection, `temperature`, `command_value`, `max_temp` 21. Beim Preset-System ordnet `_get_heating_preset_name()` die Modi automatisch aus den echten `preset_modes` zu (`HEATING_PRESET_KEYWORDS`, Rückfall `HEATING_PRESET_KNX_FALLBACK`), Preset-Steuerung ist immer an, die Schwellenwert-Logik entfällt (Zielmodus None), Zeitplan/Gelerntes/Auslöser/Anwesenheit/Ferien bleiben. Vorheizen/Aufheizrate brauchten den Comfort-Sollwert: `_heating_comfort_setpoint()` liest beim Preset-System den zuletzt in Comfort live gemeldeten `temperature`-Wert (`_comfort_setpoint_cache`, nur im Speicher, nicht wiederhergestellt; ohne Wert gilt die feste Vorheizzeit, keine Laufmessung). Formulare: Felder werden beim nächsten Öffnen ausgeblendet (HA-Formulare sind nicht live-reaktiv); der globale Speichern-Schritt ersetzt `data` komplett und `_apply_threshold_defaults` würde ausgeblendete Temperaturen auf Standard zurücksetzen - deshalb werden die neun ausgeblendeten Schlüssel vorher aus `current` übernommen (Lektion 26/27/132). Raumtyp-Folgeformular zeigt im Preset-System keine Temperaturen und behält gespeicherte. Getestet mit Stub-Tests (Preset-Zuordnung, Sollwert-Cache, Formularfelder je System); nicht an der echten Instanz. Lektion: Ein Feld auszublenden heißt nicht, seinen Wert zu verlieren - bei jedem Formular, das beim Speichern `data` ersetzt oder Standardwerte auffüllt, prüfen, ob ausgeblendete Schlüssel erhalten bleiben.

**139. Sonos-Ansagen über `announce` statt Lautstärke setzen/zurücksetzen (1.18.0).**
Nutzer-Meldung (Duschdauer-Ansage, Bad): Die Musik sprang für die Ansage auf die Sprachausgabe-Lautstärke (global 50 %, Musik lief mit ca. 23 %) und danach zurück - ein Lautsprecher hat nur EINEN Lautstärkewert, das Setzen/Zurücksetzen (Lektion 37) beeinflusst die Musik zwangsläufig. Ursache also Design, kein Fehler. Lösung für Sonos (Plattform "sonos" laut Entity-Registry, Modus "Überlagern"): `media_player.play_media` mit `media-source://tts/<TTS-Entität>?message=...`, `announce: true`, `extra: {volume: N}` (Doku der Sonos-Integration; ein Forum-Blueprint nennt `volume_level`, nicht verifiziert) - der Lautsprecher senkt die Musik selbst ab und stellt sie wieder her. `blocking=True` (Schema-Fehler abfangen, Lektion 35/50) in einem eigenen Task, damit `_evaluate()` nicht auf die Ansage wartet; schlägt ein Lautsprecher fehl, fällt genau dieser auf den klassischen Ablauf zurück (`_play_tts_classic`). Modus "Pausieren" und andere Hersteller unverändert. Der Weg steht im `push_verlauf`. Stub-Test mit Sonos/Cast-Mischung, Fehlerfall, Pausieren; nicht an der echten Instanz geprüft (offen: ob `volume` oder `volume_level` greift - bei Wirkungslosigkeit im `push_verlauf`/Log prüfen). Lektion: Wenn zwei Funktionen (Musik, Ansage) sich einen Regler teilen, ist "kurz hoch, dann zurück" nie sauber - die Trennung muss die Plattform liefern (Overlay/announce), nicht die Integration.

**140. Raum-Dialog: Kopfzeile im Bubble-Card-Stil (1.18.1).**
Nutzerwunsch (Screenshot eines Bubble-Card-Popups): Titel als abgerundete Karte mit rundem Symbol-Kreis, ↗/✕ als abgerundete Quadrate mit Rahmen. Umsetzung nur in `www/smart-climate-card.js`: `.sc-room-title` (Karte, 56 px hoch, Radius 16, Rahmen), `.sc-room-ico` (Kreis mit Raumstatus-Symbol `mdi:check-circle-outline`/`alert-circle-outline`/`alert-outline` in der Statusfarbe, aus `headerOut.icon`), Status-Chip mit Rahmen bleibt auf Nutzerwunsch in der Kopfzeile ("ausprobieren"); unter 440 px Breite zeigt der Chip nur den farbigen Punkt (Label `<b>` ausgeblendet) und die Knöpfe sind 48 px breit, damit lange Raumnamen mehr Platz haben. Chromium-Test mit nachgebautem `<home-assistant>` (280-900 px kein Überlauf, Screenshot 393 px); `ha-icon` wird ohne Home Assistant nicht gezeichnet - Aussehen des Symbols nicht gesehen. Lektion: Bei knappem Platz Zusatzinfo (Chip-Text) zuerst auf eine Kurzform reduzieren, bevor man das Element verschiebt.

**141. Fenster-Button: Symbol in der Signalfarbe, Modul v4.3 (1.19.0).**
Nutzerwunsch: Zusätzlich zur Schaltfläche (Ring/Balken) soll auch das Symbol im Fenster-Button in der Signalfarbe erscheinen, als Option. Neues globales Feld `dash_window_icon_color` (Abschnitt "Dashboard: Fenster-Button", Standard aus, Attribut `fenster_symbol_farbe` "0"/"1" am Darstellungs-Sensor). Modul: bei aktivem Schalter wird `color`/`--icon-primary-color` mit `!important` auf `ha-icon`, `ha-state-icon`, `.bubble-sub-button-icon`, `.bubble-icon` innerhalb des dreifach verketteten Button-Selektors gesetzt (gegen `subbutton_typfarben`, Lektion 115). Bewusst NICHT bei den flächigen Varianten I, K, O, P, Q, R, U (das Symbol würde in der gleichfarbigen Füllung verschwinden); Hinweistext und Doku nennen das. Offene Annahme: welche Klasse/welches Element das Symbol in der installierten Bubble-Card-Version hat (nicht an der echten Karte geprüft) - bei Wirkungslosigkeit Struktur aus den Browser-Entwicklertools prüfen. Python-Test des Modul-Templates (Node, 7 Kombinationen: Hinweis/ok, Schalter an/aus, flächige vs. Ring/Balken-Varianten). Lektion: Eine Farboption, die auf einer Fläche und einem Symbol zugleich wirkt, braucht eine Regel, wann beide dieselbe Farbe haben dürfen - sonst entsteht Unsichtbares.

**142. Flächenfarbe des Fenster-Buttons bei Signal, Modul v4.4 (1.20.0).**
Nutzer (Screenshot): Rot/Orange (Ring + Symbol) hebt sich auf dem Blau (`#1E88E5`, aus seinem Modul `subbutton_typfarben`) schlecht ab. Vorschau mit sechs Flächenfarben; Nutzer wählte Dunkelblau (Nachtblau ging ihm zu sehr Richtung Schwarz). Neues globales Feld `dash_window_fill` (Abschnitt "Dashboard: Fenster-Button", Standard `default` = unverändert; Dunkelblau/Nachtblau/Anthrazit/Hellgrau), Attribut `fenster_flaeche` (Hex oder leer, Zuordnung in `DASH_WINDOW_FILL_COLORS`, unbekannte Werte -> leer). Das Modul setzt `background-color !important` nur bei aktivem Signal und nur bei gültigem `#RRGGBB`, im selben dreifach verketteten Selektor. Gespeichert wird der Schlüssel, nicht das Hex. Node-Test (Signal an/aus, leer, ungültiger Wert) und Attribut-Test mit gestubbten HA-Modulen; nicht in einer echten Bubble Card geprüft (Annahme: `background-color` gewinnt gegen `subbutton_typfarben`, flächige Varianten I/K/O-R/U liegen mit ihrer Verlaufsfüllung darüber). Lektion: Eine Farbe, die ein fremdes Modul vorgibt, nicht überschreiben, sondern als optionalen Override anbieten, der nur im Ausnahmefall (Signal) greift.

**143. Flächenfarbe des Fenster-Buttons je Signal, Modul v4.5 (1.21.0).**
Nutzer (nach Lektion 142 und einer Kontrastrechnung zu hellen Blautönen): Die Fläche soll vom Warnton abhängen - bei Rot ein kontrastreiches Blau, bei Orange ein anderes, ohne Signal das Ursprungsblau. Kontrast (WCAG) gegen die Signalfarbe: Rot `#E53935` ist dunkel und hebt sich von hellen Tönen ab (Eisblau 3,7, Sehr hell 3,0, Dunkelblau nur 2,0), Orange `#FFA600` ist hell und hebt sich von dunklen ab (Dunkelblau 4,4; auf allen hellen Tönen 1,1-1,7). Daher zwei Felder `dash_window_fill_action` / `dash_window_fill_notice` (Standard je unverändert; Vorschlag Eisblau/Dunkelblau) statt des einen Felds aus 1.20.0, Attribute `fenster_flaeche_rot`/`fenster_flaeche_hinweis`; Auswahl um Hellblau `#90CAF9`, Sehr helles Blau `#BBDEFB`, Eisblau `#E3F2FD` erweitert. Bei hellen Tönen zeichnet das Modul das Symbol automatisch in der Signalfarbe (weißes Symbol auf Hellblau wäre schlecht lesbar), nicht bei den flächigen Varianten I/K/O-R/U. Migration `_migrate_window_fill()` (Lektion 10): ein gespeicherter Wert des alten Felds wird einmalig auf beide neuen Felder übernommen und das alte Feld entfernt. Node-Test des Modul-Templates (Rot/Hinweis/ok, leer, ungültiger Wert, flächige Variante, Symbol bei hell/dunkel), Attribut-, Migrations- und Strings-Test; nicht in einer echten Bubble Card geprüft. Lektion: Zwei gegensätzliche Signalfarben (hell/dunkel) brauchen gegensätzliche Untergründe - vor einer Farbwahl den Kontrast je Signal rechnen statt eine Fläche für alle zu suchen.

**144. Heizplan als Farbbalken über 0-24 Uhr, Berechnung im Backend (1.22.0).**
Nutzerwunsch: je Raum einen aktuellen Soll-Zeitplan der geplanten Presets als grafische Ansicht (Farbbalken 0-24 Uhr, Farbe je Preset), nur zur Anzeige (nicht für Automationen), mit dem Gelernten, im Raum-Dialog UND in der Raumtabelle ("eine Skala von 0 bis 24 reicht"). Zuerst als Konzept vorgeschlagen und vom Nutzer um Ganztag, Grafik, Gelerntes und die zweite Platzierung ergänzt. Backend: `_heating_day_plan()` liefert `[[Startminute, Modus], ...]` für den heutigen Tag (Attribut `heizung_tagesplan`), mit derselben Rangfolge wie `_evaluate()`: Sommerbetrieb (ganztägig Standby) vor Gelerntem vor Zeitplan, ein Nacht-Profil des Zeitplans verdrängt das Gelernte, Vorheizzeit eingerechnet, Ferien-/Werktagssensor stuft Comfort auf Standby. Bewusst NICHT enthalten (momentabhängig): Fenster, Anwesenheit, dynamischer Auslöser, Handeingriffe; die Heizungszeile zeigt weiter den tatsächlichen Modus. Der Modus wird nur an den Zeitpunkten ausgewertet, an denen er sich ändern kann (volle Stunden, Zeitplan-Startzeiten, beide minus Vorheizzeit) und gleiche Nachbarn werden zusammengefasst; ein 5-Minuten-Cache (Schlüssel: Datum, Schalter, Vorlauf, Lerntage) verhindert, dass jedes Schreiben des Zustands neu rechnet. Gelerntes ohne genug Daten und ohne Zeitplan ergibt "" (schraffiert), alles "" gar keinen Plan. Karte: `planHtml()` (Balken aus Flex-Abschnitten, "jetzt"-Marke, Skala 0/6/12/18/24, Wechselzeiten mit Farbpunkt als Legende) im Raum-Dialog (Zeile "Heizplan heute" unter der Heizung) und als Zeile "Heizplan" in der Geräte-Tabelle (`colspan=2`, Beschriftung mit `white-space: nowrap`, sonst bricht sie bei schmaler Karte mitten im Wort, vgl. Lektion 85); die Skalenzahl "24" sitzt mit `right: 0` statt `translateX(-100%)`, sonst bricht sie in "2/4" um (absolut positionierte Elemente am rechten Rand bekommen sonst die Breite 0). Tests: Stub-Test der Planberechnung (12 Fälle: Zeitplan, Vorheizen, Sommer, Ferien-Sensor, nur Gelerntes mit/ohne Vorheizen, Gelerntes plus Nacht-Profil, Wochenende, zu wenig Daten, Cache, Vortag-Umlauf) und Chromium-Tests beider Ansichten (Breiten 280-900 px ohne Überlauf, fehlendes/kaputtes Attribut, schraffierte Abschnitte, Screenshots bei 320/393 px angesehen). Nicht an der echten Instanz geprüft (Farbe der Heiz-Variablen im Theme des Nutzers, Darstellung in der Companion-App). Lektion: Eine Vorschau auf den Tag lässt sich aus denselben Regeln berechnen wie die Live-Steuerung, wenn man sie nur an den Zeitpunkten auswertet, an denen sich das Ergebnis ändern kann - und sie muss klar sagen, was sie NICHT enthält (momentabhängige Eingriffe), sonst sieht eine Abweichung zwischen Plan und Ist wie ein Fehler aus.

**145. Heizungsfarben im Raum-Dialog vereinheitlicht (1.22.1).**
Nutzer (Screenshot): Preset-Chips, Heizungssymbol und Heizplan sollen die Farben des Ventil-Balkens der Bubble-Card nutzen. Gleiche Bedeutung heißt gleiche Farbe: eine Tabelle `SC_HEATING_COLOR` (Komfort heat, Standby warning/gelb, Eco/Nacht auto/grün, Gebäudeschutz cool) speist Symbol, Plan und den aktiven Chip; `scPresetMode()` ordnet herstellerabhängige Preset-Namen zu. Dunkler Text auf farbigen Chips (Gelb/Grün/Hellblau tragen keinen weißen Text). Nur Karte, Test `test-chips.js` (Chromium, vier Presets). Lektion: Farben für denselben Zustand an einer Stelle definieren - drei getrennte Paletten (Balken, Symbol, Plan) liefen sonst auseinander.

**146. Push beim Herunterfahren: Sensorausfall hob den Halt der Totzone auf (1.22.2).**
Nutzer (Screenshot): Bei jedem HA-Neustart kommt beim Runterfahren eine Push (Wohnzimmer: "Luftfeuchtigkeit 49 % wieder im normalen Bereich - Fenster kann geschlossen werden"). Die Attribute zeigten: Empfehlung wegen CO2 geöffnet, CO2 (519) und Feuchte (49 %) schon unter den Schließen-Grenzen, aber die Temperatur (20,2 °C, Totzone 20-23) hielt über `temp_still_needed` offen. Beim Herunterfahren meldet die Temperaturquelle (`climate.wohnzimmer`, KNX) "nicht verfügbar", der Halt fiel weg, die Feuchte schloss und pushte; nach dem Neustart kam der wiederhergestellte "an"-Zustand und schloss still wegen CO2 (`push_verlauf` wird nicht wiederhergestellt, zeigte nur das). Zwei Ursachen, beide behoben: (1) `_evaluate()` bewertet nichts mehr, sobald HA stoppt (`EVENT_HOMEASSISTANT_STOP`/`hass.is_stopping`, `_ha_stopping`); (2) der Totzonen-Halt gilt nur für eine Größe, die die Empfehlung selbst ausgelöst hat (`_open_reasons`, beim Öffnen gesetzt, später aktive Öffnen-Gründe kommen dazu, Attribut `geoeffnet_wegen` für die Wiederherstellung; unbekannt = alter Halt). Test `test_hold.py` (Auszug der Logik, 6 Fälle). Nicht an der echten Instanz geprüft; ob beim Stop noch ein Zustand geschrieben wird, zeigt der nächste Neustart. Lektion: Ein Hysterese-Halt (hier "Totzone hält offen") gehört nur der Größe, die den Zustand ausgelöst hat - sonst hängt er an irgendeiner anderen Größe und reißt beim Ausfall genau dieses Sensors ab; und beim Herunterfahren nichts mehr bewerten, weil Sensorausfälle dort normal sind.

**147. Aufräumen (1.22.3).** Bestandsaufnahme der 62 Raum-Attribute: wer liest sie (Karte, Bubble-Modul, Sensoren, Diagnose, Doku)? Entfernt wurden nur `heizung_comfort_gesperrt` (doppelt zu `heizung_verhindert`), die ungenutzte Konstante `NOTIFY_METHOD_SONOS` und die reinen Markdown-Karten-Lektionen. Bewusst behalten: die drei Diagnose-Protokolle (`push_verlauf`, `dusche_verlauf`, `letzte_benachrichtigung`), die Wiederherstellungs-Attribute (`empfehlung_aktiv_seit`, `letzter_grund`, `geoeffnet_wegen`, `heizung_uebersteuerung_basis`) sowie `heizung_aufheizrate`, `heizung_vorheizzeit`, `raumstatus_gruende` (Information/Diagnose); Übersetzungen ohne Feld gibt es nicht, ungelesene alte Schlüssel in gespeicherten Einträgen (`dash_cycle` u. a.) bleiben harmlos liegen. Lektion: Vor dem Entfernen eines Attributs prüfen, wer es liest - Wiederherstellung, Diagnose und Live-Berechnung zählen als Leser (wie schon Lektion 82).

**148. Alte Schlüssel und Migrationen entfernt (1.22.4).** Nach Lektion 147 auf Nutzerwunsch: `_purge_obsolete_keys()` in `__init__.py` löscht einmalig die Schlüssel entfernter Felder (`notify_method`, `dash_cycle`, elf `dash_color_*`, vier `heating_*_end_*`) aus jedem Eintrag; `dash_window_fill` fehlt dort absichtlich, weil `_migrate_window_fill()` ihn vorher übernimmt (Reihenfolge in `async_setup_entry` beachten). Entfernt wurden außerdem die beiden alten Migrationen `_migrate_legacy_notify_method` (0.33.2) und `_migrate_global_entry_title` (0.59.0) samt `CONF_NOTIFY_METHOD`, `NOTIFY_METHOD_*`, `LEGACY_GLOBAL_ROOM_NAME`. Bewusst BEHALTEN: `_migrate_usage_learning_default` (1.16.0) und `_migrate_window_fill` (1.21.0), weil sie jung sind - ein Nutzer, der erst später aktualisiert, braucht sie noch (Lektion 10). Folge für sehr alte Installationen: Räume mit der alten `notify_method`-Liste bleiben stumm, bis sie einmal neu gespeichert werden (docs/fehlersuche.md). Lektion: Eine Migration darf erst weg, wenn der Stand, aus dem sie hebt, praktisch nicht mehr vorkommt - das Alter allein (hier Wochen vs. Monate) entscheidet, nicht die Menge der Zeilen.

**149. Fenster-Button: bei geschlossenem Fenster keine blaue Fläche (1.22.5, Modul v4.6).** Nutzer: Der Button erscheint auch bei geschlossenem Fenster, wenn Handlungsbedarf (rot) besteht - dann soll er nicht blau sein, blau bedeutet "Fenster offen". Zuvor Dashboard angeglichen: bei allen Raumkarten (Hannah, Kirsten, Ida, Marike, Küche, Wohnzimmer, Esszimmer-Schiebetür, Büro, HWR, Flur OG, Bad) gilt `visibility: or [Fenster on, sensor.<raum>_raumstatus == handlungsbedarf]`; Hinweis (orange) zeigt den Button bei geschlossenem Fenster NICHT (vorher bei Ida/Marike/Küche/Flur OG/Bad praktisch immer sichtbar über `luften_empfohlen_<raum>` in [on, off]). Modul: `closed = hass.states[entitaeten.fenster].state === 'off'` -> `background-color: var(--bubble-secondary-color, rgba(128,128,128,0.2)) !important` statt Flächenfarbe, Symbol in Signalfarbe (außer flächige Varianten), Ring bleibt. Test `test-winclosed.js` (Node, 9 Fälle). Offen: ob die Fläche gegen `subbutton_typfarben` gewinnt. Lektion: Die Sichtbarkeit eines Sub-Buttons liegt in der Dashboard-Konfiguration der Karte, nicht im Modul - vor einer Änderung die echte Kartenkonfiguration lesen (hier per HA-MCP), nicht die Doku-Vorlage annehmen.

**150. Gesamtübersicht im Raum-Dialog statt Dashboard-Karte (1.23.0).** Nutzerwunsch: Die normale Karte soll aus dem Dashboard verschwinden, dafür aus einem Raum-Popup zu einer Gesamtübersicht gelangen. Vorab abgestimmt: kompakte Liste (keine aufklappbaren Raumtabellen), nur aus dem Popup erreichbar (zusätzlich `ll-custom` mit `smart_climate_overview`), die Karte nimmt der Nutzer selbst aus dem Dashboard. Umsetzung nur in `www/smart-climate-card.js`: `scOverview(hass)` baut Zähler, Außenwerte (erster Raum mit Wert, wie die Karte) und je Raum eine Zeile (Räume = Sensoren mit `raum`, `integration_version` UND `raumstatus`, der Dusche-Sensor fällt dadurch weg); `openRoomDialog(SC_OVERVIEW_KEY)` nutzt dieselbe Hülle (Bottom-Sheet, Scroll-Sperre, Wegwischen) mit Titel "Übersicht", ohne Karten-Element; ein 2-Sekunden-Takt zeichnet nur bei geänderter Ausgabe neu. Neuer Listen-Knopf in der Kopfzeile der Raumansicht. Stolperstein: `overviewMode` wurde zuerst NACH dem Bauen der Kopfzeile definiert (Zugriff vor Initialisierung) - der Browser-Test hing statt zu scheitern, weil die Ausnahme in `evaluate` den Rest nicht erreichte; Tests mit `setDefaultTimeout` und `pageerror`-Ausgabe schreiben. Test `test-overview.js` (Chromium, 280-900 px kein Überlauf, Sortierung, Navigation Übersicht <-> Raum, Esc). Die Symbole (`ha-icon`) werden im Test nicht gezeichnet. Lektion: Eine neue Ansicht im bestehenden Dialog wiederverwendet am sichersten dessen Hülle - dabei alle Variablen, die schon beim Bau der Kopfzeile gebraucht werden, ganz oben definieren.

**151. Raum-Dialog: Fenster "Geöffnet/Geschlossen", Heizungs-Kopfzeile entfällt, Sollwert rot beim Heizen (1.23.1).** Nutzer (Screenshot): "Zu" soll "Geschlossen" heißen, "Heizung Soll" und der Zustand "Heizt/Leerlauf" sind überflüssig, dafür wird die Solltemperatur rot, wenn die Heizung heizt. Umsetzung nur in `www/smart-climate-card.js`: Fenster-Zeile `Geöffnet`/`Geschlossen`; `scBuildThermostat()` ohne Kopfzeile (bei "nicht verfügbar" bleibt ein Hinweis, sonst wäre der Block leer), `.sc-th-val.heating` (Farbe `--state-climate-heat-color`, Rückfall `--error-color`) nur bei `hvac_action === "heating"` - Geräte ohne `hvac_action` zeigen den Sollwert neutral (nicht geraten); `SC_ACTION_LABEL` entfernt. Test `test-thermo2.js` (Chromium: heating/idle/ohne Aktion/nicht verfügbar). Lektion: Wird eine Textzeile entfernt, prüfen, welchen Sonderfall sie mit abdeckte (hier "Nicht verfügbar"), und die Hilfs-Konstante gleich mit entfernen.

**152. Raum-Dialog: Status-Chip entfernt, größere Abschnittsüberschriften, kleinerer Abstand zur Kopfzeile (1.23.2).** Nutzerfrage (Screenshot): Was sagen die beiden Symbole links/rechts vom Raumnamen? Beide zeigten denselben Raumstatus (Symbol im Kreis, Punkt im Chip, auf dem Handy ohne Text) - der Chip war redundant und kostete Platz für lange Namen; vorab bestätigt: Chip im Raum-Dialog weg, Überschriften `.cr-h` 0,78 -> 0,9 em, Abstand Kopfzeile -> erster Abschnitt von ca. 30 auf ca. 14 px (Bar-Padding 8 -> 4, Kartenpolster oben 14 -> 4, erste Überschrift 12 -> 6). Der Chip der Gesamtübersicht bleibt (dort ist das Symbol fest `mdi:view-list`, der Chip der einzige Statushinweis). Test `test-head.js` (Chromium 280-600 px: kein Chip, Abstand, Schriftgröße, kein Überlauf). Lektion: Zwei Elemente mit derselben Aussage in einer Kopfzeile fallen erst auf, wenn man den Nutzer fragen lässt, was sie bedeuten - bei jeder doppelten Statusanzeige prüfen, ob eine reicht.

**153. Raum-Dialog: Heizplan-Legende aufklappbar, Ist-Temperatur und Luftfeuchtigkeit größer (1.23.3).** Nutzerwunsch: Die Legende mit den Wechselzeiten des Heizplans soll wie bei den Benachrichtigungen aufklappbar sein, und die Ist-Temperatur soll größer erscheinen; auf Rückfrage: die Zeile heißt nur "Heizplan" (ohne "heute"), der Pfeil steht rechts davon, und nicht nur die Temperatur, sondern auch der Wert der Luftfeuchtigkeit wird größer (CO2 bleibt). Umsetzung nur in `www/smart-climate-card.js`: Der Farbbalken mit Skala bleibt immer sichtbar, nur `.plan-times` wird über eine eigene Klappe (`.cr-planfold`, Klasse `open`, Standard zu) ein-/ausgeblendet. Bewusst KEIN `<details>`, weil dessen Inhalt bei geschlossenem Zustand komplett verschwindet (auch der Balken); stattdessen schaltet ein Klick auf `[data-plan-toggle]` im bestehenden Klick-Listener die Klasse um, der Zustand je Raum liegt in `this._planOpen` (Set, wie `_expandedCells`) und wird beim Neuzeichnen über `c.planOpen` wiederhergestellt. Größe: `gauge({big: true})` setzt `.cr-v.cr-big` (1,6 em) nur für Temperatur und Luftfeuchtigkeit. Die normale Karte (Geräte-Tabelle) behält die offene Legende. Test `test-planfold.js` (Chromium 280-900 px: zu/auf/Zustand überlebt Neuzeichnen, Balken immer sichtbar, Werte > 1,4 x CO2-Schrift, kein Überlauf); das Pfeil-Symbol (`ha-icon`) wird im Test nicht gezeichnet. Lektion: `<details>` blendet alles außer der Zusammenfassung aus - soll nur ein Teil des Inhalts einklappbar sein, ist eine eigene Klappe mit Klasse und gemerktem Zustand der einfachere Weg.

**154. Übersicht mit aufklappbaren Räumen, schlanke Kopfzeile im HA-Stil (1.24.0).** Nutzer: Der Status stand in der Übersicht doppelt in der Titelzeile, und das Abspringen in Einzel-Popups war unpraktisch; dazu die Titelzeile platzsparender nach HA-Standard. Vorab bestätigt: immer nur ein Raum offen, Kopfzeile (✕ links, zwei Zeilen Mitte, rahmenlose Knöpfe rechts) für Raum und Übersicht. Umsetzung nur in `www/smart-climate-card.js`: `scOverview()` liefert jetzt Daten (`head`, `foot`, `rooms[{id, html}]`); die Übersicht hält dauerhaftes DOM (`.ov-room` mit `.ov-row` und `.ov-body`), aktualisiert Zeilen nur bei geänderter Signatur und sortiert per `insertBefore`; der Körper eines offenen Raums enthält die Compact-Karte (`compact_room`, `_headerSink`) samt eigenem Thermostat (`scBuildThermostat`), wird erst beim Aufklappen erzeugt und beim Zuklappen/Schließen samt Controller abgebaut. Offen: Was ein Tipp auf die Raum-Kachel im Dashboard öffnen soll (Einzel-Popup bleibt vorerst). Lektion: Ein Listen-Neuzeichnen per innerHTML zerstört offene Unterelemente - Zeilen einzeln aktualisieren und den aufgeklappten Inhalt dauerhaft halten (wie Lektion 135).

**155. Link "Standardansicht" wandert ans Ende des Raum-Popups (1.24.1).** Nutzer: Weil neben der Übersicht nun auch die Standardansicht (More-Info) als Verlinkung in der Titelzeile steht, soll sie ganz unten im Popup stehen. Umsetzung nur in der Karte: `std` ist jetzt ein Textlink in `.sc-room-stdbox` unter der Compact-Karte (nur im Raum-Modus, nicht in der Übersicht). Dashboard (außerhalb des Repos, per HA-MCP): Bubble-Card `button_action.tap_action` = `more-info` mit dem Raum-Sensor (`binary_sensor.luften_empfohlen_<raum>`), das `tap_action` der Überschrift entfernt; zuerst nur Badezimmer, Rest nach Test. Offen: ob die Bubble-Card das More-Info-Ereignis wie erwartet auslöst (Lektion 129). Lektion: Dashboard-Schreibzugriffe über HA-MCP erst nach Lesen der Best-Practice-Anleitung (Key, rotiert stündlich) und mit config_hash.

**156. Standardansicht wieder als Icon oben rechts (1.24.2).** Nutzer: Der Link am Ende des Popups (Lektion 155) soll doch wieder als Icon oben rechts stehen. Umsetzung nur in der Karte: `std` (↗, 44 px, rahmenlos) hängt nach dem Listen-Knopf in der Kopfzeile, `.sc-room-stdbox` entfällt. Lektion: Eine Platzierung, die der Nutzer in Worten vorschlägt, erst am Gerät beurteilen lassen - zwei Umbauten hintereinander sind der Preis, wenn man sie ohne Vorschau umsetzt.

**157. Raum-Popup: gleich lange Messbalken, `will-change` entfernt (1.24.3).** Nutzer (Screenshot): Die Balken für Temperatur, Luftfeuchtigkeit und CO2 enden unterschiedlich weit, und das Popup wirkt weniger scharf als das übrige Dashboard. Ursache der Balkenlängen: Die Wertspalte rechts war nur so breit wie ihr Text ("21.4 °C" groß, "584 ppm" klein), der Balken nahm den Rest. Fix: `.cr-gv` mit fester Breite (`6.4em` normal, `4em` bei `.cr-big` mit 1,6 em Schrift, also gleich viel Pixel); Chromium-Test `test-gauge.js` misst Beginn und Breite der drei Balken bei 280-600 px (identisch, kein Überlauf). Schärfe: vermutete Ursache `will-change: transform` am Panel (hält eine eigene Compositing-Ebene, Text wird dort oft weicher gezeichnet) - entfernt; ob das den Eindruck behebt, ist am Gerät nicht geprüft (Chromium-Screenshots sind ohnehin nicht vergleichbar mit der iOS-App). Falls es unscharf bleibt, als Nächstes die Weichzeichner-Ebene (`backdrop-filter`) und die Abdunklung prüfen. Lektion: Soll eine Reihe von Balken vergleichbar sein, braucht die Spalte daneben eine feste Breite - sonst bestimmt der Wert die Balkenlänge; und eine Schärfe-Vermutung als Vermutung kennzeichnen, solange sie nicht am Zielgerät bestätigt ist.

**158. Fenster-Pause der Heizung pro Raum anpassbar (1.25.0).** Nutzer (Foto Esszimmer): Der Kontakt der Hebeschiebetür meldet "offen", sobald sie nur entriegelt ist - die Heizung ging dadurch dauerhaft auf Gebäudeschutz. Ein zweiter Kontakt existiert noch nicht, soll aber nachrüstbar sein. Vorab abgestimmt (Zusammenfassung): zwei Raumfelder im Abschnitt "Heizung": `heating_ignore_window` (Checkbox, schaltet die Pause für den Raum ab) und `heating_window_entity` (optionaler Fensterkontakt nur für die Heizung, ersetzt den normalen). `_is_heating_window_open()` (Schalter vor eigenem Kontakt vor normalem Kontakt; unbekannt = nicht offen) ersetzt in `_evaluate()` nur den Heizungs-Aufruf von `_is_window_confirmed_open()`; Luftentfeuchter-Pause, Fenster-Gerät-Konflikt, Sprachwiederholung, Lüftungsempfehlung und Raumstatus nutzen weiter den normalen Kontakt (bewusst, damit die Lüftungsempfehlung nicht von der Heizung abhängt). Der Heizungs-Kontakt wird verfolgt (Neubewertung), steht in `ROOM_OPTIONAL_ENTITY_KEYS` und im Bereichsfilter `window_include` (Lektion 26/27); strings/de/en in beiden Raum-Schritten (Lektion 55). Stub-Test der Methode (7 Fälle). Nicht an der echten Instanz geprüft; die Esszimmer-Einstellung (Schalter an) setzt der Nutzer selbst im Raum-Formular. Lektion: Eine Bedingung, die für mehrere Zwecke (Lüften, Entfeuchter, Heizung) denselben Sensor liest, braucht für jeden Zweck eine eigene Auflösungsstelle, sobald ein Zweck eine Ausnahme braucht - sonst ändert die Ausnahme ungewollt auch die anderen.

**159. Winter-Höchstdauer zählte ab Beginn der Empfehlung statt ab dem Öffnen des Fensters (1.25.1).** Nutzer-Meldung (Badezimmer): Fenster nach der Öffnen-Empfehlung geöffnet, wenige Minuten später "schon zu lange offen, bitte schließen". `push_verlauf` zeigte: Empfehlung 19:19, Fenster erst 19:37 geöffnet (nach Licht-an-Erinnerung), um 19:39 (20 min nach der Empfehlung) schloss `close_by_duration`, eine Sekunde später sprang die Empfehlung wegen der weiter zu hohen Temperatur wieder auf "Öffnen". Ursache: `open_duration_minutes` nutzte `_open_since` (Beginn der Empfehlung). Fix: Ist ein Fensterkontakt konfiguriert, das Fenster bestätigt offen und `_window_since` (Lektion 92) jünger als die Empfehlung, zählt die Öffnungszeit des Fensters; ohne Fensterkontakt/bei geschlossenem Fenster unverändert. Lektion: Eine "seit wann"-Größe muss zum Namen der Bedingung passen ("zu lange offen" = Fenster, nicht Empfehlung); beim Prüfen eines Zeitstempels fragen, welches Ereignis er wirklich markiert.

**160. Raum-Dialog: Presets/Betriebsmodi reagieren sofort, ein aktives Preset lässt sich erneut setzen (1.25.2).** Nutzer: Die Preset-Schaltfläche wurde erst nach einem Moment als aktiv gezeichnet (KNX meldet den neuen Zustand verzögert); außerdem soll ein erneutes Tippen auf das bereits aktive Preset es erneut setzen (um eine von Hand verstellte Solltemperatur zu verwerfen). Anlass war Hannah: der Verlauf zeigte um 22:22 Uhr eine Treppe 18 -> 23 °C im Preset Economy (jemand/etwas, nicht die Integration), die erst der Wechsel Komfort -> Economy verwarf - der Regler speichert den Economy-Wert (18) weiter, die Abweichung ist nur eine Übersteuerung des aktiven Sollwerts. Umsetzung in `scBuildThermostat()`: `opt.preset`/`opt.mode` halten den angenommenen Zustand (Chips zeigen ihn sofort, Preset-Farbe inklusive), solange das Gerät ihn nicht bestätigt, höchstens `SC_OPTIMISTIC_MS` (8 s), dann Rückfall auf den echten Zustand; ein fehlgeschlagener Dienstaufruf (`callService` -> abgelehnte Promise) verwirft die Annahme sofort. Der Betriebsmodus wird bei erneutem Tippen nicht wiederholt, das Preset schon (ob ein erneutes Senden bei KNX den Sollwert wirklich zurücksetzt, ist nicht an der echten Instanz geprüft). Test `test-optimistic.js` (Chromium: sofort aktiv, bleibt bei Dialog-Update, Bestätigung, 8-s-Rückfall, Dienstfehler, erneutes Tippen). Lektion: Eine Schaltfläche, deren Zustand von einem langsamen Gerät zurückgemeldet wird, braucht einen angenommenen Zustand mit Zeitlimit und Fehlerrückfall - nie einen dauerhaft angenommenen.

**161. Raum-Dialog: keine `overflow`-Sperre mehr auf html/body, Solltemperatur öffnet die Standardansicht der Heizung (1.25.3).** Nutzer: Beim Öffnen eines Popups springt das Dashboard in der iPhone-App an den Seitenanfang; außerdem soll ein Tipp auf die Solltemperatur die More-Info-Ansicht der Climate-Entität öffnen. Vermutete Ursache (nicht am iPhone belegt): `overflow: hidden` auf `html`/`body` beim Öffnen (Scroll-Sperre aus Lektion 117) setzt in iOS die Scrollposition zurück. Die Sperre war ohnehin wirkungslos (Lektion 118: Home Assistant scrollt in einem inneren Container) - die eigentliche Sperre sind die Abfänger für `wheel`/`touchstart`/`touchmove`, sie bleiben. Neu: die Seiten-Scrollposition (`window.scrollX/Y`) wird beim Öffnen gemerkt und beim Schließen nur wiederhergestellt, wenn sie sich geändert hat. Der Sollwert (`.sc-th-val`, `data-th="more"`) sendet `hass-more-info` mit der Heizungs-Entität; der Dialog leitet es wie bei den Bezeichnungen mit `scBypass` weiter und schließt sich (Lektion 112/129). Test `test-lock.js` (Chromium: kein `overflow` auf html/body, Scrollposition 800 bleibt, Tipp auf den Sollwert -> more-info `climate.buro` mit `scBypass`, Dialog zu); ob das Springen in der iOS-App damit verschwindet, ist nicht geprüft - sonst liegt es an Bubble Card/Home Assistant. Lektion: Eine Sperre, die eine andere Schicht (hier die Abfänger) schon leistet, nicht zusätzlich über Seiteneffekte erzwingen - `overflow` auf dem Dokument ist in mobilen WebViews nicht neutral.

**162. Raumtypen Büro und Küche bekommen ein Nacht-Profil (1.26.0).** Nutzer-Frage "warum gehen Küche und Büro nie in Eco?": Beide Raumtypen hatten (Lektion 132) kein Nacht-Profil, also gab es dort nie "Eco" ("Nacht" in der Integration); mit Raumtyp gelten nur dessen Startzeiten, ein nicht genanntes Profil ist unbenutzt. Der Nutzer setzte zuerst Overrides direkt in den Räumen (Küche 23:00, Büro 19:00, per Options-Flow über HA-MCP), danach auch die Richtwerte: `office` Nacht 19:00/19:00, `kitchen` Nacht 23:00/23:00 (`ROOM_TYPE_DEFAULTS`, docs-Tabelle). Folge: Bestandsnutzer mit diesen Raumtypen bekommen ab dem Update ein Nacht-Profil, sofern sie die Typ-Werte nicht selbst angepasst haben (angepasste Typ-Werte bleiben erhalten, nur Abweichungen werden gespeichert, Lektion 132); ein gesetzter Raum-Override geht weiter vor. Lektion: Eine Änderung an Richtwerten wirkt auf alle Räume mit diesem Typ - im Changelog/Chat als Verhaltensänderung nennen.

**163. Raum-Dialog: deutlicherer Rand oben, Sollwert größer als die Kreise (1.26.1).** Nutzer (Screenshot): Der Übergang vom Popup zum Dashboard oben sollte besser erkennbar sein, und die Solltemperatur wirkte kleiner als die Kreise von -/+ (Zahl 40 px, Kreise 48 px). Auf die Rückfrage ("Kreise müssen nicht kleiner, es ging nur darum, dass die Temperatur nicht kleiner ist") bleiben die Kreise bei 48 px, die Zahl wird 52 px (Einheit 22 px). Popup: Kante oben (1 px `--divider-color`) plus Schatten nach oben, Griff 44 x 5 px und kontrastreicher, Abdunklung dahinter 40 -> 55 %. Test `test-look.js` (Chromium 320/393/600 px: Zahl größer als Kreise, keine Überlauf, Kante/Schatten vorhanden); wie es in der iOS-App wirkt, ist nicht geprüft. Lektion: Bei "kleiner wirkt" zuerst das Verhältnis messen (Zahl vs. Kreis) und nur das ändern, was die Aussage verlangt - hier die Zahl vergrößern statt die Kreise zu verkleinern.

**164. Raum-Dialog: Taupunkt und abs. Luftfeuchtigkeit als Zusatzzeile unter dem jeweiligen Balken (1.26.2).** Nutzer (Screenshot Badezimmer): Der Block mit zwei Zellen und Trennlinien zwischen Messwerten und Thermostat wirkt zu prominent. Mein erster Vorschlag (eine kleine Sammelzeile) wurde vom Nutzer durch eine bessere Idee ersetzt: jeder Wert direkt bei der Größe, zu der er gehört - Taupunkt unter Temperatur, abs. Luftfeuchtigkeit unter Luftfeuchtigkeit. Umsetzung nur in `www/smart-climate-card.js`: `gauge()` bekommt `extra` (kleine Zeile `.cr-xtra` unter dem Balken), `.cr-two`/`.cr-cell` entfallen; ohne Feuchtesensor entfallen beide Zeilen wie bisher, die Hervorhebung der abs. Luftfeuchtigkeit (`absOpenGate`) bleibt, die Bezeichnungen bleiben antippbar (die abs. Zeile heißt dort nur "Abs.", sonst ist sie bei schmaler Karte zu lang). Zahl und Einheit sind per `&nbsp;` gekoppelt, bei 280 px bricht die Zeile sonst mitten in "°C" um (zwei Zeilen, nur zwischen Bezeichnung und Wert). Test `test-extra.js` (Chromium 280-600 px, mit/ohne Feuchtesensor). Nebenbei auf Nutzerwunsch die Automation "Regenmesser zurücksetzen" im Home Assistant des Nutzers deaktiviert (sie drückte täglich den Reset-Knopf eines anderen Regenmessers, nicht des Netatmo; die Garten-Karte liest nur Netatmo). Lektion: Eine Zusatzinfo gehört direkt an die Größe, zu der sie gehört, nicht in einen eigenen Block - und wenn der Nutzer eine bessere Platzierung vorschlägt, die eigene Empfehlung ohne Umschweife dagegen tauschen; außerdem eine Ursachenangabe ("Sensor nicht verfügbar") vor dem Nennen am Live-Zustand prüfen, nicht aus einem früheren Stand übernehmen.

**165. Zusatzzeilen im Raum-Dialog ausgeschrieben, Name links und Wert rechts (1.26.3).** Nutzer (Screenshot): Die kurze Fassung aus 1.26.2 ("Abs. 7.7 g/m³", "Taupunkt 7.5 °C") wirkt gequetscht, die Bezeichnung soll ausgeschrieben werden. Umsetzung nur in `www/smart-climate-card.js`: `.cr-xtra` ist jetzt ein Flex-Container (`space-between`, `flex-wrap`), Name links (antippbar, "Abs. Luftfeuchtigkeit"/"Taupunkt"), Wert rechts mit `nowrap`, 4 px Abstand zum Balken; bei 393 px eine Zeile, bei 320 px bricht der Wert der abs. Luftfeuchtigkeit in die nächste Zeile (bei 280 px sind es drei, bewusst hingenommen). Dabei geprüft, warum die Empfehlung "Frostschutz, 0.0 °C" zeigte: `sensor.aussentemperatur` ist der Mittelwert dreier Sensoren (1,6 / 0,4 / -2,0 °C), der Rest `3.7e-17` ist ein Gleitkomma-Artefakt, der Grund also echt. Lektion: Eine ausgeschriebene Bezeichnung braucht Platz - lieber Name und Wert auf eine Zeile verteilen (wie der Normalbereich darüber) als alles in einen Satz zu drücken; und "0.0" als Messwert erst am Live-Zustand der Quellsensoren prüfen, bevor man einen Sensorfehler vermutet.

**166. Offenes Fenster ohne Lüftungsbedarf: Schonfrist von 30 Minuten, veralteter Höchstdauer-Grund (1.27.0).** Nutzer (Screenshot Zimmer Ida, "kann man diese Empfehlungen entschärfen?"): Rote Ampel "Handlungsbedarf" mit "Das Fenster war im Winter schon lange geöffnet", obwohl das Fenster erst seit 12 Minuten offen war, innen 19,8 °C im Normalbereich, außen 3,5 °C. Ursache: Die Rückfallregel für `duration` (Lektion 54/63: `_live_reasons()` nutzte `_last_reason == "duration"` ungeprüft) galt für JEDES spätere Öffnen des Fensters, auch Wochen nach der Empfehlung (Zeitstempel "seit 20.10."), und bei geschlossenem Fenster ergab sie ein dauerhaftes Orange. Fix: `_duration_reason_still_valid()` - nur solange das Fenster offen ist und nicht erst NACH dem Ende der Empfehlung (`_last_state_change_at`) geöffnet wurde; ohne bekannte Öffnungszeit bleibt das alte Verhalten. Neu: Grund `no_need` (Fenster bestätigt offen, kein Öffnen-Grund, Außentemperatur unter der Winter-Schwelle der Höchstdauer, Öffnungszeit bekannt, Schließempfehlung nicht abgeschaltet); `_compute_room_status()` macht daraus in den ersten `WINDOW_NO_NEED_GRACE_MINUTES` (30, fest eingebaut, auf Nutzerwunsch gewählt) nur "hinweis" (`fenster_offen_kurz`), danach "handlungsbedarf" (`fenster_passt_nicht`). Karte: Chip "Hinweis" in Orange bzw. "Schließen" in Rot, eigener Satz, "seit" = Öffnen des Fensters statt Wechsel der Empfehlung, Übersicht "Fenster ohne Bedarf offen". Nur Anzeige/Raumstatus, keine Benachrichtigung. Verhaltensänderung: ein offenes Fenster bei Winterwetter ohne Lüftungsbedarf wird nach 30 Minuten rot (vorher grün oder, durch den veralteten Grund, rot ohne Bezug zur Öffnungszeit). Tests: `test_no_need.py` (ast-Harness gegen die echten Methoden, 12 Fälle: Ida-Fall, Schonfrist-Grenze, echte Höchstdauer, Sommer, Fenster zu, unbekannte Zeit, Schließempfehlung aus, Öffnen-Grund, Frost) und `test-noneed.js` (Chromium 320/393 px). Nicht an der echten Instanz geprüft. Lektion: Ein "zuletzt gespeicherter Grund" als Rückfallwert ist nur für den Vorgang gültig, in dem er entstand - bei jedem Rückfall auf einen historischen Wert prüfen, ob sich seitdem der zugrunde liegende Vorgang (hier: das Öffnen des Fensters) geändert hat; und "entschärfen" heißt hier nicht Schwellen lockern, sondern erst die Ursache der falschen Aussage beheben und dann eine ehrliche Zwischenstufe (Hinweis) einziehen.

**167. Popup-Zeilen antippbar, Rollladen-Knopf statt ↗ (1.28.0).** Nutzerwunsch: Jede Zeile des Raum-Popups öffnet die More-Info-Ansicht ihrer Entität (Temperatur, Luftfeuchtigkeit, CO2, Fenster, Geräte); die Zeile "Empfehlung" öffnet den Raum-Sensor, also die Ansicht, die bisher der ↗-Knopf oben rechts erreichte - der Knopf entfällt, an seiner Stelle steht ein Rollladen-Symbol (`mdi:window-shutter`), nur wenn eine Rollladen-Entität konfiguriert ist (neuer Schlüssel `rollladen` in `entitaeten`). Umsetzung: `row()`/`gauge()` setzen `data-rowent` und die Klasse `cr-link`; der Klick-Handler prüft erst `[data-entity]` (Bezeichnungen, Zusatzzeilen), dann `[data-cell]` (Aufklappen der Begründung), erst danach die Zeile - dadurch lösen innere Links und Aufklappen nie zusätzlich die Zeilen-Aktion aus. Die Heizplan-Zeile und Benachrichtigungen haben keine Zeilen-Entität. Test `test-links.js` (Chromium 320-600 px, mit/ohne Rollladen). Lektion: Bei überlagerten Tipp-Zielen die Reihenfolge der Auswertung (innen vor außen) festlegen und testen, statt Ereignisse einzeln zu stoppen.

**168. Raumtyp "Flur", "Wohnzimmer" heißt "Wohnraum", Büro ohne Comfort-Profil (1.29.0).** Nutzer: Die Flure (OG/KG/EG) hatten keinen Raumtyp und liefen auf dem globalen Plan; individuelle Startzeiten in Räumen sollen über Raumtypen laufen. Neuer Typ `hallway` ("Flur": 20/17/16 °C, Comfort 06:00/07:30, Nacht 22:00/22:30, kein Standby - Durchgangsräume, Fußbodenheizung ist träge, daher kein Hoch und Runter). Der Schlüssel `living` bleibt, nur das Label wurde "Wohnraum" (Wohn- und Esszimmer nutzen ihn). Büro: das Comfort-Werktag-Profil (07:30) entfällt im Typ, Comfort kommt über den Auslöser (Homeoffice-Schalter); Folge: ohne Auslöser gilt werktags tagsüber das Nacht-Profil des Vortags (Eco), Standby nur 18-19 Uhr. Die Raum-Overrides in Büro (Comfort 15:00, Nacht 19:00) und Küche (Nacht 23:00, identisch zum Typ) werden aus den Einträgen entfernt; ob ein geleertes Zeitfeld im Raum-Formular wirklich gelöscht wird, ist nicht belegt und danach zu prüfen (Lektion 27/44). Hauswirtschaftsraum bleibt ohne Typ (keine Heizung). Lektion: Wer Richtwerte eines Raumtyps ändert, ändert sie für alle Räume dieses Typs - die Typ-Tabelle in docs und die tatsächlich betroffenen Räume gegeneinander prüfen.

**169. Rollladen-Knopf im Popup: Cover automatisch aus dem HA-Bereich des Raums (1.30.0).** Nach 1.28.0 fehlte der Knopf bei Zimmer Kirsten: `entitaeten.rollladen` kam aus `CONF_SHUTTER_ENTITY`, und das ist die Klimaanlagen-SPERRE (ein `switch`, nur Flur OG hat eine eingetragen), kein Rollladen-Cover. Meine erste Suche nach Covern fand nur zwei ("rollo"/"rollade"), der Nutzer zeigte per Screenshot, dass es zehn gibt (`cover.<raum>_rollladen`, KNX, Label "Rollladen", Bereich = Raum; Büro: MQTT-Cover `cover.rollo_buro`, Bereich über das Gerät). Statt eines neuen Raumfelds (zuerst vorgeschlagen) sucht `_area_cover_entity_id()` das Cover im Bereich des Raums (`er.async_entries_for_area` plus Entitäten der Geräte des Bereichs ohne eigenen Bereich; mehrere: Label "Rollladen" bevorzugt, sonst alphabetisch das erste; deaktivierte ausgeschlossen); nur Anzeige, Fehler werden verschluckt. Test `test_area_cover.py` (ast-Harness, 7 Fälle). Die Bereichszuordnung aller zehn Cover wurde per HA-MCP gegen die Räume geprüft. Lektion: Vor der Behauptung "es gibt nur X" per Entity-Registry (Label/Bereich) suchen, nicht nur per Namen; und ein Feldname ("Rollladen") ist nicht automatisch das, was er in der UI vermuten lässt - erst die tatsächliche Bedeutung (Sperre-Switch) prüfen.

**170. Geleerte Zeitplan-Startzeiten im Raum-Formular blieben im Eintrag stehen (1.30.1).** Beim Umstellen von Büro/Küche auf Raumtypen (Lektion 168) ließen sich die individuellen Startzeiten über den Options-Flow nicht löschen: Ein geleertes `TimeSelector`-Feld kommt wie ein `EntitySelector` nicht als leerer Wert an, der Merge `{**current, **defaults}` behielt den alten Wert, und der Raum-Override ging dem Raumtyp weiter vor (Lektion 27/44/132 hatten genau das als offene Annahme vermerkt, per Diagnose bestätigt). Fix: `async_step_room()` entfernt neben `ROOM_OPTIONAL_ENTITY_KEYS` auch die sechs `_HEATING_TIME_FIELD_KEYS`, wenn sie nicht gesetzt übermittelt werden. Lektion: Eine als "unverifiziert" vermerkte Annahme über das Leeren eines Feldtyps früh gegen die echte Instanz prüfen - hier reichte ein Options-Flow-Aufruf plus Diagnose.

**171. Abwesenheit der Heizung zählte nur den exakten Zustand `not_home` - benannte Zonen (Schule, Sport) galten als "zuhause" (1.30.2).** Beim Prüfen der Kinderzimmer zeigte der Personen-Verlauf, dass Ida, Kirsten und Hannah tagsüber fast immer im Zustand eines Zonennamens stehen (Berufskolleg, Jugendheim, Sport), kaum je in `not_home`; `_is_heating_presence_away()` verlangte aber für ALLE Personen genau `not_home`, die Anwesenheits-Bremse für Comfort griff daher praktisch nie (Lektion 42/51). Fix: "weg" ist jeder Zustand außer `home` (`unknown`/`unavailable` bleiben permissiv), und erst nach `HEATING_PRESENCE_AWAY_DELAY_MINUTES` (10) ununterbrochener Abwesenheit (`_presence_away_since`, nicht wiederhergestellt) - die Personen-Zustände springen bei GPS-Rauschen im Minutentakt zwischen home und not_home; die Rückkehr wirkt sofort. Bewertet wird bei der nächsten Neubewertung (die Personen werden verfolgt, dazu der 5-Minuten-Takt), die Wartezeit ist daher 10 bis 15 Minuten. Dazu per Options-Flow (nicht im Repo): Ferien-Sperre in den vier Kinderzimmern aus (sie sperrte Comfort an Schultagen ganztägig, auch nachmittags bei gelernter Nutzung), Raumtyp "Büro" ohne Standby-Profil, Marike bekommt `person.marike`. Lektion: Eine Zustandsprüfung auf einen einzelnen Wert (`not_home`) beschreibt bei Entitäten mit offener Wertemenge (Personen-Zonen) nicht die Absicht "nicht zuhause" - den echten Verlauf der Entität ansehen, bevor man eine Bedingung darauf baut.

**172. Wartezeit der Abwesenheit nach Heizungsart (1.30.3).** Nach Lektion 171 (Abwesenheit = nicht `home`, 10 Minuten Wartezeit) fragte der Nutzer, ob Heizkörper und Fußbodenheizung unterschieden werden sollten. Ja: eine Fußbodenheizung braucht rund 2 Stunden zum Aufheizen, bei kurzen Wegen bringt Standby nach 10 Minuten kaum Ersparnis und beim Heimkommen ist der Raum kalt. Fix: `HEATING_PRESENCE_AWAY_DELAY_MINUTES_FLOOR` (60) gilt bei `heating_type == floor`, sonst 10; keine neue Einstellung (wie die Vorheizzeit-Vorbelegung), die Rückkehr wirkt weiter sofort. Per Options-Flow: alle Familienmitglieder (Ludger, Britta, Ida, Kirsten, Hannah, Marike) als Anwesenheit in Wohnzimmer, Esszimmer, Küche, Bad und den drei Fluren - ohne Personen wirkt weder die Comfort-Bremse noch die Prüfung "Licht an, aber niemand da" in der Nutzungserkennung (`_usage_active_now`). Lektion: Eine Wartezeit, die auf Trägheit reagiert, sollte zur Trägheit der Heizungsart passen - ein fester Wert für beide ist für eine der beiden falsch.

**173. Raum-Dialog oben angeheftet wie die Home-Assistant-Fenster, Heizplan-Balken in der Übersicht (1.31.0).** Nutzer: Beim Wechsel aus unserem Popup in ein Home-Assistant-Fenster (Tipp auf eine Bezeichnung) springt die Ansicht, weil unser Bottom-Sheet (Lektion 117/118) unten ansetzt; auf Rückfrage korrigierte der Nutzer meine Annahme (zentrierte Fenster): Die Home-Assistant-Fenster sind oben angebunden mit Luft nach oben. Umsetzung nur in `www/smart-climate-card.js`: Overlay `align-items:flex-start` mit Abstand `safe-area-inset-top + 40px` oben, 12 px seitlich und 16 px unten, Panel mit allen Ecken rund (28 px), Einblenden von oben (`sc-down`), Griff und Wegwischen-Code entfernt (ein oben angeheftetes Fenster wird nicht nach unten weggewischt; Schließen per Kreuz, Tippen daneben, Esc); die Abfänger für Seiten-Scrollen bleiben. Heizplan in der Gesamtübersicht: `planHtml(plan, now, compact)` ohne Wechselzeiten-Legende, jede Raumzeile mit `heizung_tagesplan` bekommt unter dem Namen einen 10-px-Balken mit Jetzt-Marke und Skala 0/6/12/18/24 (`.ov-plan`, Zeile `flex-wrap`); die Balken-CSS des Overlays musste dupliziert werden, weil die Regeln der Karte nur innerhalb der Karte gelten. Räume ohne Plan (kein Attribut) haben keinen Balken. Test `test-top.js` (Chromium 280-900 px: oben mit Luft, unten Luft, alle Ecken rund, kein Griff, mittig, kein Überlauf, Balken nur bei Räumen mit Plan, keine Legende, Skala, Segmente füllen die Zeile, Tippen daneben schließt), die vorhandenen Tests (`test-overview`, `test-head`, `test-links`, `test-lock`) unverändert grün; Aussehen in der iOS-App nicht geprüft. Lektion: Vor dem Angleichen an ein fremdes Fenster dessen echte Position vom Nutzer bestätigen lassen - meine erste Annahme (zentriert) war falsch, die Korrektur kam vor dem Bauen; und CSS einer Karte gilt nicht in einem Overlay außerhalb der Karte.

**174. Wassertank-Ansage sprach den langen Push-Text - Aussprache-Korrektur nur für die Sprachausgabe (1.31.1).** Nutzer: "Luftentfeuchters" wurde im Bad komisch ausgesprochen. Ursache: Die Wassertank-Ansage hatte (anders als die Lüftungsansagen, Lektion 105) keinen eigenen Sprachtext, sondern sprach den Push-Text mit dem Genitiv-Kompositum. Fix: fester Sprachtext `DEFAULT_TTS_MSG_TANK_FULL` ("Im {raum} ist der Wassertank voll. Bitte leeren.", auch bei der Licht-Wiederholung) und `TTS_PRONUNCIATION` (Teilstring-Ersetzung "Luftentfeuchter" -> "Luft-Entfeuchter") in `_play_tts()`; der `push_verlauf` zeigt weiter den Originaltext. Weitere Problemwörter einfach in die Liste aufnehmen. Nicht gehört/geprüft - Wirkung hängt von der TTS-Stimme ab. Lektion: Jede Ansage braucht einen eigenen, sprechgerechten Text; Zusammensetzungen, Bindestriche und Abkürzungen sind die typischen Stolpersteine.

**175. Raum-Formular blendet selten genutzte Heizungsfelder aus (1.31.2).** Nutzerfrage nach Vereinfachungen der Config-Flow-Seiten, umgesetzt wurden Punkt 2 und 3 der Vorschlagsliste: Die sechs Zeitplan-Startzeiten pro Raum (seit den Raumtypen, Lektion 168, fast überflüssig) und die feste Vorheizzeit erscheinen nur noch, wenn im Raum ein Wert gespeichert ist; die eigene Heizungs-Entität entfällt, solange "Temperaturquelle auch als Heizung" aktiv ist (Lektion 41: wird dort ignoriert). `_room_hidden_keys(defaults)` bestimmt das beim Bauen des Formulars. Stolperstein: Der Lösch-Mechanismus für geleerte Felder (`ROOM_OPTIONAL_ENTITY_KEYS` und Startzeiten, Lektion 27/170) entfernt jedes Feld, das in `defaults` fehlt - ein ausgeblendetes Feld würde dadurch beim nächsten Speichern gelöscht. Deshalb merkt sich der Options-Flow beim Anzeigen (`_room_hidden_shown`), welche Felder ausgeblendet waren, und löscht nur angezeigte. Folge: Eine neue individuelle Startzeit/Vorheizzeit lässt sich über die Oberfläche nicht mehr anlegen (bewusst, Raumtypen decken den Bedarf; Nutzer entschied sich gegen einen Schalter). Test `test_hidden.py` (ast: Sichtbarkeit, Löschen nur angezeigter Felder); Formular nicht an der echten Instanz geprüft. Lektion: Wer Felder abhängig vom gespeicherten Zustand ausblendet, muss jede Stelle prüfen, die "fehlt im Absenden" als "wurde geleert" liest.

**176. Heizplan zeigt den echten Verlauf, Popup als Bottom-Sheet nach Home-Assistant-Vorbild (1.32.0).** Nutzer (Screenshots, Büro im Homeoffice): Der Plan zeigte für Vergangenes nur Standby/Eco, obwohl real meist Comfort lief; zusätzlich passte das Popup nicht zu den Home-Assistant-Fenstern (dort volle Breite, unten bündig). Backend: `_log_heating_actual()` protokolliert den live vom Gerät gemeldeten Modus (`heizung_modus`, also inklusive Handeingriff/Auslöser/Fensterpause) als `[Startminute, Modus]` für den heutigen Tag (Attribut `heizung_tagesverlauf` + `_tag` für die Wiederherstellung per RestoreEntity, Reset um Mitternacht mit Übernahme des letzten Modus); aufgerufen im selben Live-Read wie das Anzeige-Attribut (Lektion 31/96), idempotent, "" = unbekannt (wird nicht als Start geloggt). Karte: `planHtml(plan, now, compact, history)` bildet aus Plan- und Verlauf-Einschnitten Abschnitte; bis zur Jetzt-Marke gilt der Verlauf (volle Farbe), wo keiner bekannt ist der Plan, ab jetzt der Plan mit `.plan-fut` (60 % Deckkraft); ohne Verlauf unverändert. Auch Gebäudeschutz hat jetzt Farbe/Label. Nur der live gemeldete Modus, keine Rückrechnung aus dem Recorder (nur ab dem ersten Start nach dem Update). Popup: Overlay `align-items:flex-end`, Panel volle Breite (max. 600 px), unten bündig, nur oben rund, Abstand oben `max(safe-area, 8 px)`, Griff, X als SVG (28 px), Wegwischen nach unten wieder da (am Kopf immer, im Inhalt nur bei `scrollTop <= 0`; > 110 px oder schnell schließt, sonst Rückfederung); Bereiche (`.cr-sec`, Übersichts-Kacheln) mit transparentem Hintergrund und Rahmen statt grauer Fläche. Meine Lektion-173-Annahme (oben angeheftet, Luft ringsum) war damit falsch gelesen - der Nutzer meinte die Höhe oben, nicht den Rand unten/seitlich. Tests (Scratchpad): `test-sheet.js` (Chromium 280-900 px: bündig, Ecken, Griff, X, Überlauf), `test-swipe2.js` (CDP-Touch: weit/kurz/gescrollt), `test-history.js`, `test_hlog.py` (ast-Harness des Protokolls); `test-plan.js` hat einen veralteten Titelcheck ("Heizplan heute", seit 1.23.3 "Heizplan"). Nicht in der iOS-App geprüft. Lektion: Ein "wie bei Home Assistant" muss gegen das Original an allen Rändern verglichen werden (oben, seitlich, unten, Ecken), nicht nur an dem Rand, über den gerade gesprochen wurde; und eine Anzeige "Plan vs. Ist" braucht beides getrennt gespeichert, sonst überschreibt die Gegenwart die Erinnerung.

**177. Popup: Sheet nur auf kleinen Bildschirmen, auf großen zentriert (1.32.1).** Nutzer (Screenshots Desktop): Home Assistants Fenster sind auf großen Schirmen zentriert, unser Popup war überall ein unten bündiges Sheet (Lektion 176). Rückfrage: ob sich HAs Einstellung auslesen lässt - zur Laufzeit nein, der Umschaltpunkt steckt als feste CSS-Regel im Frontend (`ha-dialog`: höchstens 450 px Breite oder 500 px Höhe = Vollbild/Sheet; aus dem Gedächtnis, nicht an der Instanz geprüft), daher dieselben Werte per Media Query (`min-width:451px and min-height:501px` = zentriert, 560 px breit, alle Ecken rund, ohne Griff, Einblenden statt Hochschieben). Das Wegwischen prüft `matchMedia` beim Berühren, die Umschaltung wirkt live. Stolperstein: Die Overrides der großen Ansicht müssen im CSS NACH den Basisregeln von Leiste und Scrollbereich stehen (gleiche Spezifität), sonst gewinnen die Basiswerte. Im Touch-Test (`isMobile`) braucht die Seite ein `meta viewport`, sonst gilt eine Layout-Breite von 980 px und die Media Query greift nicht. Test `test-sheet.js` jetzt über 13 Viewports (u. a. 450/451 px, 800x500/501, 844x390, 1280x900). Nicht in der iOS-App geprüft. Lektion: Ein "wie bei Home Assistant" gilt je Bildschirmklasse - das Original bei mehreren Größen ansehen, nicht nur am Handy.

**178. Popup-Hintergrund in der Dialogfarbe von Home Assistant, größerer Seitenrand, neues Übersichts-Symbol (1.32.2).** Nutzer (Screenshot-Vergleich Home-Assistant-Dialog vs. unser Popup): der Home-Assistant-Dialog ist heller. Ursache: Wir nutzten `--primary-background-color` (Dashboard-Hintergrund, Lektion 117), Home Assistant für Dialoge `--ha-dialog-surface-background` bzw. die Kartenfarbe; die Lektion-117-Entscheidung galt dem Vergleich mit dem Dashboard, maßgeblich ist aber der Vergleich mit den Dialogen, neben denen das Popup erscheint. Jetzt `var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--card-background-color)))`. Seitenrand der Bereiche 12 -> 20 px (Home Assistant ca. 24 pt); 22 px ließ die Zusatzzeile "Abs. Luftfeuchtigkeit" bei 393 px umbrechen (Test `test-extra.js` schlug an), 20 px passt. Das Symbol der Übersicht (`mdi:view-list`, ähnelte dem Rollladen-Symbol) ist `mdi:home-group`. Nicht in der iOS-App geprüft. Lektion: Bei "wie das Original" das Original als Maßstab nehmen, nicht eine frühere Annäherung an etwas anderes; und eine Randänderung mit dem vorhandenen Breiten-Test prüfen - er fing hier einen Umbruch, den man nicht erwartet hätte.

**179. Raum-Popup: volle Höhe auf kleinen Schirmen, Benachrichtigungen im Glocken-Menü, Sollwert mit Glühen (1.33.0).** Nutzer (Screenshots Home-Assistant-Dialog): Das Original reicht auf kleinen Geräten bis unter die Statusleiste; Benachrichtigungsmethoden als drittes Symbol (Glocke) oben rechts mit direkt darunter aufklappendem Menü (kein eigenes Feld); die Solltemperatur bleibt immer weiß, ein weicher Schein hinter Zahl und Knöpfen zeigt nur das Heizen (`hvac_action === "heating"`), Plus/Minus wie im Original (dünne graue Kreise). Umsetzung nur in `www/smart-climate-card.js`: Panel auf kleinen Schirmen `height` statt `max-height`, auf großen weiter Inhaltshöhe; `card._notifyMenu`/`notifyOut` lassen `crCompactRoom` die Zeilen an den Dialog liefern statt den Abschnitt zu zeichnen; Menü-CSS muss im Overlay dupliziert werden (Kartenregeln `.cr-*` gelten dort nicht, Lektion 173); Esc schließt zuerst das Menü. Test `test-bell.js` (Chromium), `test-std.js` ist veraltet (schlägt auch auf dem alten Stand fehl). Nicht in der iOS-App geprüft; die Schrift ist von HA geerbt, der Unterschied zum Original liegt in Gewicht/Größe der Zahl. Lektion: Ein Zustand, der schon durch ein Signal (Glühen) erkennbar ist, braucht keine zusätzliche Farbcodierung derselben Information.

**180. Sollwert im Home-Assistant-Stil (1.33.1).** Nutzer: die Zahl wie bei Home Assistant nachbauen. `scSetpointHtml()` zeigt die ganze Zahl dünn (Gewicht 300, 64 px), die Nachkommastelle klein (32 px, nur wenn nicht .0) und `°C` klein und grau; Schriftart bleibt geerbt (ein eigenes `font-family` verursachte im Test Umbrüche). Messung in Chromium: auch "21.5 °C" passt in das 130-px-Feld (kein Überlauf, 280-393 px); bei max. 340 px Breite kleinerer Knopfabstand. Nicht in der iOS-App geprüft, Größe/Gewicht sind Schätzwerte nach dem Screenshot. Lektion: Beim Vergrößern einer Zahl den Worst Case (Nachkommastelle, Einheit) messen, nicht nur den Fixture-Wert.

**181. Raum-Popup kompakter: keine Abschnittsüberschriften, Heizplan unter dem Sollwert, Geräte als Kachelreihe (1.34.0).** Nutzer (Screenshots Badezimmer): Der Inhalt war höher als der Bildschirm, beim Scrollen wippte die Seite über das Ende (leerer Streifen). Statt das Scrollen zu ändern (bewusst unverändert gelassen, "abwarten wie es sich entwickelt"), wurde der Inhalt kompakter: Überschriften (Raumklima/Lüften/Geräte) entfallen, Karten haben nur noch 8 px Abstand (`.cr-sec + .cr-sec`, wie im Licht-Dialog von Home Assistant), der Heizplan steht in der ersten Karte unter dem Sollwert, die Geräte sind eine Reihe von Kacheln (Symbol, Minuten, Kurzname) und der Text (Status/Grund, bei der Heizung Modus, Sollstellung, Gelerntes) klappt per Tipp auf die Kachel darunter auf (immer nur eines je Raum, Zustand `_devOpen` je Raum, überlebt das Neuzeichnen; Tipp auf den Text öffnet more-info der Geräte-Entität). Dazu der Sollwert im Original-Stil (Gewicht 400, 72 px, `°C` über `,0` gestapelt, Dezimale immer sichtbar) und `mdi:floor-plan` als Übersichts-Symbol. Das Badezimmer-Beispiel passt bei 393 x 852 ohne Scrollen (`scrollHeight == clientHeight`), Chromium-Test `test-devtiles.js` (280-600 px kein Überlauf, auf-/zuklappen, more-info). Verhaltensänderung: Ein Tipp auf die Gerätezeile öffnet nicht mehr direkt das Detailfenster, sondern erst den Text. Nicht in der iOS-App geprüft. Lektion: Gegen "Inhalt zu hoch" hilft zuerst weniger Platzverbrauch (Überschriften, Abstände, mehrzeilige Listen als Kacheln), nicht ein Eingriff in das Scroll-Verhalten.

**182. Raum-Popup: Heizung ohne Kachel, Beschreibung unter den Presets, Heizdauer des Ventils (1.34.1).** Nutzer: Die Heizungs-Kachel in der Gerätereihe zeigte nur, was Presets und Sollwert oben schon zeigen; die Beschreibung gehört zwischen Presets und Heizplan. Die bisherige "Laufzeit" der Heizung war die Zeit am Stück im Comfort-Modus - als Tagessumme hielt der Nutzer das nicht für relevant, ebenso "nächster Wechsel" (steht in Grafik und Legende); gewählt wurde die tatsächliche Heizzeit des Ventils heute. Backend: `_track_heating_valve()` (idempotent beim Lesen der Attribute, wie `_log_heating_actual`) zählt Abschnitte mit `hvac_action == "heating"` (ersatzweise `command_value > 0`; unavailable beendet einen Abschnitt, ohne beide Angaben kein Wert), Attribute `heizung_heizdauer_heute` (abgeschlossene Minuten), `heizung_heizdauer_tag` (Wiederherstellung per RestoreEntity, nur am selben Tag) und `heizung_heizt_seit` (laufender Abschnitt, nicht wiederhergestellt - die Neustart-Lücke zählt nicht); um Mitternacht beginnt ein laufender Abschnitt neu bei 0 Uhr. Die Karte addiert den laufenden Abschnitt live (`.cr-heatdur` rechts neben "Heizplan", vor dem Pfeil). Beschreibung `.cr-heatinfo` (seit, Grund, verhindert, Übersteuerung, gelernt; ohne Modusname und Sollstellung) mit der bestehenden Zwei-Zeilen-Kürzung `clamp()`. Kachelname "Luft­entfeuchter" mit weichem Trennzeichen (U+00AD), `.cr-dn` darf dort umbrechen statt mit "…" zu kürzen (280/300 px zweizeilig). Die Heizungszeile der normalen Karte bleibt. Tests: `test-devtiles.js` (Chromium 280-600 px: drei Kacheln, Reihenfolge Presets -> Beschreibung -> Plan, Heizdauer, kein Überlauf), `test_valve.py` (ast-Harness: Start/Ende, idempotent, command_value, Mitternacht, unavailable); nicht an der echten Instanz geprüft (ob jeder Raumregler `hvac_action` meldet - bei KNX `climate.esszimmer` laut Verlauf ja). `test-top.js` ist veraltet (Layout 1.31.0). Lektion: Bevor man eine Kennzahl umzieht, klären, was sie misst - "Laufzeit" einer Heizung war hier die Zeit im Comfort-Modus, nicht die Heizzeit; die nützlichere Zahl musste erst neu erfasst werden.

**183. Lüftungsschwellen gehören zum Raumtyp, keine globale Ebene mehr für Raumtyp-Werte (1.35.0).** Nutzerfrage: die Schwellen (Temperatur/Luftfeuchtigkeit/CO2) je Raum prüfen und mit den Raumtypen verknüpfen; danach ausdrücklich: "keine globalen Werte mehr, nur Raumprofile ändern oder je Raum eingreifen". Grundlage war ein Abgleich mit 12 Monaten Langzeitstatistik der echten Sensoren (Feuchte/CO2 Wohn-/Esszimmer, Büro, Flur KG, Bad mit Temperatur): CO2 1000/800 und Feuchte 60/50 passten, das Bad braucht 26 °C (Duschen bringen es im Winter auf 25-27 °C); für die Raumtemperaturen der Climate-Entitäten gibt es keine Langzeitstatistik (Attribute) und nur 14 Tage Recorder - Richtwerte dort sind Schätzungen. Umsetzung: `ROOM_TYPE_THRESHOLD_KEYS` in `ROOM_TYPE_KEYS`, `ROOM_TYPE_DEFAULTS` mit je sechs Schwellen, neuer Typ "Nebenraum" (`utility`, `ROOM_TYPE_FALLBACK`: gilt auch für Räume ohne/ungültigen Typ); `room_type_value()` liefert für alle Raumtyp-Schlüssel immer einen Wert, `_effective()` fällt dafür nie mehr auf global durch. Flur bleibt bei 23 °C öffnen, weil diese Schwelle im Flur OG die Klimaanlage schaltet (Nutzerentscheidung). Formulare: Raumtyp ist Pflichtfeld ohne "Kein Raumtyp" (aus `ROOM_OPTIONAL_ENTITY_KEYS` entfernt); das globale Formular verliert Schwellen, Comfort-/Standby-/Nacht-Temperatur und die Startzeiten (strings/de/en je 30 Einträge); `_apply_threshold_defaults()` entfernt diese Schlüssel statt sie aufzufüllen (sonst kämen sie bei jedem globalen Speichern zurück); das Raumtyp-Folgeformular bekommt die sechs Schwellen (Einheit/Bereich aus `_THRESHOLD_FIELDS`); die "Aktuell"-Hinweise im Raum zeigen den Typwert mit Einheit. Umstellung `_migrate_room_type_thresholds()` in `async_setup` (vor dem Einrichten der Einträge, weil sie noch die alten globalen Werte braucht): Räume ohne Typ -> Nebenraum; Raum-Overrides gleich dem Typwert werden gelöscht, bei den Schwellen auch, wenn sie nur den alten globalen Wert wiederholten (Küche 20 -> gilt jetzt 19); bewusste Abweichungen bleiben (Büro Nacht 15); globale Schlüssel entfernt, Marker `room_type_thresholds_migrated` (beim globalen Speichern erhalten, beim Neuanlegen gesetzt). Ergebnis beim Nutzer: Kinderzimmer 23->24, Büro 23->24, Küche 23/20->25/19 öffnen/schließen; Wohnzimmer, Esszimmer, Bad, Flure, HWR unverändert. Tests: `test_roomtype_thr.py` mit Platzhalter-Modulen für Home Assistant (`hastub.py`; HA selbst lässt sich unter dieser Python-Version nicht installieren) - Formularfelder je Abschnitt gegen strings, Pflichtfeld, Auflösung, Platzhalter, Folgeformular, Umstellung inkl. Einmaligkeit; gegen den alten Stand schlägt er fehl. Nicht an der echten Instanz geprüft. Lektion: Bevor man Richtwerte festlegt, die echten Verläufe ansehen - die Daten bestätigten hier mehr bestehende Werte, als sie änderten; und eine Umstellung, die alte Werte vergleichen muss, gehört vor das Einrichten der Einträge, sonst sind die Vergleichswerte schon weg.

**184. Raum-Popup: Geräte als Zeilen zu zweit, Heizungsstatus im Heizplan, Pfeile an allem Aufklappbaren (1.35.1).** Nutzer (Screenshot Badezimmer): die Geräte-Kacheln (Lektion 181) wieder wie die übrigen Einträge, aber nebeneinander; nicht erkennbar, welche Texte sich aufklappen lassen; der Heizungsstatus zwischen Presets und Heizplan gehört zur Legende; die Wechselzeiten der Legende bündig. Umsetzung nur in `www/smart-climate-card.js`: Geräte als Zeilen (Symbol, Name, Zweitzeile "12 Min · Aus", Pfeil wenn es einen Grund gibt) in einem Raster `repeat(auto-fit, minmax(140px, 1fr))` - auf dem iPhone (393 px) zwei nebeneinander, unter ca. 360 px untereinander, damit "Luftentfeuchter" nicht abgeschnitten wird; der Grund klappt über die volle Breite auf. Gekürzte Texte (`clamp()`) haben einen Pfeil, der per `_markClamped()` nach jedem Zeichnen nur bei tatsächlich abgeschnittenem Text (scrollHeight > clientHeight) oder aufgeklapptem Zustand erscheint. Heizplan: unter dem Titel eine einzeilige Kurzfassung (gewollter Modus seit, Grund), aufgeklappt Legende plus Zusätze (gelernt, verhindert, Übersteuerung); ohne Heizplan bleibt die Beschreibung als kürzbare Zeile. Legende als Raster `repeat(auto-fill, minmax(150px, 1fr))` mit `tabular-nums` (iPhone zwei Spalten, breit drei). Test `test-popup2.js` (Chromium 280-600 px, drei Geräte, Spalten, Kurzfassung, Zusätze, Pfeile, Überlauf); `test-devtiles.js` ist damit veraltet (sucht die entfallene Beschreibungszeile). Nicht in der iOS-App geprüft. Lektion: Ein Hinweis "lässt sich aufklappen" (Pfeil) darf nur dort stehen, wo wirklich etwas verborgen ist - bei gekürzten Texten nach dem Zeichnen messen statt pauschal anzeigen; und Zusatzinformation zu einer Grafik (Heizungsstatus) gehört an die Grafik, nicht als eigener Block daneben.

**185. Raum-Popup: Geräte wieder untereinander, nur ein Bereich offen, Dusche ohne Aufklappen (1.35.2).** Nutzer (Screenshot Badezimmer): Pfeil bei "Empfehlung" vertikal mittig, Überschrift allein ("seit ..." darunter), immer nur ein aufgeklappter Bereich, und ob die Dusche überhaupt aufklappen muss (nur zwei Zustände, der Text enthielt nur die Startzeit). Auf den Hinweis, dass "Luftentfeuc…" in der halben Breite gekürzt wird, wollte der Nutzer die Geräte wieder untereinander (zwei nebeneinander war erst seit 1.35.1). Umsetzung nur in `www/smart-climate-card.js`: `row()` kennt `subPre` (Zeile zwischen Überschrift und gekürztem Text); `.cr-clampwrap` mit `align-items: center`; Geräte als Spalte, der Grund steht direkt unter seiner Zeile statt unter allen; Dusche mit Zweitzeile "hh:mm · X Min" bzw. "seit hh:mm · X Min", ohne `data-dev`, mit `data-rowent` (Tipp -> more-info); `_collapseRoom(room, keep)` klappt Heizplan (`_planOpen`), Gerät (`_devOpen`) und die Begründungen (`_expandedCells` `<Raum>|reason`/`|heat`) eines Raums zu, aufgerufen beim Öffnen eines Bereichs - nur für `.cr-clampwrap`, die Kürzungen der normalen Karte bleiben unabhängig. Test `test-popup3.js` (Chromium 280-600 px: untereinander, Name nicht gekürzt, Dusche ohne Pfeil mit more-info, Empfehlung-Aufbau, Pfeil mittig, Akkordeon in allen Richtungen, Zustand überlebt Neuzeichnen); `test-popup2.js` ist damit veraltet (erwartet zwei Spalten). Lektion: Ein "Hälfte-Hälfte"-Layout lohnt nur, wenn die Inhalte in die halbe Breite passen - sobald ein Pfeil oder ein langer Name dazukommt, ist die Liste untereinander klarer; und ein Akkordeon braucht eine zentrale Zuklapp-Funktion für alle Bereichsarten, nicht je Bereich eine eigene Logik.

**186. Duschzeile wieder ausführlich (1.35.3).** Nach Lektion 185 (Geräte untereinander, volle Breite) wünschte der Nutzer den ursprünglichen, ausführlicheren Text, aber weiter in einer Zeile mit der Dauer: "Letzter Start hh:mm · X Min", beim Duschen "Luftfeuchtigkeit steigt schnell · seit hh:mm · X Min"; diese Zeile bricht bei Platzmangel um (`.cr-wrap`) statt mit "…" zu enden. Test `test-popup3.js` um die laufende Dusche bei 280/393 px ergänzt. Lektion: Wenn ein Layout-Wechsel Platz zurückgibt (halbe -> volle Breite), auch die Texte prüfen, die vorher nur aus Platzgründen gekürzt wurden.

**187. Raum-Popup ohne Aufklappen bei Empfehlung und Geräten, gelernte Nutzung als ein Block, weniger Abstand unten (1.35.4).** Nutzer (Screenshots Badezimmer): (a) iOS zeigte einen Scrollbalken, obwohl der Inhalt sichtbar passte - der Scrollbereich hatte unten den vollen Home-Balken-Abstand (`env(safe-area-inset-bottom)`, ca. 34 pt) plus 10 px Kartenpolster, zusammen rund 7 pt zu viel; jetzt `max(8px, env(...) - 20px)` und 6 px Polster. (b) Luftentfeuchter/Klimaanlage: Grund als dritte Zeile, kein Aufklappen, Tipp öffnet more-info des Geräts. (c) Empfehlung: Chip rechts in der Überschriftzeile (`row({chipTop})`, `.cr-ptop`), "seit" und volle Begründung über die ganze Breite, kein Aufklappen. (d) Heizplan: Kurzzeile ohne den Grund aus der Nutzungserkennung ("Gelernt: ..."), aufgeklappt ein gemeinsamer Block `.plan-learned` (gelernter Grund, "Werktag: ...", "Wochenende: ...", `learnedBlock()` ersetzt " und " durch Kommas); ohne Heizplan bleibt die gekürzte Beschreibung mit allen Teilen. Damit gibt es keine Geräte-Aufklappung mehr: `_devOpen`, `_collapseRoom()` und das Akkordeon aus Lektion 185 entfielen (nur noch der Heizplan klappt auf). Test `test-popup4.js` (Chromium 280-600 px: Chip in der Titelzeile, Begründung vollständig, Geräte ohne Pfeil mit Grundzeile und more-info, Kurzzeile ohne "Gelernt", Gelernt-Block, 393 x 852 ohne Scrollen, ohne Heizplan); `test-popup3.js` ist damit veraltet. Nicht in der iOS-App geprüft (Safe-Area simuliert nur als 0). Lektion: Ein Scrollbalken bei "passendem" Inhalt ist fast immer ein Abstand, der nur auf dem Zielgerät existiert (Safe-Area) - ihn in die Rechnung einbeziehen, nicht nur den sichtbaren Inhalt; und Aufklappen lohnt nur für Inhalte, die sonst wirklich zu viel Platz brauchen.

**188. Handänderung am Heizungs-Preset ging bei einem HA-Neustart verloren (1.35.5).** Nutzerfrage: werden manuelle Preset-Änderungen nach einem Neustart auf den Standard zurückgesetzt? Aus dem Code abgeleitet (nicht an der Instanz nachgeprüft) zwei Wege: (1) Die Übersteuerung wird zwar per RestoreEntity wiederhergestellt, aber die erste Neubewertung läuft oft, bevor KNX die `climate`-Entität geladen hat; `_device_entity_missing()` (Lektion 33: fehlend = Heizung gibt es nicht mehr) verwarf die Übersteuerung und setzte `_heating_state` zurück, nach dem Erscheinen wurde der Plan-Modus gesendet. (2) Eine Handänderung wurde erst bei der nächsten Neubewertung erkannt (Geräte-Entität nur für die Anzeige verfolgt, Lektion 96) - ein Neustart in diesen bis zu 5 Minuten machte sie zum "eigenen Befehl". Fix: `_heating_entity_pending()` (fehlt, aber HA startet noch oder die Entität ist in der Registry aktiv eingetragen) - dann behalten `_resolve_heating_override()` die Übersteuerung und `_update_heating()` den Tracker, es wird nichts gesendet; deaktiviert/gelöscht bleibt Lektion 33. `_handle_device_state_change()` startet bei geändertem `preset_mode`/`temperature` der Heizung eine Neubewertung (nicht beim Erscheinen und nicht bei der Ist-Temperatur). Stub-Test `test_pending.py` (ast, 10 Fälle). Lektion: "Entität fehlt" hat beim Start eine andere Bedeutung als im Betrieb - wer bei fehlender Entität Zustand verwirft, muss den Start (und eine noch ladende Integration) ausnehmen; die Registry unterscheidet "noch nicht geladen" von "deaktiviert".

**189. Heizplan-Legende in drei Spalten (1.35.6).** Nutzer (Screenshot Badezimmer): die Wechselzeiten der Legende sollen dreispaltig stehen. Gemessen (Chromium, Text plus Punkt): bei 393 pt sind 329 px frei, die Einträge brauchten 100-107 px ("08:01 Standby"), "Eco (Nacht)" 112-132 px, "Gebäudeschutz" 130-154 px - also zwei Spalten. Umsetzung nur in `www/smart-climate-card.js`: Legende `font-size` 0,78 em (12,5 px), Spaltenabstand 8 px, Raster `repeat(auto-fill, minmax(max(96px, calc((100% - 16px) / 3)), 1fr))` (höchstens drei Spalten, bei zu wenig Platz zwei); "Eco (Nacht)" heißt in der Legende "Eco" (nicht "Nacht", Nutzerkorrektur), "Gebäudeschutz" wird vom bereits vorhandenen `text-overflow: ellipsis` gekürzt (Nutzervorschlag, kein eigener Kurzname), voller Name im `title`. Gemessen: ab 375 pt drei Spalten, 360 und darunter zwei, nur "Gebäudeschutz" wird gekürzt; Breiten 280-900 px kein Überlauf. Test `measure-legend2.js` (Scratchpad). Lektion: Eine Spaltenzahl vorab mit den echten Textbreiten (inklusive des längsten möglichen Eintrags) rechnen, bevor man sie zusagt; und einen Nutzervorschlag, der mit vorhandenen CSS-Mitteln auskommt (Ellipsis), einem eigenen Kurznamen vorziehen.

**190. Gerätezeilen im Raum-Popup mit Zustands-Chip und "Laufzeit / Letzter Start" (1.35.7).** Nutzer: Der Zustand (Läuft/Aus) soll als Chip rechts stehen (wie "Schließen" bei der Empfehlung), die Statuszeile "Laufzeit: 12 Min · Letzter Start 10:14" (Laufzeit zuerst, mit Vorsatz). Die Startzeit gab es bisher nur bei der Dusche; Backend `binary_sensor.py`: `_dehumidifier_last_start`/`_ac_last_start` werden beim Lesen der Attribute gesetzt, solange das Gerät läuft (= `_on_since`), und bleiben danach stehen; Attribute `luftentfeuchter_letzter_start`/`klimaanlage_letzter_start`, per RestoreEntity wiederhergestellt (ohne gespeicherten Wert beim ersten Start nach dem Update der laufende Lauf, sonst keiner). Karte: `row`-ähnlicher Aufbau je Gerät (`.cr-ptop` mit Chip), `start`/`on` je Gerät, Dusche mit Grund-Zeile "Luftfeuchtigkeit steigt schnell" während des Duschens. Test `test_laststart.py` (ast-Auszug der beiden Geräteblöcke, 6 Fälle, schlägt ohne die Änderung fehl) und `test-popup5.js` (Chromium 280-600 px: Chips, Statuszeile, Chip in der Titelzeile). Backend und Karte in einer Version (zuerst als 1.35.7/1.35.8 angekündigt), weil die Karte ohne das Attribut nur die Dauer zeigt. Lektion: Eine Anzeige, die auf einem bisher nur für ein Gerät gespeicherten Wert aufbaut, braucht den Wert für alle gleichartigen Geräte im Backend - und einen Rückfall, solange er noch fehlt.

**191. Eine echte Dusche wurde in drei Stücke zerlegt - Pausen werden zusammengefasst (1.35.8).** Nutzerfrage (Karte: "Letzter Start 00:59 · 2 Min"): wieso hat die Dusche um 00:59 gelaufen? Der Verlauf (HA-MCP, Sensor `binary_sensor.badezimmer_dusche_aktiv` plus Feuchte/Fenster) zeigte eine echte Dusche (Feuchte 44 -> 81 %, Fenster zu, 00:40-01:05), die Erkennung meldete aber drei Starts (00:42-00:48, 00:57-00:58, 00:59-01:02), die Karte nur den letzten. Ursache (meine erste Vermutung - zwei Punkte unter dem Höchstwert - war falsch): das Ende um 00:48:29 kam von der Regel "seit 3 Minuten kein neuer Höchstwert" (66,83 % um 00:45:28, danach 64 %, 62 %), also einer kurzen Pause mitten in der Dusche. Fix in `_update_shower_state()`: nach einem Ende merkt sich `_shower_ended_at`/`_shower_series_start`; beginnt innerhalb von `SHOWER_MERGE_MINUTES` (10) wieder eine Dusche, bleibt `_shower_on_since`/`_shower_last_start` beim ersten Start, die Dauer läuft über alles, `_shower_long_announced` bleibt erhalten (keine Doppelansage); `_begin_shower_tracking()` setzt die Höchstwert-Zeit auf "jetzt" (sonst endete die fortgesetzte Dusche sofort wegen der alten Startzeit). Zusätzlich auf Zusage an den Nutzer das Absinken-Kriterium von 2 auf 3 Punkte (`SHOWER_END_HUMIDITY_DROP`); die 3-Minuten-Regel blieb (die Zusammenfassung deckt solche Pausen ab). Stub-Test `test_shower_merge.py` (ast-Auszug, 9 Fälle, schlägt ohne die Änderung fehl). Nicht an der echten Instanz geprüft. Lektion: Vor dem Erklären einer Ursache den Zeitstempel des tatsächlichen Auslösers gegen die Regeln halten (00:48:29 = 00:45:28 + 3 min) - die zuerst genannte Regel passte nicht; und wer eine Anzeige "letzter Lauf" baut, muss mit zerlegten Läufen rechnen.

**192. Raum-Popup: Heizung bei der Temperatur, Luftfeuchtigkeit bei der Lüftung (1.35.9).** Nutzerfrage (Screenshot Badezimmer): ob Sollwert/Heizung nach oben zur Ist-Temperatur gehören. Bisher: Karte 1 Temperatur, Luftfeuchtigkeit, CO2, Sollwert, Presets, Heizplan; Karte 2 Fenster, Empfehlung. Neu (nur `www/smart-climate-card.js`): `vals` (Temperatur) und `humVals` (Luftfeuchtigkeit, CO2) getrennt; mit Heizung (Thermostat-Platzhalter, Heizplan oder Heizungsbeschreibung) steht in Karte 1 Temperatur, Sollwert, Presets, Heizplan und in Karte 2 Luftfeuchtigkeit, CO2, Fenster, Empfehlung (die Empfehlung nennt meist genau diese Werte); ohne Heizung bleibt es bei Temperatur plus Luftfeuchtigkeit in einer Karte; ohne Luftfeuchtigkeit/CO2/Fenster entfällt die Lüften-Karte. Höhe unverändert (Badezimmer passt bei 393 x 852 ohne Scrollen). Test `test-layout.js` (Chromium 280-600 px: Reihenfolge Temperatur < Sollwert < Heizplan < Luftfeuchtigkeit < CO2 < Fenster < Empfehlung, Karten je Fall, Überlauf); Stolperstein im Test: "Luftfeuchtigkeit" steht auch im Begründungstext der Empfehlung - Negativprüfungen auf eine Bezeichnung nicht auf den ganzen Kartentext machen. Lektion: Eine Karte nach Thema gliedern (Heizen / Lüften), nicht nach Messgröße - und die Sonderfälle (ohne Heizung, ohne Feuchte, ohne Fenster) einzeln testen.

**193. Kinderzimmer sprangen im Betrieb ständig zwischen Comfort und Standby - die automatische Vorheizzeit war ein Regelkreis (1.35.10).** Nutzerfrage: warum springen die Kinderzimmer immer wieder von Comfort auf Standby? Verlauf von `climate.zimmer_kirsten` (HA-MCP): Comfort um 09:01:12, Standby um 09:01:44, Comfort 09:11:12, Standby 09:21:44, Comfort 09:31:12, Standby 09:46:44, ... jeweils Standby unmittelbar nach einer Temperaturstufe (19,0 -> 19,1 usw.), Comfort wieder beim nächsten 5-Minuten-Takt. Ursache: `_get_learned_heating_mode()` heizt vor, wenn die Stunde von "jetzt + Vorheizzeit" genutzt wird; die Vorheizzeit wird bei jeder Neubewertung aus dem Abstand zum Sollwert neu gerechnet (hier 184 min je K, 276 min um 10:26). Steigt die Temperatur um 0,1 K, schrumpft sie um rund 18 min, "jetzt + Vorheizzeit" rutscht vor die Nutzungsstunde zurück -> Standby (die Temperatur steigt nicht mehr), bis die Zeit die Grenze wieder einholt -> Comfort. Der Raum pendelt damit genau um den Grenzfall "rechtzeitig fertig" (Sägezahn). Dasselbe galt für das Zeitplan-Vorheizen. Zusätzlich: Ida/Hannah bekamen morgens 20 Minuten Comfort (07:40-08:00), weil der Zeitplan-Comfort ab 08:00 vorgeheizt wurde, ab 08:00 aber das Gelernte (Stunde ungenutzt) Vorrang hatte. Fix in `binary_sensor.py`: einmal begonnenes Vorheizen wird festgehalten (`_preheat_until` = Beginn der Nutzungsstunde bzw. `_schedule_preheat_until` = Comfort-Start des Zeitplans) und läuft bis dahin durch; Zeitplan-Vorheizen entfällt, wenn das Gelernte für die Zielstunde "ungenutzt" sagt (`_learned_unused_at()`); die AUTOMATISCHE Vorheizzeit ist auf 60 (Heizkörper) bzw. 120 min (Fußbodenheizung) gedeckelt (`HEATING_PREHEAT_AUTO_MAX_MINUTES`, die feste Zeit bleibt). Stub-Test `test_preheat_latch.py` mit einem kleinen Regelkreis (Vorheizzeit 184 min/K, Temperatur steigt nur im Comfort): gegen den alten Stand schlägt er mit dem Sägezahn fehl, mit der Änderung bleibt es durchgehend Comfort; dazu Zeitplan-Latch, Ida-Fall, Ziel unbekannt. Nicht an der echten Instanz geprüft. Lektion: Eine Größe, die aus dem Zustand berechnet wird, den die Entscheidung selbst verändert (hier Vorheizzeit aus der Temperatur, die das Heizen erhöht), braucht eine Haltefunktion (Latch) oder Hysterese - sonst entsteht ein Regelkreis, der um die Schaltschwelle pendelt; und ein Verlauf mit regelmäßigen Wechseln zeigt die Ursache schon im Muster (hier: Standby genau bei jeder Temperaturstufe).

**194. Raum-Popup: Klammertext der Geräte in eigener Zeile, Luftfeuchtigkeit/CO2 wieder bei der Temperatur, Heizplan geglättet (1.35.11).** Drei Nutzerwünsche (Screenshots Badezimmer). (1) Der Grund der Gerätezeilen ("Luftfeuchtigkeit unter Schwelle (Einspeiseleistung zu gering)") brach mitten in der Klammer um; `parenBreak()` (Lektion 97) setzt jetzt auch im Popup jeden Klammertext in eine eigene Zeile (nach `esc()`, keine neue Injektionsfläche). (2) Luftfeuchtigkeit und CO2 stehen wieder in Karte 1 bei der Temperatur, aber unter dem Heizplan; Karte 2 enthält nur noch Fenster und Empfehlung (Test `test-layout.js` angepasst). (3) Der Heizplan zeigte Mini-Abschnitte wie "05:06 Komfort, 05:09 Eco": `_heating_day_plan()` wertet den Modus an vollen Stunden, Startzeiten und diesen Zeitpunkten minus Vorheizzeit aus, zwei verschobene Zeitpunkte liegen so nur Minuten auseinander. `_smooth_day_plan()` schlägt Abschnitte unter `HEATING_PLAN_MIN_SEGMENT_MINUTES` (30) dem vorherigen zu (erster und gerade laufender Abschnitt bleiben), danach werden gleiche Nachbarn zusammengefasst - nur die Anzeige, die Steuerung ist unberührt; eine feste Vorheizzeit unter 30 Minuten (Heizkörper 20) wird dadurch im Plan nicht mehr als eigener Abschnitt gezeigt. Offen (vom Nutzer nicht gewählt): ein Glätten des Gelernten selbst (einzelne ungenutzte Stunde zwischen genutzten), das das echte Verhalten ändern würde - erst nach einigen Tagen Beobachtung. Stub-Test der Glättung, nicht an der echten Instanz geprüft. Lektion: Eine Anzeige, die aus Auswertungszeitpunkten mit unterschiedlichen Verschiebungen zusammengesetzt wird, erzeugt Artefakte an den Nahtstellen - eine Mindestlänge für Abschnitte ist die einfachste Absicherung.

**195. Raum-Popup: kurze Begründungen, Chip "Kein Bedarf", Heizplan-Legende auf 9 Einträge begrenzt (1.35.12).** Nutzer (Screenshots Badezimmer): Der Empfehlungstext soll kürzer werden, ohne Aufklappen ("Lüften entfeuchtet" und "Obergrenze" weg, "Luftfeuchtigkeit (70 %) liegt über 60 %."), bei "Aktuell keine Empfehlung" fehlte ein Chip, und die Legende des Heizplans soll nie größer als drei Zeilen à drei Spalten werden. `reasonSentence()` (gilt für Popup und normale Karte) nennt nur noch Messwert in Klammern und Grenze als Zahl, die Folge ("Lüften kühlt", "weiteres Lüften nicht nötig") entfällt, weil der Chip und die Werte sie schon sagen; `planHtml()` zeigt bei mehr als 9 Wechseln 8 Einträge plus "…" (Tooltip: übrige Zeiten). Zur Heizplan-Glättung (Lektion 194): Die "05:06 Komfort / 05:09 Eco"-Reste kamen NICHT vom Plan, sondern vom echten Verlauf (`heizung_tagesverlauf`, das Gerät hatte wirklich 3 Minuten Komfort gemeldet) - meine Erklärung "HA-Neustart nötig" war falsch; der Nutzer wollte den Verlauf bewusst unverändert lassen (soll die Realität zeigen). Aufgeräumt: der versehentlich eingecheckte Ordner `undefined/` (Test-Screenshots) ist entfernt. Test `test-legend.js` (5, genau 9, 10 Einträge). Lektion: Bei "Anzeige zeigt noch den alten Zustand" zuerst das Attribut an der Instanz lesen, bevor man eine Ursache behauptet - hier hätte ein einziger `ha_get_state` die falsche Erklärung verhindert.

**196. Raum-Popup: Chips vertikal mittig, Fenster-Status als Chip, Legende größer und enger (1.35.13).** Nutzer (Screenshot Badezimmer): Abstand der Legenden-Zeilen verringern und dafür die Schrift etwas größer, das "…" fällt kaum auf; der Fenster-Status soll wie die anderen ein Chip sein, und alle Chips sollen vertikal mittig zu Überschrift und erster Statuszeile stehen (bisher bündig mit der Überschrift). Zu "Werte außerhalb der Norm anders einfärben" stellte sich heraus, dass sie schon farbig sind (Hauptwerte nach Normalbereich, abs. Luftfeuchtigkeit als Freigabe rot) - der Nutzer ließ es so. Umsetzung nur in `www/smart-climate-card.js`: `row()` baut mit `chipTop` einen Kopfblock `.cr-hd` (links `.cr-hdl` mit Überschrift und erster Statuszeile, rechts der Chip, `align-items: center`), weitere Zeilen (Begründung) laufen darunter; die erste Statuszeile ist `subPre` ("seit ...") oder, falls keine, `sub` (Fenster, "Aktuell keine Empfehlung"); Geräte analog (`.cr-dhd`). `.cr-ptop` entfällt. Legende `0,86 em`, Zeilenhöhe 1,35, `row-gap` 1 px; das "…" ist fett, größer und in Textfarbe (`.plan-more`). Tests: `test-popup4/5` (Chip-Mitte gegen Kopfblock-Mitte, ±2 px), `test-chipcenter.js`, `test-legend.js`. Nicht in der iOS-App geprüft. Lektion: Soll ein Element "mittig zu mehreren Zeilen" stehen, gehört es mit diesen Zeilen in einen gemeinsamen Flex-Block - nicht per Hand-Offset an eine einzelne Zeile gehängt.

**197. Raum-Popup: Heizplan-Kurzzeile in die Titelzeile, Zusatztexte enger (1.35.14).** Nutzer (Screenshot Badezimmer): Der Heizplan-Bereich ist zu hoch, und "Komfort seit ..." in eigener Zeile stört. Zwei Varianten vorgeschlagen, Nutzer wählte B: Titelzeile `Heizplan · Komfort seit 08:44` links (`.cr-plant`, einzeilig, mit "…" gekürzt), `26 Min geheizt` und Pfeil rechts; die eigene Kurzzeile entfällt. Die Zusätze unter der Legende (`.plan-extra`, `.plan-learned`) laufen mit Zeilenhöhe 1,3, Schrift 0,86 em und ohne Zeilenabstand; "Gelernt: genutzt (5 von 9 Wochenend-/Freitagen)" wird zu "Gelernt (5 von 9 Tagen)". Nur `www/smart-climate-card.js`; Tests `test-popup4/5` angepasst. Nicht in der iOS-App geprüft. Lektion: Eine Zusatzzeile, die nur kurz Zustand nennt, gehört in die Titelzeile des Blocks, wenn dort Platz ist.

**198. Raum-Popup: ganzer Heizplan-Block klappt per Tipp auf/zu (1.35.15).** Nutzerfrage, ob die ganze Fläche des Heizplans zum Auf-/Zuklappen taugt. `data-plan-toggle`, `role="button"` und `aria-expanded` sitzen jetzt auf `.cr-planfold` statt nur auf der Titelzeile (der Klick-Handler nutzt `closest("[data-plan-toggle]")`, Zustand wie bisher je Raum in `_planOpen`); Zeiger-Cursor auf dem Block. Nur `www/smart-climate-card.js`, `test-planfold.js` um Tipps auf Balken, Legende und Skala ergänzt. Nicht in der iOS-App geprüft. Lektion: Wo ein Handler per `closest()` delegiert, genügt es, das Attribut auf den Container zu verschieben - keine neue Logik nötig.

**199. Raumtyp-Richtwerte nach Grundprinzip überarbeitet (1.35.16).** Nutzer: Standby/Eco passen "vorne und hinten nicht", die Zeiten sollen grundsätzlich je Raumtyp stimmen, individuelle Einstellungen sollen weg. Prinzip: Komfort = Raum genutzt, Standby = geplant tagsüber ungenutzt (lohnt nur bei mehreren Stunden, Fußbodenheizung erst ab ca. 6 h), Eco/Nacht = Schlafenszeit; Ausnahmen fangen Anwesenheit, Gelerntes und Auslöser ab, der Zeitplan beschreibt nur den Normalfall. Änderungen in `ROOM_TYPE_DEFAULTS`: Wohnraum Nacht Werktag 23:00 -> 22:30, Schlafzimmer neu Standby 07:30/09:30, Kinderzimmer neu Standby Werktag 07:30 (Wochenende keiner). Bestandsstand per Diagnose gelesen: einzige individuelle Abweichungen waren `room_type_profiles.office` (Standby-Start leer) im globalen Eintrag und `heating_night_temp: 15` im Raum Büro/Schlafzimmer (Typ Schlafzimmer, Auslöser Schalter Homeoffice); beide per Options-Flow entfernt. Bad bekommt den Auslöser `binary_sensor.badezimmer_dusche_aktiv` (Comfort, 5 min Verzögerung, 60 min Nachlauf) für den Abend. Lektion: Vor dem Entfernen "individueller Einstellungen" erst per Diagnose lesen, was tatsächlich abweicht - hier waren es nur zwei Werte.

**200. Duscherkennung endete bei gesättigtem Feuchtesensor 10 Minuten nach der Sättigung, obwohl die Dusche lief (1.35.17).** Nutzer (Screenshot Badezimmer, 21:57): Dusche "Aus", obwohl sie lief. Verlauf (HA-MCP): Start 21:43:57, Sensor 99 % ab 21:44:36 (danach keine Meldung mehr), Temperatur stieg weiter bis 24,7 °C (21:53:50), Ende 21:54:40 "Anstieg unter der Schwelle". Ursache: Die Rate wird über ein 10-Minuten-Fenster gerechnet; sobald der Startwert (48 %) um 21:54:36 herausrutscht, bleibt nur 99 % -> Rate 0. Das Temperatur-Kriterium (Lektion 101) kann eine Dusche nur beenden, nie am Leben halten. Fix in `_update_shower_state()`: `_track_shower_temp_rise()` merkt, wann die Temperatur zuletzt auf einen neuen Höchstwert stieg; `_shower_saturated_keep_alive()` hält die Dusche am Leben, solange die Feuchte >= 97 % ist, der letzte Anstieg höchstens `SHOWER_TEMP_RISE_RECENT_MINUTES` (8, die Sensormeldungen kommen alle 2-6 min) zurückliegt und die Dusche weniger als `SHOWER_SATURATED_MAX_MINUTES` (30) läuft; das Ende kommt dann über das bestehende Temperatur-Kriterium. Stub-Test `test_shower_sat.py` mit dem echten Verlauf von heute (Ende erst nach Temperatur-Plateau, Abfall beendet sofort, Sicherheitsnetz, flache Temperatur wie bisher; gegen den alten Stand schlägt er fehl). Nicht an der echten Instanz geprüft. Lektion: Ein Kriterium, das nur beenden kann, hilft nicht, wenn die Rate-Logik das Ende selbst erzeugt - der Verlauf des tatsächlichen Auslösers (hier der herausrutschende Startwert) zeigt es.

**201. Reste von Raum-Temperaturen im Preset-System per Migration entfernt (1.35.18).** Nutzer: der Rest `heating_night_temp: 15` im Raum Büro/Schlafzimmer (Lektion 199: im Formular nicht mehr entfernbar) soll per Migration verschwinden. `_purge_unused_room_setpoints()` in `__init__.py` (läuft bei jedem `async_setup_entry` eines Raum-Eintrags) löscht `heating_comfort_temp`/`_standby_temp`/`_night_temp`/`heating_threshold_temp` aus dem Raum, wenn das globale Heizungssystem "Preset-System" ist (der Raumregler gibt die Sollwerte vor, nichts liest sie, das Formular bietet sie nicht an). Im Setpoint-System bleiben sie unberührt, weil sie dort gültige Raum-Overrides sein können; wer später auf Setpoint zurückschaltet, setzt Temperaturen über den Raumtyp. Stub-Test `test_purge_setpoints.py` (Preset entfernt, Setpoint bleibt, nichts zu tun, globaler Eintrag unberührt, ohne globalen Eintrag). Nicht an der echten Instanz geprüft (wirkt beim nächsten HA-Start). Lektion: Eine Migration, die Werte löscht, an die Bedingung binden, unter der sie wirklich unbenutzt sind (hier Preset-System), statt pauschal alle Räume zu bereinigen.

**202. Nacht-Startzeit richtet sich nach dem Folgetag (1.35.19).** Nutzerfrage: Gelten die Wochenende-Abendzeiten am Freitag- und Samstagabend, weil Sonntag wegen des Werktags nicht dazu zählt? Code geprüft (`_scheduled_profile_starts`): Der Wochentyp richtete sich nach dem Tag, an dem das Profil startet - Freitagabend zählte als Werktag, Sonntagabend als Wochenende, also genau andersherum als logisch. Fix: `_scheduled_profile_starts(weekday)` bekommt den Wochentag statt eines Bools; Komfort und Standby nutzen weiter den Tag selbst, die Nacht den Folgetag (`(weekday + 1) % 7 >= 5`): Freitag- und Samstagabend Wochenende-Zeit, Sonntag bis Donnerstag Werktag-Zeit. Die Aufrufer (`_get_scheduled_heating_mode`, Heizplan-Kandidaten) übergeben `now.weekday()` bzw. den Vortag. Nicht geändert: die Nutzungserkennung (`_usage_day_type`, zählt den Tag selbst) und der Ferien-/Werktagssensor (wirkt nur auf Komfort). Verhaltensänderung für alle Räume mit Nacht-Profil. Stub-Test `test_night_daytype.py` (Nacht je Wochentag, Komfort nach dem Tag selbst, Modus Fr 20:45/21:15, So 20:45, Sa 07:00, Mo 06:00; gegen den alten Stand schlägt er fehl). Nicht an der echten Instanz geprüft. Lektion: Ein Profil, das über Mitternacht in den nächsten Tag reicht, gehört dem Tagestyp des Tages, an dem es endet bzw. für den es gedacht ist - bei jeder "Werktag/Wochenende"-Einteilung fragen, welcher Tag gemeint ist.

**203. Raum-Popup blieb beim Festhalten halb verschoben stehen und ließ sich nur noch nach unten ziehen (1.35.20).** Nutzer (Screenshot Badezimmer: Panel um etwa die halbe Bildschirmhöhe nach unten verschoben, Inhalt unten abgeschnitten): Hält man den Finger nach dem Öffnen auf dem Popup, "friert" es irgendwann ein. Ursache (aus dem Code abgeleitet, nicht am Gerät reproduziert): Die Karte im Dialog zeichnet sich bei jedem `hass`-Update per `innerHTML` neu (2-Sekunden-Takt). Wird das berührte Element dabei ersetzt, schickt iOS `touchmove`/`touchend` nur noch an den entfernten Knoten - das Panel bekam kein `touchend`, `swipeEnd` lief nie, `transform` und `transition:none` blieben stehen; eine neue Geste nach oben änderte nichts, weil der Zug erst bei `dy > 8` nach unten beginnt. Fix nur in `www/smart-climate-card.js`: (1) `touchmove`/`touchend`/`touchcancel` werden am `touchstart`-Ziel selbst registriert (`ev.target`) und beim Ende entfernt; (2) solange ein Finger liegt (`touching()`, höchstens 10 s ohne Ereignis), zeichnet der Takt (`tick()`) nichts neu und holt das nach dem Loslassen nach; ohne Ereignis seit 10 s federt das Panel zurück (Sicherheitsnetz, bewusst nicht 1,5 s: ein ruhig gehaltener Finger ist legitim); (3) `touchstart` verwirft eine liegen gebliebene Verschiebung; (4) die Scroll-Sperre ignoriert Bewegungen unter 3 px (ein erstes `touchmove` mit `dy = 0` brach sonst das Scrollen ab). Test `test-touchlost.js` (Chromium: gezogen, kein Neuzeichnen beim Halten, berührtes Element entfernt, Rückfederung, Rest wird beim Antippen verworfen; gegen den alten Stand schlägt er mit 2 Prüfungen fehl); vorhandene Dialog-Tests unverändert grün. Nicht in der iOS-App geprüft. Lektion: Wer Touch-Ereignisse an einem Container abfängt, der sich bei jedem Update neu zeichnet, verliert sie, sobald das berührte Kind ersetzt wird - Listener am `touchstart`-Ziel binden und während einer Geste nicht neu zeichnen; und ein Zwischenzustand (Verschiebung) braucht immer einen Weg zurück, der nicht von genau dem Ereignis abhängt, das verloren gehen kann.

**204. Vorheizzeit höchstens 60 Minuten, Begründung im Heizplan, Schrift wie Home Assistant (1.36.0).** Nutzerfrage (Esszimmer und Flur EG standen früh auf Comfort, Flur KG nicht): Alle fünf Räume waren gleich konfiguriert (Fußbodenheizung, automatische Vorheizzeit). Die Unterschiede kamen aus den Messwerten: Flur EG hat 0,6 K Abstand und 0,24 K/h Rate -> 150 Min., auf 120 begrenzt; Flur KG hat den Comfort-Sollwert 18 °C am KNX-Regler und ist schon warm -> 0; das Esszimmer hat noch keine gemessene Rate und bekam deshalb pauschal die feste Vorbelegung 120 Min., egal wie warm der Raum war. Meine erste Antwort ("Fußbodenheizungen heizen bis zu 2 Stunden vor") war zu pauschal - die Vorheizzeit entsteht aus Abstand und Rate, nur ohne Rate gilt der feste Wert. Fix: Obergrenze UND feste Vorbelegung für Fußbodenheizung 120 -> 60 Min. (`HEATING_PREHEAT_AUTO_MAX_MINUTES`, `DEFAULT_HEATING_PREHEAT_MINUTES`); `_preheat_lead_minutes()` gibt auch ohne Rate 0 zurück, wenn Ist >= bekannter Comfort-Sollwert; neues Attribut `heizung_vorheizung` ({grund: warm/berechnet/begrenzt/keine_rate/fest, minuten, soll, ist, rate, grenze}); die Karte zeigt es als Zeile im aufgeklappten Heizplan (`heatingInfo().preheat`). Der Comfort-Sollwert beim Preset-System ist nur im Speicher (`_comfort_setpoint_cache`) und nach einem Neustart unbekannt, bis einmal Comfort gemeldet wurde - bis dahin gilt weiter der feste Wert. Folge: Der Flur EG heizt ab 05:00 statt 04:00 und erreicht 19 °C zum Comfort-Beginn vermutlich nicht ganz (Rate 0,24 K/h). Schrift: Popup und Übersicht setzen `--sc-fl/-fm/-fs` aus `--ha-font-size-l/-m/-s` (Rückfall 16/14/12 px); Haupttexte 16, Zweitzeilen/Legende/Zusatzzeilen/Chips 14, Heizplan-Skala 12 px; die großen Zahlen (Ist-Wert 1,6 x 14 px, Sollwert 72 px) und der Titel bleiben; die Wertspalte der Balken (`.cr-gv`) wird mit derselben Basis gerechnet, sonst enden die Balken unterschiedlich weit (Lektion 157). Die normale Dashboard-Karte (Tabellen) bleibt unverändert. Die HA-Variablen und die Zuordnung 16/14/12 sind aus einem Screenshot geschätzt, nicht aus dem HA-Quelltext - der Nutzer kann die Variablen in der Browser-Konsole prüfen. Tests: `test_preheat_info.py` (10 Fälle inkl. Flur-EG/KG/Esszimmer), Chromium-Tests unverändert grün (`test-gauge` und `test-planfold` an die neue Basis angepasst). Nicht in der iOS-App geprüft; das Badezimmer passt im Test bei 393 x 852 weiter ohne Scrollen. Lektion: Bei "warum verhalten sich zwei gleich konfigurierte Räume verschieden" zuerst die Eingangswerte der Berechnung vergleichen (Ist, Soll, Rate), nicht die Einstellungen; und eine Berechnung, die der Nutzer nicht nachvollziehen kann, braucht ihre Begründung in der Anzeige.

**205. Aufgeklappter Heizplan schwebt über dem Inhalt statt ihn zu verschieben (1.36.1).** Nutzer: Der aufgeklappte Heizplan nimmt viel Platz, der Dialoginhalt scrollt dadurch; entweder soll alles nach unten wegrutschen und abblenden, ohne dass die Karte scrollt, oder der Heizplan soll sich über die anderen Inhalte legen - plus: Tipp irgendwo außerhalb schließt ihn. Empfohlen und umgesetzt wurde das Überlagern; das Wegrutschen hätte Luftfeuchtigkeit, Fenster, Empfehlung und Geräte unerreichbar gemacht, solange der Dialog nicht scrollt. Umsetzung nur in `www/smart-climate-card.js`: `planHtml(..., parts)` gibt die Legende getrennt zurück (`parts.times`, der Balken bleibt im Fluss), Legende und Zusatzzeilen stehen in `.plan-pop` (`position:absolute` unter der Titelzeile, `z-index` 6, Dialog-Hintergrund, Rahmen, Schatten, `left/right:-10px` auf die Kartenbreite); `.cr-planfold` ist `position:relative`. Wichtig: Eine absolut positionierte Fläche, die über das Ende des scrollbaren Inhalts hinausragt, verlängert diesen (Scrollbereich) - deshalb setzt `_fitPlanPops()` nach jedem Zeichnen und beim Umschalten `max-height` auf den freien Platz bis zum Unterrand von `.sc-room-scroll` (mindestens 120 px, darüber scrollt die Fläche in sich, `overscroll-behavior: contain`). Schließen bei Tipp außerhalb: ein Capture-Listener am `document` (`_planOutside`, in `connectedCallback` gesetzt, in `disconnectedCallback` entfernt) schließt alle offenen Flächen, wenn das Ziel im Karteninhalt, aber nicht im `.cr-planfold` liegt, und verschluckt diesen Tipp (`stopPropagation`/`preventDefault`) - sonst würde derselbe Tipp zugleich eine Detailansicht öffnen; Tipps außerhalb der Karte (Kopfzeile, Hintergrund des Dialogs) laufen normal durch. Folge für Tests: Wer in einem Test bei offenem Heizplan auf etwas anderes tippt, schließt damit nur den Heizplan - bestehende Tests (`test-popup4/5`) tippen jetzt zweimal. Test `test-pop.js` (Chromium 320x700, 393x852, 393x560, 600x900: schwebt, Inhalt darunter bleibt exakt an seinem Platz, Scrollhöhe gleich, endet im Dialoginhalt, deckender Hintergrund, verdeckt den Inhalt darunter, Tipp außen schließt ohne Aktion, Tipp in die Fläche schließt, übersteht Neuzeichnen, niedriger Dialog: Höhe begrenzt). Nicht in der iOS-App geprüft. Lektion: Soll etwas "aufklappen", ohne den Rest zu verschieben, ist Überlagern der einzige Weg, der keinen Inhalt unerreichbar macht - aber eine überlagernde Fläche in einem scrollbaren Container verlängert diesen, wenn man ihre Höhe nicht begrenzt; und ein "Tipp außerhalb schließt" muss den Tipp verschlucken, sonst löst er zusätzlich die Aktion der getippten Stelle aus.

**206. Schwebender Heizplan wurde im niedrigen, zentrierten Dialog abgeschnitten (1.36.2).** Nutzer (Screenshot iPad, zentrierter Dialog): Ist die aufgeklappte Legende länger als der Rest der Karte, verschwindet ihr unterer Teil ("Wochenende: ..." kaum erreichbar). Ursache: `_fitPlanPops()` aus 1.36.1 begrenzte die Höhe auf den freien Platz bis zum Unterrand des Dialoginhalts (mindestens 120 px) - der zentrierte Dialog ist nur so hoch wie sein Inhalt, die Fläche scrollte daher in sich. Fix (nur `www/smart-climate-card.js`): Die Höhenbegrenzung entfällt; `_fitPlanPops()` misst die Inhaltshöhe ohne die Fläche (kurz `display:none`, sonst zählt die absolute Fläche als Überlauf), und legt am Ende von `.sc-room-scroll` ein leeres Element `.sc-pop-spacer` in der fehlenden Höhe an. Der zentrierte Dialog wächst dadurch (bis `max-height`), sonst scrollt der Dialog; der Inhalt darüber verschiebt sich nicht, beim Zuklappen ist der Abstand 0. Test `test-popgrow.js` (Chromium 1024x768, 1024x560, 900x520, 393x852, 393x560: Fläche scrollt nicht in sich, Ende erreichbar, zentrierter Dialog wächst, zu = Höhe wie vorher); `test-pop`, `test-planfold`, `test-popup4/5` unverändert grün. Nicht in der iOS-App geprüft. Lektion: Eine Höhenbegrenzung "bis zum Rand des Containers" setzt voraus, dass der Container Platz hat - bei einem inhaltsgroßen Container ist stattdessen der Container selbst zu vergrößern (Zusatzabstand), nicht die schwebende Fläche zu beschneiden.

**207. Fenster-Gerät-Konflikt meldete bei ausgefallenem Außensensor einen Fehlalarm (1.36.3).** Nutzer (Bad, Fenster nach dem Duschen geöffnet): sofort Push und Ansage "Fenster schließen, der Luftentfeuchter arbeitet sonst dagegen", außerdem klang "Luftentfeuchter" schlecht. Ursache: Der Außenfeuchte-Sensor (Netatmo-Außenmodul, fällt seit Tagen immer wieder aus, seit 03:00 Uhr `unavailable`) machte `outdoor_drier_enough` konservativ `False` (Lektion 2), und `_check_device_window_conflict()` las `not outdoor_drier_enough` als "Außenluft ungünstiger" - obwohl nur der Wert fehlte (draußen 1,4 °C, 96 %, also deutlich trockener als die 16,2 g/m³ im Bad). Das konservative Pausieren des Geräts ist richtig, eine Meldung an den Menschen ist es nicht (Lektion 11/16). Fix: `_evaluate()` bildet `outdoor_humidity_confirmed_unfavourable`/`outdoor_temp_confirmed_unfavourable` (Sensor konfiguriert UND alle nötigen Werte vorhanden UND Außenluft nicht günstiger) und übergibt sie statt der Gate-Flags; kein Rückgriff auf letzte Werte (Nutzerentscheidung). Ein bereits sichtbarer Konflikt wird bei Sensorausfall wieder aufgelöst. Für Luftentfeuchter und Klimaanlage gleich. Aussprache: Die Ansage hat jetzt einen festen Sprachtext (`DEFAULT_TTS_MSG_DEVICE_WINDOW_CONFLICT`, "Der Luftentfeuchter"/"Die Klimaanlage"), der Ersatz "Luft-Entfeuchter" (Lektion 174) entfiel - Nutzer bestätigte, dass der Bindestrich eine Pause im Wort erzeugte; `TTS_PRONUNCIATION` ist leer, bleibt als Hook. Test `test_conflict_unknown.py` (ast-Auszug, Sensor ausgefallen/ bestätigt feuchter/ Klimaanlage/ Auflösung). Nicht an der echten Instanz geprüft. Lektion: Ein konservativer Ersatzwert für fehlende Daten (Pausieren) darf nie als Beleg für einen Befund (ungünstige Außenluft) in eine Meldung an den Menschen durchschlagen - eine Meldung braucht bestätigte Daten, ein Schutz nur den Zweifel.

**208. Tipps im Raum-Popup gingen verloren, weil die Karte sich im Hintergrund neu zeichnete (1.36.4).** Nutzer: Heizplan, X und Solltemperatur reagieren oft erst beim zweiten oder dritten Tippen. Aus dem Code abgeleitet und im Chromium-Test reproduziert (Drücken, hass-Takt, Loslassen: gegen den alten Stand 8 Fehlschläge): Der Dialog setzt alle 2 s das neue `hass`, `_render()` ersetzte jedes Mal den gesamten Inhalt per `innerHTML`, auch bei identischer Ausgabe; fällt das zwischen Drücken und Loslassen, existiert das getippte Element nicht mehr und der Klick geht verloren. Der Schutz `touching()` galt nur bei aktiver Wischgeste (Handy-Sheet), und `swipeEnd` rief `tick()` beim Loslassen noch VOR dem Klick auf. Fix nur in `www/smart-climate-card.js`: (1) `_render()` merkt sich die Ausgabe (`_lastHtml`) und zeichnet nur bei Änderung neu; (2) der Takt pausiert, solange ein Zeiger gedrückt ist und 450 ms danach (`pointerdown`/`pointerup`/`click`, auf jedem Gerät), das Nachholen in `swipeEnd` kommt per `setTimeout` nach dem Klick; (3) die Scroll-Sperre greift erst ab 10 px Bewegung, damit ein wackelnder Tipp als Klick durchgeht. Beim X (außerhalb des neu gezeichneten Inhalts) ließ sich die Ursache im Test NICHT reproduzieren, die Toleranz in (3) ist dort eine Vermutung. Test `test-tap.js` (Chromium 600x900 und 393x852, Takt mit gleichem und geändertem Zustand zwischen Drücken und Loslassen, Heizplan und Sollwert, X mit 6 px Wackeln); nicht in der iOS-App geprüft. Lektion: Eine Anzeige, die sich zyklisch komplett neu zeichnet, verliert Tipps, die über einen Zeichenvorgang hinweg laufen - nur bei Änderung neu zeichnen und während eines Drückens nichts ersetzen; und ein Test muss genau diese Abfolge (Drücken, Update, Loslassen) nachstellen, nicht nur den fertigen Klick.

**209. Thermostat im Raum-Popup: Schein nur hinter der Zahl, Zustandszeile über dem Sollwert; Heizplan-Fläche oben offen (1.36.5).** Nutzer (Screenshot des Original-Thermostats von Home Assistant): Der Schein beim Heizen soll sich auf die Mitte konzentrieren und nicht hinter Plus und Minus ragen; "Heizbetrieb"/"Leerlauf" gehören wie im Original über den Sollwert. Zusätzlich der schwebende Heizplan (Lektion 205): oben offen, etwas breiter als der Inhalt, deutlicherer Schatten. Umsetzung nur in `www/smart-climate-card.js`: Der Schein hängt jetzt als `::before` an `.sc-th-val` statt an der ganzen Reihe (`.sc-th-set.heating`), 8 px Überstand seitlich, 30 px oben/unten - bei schmalen Karten (Knopfabstand 12 px) hätten 12 px die Knöpfe exakt berührt, das fing der Test. Über dem Sollwert steht `.sc-th-state` ("Heizbetrieb" in der Heizfarbe bei `hvac_action === "heating"`, "Leerlauf" grau bei `idle`; ohne `hvac_action` keine Zeile, es wird nicht geraten, Lektion 151). Die Heizplan-Fläche hat keinen oberen Rand und keine oberen Rundungen (liegt wie eine Schublade direkt unter dem Balken), reicht 16 px über den Inhalt (5 px über den Rahmen der Karte, bleibt im Dialog) und wirft `0 10px 24px` mit 55 % Deckkraft. Tests: `test-thermo3.js` (Chromium 280-600 px: Zeile und Farbe je Zustand, Schein nur Zahl + 8 px, nie hinter den Knöpfen, keine Zeile ohne hvac_action) und `test-popopen.js` (oben offen, Ecken, Schatten, breiter als der Kartenrahmen, nicht abgeschnitten); `test-thermo2.js` und `test-bell.js` erwarteten das alte Verhalten (kein Zustandstext, Schein an der Reihe) und wurden angepasst. Nicht in der iOS-App geprüft. Lektion: Eine Zusatzfläche, die "über" etwas liegen soll, braucht Abstand zu ihren Nachbarn in der kleinsten Breite - Überstände immer am schmalsten Fall messen, nicht am Handy-Standard.

**210. Duschdauer-Ansage entfällt bei nach dem Duschstart geöffnetem Fenster (1.36.6).** Nutzer (Bad): Nach dem Duschen Fenster geöffnet, trotzdem kam "Dusche läuft seit 8 Minuten". Wer das Fenster öffnet, ist fertig - die Ansage ist dann Lärm. Umsetzung nur in `_check_shower_too_long()`: ist `_is_window_confirmed_open()` wahr und `_window_since` jünger als `_shower_on_since`, kommt keine Ansage und sie gilt als erledigt (wie bei Nachtruhe, kein Nachholen); ein vorher schon offenes Fenster oder eine unbekannte Öffnungszeit ändern nichts. Die Duscherkennung selbst bleibt unverändert (manche lüften schon beim Duschen). Warum die Erkennung nach dem Öffnen noch lief, wurde nicht am `dusche_verlauf` geprüft (Vermutung: Halten bei gesättigtem Sensor, Lektion 200). Der Luftentfeuchter bleibt bei offenem Fenster unverändert (Pause nur bei nicht bestätigt trockenerer Außenluft, Lektion 24/34). Stub-Test `test_shower_window.py` (4 Fälle). Lektion: Ein Signal, das eine Aktion des Menschen beweist (Fenster geöffnet), darf eine Ansage über den Zustand davor unterdrücken, ohne die Erkennung des Zustands anzutasten.

**211. Thermostat-Schein breiter und oben höher, Heizplan-Fläche unten mit Abstand (1.36.7).** Nutzer (Screenshots Zimmer Marike/Ida): Der aufgeklappte Heizplan, der länger ist als der Rest der Karte, stößt unten an den Dialograndbogen und wirkt abgeschnitten; der Schein hinter dem Sollwert soll seitlich und oben weiter reichen, aber nicht in andere Bereiche wie die Preset-Schaltflächen. Umsetzung nur in `www/smart-climate-card.js`: `_fitPlanPops()` gibt unter der Fläche 24 statt 8 px Abstand, die Fläche ragt nur noch 6 px (statt 16) über den Inhalt (`left/right: -6px`, Innenabstand 6 px); der Schein reicht 20 px seitlich (bei höchstens 340 px Breite 8 px, wegen des kleineren Knopfabstands) und 46 px nach oben. Wichtig: Der Test zeigte, dass der Schein schon in 1.36.5 unten (30 px) rund 22 px in die Preset-Schaltflächen ragte - das Auge sah es wegen des schwachen Verlaufs kaum. Statt die Box unten zu verkleinern (das verschiebt den Mittelpunkt des Verlaufs nach oben) ist die Box jetzt symmetrisch (46 px oben und unten) und wird unten per `mask-image` (Verlauf, mit `-webkit-`-Präfix) ausgeblendet, sodass der Schein höchstens 6 px unter die Zahlbox reicht (die Presets liegen mindestens 8 px darunter). Ein harter `clip-path` hätte an der Schnittkante eine sichtbare Linie ergeben. Tests (Scratchpad): `test-thermo3.js` (Schein seitlich +20 bzw. +8 px, nie hinter den Knöpfen, unten vor den Presets), `test-popopen.js` (Fläche innerhalb des Kartenrahmens), `test-pop/-popgrow/-planfold/-popup4/-popup5/-tap` unverändert grün; nicht in der iOS-App geprüft. Lektion: Eine Behauptung wie "endet vor den Presets" gehört gemessen (Geometrie der Box gegen das Nachbar-Element), nicht aus dem optischen Eindruck abgeleitet - die zuerst gebaute Version war schon vorher falsch; und einen Verlauf, der an einer Seite enden soll, mit einer Maske ausblenden, statt die Box zu beschneiden.

**212. Dynamischer Heizungs-Auslöser mit mehreren Entitäten, ODER/UND per Checkbox (1.37.0).** Nutzerwunsch (Büro, Homeoffice-Auslöser): nach dem Ende des Auslösers soll die Heizung wieder auf den sonst üblichen Modus zurück - das tat die Kaskade schon (Auslöser steht vor Gelerntem/Zeitplan, nach der Nachlaufzeit fällt der Zielmodus durch); neu: mehrere Entitäten zugleich prüfen. Vom Nutzer gewählt: Mehrfachauswahl (üblich = ODER) plus Checkbox `heating_trigger_require_all` (Standard aus, an = UND) statt eines Dropdowns. `_trigger_entities()` liest einen alten Einzelwert als Liste mit einem Eintrag (keine Migration); `_heating_trigger_engaged()` bildet `any`/`all` über die Zustände (on/home, unbekannt = nicht aktiv, bei UND blockiert eine ausgefallene Entität), Verzögerung und Nachlauf gelten für das kombinierte Ergebnis. Alle Entitäten werden verfolgt, die Checkbox steht als Boolean-Feld (Default False, kein Eintrag in `ROOM_OPTIONAL_ENTITY_KEYS` nötig). Lektion: Bei Mehrfachauswahl-Feldern ist ODER die erwartete Grundbedeutung - eine Verknüpfungsoption als Schalter für die Ausnahme (UND) statt als Auswahl für beide Fälle.

**213. Mehrfachauswahl-Feld mit altem Einzelwert ließ sich nicht speichern (1.37.1).** Nutzer (Screenshots Büro): Nach 1.37.0 meldete das Raum-Formular `Value should be a list at 'heating_schedule.heating_trigger_entity'`, das Auslöser-Feld fehlte sichtbar im Formular, und die Checkbox "Alle Auslöser müssen aktiv sein" stand weit weg von der Entitätsliste; der Nutzer hatte HomeOffice und Deckenlampen in die "Nutzungs-Signale" getragen, weil das das einzige sichtbare Listenfeld war. Ursache: Der vor 1.37.0 als einzelner String gespeicherte Auslöser wurde dem jetzt mehrfachen `EntitySelector` als `suggested_value` (String) vorbelegt; HA verlangt eine Liste. Fix: `_entity_marker(..., multiple=True)` macht aus einem String eine Ein-Element-Liste (für Auslöser, Nutzungs-Signale, Heizungs-Anwesenheit, Lautsprecher); im Abschnitt "Heizungs-Zeitplan" stehen jetzt Auslöser, Checkbox, Profil, Verzögerung, Nachlauf zusammen, danach Nutzungs-Signale und "Gelernte Zeiten verwenden"; Labels/Texte nennen nicht mehr nur Licht ("Nutzungs-Signale", Hinweis auf feste Rhythmen statt dynamischer Schalter wie Homeoffice). Lektion: Wird ein Einzelfeld zur Mehrfachauswahl, müssen bereits gespeicherte Einzelwerte beim Anzeigen als Liste vorbelegt werden - die Rückwärtskompatibilität im Lesepfad (`_as_list`) reicht nicht, weil der Formular-Pfad den Rohwert selbst weiterreicht; und das Formular nach so einer Umstellung mit einem alten Einzelwert aufrufen, nicht nur mit einem neuen.

**214. Aufgeklappte Heizplan-Fläche so breit wie die Karte (1.37.2).** Nutzer (Screenshot Zimmer Ida): Die schwebende Fläche (Lektion 205/209) war an den Seiten rund 5 px schmaler als die Karte, dadurch lugte die untere Kante der Karte samt Ecken links und rechts darunter hervor, und die Fläche wirkte nicht wie ein Teil der Karte. Meine erste Deutung ("unten fehlt die Umrandung", Vermutung eines iOS-Darstellungsfehlers) war falsch; der Nutzer präzisierte: unten sieht es gut aus, nach oben soll sie offen und in der Breite identisch mit der Karte sein. Fix nur in `www/smart-climate-card.js`: `left/right` der Fläche von -6 px auf -11 px (Kartenpolster 10 px plus Rahmen 1 px, `.cr-sec`), die Seitenlinien liegen damit genau auf denen der Karte, die Fläche bleibt oben offen und überdeckt die Unterkante der Karte. Vorab als Vorschau (Chromium, alt/neu) bestätigt; Test `test-popwidth.js` misst Kartenkanten gegen Flächenkanten bei 280-600 px. Lektion: Ein Überstand in Pixeln muss aus Padding und Rahmen des Containers abgeleitet werden (hier 10 + 1), nicht geschätzt; und eine Beschreibung wie "unten fehlt etwas" erst mit einer Vorschau gegen das tatsächlich Gemeinte abgleichen, bevor man eine Ursache in der Browser-Engine vermutet.

**215. Sollwert vom Preset abweichend: Chip nur umrandet, Vergleichswert je Preset gelernt (1.38.0).** Nutzeridee (Screenshot Flur OG: Komfort aktiv, Sollwert 19,0): Weicht der Sollwert vom Preset ab, soll das aktive Chip nicht mehr gefüllt, sondern nur noch umrandet sein, ein erneuter Tipp stellt den Preset-Sollwert wieder her (Lektion 160). Home Assistant meldet nur den aktuellen Sollwert, nicht den des Presets - `_update_preset_reference()` in `binary_sensor.py` lernt ihn je Preset: nach einem Wechsel gilt der Sollwert als Vergleichswert, sobald er `PRESET_REFERENCE_SETTLE_SECONDS` (30) unverändert blieb (KNX meldet Preset und Temperatur nacheinander; ein Timer schreibt den Zustand danach noch einmal); der erste beobachtete Preset nach einem Start wird bewusst NICHT gelernt (Gerät könnte schon verstellt sein), die Anzeige bleibt neutral bis zum nächsten Wechsel; Schwelle `PRESET_DEVIATION_THRESHOLD` 0,5 °C. Neue Attribute `heizung_preset_sollwert`, `heizung_sollwert_abweichend` (nur mit bekanntem Vergleichswert). Karte: `scBuildThermostat(..., roomId)` liest die Attribute der Raum-Entität; `.sc-th-chip.on.dev` = transparent, 2 px Rand in der Preset-Farbe. Stolperstein: Das Gerät meldet beim erneuten Setzen desselben Presets schon "comfort" - der optimistische Zustand (`opt.preset`) wird dadurch sofort verworfen und das Chip fiele zurück auf "umrandet"; deshalb ein eigener Zustand `resetting` (bis die Abweichung weg ist, höchstens 8 s). Tests: `test_preset_ref.py` (ast-Auszug, 16 Prüfungen), `test-chipdev.js` (Chromium 280-600 px). Der Übersichts-Hinweis wurde nicht umgesetzt. Nicht an der echten Instanz geprüft. Lektion: Ein Vergleichswert, den das Gerät nicht liefert, lässt sich nur aus dem Verhalten rund um die eigenen Befehle lernen - dabei den allerersten Wert nach einem Start nie als Wahrheit nehmen; und ein "sofort erledigt"-Zustand braucht ein eigenes Flag, wenn die Rückmeldung des Geräts schon vor dem Tippen den Zielwert zeigt.

**216. Plus am Thermostat senkte den Sollwert, wenn dieser über `max_temp` lag; Schatten der Heizplan-Fläche verursachte eine Kante (1.38.1).** Nutzer (Screenshots Badezimmer): Im Preset Komfort stand der Sollwert auf 22, ein Tipp auf Plus ergab 21. Ursache (am Gerät bestätigt): Der KNX-Regler meldet `max_temp: 21`, hat aber im Komfort-Preset den Sollwert 22; der Klick rechnete 22 + 0,5 und kappte auf das Maximum, also 21 - Plus bewegte den Wert nach unten. Fix in `scBuildThermostat()`: Ein Tipp darf den Sollwert nie in die Gegenrichtung bewegen (`plus` und Ergebnis < aktuell bzw. `minus` und Ergebnis > aktuell = kein Befehl); liegt der Sollwert schon am oder über dem Maximum (bzw. am oder unter dem Minimum), ist der Plus- (Minus-)Knopf `disabled` und zu 35 % ausgegraut. Fehlende oder `null`-Grenzen gelten als "keine Grenze" (`Number(null)` wäre 0 und hätte sonst gesperrt). Minus von 22 geht weiter auf 21 (Grenze), nach oben über 21 kommt man in dieser Ansicht nicht, weil Home Assistant Werte über `max_temp` ablehnt - die Obergrenze gehört dann in die KNX-Konfiguration. Zweiter Punkt: Der Übergang von der Skala zur aufgeklappten Heizplan-Fläche wirkte "abgehackt", weil der Schatten `0 10px 24px` oben und seitlich über die Kartenkante hinaus sichtbar war (grauer Rand an den oberen Ecken). Jetzt `0 14px 20px -14px`: der Schatten fällt nur nach unten (Vorschau alt/neu vom Nutzer bestätigt). Tests: `test-limits.js` (Chromium 280-600 px: über Maximum, am Maximum/Minimum, ohne Grenzen, normaler Schritt, Minus von 22), `test-popopen.js` auf den neuen Schatten angepasst. Nicht in der iOS-App geprüft. Lektion: Eine Begrenzung (`clamp`) darf einen Wert, der schon außerhalb liegt, nie über die Richtung der Bedienung hinweg verschieben - vorher prüfen, ob der Istwert selbst gültig ist; und ein Schatten, der nur eine Seite betonen soll, braucht einen negativen Spread, sonst ragt er an den anderen Seiten heraus.

**217. Thermostat reagiert sofort: Abweichung in der Karte gerechnet, Preset-Sollwerte als Attribut, schnelleres Nachfragen (1.39.0).** Nutzer: Nach Änderung des Sollwerts dauert es einige Sekunden, bis die Preset-Schaltfläche wechselt, und nach einem Tipp auf ein Preset ändert sich der Sollwert erst nach einigen Sekunden. Ursachen: KNX meldet Preset und Sollwert verzögert und nacheinander; die Abweichung kam nur aus dem Backend-Flag der Raum-Entität; der Dialog liest `hass` nur alle 2 s. Vorab bestätigt: alle drei Maßnahmen samt Wiederherstellung. (A) `scBuildThermostat()` rechnet die Abweichung selbst aus dem angezeigten Sollwert (`pending`/`hold`/Gerätewert) gegen `heizung_preset_sollwert` (Schwelle 0,5), das Backend-Flag wird nicht mehr gelesen; `resetting` entfiel, weil der angenommene Sollwert das Zurücksetzen schon abbildet. (B) Backend-Attribut `heizung_preset_sollwerte` (alle gelernten Werte, RestoreEntity); die Karte setzt nach einem Preset-Tipp `hold` auf den erwarteten Wert (bis das Gerät ihn meldet, höchstens 8 s; unbekannt = kein Hold) und hält nach Plus/Minus den gesendeten Wert, bis das Gerät ihn bestätigt (sonst sprang die Anzeige nach dem Senden auf den alten Gerätewert zurück). `_update_preset_reference()` verwirft den Vergleichswert nur noch bei einem echten Wechsel, der erste Preset nach dem Start behält den wiederhergestellten Wert. (C) `scBoostPolling()` setzt 10 s lang einen 0,5-s-Takt statt 2 s (`tick()` läuft immer alle 0,5 s und überspringt ohne Boost, bis 2 s vergangen sind). Tests (Scratchpad): `test-fast.js` (Chromium 320/393/600 px), `test_preset_ref.py` um den Wiederherstellungsfall erweitert, `test-chipdev/-limits/-thermo3/-optimistic/-popwidth` unverändert grün. Nicht an der echten Instanz/iOS geprüft; die Verzögerung des KNX-Reglers selbst bleibt. Lektion: Eine Anzeige, die aus einem Backend-Flag abgeleitet wird, hinkt der Bedienung um Gerät plus Takt hinterher - was die Karte aus Werten, die sie ohnehin kennt, selbst rechnen kann, gehört in die Karte; und ein angenommener Wert muss gehalten werden, bis das Gerät ihn bestätigt, nicht nur bis zum Senden.

**218. Preset-Vergleichswert wurde nach einem Neustart nie gelernt, weil der Sollwert beim Wechsel noch fehlte (1.39.1).** Nutzer (Screenshots Küche): Beim Senken der Solltemperatur bleibt das Komfort-Chip gefüllt (statt umrandet), und der Nutzer fragte, ob der KNX-Regler im Standby beim Senken auf Komfort springt. Verlauf von `climate.kuche` (HA-MCP): Das Preset bleibt bei allen Sollwert-Tipps auf Komfort; der scheinbare Sprung war der Neustart (07:25 `unavailable`, 07:27:04 meldet der Regler kurz Standby, eine Sekunde später setzt die Integration nach Plan Komfort). Die Küche lieferte auf 1.39.0 kein `heizung_preset_sollwert`: `_update_preset_reference()` startete das Lernen nur bei `known and target is not None`, aber nach dem Neustart meldet KNX `temperature: null` noch 1-2 s nach dem Preset-Wechsel - das Lernen wurde nie gestartet, der Wechsel galt danach als erledigt. Fix: Das Lernen beginnt bei jedem echten Wechsel (`known`), auch ohne Sollwert; der Zweig für den eintreffenden Sollwert startet den 30-s-Timer neu. Test `test_preset_ref.py` um den Fall erweitert (schlägt gegen den alten Stand fehl). Ein bereits aktives Preset lernt erst beim nächsten Wechsel (z. B. Standby und zurück). Nicht an der echten Instanz geprüft. Lektion: Eine Bedingung, die zwei Eingaben verlangt (Wechsel UND Wert), verliert den Fall, in dem eine Eingabe verzögert kommt - bei Geräten, die Zustand nacheinander melden, den Start des Vorgangs von der zweiten Eingabe entkoppeln; und eine Nutzerfrage "springt das Gerät von selbst?" zuerst am Verlauf prüfen, bevor man dem Regler ein Verhalten zuschreibt.

**219. Duscherkennung: Anstieg ab dem Tiefpunkt, Dauer ab Anstiegsbeginn, Mindestanstieg nach Ausgangswert, Zusammenfassen ohne Pause und ohne kurze Ausschläge (1.39.2).** Zwei Nutzermeldungen (Bad). (1) 07.12., zwei Duschen nacheinander: bei der zweiten keine Duschdauer-Ansage. Die Feuchte sank nach der ersten Dusche von 92 % auf 75 %, der echte Anstieg begann 07:57:06; `_update_shower_detection()` verglich mit dem ÄLTESTEN Wert im 10-Minuten-Fenster (92 %, ein Hochpunkt), der Anstieg kam nur auf 7 Punkte (< 8), erkannt wurde erst 08:06:20, Ende nach 6,6 min (< 8 min Schwelle). Fix: Bezugspunkt ist der Tiefpunkt im Fenster (`_shower_rise_start`, wird zum Start, damit zählen Dauer, Ansage und "Letzter Start" ab Anstiegsbeginn); nötiger Anstieg `max(8, 0,25 x (100 - Tiefpunkt))`, höchstens 20 Punkte (`SHOWER_RISE_HEADROOM_FACTOR`, `SHOWER_MAX_RISE_POINTS`: 20 -> 20, 40 -> 15, 50 -> 12,5, 75 -> 8); Rate über mindestens `SHOWER_MIN_HISTORY_MINUTES`. (2) 16.12., Ansage "läuft schon seit 12 Minuten" nach einer Minute: Ein kurzer Lauf (07:57:04-08:00:13, 3,1 min, nie angesagt) wurde 9,5 min später (08:09:45) mit der echten Dusche zusammengefasst (Lektion 191), der Start blieb 07:57:04, die Pause zählte als Duschzeit und `_shower_announced_before` war False - die Ansage kam sofort. Fix: beim Zusammenfassen wird der Start auf `neuer Anstieg - bisherige Laufzeit` gesetzt (Pause zählt nicht); ein nie angesagter Lauf unter `SHOWER_MERGE_MIN_RUN_MINUTES` (5) wird nicht mitgezählt. Verhaltensänderung: niedrige Ausgangswerte brauchen mehr Anstieg (die Dusche mit 51 % wird ca. 35 s später erkannt). Nicht an der echten Instanz geprüft. Lektion: Ein Vergleich mit dem "ältesten Wert im Fenster" setzt voraus, dass die Feuchte vorher flach war - für "wann begann der Anstieg" ist der Tiefpunkt der richtige Bezug; eine Dauer gehört ab dem Beginn des Vorgangs gezählt, nicht ab der Erkennung; und wer Läufe zusammenfasst, darf weder die Pause als Laufzeit zählen noch einen kurzen Ausschlag als bereits "laufende" Dusche übernehmen.

**220. Statistisches Lernen aus, echte Signale zuerst: Hauptbeleuchtung als automatischer Heizungs-Auslöser (1.40.0).** Nutzer: Die Nutzungserkennung (Lektion 131/137) war ihm "zu willkürlich"; nicht löschen, aber deaktivieren, und stattdessen auf echte Signale (Licht, Personen) setzen, vor allem in Schlaf- und Kinderzimmern. Vorab bestätigt: (1) `DEFAULT_USAGE_LEARNING_ENABLED = False`; `_migrate_usage_learning_default()` setzt ein früher gespeichertes globales Ja einmalig auf Nein (neuer Marker `usage_learning_off_migrated`, der beim globalen Speichern erhalten bleiben muss, Lektion 132/137; der alte Marker entfiel), ein danach bewusst gesetztes Ja bleibt. Beobachtung, Speicher und Schalter bleiben unverändert. (2) Neue Raum-Option `heating_auto_light` (Tri-State, leer = Standard des Raumtyps: Ja bei Schlaf- und Kinderzimmern, sonst Nein): `_auto_light_entity_id()` sucht per Entity-Registry (Bereich, auch über das Gerät, wie `_area_cover_entity_id()`, 10 Minuten gemerkt) ein `light` mit "Decken" im Namen (bei mehreren die Gruppe "Beleuchtung"), sonst die Gruppe, sonst die einzige Lampe; Nachttisch-, LED-, Status-, Ring-, Spiegel-, Garderoben- und Druckraumlampen zählen nicht. `_trigger_entities()` liefert sie nur, wenn im Raum KEIN eigener Auslöser steht (der hat immer Vorrang, Büro bleibt unverändert) - damit nutzt sie die vorhandene Auslöser-Kaskade (Fenster/Sommer > manuell > Auslöser > Zeitplan) samt Anwesenheits-Bremse. Feste Zeiten: 5 Min. Einschalt-Verzögerung / 30 Min. Nachlauf, bei Fußbodenheizung 20 / 120 (träges System, nicht flexibel reagieren); Schätzwerte, nach Betrieb nachjustieren. Personen bleiben wie bisher nur Bremse (kein "Person da = Comfort", GPS-Zustände sind zu unruhig, Lektion 171). Stub-Test `test_autolight.py` (ast-Auszug gegen eine Fake-Registry: Kinderzimmer, Nebenraum, Override, eigener Auslöser, Küche mit Gruppe, Wohnzimmer, nichts Passendes, deaktiviert). Nicht an der echten Instanz geprüft; die Raumeinträge der Kinderzimmer/Schlafzimmer brauchen weder Migration noch Handarbeit (Standard greift über den Raumtyp). Lektion: Wenn eine gelernte Größe als "willkürlich" empfunden wird, lieber ein einfaches, erklärbares Signal (Licht an) in die vorhandene Auslöser-Logik einhängen als die Statistik nachzujustieren - und eine Änderung des Standardwerts erreicht bestehende Einträge nur über eine Migration mit Marker (Lektion 10).

**221. Duschdauer-Ansage kam sofort nach der Erkennung, weil der Beginn am Tiefpunkt einer langen flachen Phase lag (1.40.1).** Nutzer: Wieder (gestern Abend und heute) "läuft schon seit 8 Minuten", obwohl die Dusche gerade erst angegangen war. `dusche_verlauf` zeigte: Feuchte 57 % von 13:49 bis 13:56 flach (59, 59, 59), 64 % um 13:58, 81 % um 13:59:01 - Erkennung 13:59:01 mit "Anstieg über 9,4 min (von 57,0 %)". Ursache: Seit 1.39.2 (Lektion 219) ist der Beginn der Tiefpunkt im 10-Minuten-Fenster (`low_time`); die flache Phase davor zählte als Duschzeit, die Ansage kam sofort. Fix in `_update_shower_detection()`: Beginn = letzter Wert ab dem Tiefpunkt, der noch höchstens `SHOWER_PLATEAU_TOLERANCE` (2 Punkte) darüber liegt, aber höchstens `SHOWER_MAX_BACKDATE_MINUTES` (4) vor der Erkennung. Heute wäre das 13:56:26 gewesen (2,6 min); der Fall 07.12. (75 -> 78,7 -> 99) behält den Beginn 07:57:06. Meine erste Idee im Chat (erster Wert mit 25 % des Gesamtanstiegs) hätte den 07.12.-Beginn auf 07:58:45 verschoben - die absolute Toleranz trennt Plateau und langsamen Anstieg besser. Test `test_shower_rise.py` um den 20.12.-Verlauf erweitert (gegen den alten Stand schlägt er mit 9,4 min fehl). Nicht an der echten Instanz geprüft. Lektion: Eine Korrektur, die einen Bezugspunkt auf ein Extremum (Tiefpunkt) legt, braucht eine Aussage, wie lange das Extremum zurückliegen darf - sonst zählt eine lange flache Phase davor mit; und beim Fix eines Verlaufsfalls beide echten Verläufe (07.12. und 20.12.) als Tests mitlaufen lassen.

**222. Luftentfeuchter pausierte bei offenem Fenster auch dann, wenn nur der Außen-Feuchtesensor ausgefallen war (1.40.2).** Nutzerfrage (Bad): Der Luftentfeuchter werde relativ oft abgeschaltet. Der Verlauf vom 26.12. zeigte zwei Abschaltungen bei 97 % bzw. 90 % Luftfeuchtigkeit, beide auf die Zehntelsekunde genau beim Öffnen des Fensters (10:09:49, 11:41:25), Wiedereinschalten kurz nach dem Schließen (11:54:27); `sensor.esszimmer_aussen_luftfeuchtigkeit` (Netatmo-Außenmodul) war seit mindestens 09:30 "nicht verfügbar". `dehumidifier_pause_open_window` nutzte `not outdoor_drier_enough`, und dieses Flag ist bei fehlendem Messwert absichtlich konservativ `False` (Lektion 2) - gut als Öffnen-Gate, hier aber ein Fehlalarm: ein Gerät wird abgeschaltet, nur weil ein Sensor schweigt (dieselbe Klasse wie Lektion 207). Fix: Pausiert wird nur noch bei `outdoor_humidity_confirmed_unfavourable` (Sensor konfiguriert, alle Werte vorhanden, Außenluft nicht trockener); die Berechnung wurde dafür vor die Pausen-Bedingung gezogen und wird von der Fenster-Gerät-Konflikt-Meldung weiter mitgenutzt. Ohne Außensensor, mit gültigen Werten und die Einspeise-Ausnahme unverändert. Stub-Test `test_pause_missing.py` (7 Fälle). Nicht an der echten Instanz geprüft. Offen: Die vielen kurzen Läufe vom 19.12. (1-5 Min.) wurden nicht einzeln auf ihre Ursache geprüft. Lektion: Ein konservativer Ersatzwert für fehlende Daten gehört nur dorthin, wo "nichts tun" der sichere Zustand ist - beim Abschalten eines Geräts ist "weiterlaufen" bei Unsicherheit meist die harmlosere Seite; und bei jedem Flag mit konservativem Fehlwert alle Verwender daraufhin prüfen, ob sie dieselbe Richtung brauchen.

**223. Comfort-Sollwert beim Preset-System wurde aus der ersten Meldung nach dem Wechsel gelernt (1.40.3).** Nutzerfrage, warum die Kinderzimmer unterschiedliche Presets zeigen: Kirsten/Ida heizten vor, Hannah/Marike nicht. Ihr gemerkter Comfort-Sollwert war 18 bzw. 15 °C. Der Verlauf zeigte: KNX meldet beim Wechsel für Sekundenbruchteile (einmal 5 s) "comfort" noch mit dem Sollwert des vorigen Presets, erst danach 21. `_update_comfort_setpoint_cache()` übernahm jede Meldung sofort, der Raum galt damit als "warm". Fix: erst nach `PRESET_REFERENCE_SETTLE_SECONDS` (30) unverändert übernehmen (eigener Timer), ein Wechsel aus Comfort verwirft die Wartezeit. Stub-Test mit 12 Schritten, schlägt gegen den alten Stand fehl; nicht an der echten Instanz geprüft. Meine erste Erklärung im Chat (vermutlich falsch eingestellte Regler) war falsch, erst der Verlauf zeigte es. Lektion: Ein Wert, den ein Gerät nacheinander mit dem Zustand meldet, darf nie aus der ersten Meldung gelernt werden - dieselbe Beruhigungszeit wie bei Lektion 215/218 gilt für jede Stelle, die aus solchen Meldungen lernt.

**224. Wochenende/Feiertag: Comfort ab 9 Uhr, kein Vorheizen, Werktag-Sensor für den Zeitplan (1.41.0).** Nutzerwunsch: an Wochenenden und Feiertagen reicht Comfort frühestens ab 9 Uhr; Frage, ob 60 Minuten Vorheizen nötig sind (Verlauf: Kinderzimmer heizen nur ca. 0,2-0,5 °C/h, 60 Minuten reichen nicht bis 21 °C). Richtwerte `comfort_we` 09:00 (Flur vorher 07:30), dazu `standby_we` Schlafzimmer 10:30 und Bad 11:00. Neues globales Feld `heating_workday_entity`: meldet er "off", gelten für Comfort/Standby die Wochenendzeiten (`_is_free_day()`, nur für heute - für andere Tage kennt der Sensor keinen Wert, dort zählt der Wochentag; Nacht-Zeiten unverändert). An freien Tagen liefert `_preheat_lead_minutes()` 0, damit entfallen Zeitplan-, gelerntes und Plan-Vorheizen an einer Stelle. Der bestehende Ferien-/Werktagssensor (Comfort-Sperre) bleibt davon unabhängig. Stub-Test (10 Fälle); nicht an der echten Instanz geprüft.

**225. Übersicht der Heiz-Presets je Raumtyp im globalen Formular (1.42.0).** Nutzerwunsch: eine Übersicht als Hilfe in der Integration. `_room_type_overview()` in `config_flow.py` erzeugt aus den wirksamen Werten (Richtwerte plus `room_type_profiles`) eine Markdown-Liste und übergibt sie als Platzhalter `{room_type_overview}` an den globalen Schritt; sie steht im Hinweistext des Felds "Raumtyp bearbeiten" (Feld-Hinweise rendern Markdown, Abschnittsbeschreibungen laut Lektion 125 nicht - für diesen Feld-Hinweis nicht an der echten Instanz geprüft). Im Preset-System ohne Temperaturen. Der Listentext ist in allen Sprachen deutsch (wie die Raumtyp-Namen).

**226. Komfort nur noch in einem Zeitraum, Licht entscheidet darin; Protokoll der Umschaltungen (1.43.0).** Nutzerfrage, warum zwei Kinderzimmer spät abends auf Comfort standen: Der Licht-Auslöser (Lektion 220) hatte Vorrang vor dem Nacht-Profil. Vorgabe: je Raum ein Zeitraum, in dem Comfort möglich ist, darin gesteuert durch die Beleuchtung (wenn hinterlegt), außerhalb immer Eco. Umsetzung: `_comfort_window_open()` (Comfort- bis Nacht-Startzeit, `None` ohne Zeitplan oder Comfort-Start); `_light_controlled()` (Auslöser mit Profil Comfort und Zeitraum): im Zeitraum an = Comfort, aus = Standby, kein Vorheizen, außerhalb Eco; andere Räume außerhalb Eco (Zeitplan-Vorheizen darf hineinreichen). Folgen, dem Nutzer genannt bzw. beim Berichten zu nennen: auch eigene Auslöser (Bad: Dusche, Büro: Homeoffice) gelten nur im Zeitraum, das Bad hat morgens erst mit der Dusche Comfort; Raumtyp Büro bekam Comfort 07:00/09:00. Protokoll: `_track_heating_switch()` beim Lesen des Live-Modus, Zuordnung zur Integration über den gemerkten Befehl (10 Min.), sonst über den HA-Kontext (Benutzer/Automation/Gerät - nicht garantiert), Attribut `heizung_protokoll` (20 Einträge, wegen der Recorder-Grenze für Attribute) und `logbook_entry`. Test `test_window.py`, nicht an der echten Instanz geprüft. Lektion: Eine Regel "Signal X hat Vorrang" braucht eine Aussage, in welchem Zeitraum sie gilt; und ohne Protokoll mit Quelle lässt sich "wer hat umgeschaltet" nachträglich nicht beantworten.

**227. Fußbodenheizung: Eco eine Stunde früher und Vorheizen auch an freien Tagen; Raumtyp-Übersicht als eigene Seite (1.44.0).** Nutzer: Zeiten sollen die Heizungsart berücksichtigen. Umsetzung ohne neue Einstellung: `_scheduled_profile_starts()` zieht bei `heating_type == floor` den Nacht-Start um `HEATING_FLOOR_NIGHT_LEAD_MINUTES` (60) vor (frühestens 00:00) - damit gelten Zeitplan, Komfort-Zeitraum und Heizplan gleich. Ein Standby-Start in der vorgezogenen Stunde entfällt, sonst löste er die Nacht wieder ab (Küche Wochenende: Standby 22:30, Nacht 23:00 -> 22:00). `_preheat_lead_minutes()` unterdrückt das Vorheizen an freien Tagen nur noch für Heizkörper (Lichtsteuerung weiter ohne Vorheizen). Die Übersicht ist eine eigene Options-Seite (Auswahl "Übersicht anzeigen"), weil Feld-Hinweise eine feste kleine Schrift haben; "Wohnraum" heißt "Wohn- und Esszimmer" (nur Anzeige, Schlüssel `living`). Nicht an der echten Instanz geprüft. Lektion: Wird in einem "letzter Start gewinnt"-Zeitplan ein Profil verschoben, prüfen, welche anderen Startzeiten dadurch hinter ihm liegen.

**228. Raumtyp-Übersicht nennt die Lichtsteuerung (1.44.1).** Nutzer: Die Comfort-Zeiten der Lichträume sind nur mögliche Zeiten, das soll in der Tabelle stehen. Spalte "Comfort möglich" mit "ab hh:mm" bei allen Typen (Nachtrag des Nutzers: in jedem Raum lässt sich ein Signal hinterlegen); die Typen aus `HEATING_AUTO_LIGHT_ROOM_TYPES` bekommen zusätzlich eine Hinweiszeile, ohne Comfort-Startzeit gibt es keinen Zeitraum, dann steht "Comfort bei Licht zu jeder Zeit". Nur Anzeige, Raum-Abweichungen nennt die Fußnote. Lektion: Ein Hinweistext zu einer Regel muss den Fall mit abdecken, in dem ihre Voraussetzung fehlt.

**229. Plausibilitätszeile für die Feiertags-Sensoren, Polarität des Werktag-Sensors wählbar (1.45.0).** Nutzer: Ein Sensor kann auch andersherum angelegt sein, ein kurzer Check gegen den heutigen Tag soll das zeigen. `_sensor_check_placeholders()` füllt `{workday_check}`/`{free_day_check}` in den Feld-Hinweisen des globalen Formulars; neues Feld `heating_workday_free_state` (Standard "off"). Ohne Feiertagskalender ist nur das Wochenende beweisend, werktags heißt es "nur richtig, wenn Feiertag". Die Zeile nutzt die gespeicherten Werte. Nicht an der echten Instanz geprüft. Lektion: Eine Plausibilitätsprüfung muss sagen, was sie nicht prüfen kann.

## Versionierung & Release

- Semantic Versioning in `manifest.json` (`version`): Patch für
  Bugfixes/Textänderungen, Minor für neue Features, Major für Breaking
  Changes. Bei **jeder** Änderung anheben.
- `.github/workflows/auto-release.yml` erstellt bei jeder Änderung an
  `manifest.json` (`version`-Feld) auf `main` automatisch Tag + GitHub
  Release mit kategorisierten Notes (`.github/release.yml`) - erfordert
  "Read and write permissions" unter Settings → Actions → General
  (einmalig einzurichten, sonst 403-Fehler).

## Offene/mögliche nächste Schritte

- Home-Assistant-Brands-Repo-Aufnahme / offizielle HACS-Aufnahme (Prozess
  wurde besprochen, aber noch nicht durchgeführt - siehe README für Details)
- Konfigurierbare Benachrichtigungstexte sind seit Version 0.27.0 nur
  **global** einstellbar, nicht pro Raum - Codepfad (`_effective()`) würde
  einen Raum-Override ohne weitere Änderung bereits unterstützen, dafür
  fehlt aktuell nur die UI im Raum-Formular.
- Dashboard-Karte: nur noch die JS-Karte (siehe README, Abschnitt
  "Dashboard-Karte"); sie wird mit der Integration ausgeliefert und braucht
  keinen separaten Versionsstand.
- Überschreibbare Dropdowns für Zahlenfelder (siehe Lektion 53): bisher nur
  für Erinnerungsintervall und Mindesteinspeiseleistung umgesetzt (global +
  Raum-Override). Der Nutzer wollte weitere geeignete Felder selbst nennen
  (offen) - bei Bedarf `_THRESHOLD_DROPDOWN_OPTIONS` in `config_flow.py`
  um die genannten Felder samt sinnvoller Vorschlagswerte ergänzen, keine
  weiteren Codeänderungen nötig (`_numeric_field_selector()` greift dafür
  automatisch, sowohl global als auch beim Raum-Override).
- Winter-Höchstdauer (`duration`) ist seit Lektion 54 der letzte
  verbleibende Auslöser, den die Dashboard-Karte nur noch historisch aus
  `letzter_grund` anzeigt, nicht live nachrechnet - auf Nutzerwunsch
  ("reicht erstmal") bewusst zurückgestellt. Für eine Live-Berechnung
  fehlen der Karte noch drei Attribute (Winter-Schwelle, Höchstdauer,
  Prioritäts-Flag `CONF_HUMIDITY_PRIORITY_OVER_DURATION`) - `empfehlung_
  aktiv_seit` (bisherige Öffnungsdauer) ist dagegen bereits vorhanden.
