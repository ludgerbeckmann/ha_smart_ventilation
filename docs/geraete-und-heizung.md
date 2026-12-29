# Geräte-Steuerung und Heizung

[← Zurück zur Übersicht](../README.md)

## Geräte-Steuerung (Luftentfeuchter/Klimaanlage/Heizung/Sommer-/Winterbetrieb)

Optional kann pro Raum ein Luftentfeuchter, eine Klimaanlage und/oder eine
Heizung hinterlegt werden, die automatisch gesteuert werden:

- **Luftentfeuchter**: an bei Luftfeuchtigkeit ≥ "Schwelle zum Öffnen", aus
  bei ≤ "Schwelle zum Schließen" - grundsätzlich unabhängig vom
  Fenster-Status. Eine Ausnahme: Meldet der Fensterkontakt-Sensor das
  Fenster als **offen**, pausiert der Luftentfeuchter, sofern die Außenluft
  dabei nicht absolut trockener ist als die Innenluft (derselbe Vergleich
  wie bei der Öffnen-Empfehlung wegen Luftfeuchtigkeit, siehe ["Absolute vs.
  relative Luftfeuchtigkeit"](logik.md) unten) - sonst würde er nur gegen ständig
  nachströmende feuchte Luft anarbeiten und dabei Energie verschwenden. Ist
  die Außenluft dagegen absolut trockener, läuft er bei offenem Fenster
  unverändert weiter, da das Lüften die Entfeuchtung zusätzlich
  unterstützt. Pausiert wird nur bei **bestätigt** feuchterer Außenluft:
  Liefert der Außen-Luftfeuchtigkeitssensor gerade keinen Wert (ausgefallen,
  "nicht verfügbar"), läuft der Luftentfeuchter bei offenem Fenster weiter
  (ab 1.40.2; vorher pausierte er dann vorsorglich). Ohne konfigurierten
  Fensterkontakt-Sensor oder ohne Außen-Luftfeuchtigkeitssensor entfällt
  diese Ausnahme komplett (wie bisher rein nach den Innen-Schwellen). Ist ein Leistungssensor
  konfiguriert (siehe unten) UND meldet dieser gerade genug
  Einspeiseleistung, entfällt die Pausierung ebenfalls - überschüssige,
  sonst ungenutzte Leistung zu verbrauchen ist kein Verlust, selbst wenn
  der Luftentfeuchter dabei nur gegen nachströmende feuchte Luft ankämpft.
- **Klimaanlage**: an, wenn Innentemperatur ≥ "Schwelle zum Öffnen" **und**
  Lüften nicht helfen würde (draußen nicht ausreichend kühler). Aus, sobald
  die Innentemperatur die "Schwelle zum Schließen" erreicht **oder** Lüften
  wieder ausreicht. Ergänzt damit gezielt die Fensterlogik, statt sie zu
  duplizieren: Wenn Lüften reicht, läuft keine Klimaanlage.
- **Heizung**: anders als Luftentfeuchter/Klimaanlage kein einfaches
  Ein/Aus, sondern ein Umschalten zwischen festen Sollwerten (Comfort/
  Standby/Nacht, über `climate.set_temperature`) - wie für Heizungen
  typisch. Zwei echte Pausen (Fenster offen, Sommerbetrieb aktiv - beide
  siehe unten) haben dabei immer höchste Priorität und schalten sofort auf
  **Gebäudeschutz** bzw. **Standby** (siehe unten), unabhängig von allem
  anderen weiter unten. Die Fenster-Pause lässt sich pro Raum anpassen (ab 1.25.0,
  Abschnitt "Heizung" im Raum-Formular): "Fenster pausiert Heizung nicht" schaltet
  sie für den Raum ganz ab (z. B. Hebeschiebetür, deren Kontakt auch "entriegelt"
  als offen meldet), und ein optionaler "Fensterkontakt (nur Heizung)" ersetzt für
  die Heizung den normalen Fensterkontakt (z. B. ein zweiter Kontakt für "wirklich
  aufgeschoben"). Lüftungsempfehlung und Anzeige bleiben unverändert. Abwesenheit (siehe unten) ist dagegen **keine**
  eigene Pause, sondern verhindert ausschließlich den Wechsel in **Comfort**
  - ein bereits anderweitig ermittelter Standby-/Nacht-/Gebäudeschutz-Modus
  bleibt davon unberührt.

  **Preset-System (KNX)**: Ist global das Heizungssystem "Preset-System"
  gewählt, schaltet die Integration ausschließlich Presets. Die Zuordnung
  der vier Modi geschieht automatisch aus den `preset_modes` der Entität
  (comfort, standby, economy → Nacht, building_protection; sonst diese
  KNX-Standardnamen). Die reine Schwellenwert-Logik entfällt: Greift weder
  Zeitplan, Gelerntes noch Auslöser, ändert die Integration nichts. Für
  Vorheizen und Aufheizrate wird der Comfort-Sollwert aus dem
  `temperature`-Attribut gelesen, solange die Entität in Comfort steht
  (bis dahin gilt die feste Vorheizzeit). Seit 1.40.3 wird der Wert erst übernommen,
  wenn er 30 Sekunden unverändert blieb (manche Regler melden beim Wechsel
  kurz noch den Sollwert des vorigen Presets).

  **Presets statt Sollwert** (optional, Option "Presets steuern/anzeigen",
  Standard auch global Ja): Manche climate-Integrationen (z. B. KNX) bilden
  Comfort/Standby/Nacht/Gebäudeschutz nativ als `preset_mode`
  (`climate.set_preset_mode`) ab statt nur als Zahlen-Sollwert - portabler
  wäre eigentlich der reine Zahlen-Sollwert (Preset-Namen sind zwischen
  Herstellern nicht standardisiert), aber wo eine Entität das native
  Preset-Konzept anbietet, ist die direkte Steuerung darüber die
  naheliegendere Wahl. Aktiv nur, wenn die gewählte Heizungs-Entität
  `preset_mode` tatsächlich unterstützt (automatisch geprüft, keine
  Einstellung nötig) UND für den jeweiligen Zustand ein Preset-Name
  hinterlegt ist (vier Felder im Raum-Formular, Dropdown mit den von der
  Entität tatsächlich gemeldeten Presets) - fehlt der Name für einen
  einzelnen Zustand, greift für genau diesen weiterhin der entsprechende
  Zahlen-Sollwert. **Gebäudeschutz** ersetzt dabei Standby ausschließlich
  beim Pausier-Grund "Fenster offen" (nicht bei Abwesenheit/Sommerbetrieb) -
  es gibt dafür keinen eigenen Zahlen-Sollwert, ohne hinterlegten
  Preset-Namen wird ersatzweise der Standby-Sollwert verwendet. Bei aktiver
  Preset-Steuerung liest auch die Anzeige (`heizung_modus`,
  Dashboard-Karte) direkt den live vom Gerät gemeldeten `preset_mode`
  zurück, statt den Sollwert näherungsweise zu erraten.

  Ist **"Heizungs-Zeitplan aktivieren"** (Abschnitt "Heizungs-Zeitplan")
  **deaktiviert** (Standard), gilt außerhalb dieser Pausen weiterhin die
  ursprüngliche reine Schwellenwert-Logik: Fällt die Innentemperatur unter
  die "Heizungs-Schwelle", wird der **Comfort-Sollwert** gesetzt; erreicht
  sie die Schwelle plus Toleranz-Marge wieder (Hysterese, verhindert
  Flackern nahe der Schwelle), wird auf den **Standby-Sollwert**
  zurückgeschaltet. Dazwischen bleibt der zuletzt gesetzte Sollwert
  unverändert. Ist gerade kein Innentemperatur-Messwert verfügbar, wird
  bewusst **nichts** geändert (kein sicherheits-, nur komfortrelevanter
  Fall).

  Ist der Zeitplan **aktiviert**, erzwingt stattdessen das aktuell aktive
  **Profil** den Sollwert **unabhängig von der Innentemperatur**: Comfort
  setzt den **Comfort-Sollwert**, Standby den **Standby-Sollwert**, Nacht den
  **Nacht-Sollwert**. Jedes Profil hat nur eine **Startzeit** (je einmal für
  Werktage und einmal fürs Wochenende, da sich z. B. der Aufstehzeitpunkt am
  Wochenende typischerweise verschiebt); das Ende ergibt sich dadurch, dass
  ein anderes Profil startet. Es gilt das Profil mit der zuletzt erreichten
  Startzeit, vor der ersten Startzeit des Tages das zuletzt gestartete Profil
  vom Vortag (in der Nacht auf Samstag also noch das der Freitag-Zeiten). Ein
  leeres Feld heißt: Dieses Profil wird nicht genutzt; ist gar keine
  Startzeit gesetzt, ändert der Zeitplan nichts. Beim Update bleiben die
  bisherigen Comfort-/Nacht-Startzeiten erhalten, die früheren Endzeiten
  werden nicht mehr gelesen (hatte jemand eine Lücke zwischen zwei Fenstern,
  die bisher Standby war, gilt dort jetzt das vorherige Profil weiter - dafür
  eine Standby-Startzeit setzen). Die "Heizungs-Schwelle" selbst bleibt bei
  aktiviertem Zeitplan ohne Wirkung.

  **Manuelle Übersteuerung:** Ändert jemand den Preset bzw. Sollwert von Hand
  (oder eine andere Automation tut es), behält die Integration diesen Wert, bis
  die Regeln einen anderen Modus verlangen (z. B. das nächste Zeitplan-Profil
  startet), längstens 24 Stunden. Ein Handeingriff wird nur erkannt, wenn das
  Gerät den zuletzt von der Integration gesendeten Wert vorher bestätigt hatte
  - ein nie angekommener Funkbefehl wird weiter wiederholt. Fenster offen und
  Sommerbetrieb beenden die Übersteuerung sofort. Anwesenheit (kein Comfort)
  hebt eine bewusste manuelle Wahl nicht auf. Die Erkennung erfolgt sofort,
  sobald sich Preset oder Sollwert der Heizung ändern. Die Übersteuerung
  übersteht einen Neustart von Home Assistant: Solange die Heizungs-Entität
  beim Start noch nicht da ist (z. B. KNX lädt noch), wird nichts gesendet und
  nichts verworfen; nur eine deaktivierte oder gelöschte Entität beendet sie. Das Attribut
  `heizung_uebersteuert` zeigt den Zustand, `heizung_grund` den Text
  "manuell geändert (bleibt bis zum nächsten Moduswechsel)".

  **Komfort-Zeitraum (ab 1.43.0):** Bei aktivem Zeitplan läuft der Zeitraum
  von der Comfort-Startzeit bis zur Nacht-Startzeit des Tages. Außerhalb gilt
  immer Eco ("Nacht"), Auslöser und Gelerntes werden ignoriert. Hat ein Raum
  eine Beleuchtung bzw. einen Auslöser mit Profil Comfort, entscheidet im
  Zeitraum dieser: an = Comfort (nach der Einschalt-Verzögerung), aus = nach dem
  Nachlauf Standby; die Standby-Startzeit spielt dort keine Rolle und es wird
  nicht vorgeheizt. Räume ohne Auslöser folgen im Zeitraum dem Zeitplan (mit
  Vorheizen). Ohne Comfort-Startzeit gibt es keinen Zeitraum. Der Heizplan zeigt
  bei Licht-Räumen den ganzen Zeitraum als "Komfort möglich".

  **Protokoll der Umschaltungen:** Jeder Wechsel des vom Gerät gemeldeten Modus
  steht mit Uhrzeit, Quelle (Integration mit Grund, App/Dashboard,
  Automation/Skript, Gerät/KNX - soweit Home Assistant das mitliefert) in der
  Aktivität von Home Assistant, im Attribut `heizung_protokoll` (letzte 20) und
  mit den letzten fünf im aufgeklappten Heizplan.

  **Dynamischer Auslöser:** Ist für den Raum eine Auslöser-Entität gewählt (z. B.
  das Licht im Homeoffice-Büro oder die Person im Schlafzimmer), gilt das
  gewählte Profil, solange sie "an" bzw. "zuhause" ist - und **ersetzt** dabei
  Zeitplan bzw. Schwellenwert-Logik. Er greift erst, wenn er die
  Einschalt-Verzögerung lang ununterbrochen aktiv war, und wirkt nach seinem
  Ende noch für die Nachlaufzeit (gegen Flackern). Unbekannt/nicht verfügbar
  zählt als nicht aktiv. Bei mehreren Auslöser-Entitäten genügt standardmäßig
  eine aktive (ODER); die Option **Alle Auslöser müssen aktiv sein** verlangt,
  dass alle gleichzeitig aktiv sind (UND, eine ausgefallene Entität blockiert
  dann); Verzögerung und Nachlaufzeit gelten für das Ergebnis. Rangfolge:
  Fenster offen/Sommerbetrieb, dann manuelle
  Übersteuerung, dann Auslöser, dann Zeitplan/Schwelle; "niemand zuhause" macht
  weiterhin aus Comfort ein Standby. Nach einem Neustart beginnt die
  Einschalt-Verzögerung neu. `heizung_grund` zeigt "Auslöser aktiv: Comfort" bzw. bei Licht-Steuerung "An: <Name> (Comfort)" oder "Licht/Auslöser aus (Standby)".

  **Hauptbeleuchtung als automatischer Auslöser (ab 1.40.0):** Mit der
  Raum-Option **Hauptbeleuchtung als Auslöser** (leer = Standard des
  Raumtyps: Ja bei Schlaf- und Kinderzimmern, sonst Nein) wählt die
  Integration die Hauptbeleuchtung des Raums selbst aus dem HA-Bereich: ein
  `light` mit "Decken" im Namen (bei mehreren die Gruppe "Beleuchtung"),
  sonst die Gruppe "Beleuchtung", sonst die einzige Lampe. Nachttisch-,
  LED-, Status-, Ring- und Spiegellampen zählen nicht; ohne eindeutigen
  Treffer passiert nichts. Licht an = Comfort nach **5 Minuten**
  (Fußbodenheizung **20**), nach dem Ausschalten noch **30 Minuten**
  (Fußbodenheizung **120**), danach gilt wieder der Zeitplan. Die Zeiten sind
  fest eingebaut. Ein eigener "Dynamischer Auslöser" im Raum hat immer
  Vorrang (dann gelten dessen Einstellungen); die Rangfolge der Pausen bleibt
  gleich.

  Die Heizung setzt voraus, dass die gewählte `climate`-Entität bereits im
  gewünschten Heiz-Betriebsmodus steht (z. B. "Heizen"/"Auto") - diese
  Integration ändert nur den Sollwert, nicht den Betriebsmodus selbst.
  Unberührt vom Leistungssensor unten - die Heizung startet unabhängig von
  einer eventuell konfigurierten Mindest-Einspeiseleistung. Ist die als
  Innentemperatur-Quelle gewählte Entität selbst bereits eine `climate`-
  Entität, kann sie über die Checkbox "Temperaturquelle auch fürs Heizen
  verwenden" direkt als Heizungs-Gerät wiederverwendet werden, statt sie
  zusätzlich im Feld "Heizung" ein zweites Mal auszuwählen.

  **Pausen im Detail** (schalten sofort auf Gebäudeschutz/Standby,
  unabhängig vom eigentlich gewollten Zielmodus):
  - Solange der Fensterkontakt-Sensor das Fenster als **bestätigt offen**
    meldet - gegen ein offenes Fenster zu heizen verschwendet nur Energie.
  - Solange der globale **Sommer-/Winterbetrieb-Schalter** (siehe unten)
    **an** ist (Sommerbetrieb) - pausiert dann die Heizung **aller** Räume.

  **Abwesenheit - keine Pause, sondern ein reines Comfort-Verbot:** Sobald
  im Abschnitt "Heizung" mindestens eine
  Anwesenheits-Entität für die Heizung hinterlegt ist UND ALLE davon seit
  mindestens 10 Minuten (Fußbodenheizung: 60 Minuten) ununterbrochen "nicht zuhause" melden (auch eine
  benannte Zone wie Schule oder Sport zählt als nicht zuhause; die Rückkehr
  wirkt sofort), wird ein ansonsten ermittelter
  Comfort-Zielmodus auf Standby herabgestuft - ein bereits anderweitig
  ermittelter Standby-, Nacht- oder Gebäudeschutz-Zielmodus läuft dagegen
  unverändert normal weiter, genau wie ohne Abwesenheit. Meldet mindestens
  eine Entität "zuhause", oder ist der Zustand einer von ihnen gerade
  unbekannt/nicht verfügbar, greift diese Herabstufung gar nicht (permissiv,
  ein einzelner GPS-Aussetzer soll die Heizung nicht fälschlich aus dem
  Comfort-Modus nehmen). Ohne konfigurierte Entität entfällt diese
  Bedingung komplett.

  **Ferien-/Werktagssensor - ebenfalls nur ein Comfort-Verbot:** In den
  globalen Einstellungen (Abschnitt "Heizung") kann ein
  **Ferien-/Werktagssensor** (`binary_sensor`, `input_boolean` oder
  `schedule`) hinterlegt werden. **"Comfort erlaubt, wenn Sensor"** (An/Aus)
  legt fest, bei welchem Zustand Comfort normal genutzt wird: **An** für
  einen Ferien-Sensor (Ferien = an: Comfort normal, Ferien = aus: nur
  Standby), **Aus** für einen Werktag-Sensor (Werktag = an: kein Comfort,
  Werktag = aus: Comfort normal). **"Sensor für alle Räume nutzen"**
  (global, Standard Nein) und die Raum-Option **"Ferien-/Werktagssensor
  nutzen"** (Ja/Nein/leer = global) bestimmen, welche Räume den Sensor
  beachten - nur dort wird ein ermittelter Comfort-Zielmodus auf Standby
  herabgestuft, wenn der Sensor Comfort sperrt; Nacht, Standby und
  Gebäudeschutz laufen unverändert (auch eine per Hand gesetzte Comfort-
  Wahl bleibt bestehen, wie bei der Anwesenheit). Das gilt auch für
  Auslöser und Zeitplan. Ist der Sensor unbekannt/nicht verfügbar, heizt der
  Raum normal weiter. `heizung_grund` zeigt "Ferien-/Werktagssensor (kein
  Comfort)", das Attribut `heizung_verhindert` den Wert `ferien`, solange der
  Sensor Comfort verhindert. Die Auswertung
  läuft bei jeder Neubewertung (spätestens im 5-Minuten-Takt).

- **Raumtypen (ab 1.14.0, Lüftungsschwellen ab 1.35.0):** Im Abschnitt
  "Heizung" eines Raums wählen Sie einen **Raumtyp** (Wohn- und Esszimmer, Schlafzimmer,
  Kinderzimmer, Büro, Küche, Bad, Flur, Nebenraum) - seit 1.35.0 ist das ein
  Pflichtfeld. Der Typ liefert die **Lüftungsschwellen** (Temperatur,
  Luftfeuchtigkeit, CO2, je öffnen/schließen), die **Comfort-/Standby-/
  Nacht-Temperatur** und die **sechs Startzeiten** des Heizungs-Zeitplans
  (Werktag/Wochenende). Rangfolge: **Raum-Override, dann Raumtyp** - für diese
  Werte gibt es seit 1.35.0 keine globale Ebene mehr. Nichts wird beim
  Speichern eingefroren: ändern Sie den Typ oder seine Werte, wirkt das auf
  alle Räume mit diesem Typ ohne eigenen Wert. Für die Startzeiten gelten
  ausschließlich die des Typs; ein Profil, das der Typ nicht nennt, wird nicht
  genutzt. "Nebenraum" ist für Hauswirtschafts-, Abstell- und Technikräume
  gedacht und gilt auch für einen Raum, dem (noch) kein Typ zugeordnet ist.
  Eigene Startzeiten pro Raum werden im Raum-Formular nur noch angezeigt, wenn
  für den Raum bereits eine gespeichert ist; neue Abweichungen laufen über den
  Raumtyp. Das Feld "Heizungs-Entität" ist ausgeblendet, solange
  "Temperaturquelle auch als Heizung" aktiv ist (dort wird es ignoriert).

  Comfort und Standby richten sich nach dem Tag selbst (Samstag/Sonntag = Wochenende). Die **Nacht** richtet sich seit 1.35.19 nach dem **Folgetag**: Die Wochenende-Zeit gilt am Freitag- und Samstagabend (vor einem freien Tag), die Werktag-Zeit von Sonntag bis Donnerstag.

  **Übersicht im Formular (seit 1.44.0):** Wählen Sie in den globalen Einstellungen, Abschnitt "Raumtypen", bei "Raumtyp bearbeiten" den Eintrag **"Übersicht anzeigen"** und speichern Sie. Es folgt eine Seite mit einer Tabelle je Raumtyp (einschließlich eigener Anpassungen). Seit 1.44.1 heißt die Spalte "Comfort möglich": Mit Auslöser oder Lichtsteuerung gibt es Comfort nur bei diesem Signal (Kinder- und Schlafzimmer standardmäßig), sonst schaltet der Zeitplan selbst.

  **Wochenenden und Feiertage:** Heizkörper heizen an diesen Tagen nicht vor (seit 1.41.0), Fußbodenheizungen schon (seit 1.44.0). Feiertage kennt der Zeitplan nur über den global hinterlegten **Werktag-Sensor für den Zeitplan** (z. B. ein Workday-Sensor): Meldet er einen freien Tag (Standard "aus", über "Freier Tag, wenn Werktag-Sensor" umstellbar, seit 1.45.0), gelten für Comfort und Standby die Wochenendzeiten.

  **Sensor-Prüfung (seit 1.45.0):** In den globalen Einstellungen steht unter dem Werktag-Sensor und unter "Comfort erlaubt, wenn Sensor" eine Prüfzeile für heute. Sicher prüfbar ist nur das Wochenende; werktags kann "frei" auch ein Feiertag sein. Sie bezieht sich auf die gespeicherten Werte - nach einer Änderung speichern und erneut öffnen.

  **Eco bei Fußbodenheizung (seit 1.44.0):** Die Nacht (Eco) beginnt eine Stunde vor der eingetragenen Startzeit (frühestens 00:00), weil der Boden lange nachwärmt. Damit endet auch der Komfort-Zeitraum eine Stunde früher. Ein Standby-Start in dieser Stunde entfällt.

  | Raumtyp | Comfort / Standby / Nacht | Startzeiten Werktag / Wochenende |
  |---|---|---|
  | Wohn- und Esszimmer | 21 / 18 / 17 °C | Comfort 06:30 / 09:00, Nacht 22:30 / 23:30 |
  | Schlafzimmer | 19 / 17 / 16 °C | Comfort 06:00 / 09:00, Standby 07:30 / 10:30, Nacht 21:30 / 22:30 |
  | Kinderzimmer | 21 / 18 / 18 °C | Comfort 06:30 / 09:00, Standby 07:30 / -, Nacht 20:30 / 21:00 |
  | Büro | 21 / 17 / 16 °C | Comfort 07:00 / 09:00, Standby 18:00 / 00:00, Nacht 19:00 / 19:00 |
  | Küche | 20 / 17 / 16 °C | Comfort 06:30 / 09:00, Standby 21:30 / 22:30, Nacht 23:00 / 23:00 |
  | Bad | 23 / 18 / 17 °C | Comfort 06:00 / 09:00, Standby 08:00 / 11:00, Nacht 22:00 / 23:00 |
  | Flur | 20 / 17 / 16 °C | Comfort 06:00 / 09:00, Nacht 22:00 / 22:30 (kein Standby) |
  | Nebenraum | 18 / 16 / 15 °C | keine (kein Zeitplan) |

  | Raumtyp | Temperatur öffnen / schließen | Luftfeuchtigkeit öffnen / schließen | CO2 öffnen / schließen |
  |---|---|---|---|
  | Wohn- und Esszimmer | 23 / 20 °C | 60 / 50 % | 1000 / 800 ppm |
  | Schlafzimmer | 22 / 17 °C | 60 / 50 % | 1000 / 800 ppm |
  | Kinderzimmer | 24 / 18 °C | 60 / 50 % | 1000 / 800 ppm |
  | Büro | 24 / 19 °C | 60 / 50 % | 1000 / 800 ppm |
  | Küche | 25 / 19 °C | 60 / 50 % | 1200 / 900 ppm |
  | Bad | 26 / 20 °C | 60 / 50 % | 1000 / 800 ppm |
  | Flur | 23 / 19 °C | 60 / 55 % | 1000 / 800 ppm |
  | Nebenraum | 26 / 17 °C | 60 / 50 % | 1000 / 800 ppm |

  Die Temperatur-Obergrenze steuert auch die Klimaanlage (Flur 23 °C, damit
  eine Klimaanlage im Flur wie bisher anspringt), die Luftfeuchtigkeits-Grenzen
  auch den Luftentfeuchter (Flur 60/55 %). Das Bad hat 26 °C, weil Duschen den
  Raum im Winter allein schon auf 25-27 °C bringt.

  **Umstellung auf 1.35.0:** Beim ersten Start werden einmalig Räume ohne Typ
  zu "Nebenraum", und eigene Raumwerte, die nur den Typwert oder (bei den
  Lüftungsschwellen) den bisherigen globalen Wert wiederholten, werden
  entfernt; bewusst abweichende Raumwerte bleiben. Die globalen Felder für
  Schwellen, Heizungs-Temperaturen und Startzeiten entfallen.

  **Werte anpassen:** In "Smart Climate Optionen" im Abschnitt **"Raumtypen"**
  den Raumtyp unter "Raumtyp bearbeiten" wählen und speichern - danach öffnet
  sich ein Formular mit den Werten dieses Typs (vorbelegt mit dem aktuell
  wirksamen Wert; seit 1.35.0 auch mit den Lüftungsschwellen). Gespeichert werden nur Abweichungen vom Standard des Typs;
  ein leeres Zeitfeld heißt "Profil nicht genutzt"; die Checkbox "Auf
  Standard des Typs zurücksetzen" verwirft die Anpassungen dieses Typs. Für
  weitere Typen die Einstellungen erneut öffnen. Spätere Änderungen der
  Richtwerte in einem Update lassen Ihre gespeicherten Anpassungen unberührt.

- **Nutzungserkennung (lernende Heizzeiten, ab 1.13.0; seit 1.40.0 standardmäßig nur beobachtend, die Heizung folgt echten Signalen wie der Hauptbeleuchtung):** Im Abschnitt
  "Heizungs-Zeitplan" eines Raums wählen Sie unter **"Nutzungs-Signale"** (nur Signale mit festem Rhythmus, nicht kurzfristige wie einen Homeoffice-Schalter) ein
  oder mehrere Lichter (später auch Präsenzsensoren). Die Integration lernt
  daraus, in welchen Stunden der Raum an **Werktagen** und am **Wochenende**
  genutzt wird. Als genutzt zählt eine Stunde, wenn mindestens ein Signal an
  war und - falls unter "Heizung" Personen für die Anwesenheit hinterlegt
  sind - mindestens eine Person nicht bestätigt abwesend war. Ferientage
  (Ferien-/Werktagssensor sperrt Comfort) zählen wie Wochenende. Beim Start
  werden bis zu 28 Tage aus dem Verlauf (Recorder) nachgeladen, danach wird
  laufend ergänzt; die Daten liegen lokal im Speicher von Home Assistant
  (`.storage`), nicht in Attributen. Es ist einfache Statistik, kein
  Machine Learning: nachvollziehbar und ohne Trainingsphase.
  - **Handeingriffe am Thermostat (ab 1.16.0):** Auch das, was Sie am
    Thermostat von Hand einstellen, wird gelernt - mit oder ohne
    Nutzungs-Signale (jeder Raum mit Heizung lernt). Stellen Sie von Hand auf
    **Comfort**, zählt nur diese Stunde als genutzt (wann die Nutzung endet,
    ist unbekannt, daher zählen Folgestunden nicht). Stellen Sie bewusst auf
    **Eco/Standby/Nacht/Gebäudeschutz**, zählen diese Stunde und alle
    Folgestunden, solange die Übersteuerung besteht, als **nicht genutzt**;
    das ist ein Veto, das ein Licht-Signal oder der Verlauf aus dem Recorder
    nicht überschreibt. Ein Wert, der keinem Modus entspricht, zählt nicht.
    Die Schwelle bleibt 40 % der Vergleichstage, einzelne Absenkungen kippen
    also keine oft genutzte Stunde. Die Integration sieht nicht, wer den
    Sollwert geändert hat - eine andere Automation zählt genauso. Rückwirkend
    lernt nur das Licht (Recorder), Handeingriffe zählen ab 1.16.0; nach
    einem Neustart endet das Veto der laufenden Übersteuerung.
  - **"Gelernte Zeiten verwenden" = Ja (seit 1.40.0 standardmäßig **aus**, global und pro
    Raum überschreibbar):** In typischerweise genutzten Stunden gilt Comfort,
    sonst Standby. Das ersetzt den Zeitplan, sobald genug gelernt wurde
    (**Mindest-Lernzeit**, Standard 14 Tage, und mindestens 2 Vergleichstage
    der jeweiligen Stunde); bis dahin gilt weiter Zeitplan bzw.
    Schwellenwert-Logik. Eine Stunde gilt als genutzt, wenn der Raum an
    mindestens **40 %** (**Nutzungs-Schwelle**) der Vergleichstage genutzt
    wurde. **Nein** = Vorschlagsmodus: Es wird nur gelernt und angezeigt - im
    Raum-Dialog und in der Geräte-Tabelle steht z. B. "Gelernte Nutzung:
    Werktag 7–8 und 15–22 Uhr (nur Anzeige)", die Heizung ändert sich nicht.
    Beim Update auf 1.16.0 wird ein bisher gespeichertes globales Nein einmalig
    auf Ja gehoben (der frühere Standard wurde immer mitgespeichert); ein
    danach bewusst gesetztes Nein bleibt erhalten, ebenso ein Nein in einem
    einzelnen Raum.
  - **Rangfolge:** Fenster offen, Sommerbetrieb, manuelle Übersteuerung und
    der dynamische Auslöser haben Vorrang; ein aktives **Nacht-Profil des
    Zeitplans** bleibt bestehen; Anwesenheit und Ferien-/Werktagssensor
    stufen Comfort wie gewohnt auf Standby herab. Frost-/Gebäudeschutz bleibt
    unberührt. `heizung_grund` zeigt z. B. "Gelernt: genutzt (7 von 10
    Werktagen)".
  - Attribute: `nutzung_lerntage`, `nutzung_aktiv`,
    `nutzung_gelernt_werktag`, `nutzung_gelernt_wochenende` (nur mit
    konfigurierter Heizung). Der Dienst
    `ha_smart_ventilation.reset_usage_learning` (Ziel: die
    Lüftungsempfehlung des Raums) verwirft das Gelernte.

- **Heizungsart und Vorheizen (ab 1.15.0):** Im Abschnitt "Heizung" eines
  Raums (nur pro Raum) wählen Sie die **Heizungsart**: **Heizkörper** oder
  **Fußbodenheizung** (eine Fußbodenheizung ist deutlich träger). Mit
  Heizungsart beginnt **Comfort** - im Zeitplan wie in der gelernten Nutzung -
  um die **Vorheizzeit früher** als die Startzeit. Vorgezogen wird nur
  Comfort; Standby, Nacht und Gebäudeschutz beginnen nicht früher. Fenster
  offen, Sommerbetrieb, manuelle Übersteuerung, Anwesenheit und
  Ferien-/Werktagssensor haben weiter Vorrang, der dynamische Auslöser
  (Licht/Person) wird nicht vorgeheizt. Ohne Heizungsart ändert sich nichts.
  - **Feste Vorheizzeit:** Vorbelegung **20 Min. (Heizkörper)** bzw.
    **60 Min. (Fußbodenheizung, seit 1.36.0; vorher 120)**; im Feld "Vorheizzeit" überschreibbar
    (leer oder 0 = Vorbelegung). Das Feld erscheint im Raum-Formular nur,
    wenn für den Raum bereits ein Wert gespeichert ist (seit 1.31.2).
  - **Automatisch lernen (Standard an):** Die Integration misst jeden
    Aufheizlauf auf Comfort (mindestens 30 Min. und 0,5 K Anstieg, Ende bei
    Erreichen des Sollwerts; Läufe mit offenem Fenster oder manueller
    Änderung zählen nicht). Aus dem **Median der letzten 10 Läufe** (ab 2
    Läufen) ergibt sich die Aufheizrate in K/h. Die Vorheizzeit ist dann
    `(Comfort-Sollwert − Ist-Temperatur) ÷ Rate × 1,1`, seit 1.35.10 höchstens
    **60 Min.** (Heizkörper und seit 1.36.0 auch Fußbodenheizung; die feste, selbst
    eingestellte Zeit wird nicht gekürzt), und wird bei jeder Neubewertung neu
    gerechnet (ist der Raum schon warm, entfällt sie). Seit 1.36.0 entfällt sie
    auch ohne gemessene Aufheizrate, sobald die Ist-Temperatur auf oder über
    dem bekannten Comfort-Sollwert liegt; ohne bekannten Sollwert (beim
    Preset-System erst nach einmal gemeldetem Comfort seit dem Start) gilt
    weiter die feste Vorbelegung. **Einmal begonnenes
    Vorheizen bleibt bis zum Beginn der Nutzung bzw. des Zeitplan-Comforts
    bestehen** (seit 1.35.10; vorher konnte der Raum zwischen Comfort und
    Standby hin- und herspringen, weil die Vorheizzeit mit steigender
    Temperatur schrumpft). Für einen Zeitplan-Comfort wird nicht vorgeheizt,
    wenn das Gelernte für die Zielstunde sagt, dass der Raum dann nicht genutzt
    wird. Bis genug Läufe vorliegen, gilt die feste Vorheizzeit. Die
    Außentemperatur fließt nicht ein. Der Dienst `reset_usage_learning`
    verwirft auch die Aufheizrate.
  - `heizung_grund` zeigt "Zeitplan: Vorheizen (Comfort beginnt in X Min.)"
    bzw. "Gelernt: Vorheizen (...)". Attribute: `heizung_vorheizzeit` (Minuten,
    nur mit Heizungsart) und `heizung_aufheizrate` (K/h, sobald gelernt).
  - **Tipp Fußbodenheizung:** Standby-/Nacht-Sollwert nur wenig unter Comfort
    legen - eine tiefe Absenkung lohnt wegen der Trägheit kaum und kostet
    beim Wiederaufheizen viel. Das wird nicht erzwungen.
- **Sommer-/Winterbetrieb**: **kein** eigenes, von dieser Integration
  angelegtes Gerät, sondern eine bereits **vorhandene** `switch`-Entität,
  die in "- Smart Climate Optionen -" hinterlegt und von dieser Integration
  **aktiv gesteuert** wird - genau wie Luftentfeuchter/Klimaanlage/Heizung
  jeweils eine bereits vorhandene Entität steuern, statt eine eigene
  anzulegen. **An** = Sommerbetrieb, pausiert die Heizung **aller** Räume
  (siehe oben). **Aus** = Winterbetrieb, Heizung läuft normal. Nur global
  verfügbar (kein Raum-Override), da mehrere Räume mit unterschiedlichen
  Schwellen sonst gegensätzlich auf denselben gemeinsamen Schalter schreiben
  könnten.

  Wird **automatisch** ein-/ausgeschaltet, sobald in "- Smart Climate
  Optionen -" sowohl eine **Sommermodus-Vorhersagequelle** als auch der zu
  steuernde Schalter hinterlegt sind: Erreicht die Vorhersage-Temperatur die
  "Sommermodus-Schwelle" plus Toleranz-Marge, wird der Schalter
  eingeschaltet; fällt sie unter die Schwelle minus Toleranz-Marge, wieder
  ausgeschaltet - dazwischen sowie ohne verfügbare Vorhersage bleibt der
  aktuelle (automatisch ODER manuell gesetzte) Live-Zustand des Schalters
  unverändert. Ein manueller Schaltvorgang wird dadurch nicht sofort wieder
  überschrieben, sondern bleibt bestehen, bis die Vorhersage die jeweilige
  Grenze eindeutig über-/unterschreitet - der Schalter bleibt also jederzeit
  auch manuell bedienbar. Ohne konfigurierte Vorhersagequelle **oder** ohne
  konfigurierten Schalter unterbleibt jede automatische Schaltung. Da jeder
  Raum unabhängig voneinander dieselbe Entscheidung anhand derselben
  globalen Vorhersage-/Schwellenwerte trifft und ggf. denselben Schalter
  ansteuert, sind redundante, aber harmlose Schreibversuche mehrerer Räume
  im selben Bewertungslauf möglich - nur der erste tatsächlich abweichende
  Schreibversuch ändert etwas, alle weiteren sehen bereits den neuen
  Live-Zustand und tun nichts.

  Diese Integration ruft dafür **keinen eigenen `weather.get_forecasts`-
  Service** auf (das wäre der erste nicht-simple State-Read dieser
  Integration gewesen) - stattdessen wird eine vom Nutzer selbst gepflegte
  Entität gelesen, z. B. ein Template-Sensor, der die Tagesvorhersage per
  eigener `time_pattern`-Automation regelmäßig aus `weather.get_forecasts`
  in ein Attribut schreibt (siehe Home-Assistant-Dokumentation zu
  `weather`-Vorhersage-Entitäten für ein Beispiel-Template).
- **Leistungssensor (optional)**: Ist eine "Mindest-Einspeiseleistung"
  konfiguriert, wird ein Gerät (Luftentfeuchter/Klimaanlage, nicht die
  Heizung, nicht der Sommer-/Winterbetrieb-Schalter) nur eingeschaltet, wenn
  der Sensor mindestens diesen Wert meldet (z. B. um nur bei PV-Überschuss
  zu starten). Ohne Leistungssensor entfällt diese Bedingung komplett.
- **Verzögertes Abschalten bei Einspeisung**: Ist die Einspeiseleistung
  ununterbrochen seit mindestens der eingestellten "Verzögerung bis
  Abschalten" zu niedrig, wird ein bereits laufendes Gerät deswegen
  abgeschaltet. Kurze Schwankungen (z. B. eine vorbeiziehende Wolke) führen
  also nicht sofort zum Abschalten - erst wenn der Zustand dauerhaft anhält.
  Unabhängig davon wird ein Gerät natürlich sofort abgeschaltet, sobald die
  eigentliche Zielbedingung (Temperatur/Feuchtigkeit) erreicht ist.
- Wird die Mindest-Einspeiseleistung beim gewünschten Einschalten nicht
  erreicht, wird die Prüfung spätestens alle 5 Minuten automatisch wiederholt.
- **Live-Anzeige der Geräte (seit 0.92.2)**: Die Integration verfolgt die
  Geräte-Entitäten (Luftentfeuchter, Klimaanlage, Heizung, Tankstatus-Sensor)
  und schreibt bei jeder Zustandsänderung sofort den Sensorzustand neu. Die
  Dashboard-Karte zeigt ein ein- oder ausgeschaltetes Gerät (auch von Hand oder
  durch eine andere Automation geschaltet) deshalb ohne Verzögerung. Die
  Lüftungslogik wird dadurch nicht neu bewertet.
- **Extreme Luftfeuchtigkeit (seit 0.92.0, nur Luftentfeuchter)**: Liegt die
  Luftfeuchtigkeit mindestens bei der Schwelle "Extreme Luftfeuchtigkeit"
  (Standard 80 %, 0 = aus; global, pro Raum überschreibbar), läuft der
  Luftentfeuchter auch bei zu geringer Einspeiseleistung: Die
  Mindest-Einspeiseleistung gilt dann nicht, und die Abschaltverzögerung
  schaltet ihn nicht ab. Unverändert wirksam bleiben die Pause bei offenem
  Fenster (feuchtere Außenluft), der Tankstatus, die Obergrenze des
  Normalbereichs (ohne Überschreitung wird nicht eingeschaltet), die
  Ruhezeit nach der Höchstlaufzeit und die Höchstlaufzeit "bei geringer
  Einspeiseleistung" (sie richtet sich weiter nach der tatsächlichen
  Einspeisung). Der Grund in der Gerätetabelle lautet dann "extreme
  Luftfeuchtigkeit (läuft trotz geringer Einspeiseleistung)". Ohne
  Leistungssensor ändert die Schwelle nichts.
- **Rollladen-Kopplung**: Ist bei der Klimaanlage eine Fenstersperre/Rollladen
  hinterlegt, wird diese automatisch aktiviert, sobald die Klimaanlage
  einschaltet, und wieder deaktiviert, sobald sie ausschaltet. Unterstützt
  sowohl `cover`-Entitäten (auf/zu) als auch `switch`-Entitäten (an =
  herunterfahren + gesperrt, aus = hochfahren + entsperrt).
- **Höchstlaufzeit** (Abschnitt "Luftentfeuchter, Klima & Dusche", global + Raum-Override):
  Läuft Luftentfeuchter oder Klimaanlage ununterbrochen länger als diese
  Zeit, werden sie zwangsweise abgeschaltet - unabhängig davon, ob die
  eigentliche Zielbedingung (Feuchtigkeit/Temperatur) noch erfüllt ist.
  Verfolgt wird dafür die tatsächlich am Gerät live abgefragte Laufzeit,
  nicht nur der zuletzt von dieser Integration gesendete Befehl. Es gibt
  **zwei Werte**, je nach aktueller Einspeiseleistung (Grenze ist die
  **Mindesteinspeiseleistung** aus dem Leistungssensor oben):
  - **Höchstlaufzeit bei geringer Einspeisung** (Standard 0 =
    deaktiviert): gilt, solange die Leistung unter der
    Mindesteinspeiseleistung liegt - und immer dann, wenn kein
    Leistungssensor konfiguriert ist.
  - **Höchstlaufzeit bei hoher Einspeisung** (Standard 0 =
    unbegrenzt, wie bisher): gilt, solange die Leistung mindestens der
    Mindesteinspeiseleistung entspricht (nur mit konfiguriertem
    Leistungssensor). Damit lässt sich z. B. bei viel PV-Überschuss eine
    längere Laufzeit erlauben als bei knappem Überschuss.

  Nach einem Zwangs-Abschalten (in beiden Fällen) gilt zusätzlich eine
  gemeinsame, konfigurierbare **Ruhezeit** (Standard 30 Minuten), bevor das
  Gerät wieder einschalten darf - ohne sie würde es bei weiterhin hoher
  Feuchtigkeit/Temperatur sofort wieder anspringen und die Begrenzung wäre
  wirkungslos. Während der Ruhezeit zeigt die Geräte-Tabelle als Grund
  "Ruhezeit nach Höchstlaufzeit, bis HH:MM" an.
