# Jobradar + Bewerbungsmappe

Ein kleines, lokales Werkzeug für die Jobsuche:

- **Jobradar** sammelt täglich neue Stellen (Bundesagentur für Arbeit, Indeed, LinkedIn, Arbeitnow), filtert grob vor
  und zeigt sie in einer Browser-Übersicht. Bewertet werden sie von Claude anhand deines Suchprofils
  (Passung 1–5, Muss-Kriterien, Haken, nächster Schritt). Du markierst Stellen mit „Merken“, „Beworben“ oder „Passt nicht“,
  und der nächste Lauf lernt daraus.
- **Bewerbungsmappe** schneidet für jede gute Stelle Anschreiben und Lebenslauf zu, baut daraus PDFs
  (plus ein Gesamt-PDF mit Anhängen wie Zeugnissen) und lässt dich alles im Browser nachbearbeiten.
- **Archiv:** Sobald du „Beworben“ klickst, wird die Ausschreibung als PDF und Text gesichert. Praktisch, wenn die Firma
  die Anzeige vor dem Gespräch löscht.

Alles läuft auf deinem Rechner (`http://localhost:8765`). Es gibt keinen Server im Netz und keine Datenbank, nur JSON-Dateien.

![Tagesübersicht des Jobradars](docs/screenshots/tagesuebersicht.png)

## Funktionen

Alle Bilder zeigen erfundene Beispieldaten („Max Mustermann“). Du bekommst sie mit `python tools/demo_daten.py` auf den eigenen Rechner.

### Einrichtung: aus deinen Unterlagen in zehn Minuten startklar

![Einrichtung, Schritt 1: Unterlagen hochladen](docs/screenshots/einrichtung-unterlagen.png)

1. **Unterlagen hochladen:** Lebenslauf, alte Anschreiben, Zeugnisse, Zertifikate (PDF, Word, OpenDocument, Text, Foto).
   Text wird sofort lokal ausgelesen, die Art jeder Datei erkannt. **Das Bewerbungsfoto wird automatisch aus dem
   Lebenslauf-PDF oder der Word-Datei ausgeschnitten**; du legst nur noch den Ausschnitt fest (Format wie im Lebenslauf).
2. **Auswerten lassen:** Claude liest alles nach [EINRICHTUNG.md](EINRICHTUNG.md) und schlägt vor: Stammdaten, belegte
   Erfolge, deinen Ton aus alten Anschreiben, passende Rollen und Stichworte. Was die Unterlagen nicht beantworten,
   kommt als offene Frage zurück. Erfunden wird nichts.
3. **Über dich:** Vorschlag prüfen, Fakten ab- oder anhaken, übernehmen. Zeugnisse werden Anhänge im Gesamt-PDF.
4. **Suche:** Rollen als Chips (Vorschläge mit einem Klick dazu), Ort mit Umkreis, Remote deutschlandweit, Homeoffice-Anteil
   und Bürotage, Gehaltsrahmen, Stufe, Sprache, Festanstellung, was nie passt, Quellen. Rechts siehst du live,
   wie gesucht wird. Gespeichert wird in `config.toml` und `profil.md`, die vorige Fassung bleibt als Sicherung.

![Einrichtung, Schritt 4: Suche festlegen](docs/screenshots/einrichtung-suche.png)

Danach startet ein Klick den ersten Lauf. Die Einrichtung lässt sich jederzeit wieder öffnen (`/start`), etwa nach dem
nächsten Jobwechsel mit dem neuen Zeugnis.

### Jeden Morgen: was heute zählt

- **Tagesübersicht** mit einem Fazit in zwei Sätzen und den Zahlen des Tages. Die Tagesleiste zeigt je Treffer einen Punkt,
  mit den Pfeiltasten blätterst du durch die Tage.
- **Passung 1–5** als Zahl mit Balken. Dazu auf einen Blick: Arbeitsmodell, Gehalt, Frist mit Countdown, Muss-Kriterien,
  was für die Stelle spricht und wo der Haken ist.
- **Deine nächsten Schritte**: Der Jobradar sagt von sich aus, was ansteht. Ein Gespräch in zwei Tagen, eine Frist, die abläuft,
  ein Entwurf, der auf dich wartet, eine Bewerbung, bei der sich Nachfragen lohnt.
- **Merken, Beworben, Passt nicht** mit einem Klick, jede Markierung lässt sich rückgängig machen.
  Aus „Passt nicht“ lernt der nächste Lauf.
- **Dein Stand**: wie viele Anzeigen für dich gesichtet wurden und wie weit du gekommen bist.

### Bewerbungen im Blick

![Bewerbungen mit Verlauf](docs/screenshots/bewerbungen.png)

Jede Bewerbung zeigt ihren Verlauf (Beworben, Gespräch, Angebot). Die Ausschreibung wird beim Klick auf „Beworben“
als PDF und Text gesichert, damit du sie vor dem Gespräch noch hast, auch wenn die Firma sie längst gelöscht hat.

### Gespräch vorbereiten

![Gespräch vorbereiten](docs/screenshots/gespraech.png)

Steht ein Gespräch an, führt der Schritt „Gespräch bei … in zwei Tagen“ direkt auf diese Seite. Sie kommt ohne KI aus.

- **Alles an einem Ort:** die Anzeige (auch wenn sie längst offline ist), was für die Stelle spricht, die Haken,
  dein abgeschicktes Anschreiben, Gehaltswunsch und Verfügbarkeit.
- **„Das kannst du belegen“:** die Fakten aus deinen Stammdaten, sortiert nach Begriffen, die auch in der Anzeige stehen.
- **Deine Notizen:** Termin, wer dir gegenübersitzt, deine Antwort auf jeden Haken, Fragen, mit denen du rechnest,
  deine Fragen an die Firma. Nach dem Gespräch hältst du fest, was besprochen wurde.
- **Spickzettel drucken:** eine A4-Seite. Die Schrift passt sich an, freier Platz wird zu Schreiblinien.
- **Optional mit KI:** In der Woche vor dem Termin darf der tägliche Lauf Fragen vorschlagen, nur aus Anzeige und Fakten.

### Bewerbungsmappe

![Mappen-Übersicht](docs/screenshots/mappen.png)

Für starke Treffer liegt der Entwurf schon bereit. Der Stand jeder Mappe ist farbig markiert (Entwurf, Geprüft, Beworben),
die PDFs lädst du direkt aus der Liste.

![Mappe bearbeiten mit Vorschau](docs/screenshots/mappe-editor.png)

- **Links schreiben, rechts sehen:** Die Vorschau zeigt das fertige Blatt beim Tippen.
- **„So wurde zugeschnitten“** erklärt, worauf der Entwurf zielt und welche Lücke offen benannt ist.
- **Länge im Griff:** Eine Messlatte zeigt, ob das Anschreiben im Zielbereich liegt. Der PDF-Bau prüft Seitenzahl
  (Anschreiben 1 Seite, Lebenslauf höchstens 2) und verbotene Floskeln.
- **Lebenslauf je Stelle:** Einträge ausblenden oder umformulieren, ohne die Stammdaten anzufassen.
- **Speichern mit Strg/⌘+S.** Ungespeicherte Änderungen sind markiert, beim Verlassen der Seite wird gewarnt.

### Stammdaten

![Stammdaten](docs/screenshots/stammdaten.png)

Dein Lebenslauf an einer Stelle, mit Sprungmarken für jeden Abschnitt. Unter **Fakten & Erfolge** steht, was über dich
behauptet werden darf, und nichts anderes landet in einem Anschreiben. Trag neue Erfolge ein, sobald sie passieren.
So ist alles da, wenn du dich in ein paar Jahren wieder umsiehst.

- **„Erfolg festhalten“** legt einen neuen Eintrag ganz oben an, das Datum von heute ist schon eingetragen.
  Das Datum ist freiwillig, ältere Einträge ohne Datum bleiben, wie sie sind.
- **Der Jobradar erinnert dich sanft:** Ist seit mehr als drei Monaten nichts dazugekommen, fragt die Seitenleiste
  „Was ist dir zuletzt gelungen?“. Mit „Gerade nichts“ ist vier Wochen Ruhe.

### Wenn du einen Job hast: Beobachtungsmodus

![Übersicht im Beobachtungsmodus](docs/screenshots/beobachten.png)

Der Jobradar bleibt nützlich, wenn du nicht suchst. Mit `modus = "beobachten"` in `config.toml` (Abschnitt `[suche]`)

- nimmt der Lauf nur noch Stellen mit **Passung 5** auf, also das, wofür sich ein Wechsel wirklich lohnen könnte,
- schreibt er **keine Entwürfe** von sich aus (der Knopf „Bewerbung erstellen“ geht weiter),
- wird die Übersicht ruhig: kein hervorgehobener „Offen“-Zähler, keine Frist-Warnfarben, und unter
  „Deine nächsten Schritte“ steht nur Außergewöhnliches (ein seltener Treffer, ein Gespräch).

Dann reicht ein Lauf pro Woche, siehe [Seltener laufen lassen](#seltener-laufen-lassen-beobachtungsmodus).
Nur ansehen, ohne etwas umzustellen: `http://localhost:8765/?modus=beobachten`.
Zurück in die aktive Suche: `modus = "aktiv"`. Deine Fakten, Mappen und Markierungen sind dann alle noch da.

### Kostenzähler

![Kostenzähler in der Kopfzeile](docs/screenshots/kosten.png)

Oben auf jeder Seite steht, was die KI diesen Monat gekostet hat; aufgeklappt auch gesamt, die letzten Monate und wofür
(täglicher Lauf, Anschreiben-Entwürfe, Einrichtung). Erfasst wird jeder Aufruf, den der Jobradar selbst startet,
mit dem Betrag, den Claude Code meldet. Mit einem Monatsbudget färbt sich der Zähler, bevor es knapp wird.

### Hell, dunkel, schmal

| Dunkelmodus (folgt dem System) | Schmales Fenster |
|---|---|
| ![Tagesübersicht im Dunkelmodus](docs/screenshots/tagesuebersicht-dunkel.png) | <img src="docs/screenshots/schmal.png" alt="Tagesübersicht in einem schmalen Fenster" width="300"> |

## Aufbau

```
jobradar.py        Stellen sammeln (fetch) und Übersicht bauen (render)
server.py          lokaler Webserver, Markierungen, Weiche zur Mappe
archiv.py          Ausschreibungen sichern
einrichtung.py     Einrichtung (/start): Unterlagen auslesen, Foto ausschneiden, Vorschlag übernehmen, Suche schreiben
kosten.py          KI-Verbrauch erfassen (data/kosten.jsonl) und für den Zähler zusammenfassen
gemeinsam.py       Konfiguration, Chrome/Edge- und Claude-Suche
template.html      Oberfläche des Jobradars
TAGESLAUF.md       Anleitung für den täglichen Claude-Lauf
EINRICHTUNG.md     Anleitung für Claude: Unterlagen auswerten
config.example.toml, profil.example.md   Vorlagen für deine Einstellungen
mappe/             Bewerbungsmappe (mappe.py, Vorlagen, Schreibregeln in ANLEITUNG.md)
mappe/vorlagen/    ui.css und ui.js: gemeinsames Aussehen und Symbole für Jobradar und Mappe
tools/             demo_daten.py (Beispieldaten), screenshots.py (Bilder für diese README),
                   attrappe_einrichtung.json (Testantwort für die Einrichtung ohne KI-Kosten)
```

Die Oberfläche ist reines HTML, CSS und JavaScript ohne Build-Schritt und ohne Fremdbibliotheken.

## Voraussetzungen

- **Python ≥ 3.11** (Windows: von python.org oder `winget install Python.Python.3.12`)
- **Chrome, Chromium oder Edge** für den PDF-Druck. Unter Windows reicht das vorinstallierte Edge.
  Wird nichts gefunden: Pfad in `config.toml` → `[werkzeuge] chrome` oder Umgebungsvariable `CHROME_PATH`.
- **Claude Code** (`claude`-CLI) bzw. die Claude-Desktop-App für die Bewertung und die Anschreiben.
  Einmal `claude` starten und `/login` eingeben.

## Einrichtung

**Windows** (PowerShell im Projektordner):

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

**macOS / Linux:**

```bash
./start.sh
```

Beim ersten Start wird `.venv` angelegt, die Pakete aus `requirements.txt` werden installiert, und aus den Beispielen
entstehen deine eigenen Dateien. Danach öffnet sich im Browser die **Einrichtung** (`http://localhost:8765/start`):
Unterlagen hochladen, auswerten lassen, prüfen, Suche festlegen, ersten Lauf starten (siehe [Funktionen](#einrichtung-aus-deinen-unterlagen-in-zehn-minuten-startklar)).
Die Konsole offen lassen, Beenden mit Strg+C.

Die Einrichtung schreibt diese Dateien. Von Hand ändern geht genauso:

| Datei | Inhalt |
|---|---|
| `config.toml` | Port, Modus (aktiv suchen oder nur beobachten), Suchbegriffe je Quelle, Ort und Umkreis, Wunschorte, Ausschlüsse, Gewichte der Vorsortierung |
| `profil.md` | Dein Suchprofil in Worten: was passt, harte Kriterien, formale Fakten, schon beworben. Danach bewertet Claude. |
| `mappe/stammdaten.json` | Lebenslauf, Kontaktdaten, Skills, Anhänge, **`fakten`** (das Einzige, was die KI über dich behaupten darf; je Eintrag ein Text oder `{"text": "…", "datum": "JJJJ-MM-TT"}`), eigene Schreibregeln. Bequemer im Browser: `http://localhost:8765/mappe/stammdaten` |

Die Beispiele beschreiben eine erfundene Person („Max Mustermann“, Backend-Entwickler in Berlin).

**Foto:** schneidet die Einrichtung aus deinen Unterlagen aus oder nimmt ein hochgeladenes Bild. Von Hand: Bild als
`mappe/foto.jpg` ablegen und in den Stammdaten `person.foto` auf `foto.jpg` setzen; leer = Lebenslauf ohne Foto.
**Anhänge:** Zeugnisse, die du in der Einrichtung hochlädst, landen automatisch in `mappe/anhaenge/`. Von Hand: PDF dort
ablegen und in `anhaenge` eintragen.

**Einrichtung ausprobieren, ohne KI-Kosten:** Server mit der Umgebungsvariable `JOBRADAR_KI_ATTRAPPE=1` starten. Dann antwortet
beim Auswerten eine Attrappe (`tools/attrappe_einrichtung.json`) statt Claude.

**Ausprobieren ohne echte Daten:**

```bash
.venv/bin/python tools/demo_daten.py          # Windows: .venv\Scripts\python.exe tools\demo_daten.py
```

legt sieben erfundene Bewertungstage, Markierungen, Bewerbungen, drei Mappen mit PDFs und Notizen für ein Gespräch an
(ohne KI, ohne Netz).
Die Übersicht wird dabei gleich neu gebaut, im Browser einfach neu laden.
`tools/demo_daten.py --entfernen` räumt alles wieder weg. Liegen schon eigene Daten in `data/`, macht das Skript nichts.

Nur eine einzelne Beispiel-Mappe: `.venv/bin/python mappe/mappe.py demo`, sie erscheint unter `http://localhost:8765/mappe`.

**Schrift:** Das Layout nutzt *Poppins*. Die Schrift liegt in `mappe/vorlagen/fonts/` (SIL Open Font License) und wird
automatisch eingebunden, eine Installation ist nicht nötig. Fehlt sie, wird auf Segoe UI / Helvetica / Arial ausgewichen.
Dann können sich Zeilenumbrüche leicht verschieben.

## Der tägliche Lauf

Die eigentliche Arbeit (Websuche ergänzen, Anzeigen an der Quelle prüfen, bewerten, Anschreiben schreiben) macht Claude
nach `TAGESLAUF.md`. Drei Wege, von bequem bis manuell:

1. **Geplante Aufgabe in der Claude-Desktop-App** (Windows und macOS): neue geplante Aufgabe, täglich z. B. 8:00,
   Arbeitsordner = dieser Ordner, Auftrag: *„Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus.“*
2. **Windows-Aufgabenplanung** mit `taeglich.ps1` (ruft `claude -p` auf):

   ```powershell
   schtasks /Create /SC DAILY /ST 08:00 /TN "Jobradar taeglich" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"C:\Pfad\zu\jobradar\taeglich.ps1\""
   ```

   macOS/Linux entsprechend per cron: `0 8 * * * /pfad/zu/jobradar/taeglich.sh`
3. **Von Hand** in einer Claude-Code-Sitzung im Projektordner: „Mach den Jobradar-Lauf für heute.“

Damit der Server nach dem Anmelden automatisch läuft (Windows):

```powershell
schtasks /Create /SC ONLOGON /TN "Jobradar Server" /TR "powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"C:\Pfad\zu\jobradar\start.ps1\""
```

(`start.ps1` öffnet dabei jedes Mal den Browser. Wer das nicht will, ruft stattdessen `.venv\Scripts\python.exe server.py` auf.)

### Seltener laufen lassen (Beobachtungsmodus)

Mit `modus = "beobachten"` genügt ein Lauf pro Woche. `jobradar.py fetch` schaut dann von selbst acht statt drei Tage
zurück (`tage_beobachten` in `config.toml`). Die Planung stellst du einmal um:

1. **Claude-Desktop-App:** die geplante Aufgabe von täglich auf wöchentlich stellen, z. B. montags 8:00. Der Auftrag bleibt gleich.
2. **Windows-Aufgabenplanung:** die tägliche Aufgabe löschen und wöchentlich neu anlegen:

   ```powershell
   schtasks /Delete /TN "Jobradar taeglich" /F
   schtasks /Create /SC WEEKLY /D MON /ST 08:00 /TN "Jobradar woechentlich" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File \"C:\Pfad\zu\jobradar\taeglich.ps1\""
   ```

   macOS/Linux per cron, montags um 8: `0 8 * * 1 /pfad/zu/jobradar/taeglich.sh`
3. **Von Hand**, wann immer du neugierig bist: „Mach den Jobradar-Lauf für heute.“

Der Modus wirkt ab dem nächsten Lauf. Sofort sichtbar wird er mit `python jobradar.py render` oder einem Neustart des Servers.
Sehr gefragte Suchbegriffe liefern je Abfrage höchstens 25 bis 50 Anzeigen. Bei wöchentlichem Lauf kann deshalb einmal
etwas durchrutschen. Wer das nicht will, lässt den Lauf täglich: Er ist im Beobachtungsmodus deutlich sparsamer,
weil kaum Anzeigen geöffnet und keine Anschreiben geschrieben werden.

Nur sammeln, ohne Claude: `python jobradar.py fetch` schreibt die vorsortierten Kandidaten nach `data/kandidaten/`.
Die Übersicht zeigt aber nur, was in `data/bewertungen/` steht. Das Format steht in `TAGESLAUF.md`, Schritt 5.

## Bewerbungsmappe

`http://localhost:8765/mappe`, siehe auch [mappe/LIESMICH.md](mappe/LIESMICH.md).
Für Stellen mit Passung ≥ 4 schreibt der tägliche Lauf selbst einen Entwurf (nicht im Beobachtungsmodus). Der Knopf „Neu entwerfen lassen“ ruft
das `claude`-CLI direkt auf (`mappe.py entwurf`). Ist es nicht angemeldet, landet der Auftrag in einer Warteschlange,
die der nächste tägliche Lauf abarbeitet. Die Schreibregeln stehen in `mappe/ANLEITUNG.md`. `mappe.py pdf` prüft Länge
(Anschreiben 1 Seite, Lebenslauf max. 2) und verbotene Floskeln. **Abgeschickt wird nie etwas automatisch.**

## Kosten

Alles läuft über dein **Claude-Abo** (Pro/Max) über Claude Code bzw. die Desktop-App, ein API-Schlüssel ist nicht nötig.
Ein täglicher Lauf mit Websuche und ein paar Anschreiben verbraucht spürbar Kontingent. Bei Pro kann das Limit knapp werden,
dann den Lauf seltener planen oder in `config.toml` → `[ki] modell = "sonnet"` setzen. Im Beobachtungsmodus
mit einem Lauf pro Woche bleibt der Verbrauch klein. Die Jobquellen selbst sind kostenlos.

**Kostenzähler:** Jeder Aufruf, den der Jobradar selbst startet (Einrichtung, „Neu entwerfen lassen“, erster Lauf,
`taeglich.ps1` / `taeglich.sh`), landet mit Betrag und Tokens in `data/kosten.jsonl`. Der Betrag ist das, was Claude Code
als Kosten meldet. Mit Pro oder Max zahlst du nicht pro Aufruf; dann ist es der API-Gegenwert, also ein Maß dafür, wie viel
Kontingent verbraucht wurde. **Nicht erfasst** werden Läufe über geplante Aufgaben der Desktop-App, weil die ihre Kosten nicht
nach außen geben. Auf der Kommandozeile: `python kosten.py`. Einstellungen in `config.toml` unter `[ki]`:

| Schlüssel | Wirkung |
|---|---|
| `budget_monat_usd` | Monatsbudget: Der Zähler wird ab 80 % gelb, ab 100 % rot. `0` = kein Budget. |
| `max_usd_einrichtung` | Obergrenze für einmal Auswerten (Standard 3). Claude bricht ab, wenn sie erreicht ist. |
| `max_usd_je_aufruf` | Optionale Obergrenze für jeden anderen Aufruf (Entwürfe, Läufe). |

## Datenschutz

- Deine persönlichen Daten (`config.toml`, `profil.md`, `mappe/stammdaten.json`, `data/`, `mappe/bewerbungen/`,
  `mappe/anhaenge/`, Fotos) bleiben lokal und stehen in `.gitignore`. Vor einem Push trotzdem `git status` ansehen.
- Der Server hört nur auf `127.0.0.1` und ist im Netz nicht erreichbar.
- Beim Bewerten und Schreiben liest Claude Profil, Stammdaten und Anzeigen, das läuft über dein Claude-Konto.
- Hochgeladene Unterlagen liegen in `data/einrichtung/` (in `.gitignore`). Claude liest sie erst, wenn du „Auswerten“ klickst.
- Indeed und LinkedIn werden über `python-jobspy` abgefragt. Das ist inoffiziell und kann zeitweise blockiert werden oder
  ausfallen. Die Arbeitsagentur-API ist offiziell und öffentlich.

## Anpassen

- **Andere Suche:** nur `config.toml` und `profil.md` ändern, der Code bleibt gleich.
- **Weitere Quelle:** in `jobradar.py` eine Funktion nach dem Muster von `fetch_arbeitnow()` schreiben, die `mk(...)`-Einträge
  liefert, und in `fetch()` bei `quellen` eintragen.
- **Layout der PDFs:** `mappe/vorlagen/stil.css` (A4, Druck über Chrome/Edge headless).
