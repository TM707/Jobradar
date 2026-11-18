# Handbuch

Alles zum Einrichten, Betreiben und Anpassen. Den Überblick mit Bildern gibt es in der [README](../README.md).

- [Aufbau](#aufbau) · [Voraussetzungen](#voraussetzungen) · [Claude verbinden](#claude-verbinden) · [Einrichtung](#einrichtung) · [Der tägliche Lauf](#der-tägliche-lauf)
- [Seltener laufen lassen](#seltener-laufen-lassen-beobachtungsmodus) · [Bewerbungsmappe](#bewerbungsmappe) · [Kosten](#kosten)
- [Datenschutz](#datenschutz) · [Anpassen](#anpassen) · [Bilder für die README neu bauen](#bilder-für-die-readme-neu-bauen)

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
docs/              HANDBUCH.md, Screenshots und die Quellen von Titelbild und Ablaufgrafik (docs/grafik/)
mappe/vorlagen/    ui.css und ui.js: gemeinsames Aussehen und Symbole für Jobradar und Mappe
tools/             demo_daten.py (Beispieldaten), screenshots.py und grafiken.py (Bilder für die README),
                   attrappe_einrichtung.json (Testantwort für die Einrichtung ohne KI-Kosten)
```

Die Oberfläche ist reines HTML, CSS und JavaScript ohne Build-Schritt und ohne Fremdbibliotheken.

## Voraussetzungen

- **Python ≥ 3.11** (Windows: von python.org oder `winget install Python.Python.3.12`)
- **Chrome, Chromium oder Edge** für den PDF-Druck. Unter Windows reicht das vorinstallierte Edge.
  Wird nichts gefunden: Pfad in `config.toml` → `[werkzeuge] chrome` oder Umgebungsvariable `CHROME_PATH`.
- **Claude Code** (`claude`-CLI) für die Bewertung und die Anschreiben, siehe [Claude verbinden](#claude-verbinden).
  Ohne Claude läuft der Jobradar auch, dann nur mit Vorsortierung.

## Claude verbinden

Der Jobradar spricht nicht selbst mit einem KI-Server. Für alles, was KI braucht, ruft er im Hintergrund
**Claude Code** auf (`claude -p …`), also dasselbe Programm, das du im Terminal benutzt. Wie Claude Code bezahlt wird,
entscheidest du einmal beim Anmelden und in `config.toml` unter `[ki] zugang`:

| Du hast … | So geht's | `zugang` | Kosten |
|---|---|---|---|
| **ein Claude-Abo** (Pro oder Max) | Claude Code installieren, einmal `claude` starten, `/login` eingeben und im Browser mit deinem claude.ai-Konto bestätigen. Die Anmeldung bleibt gespeichert. | `"abo"` (Standard) | im Abo enthalten, verbraucht Kontingent |
| **ein kleines Abo** (Pro) | wie oben, zusätzlich `umfang = "sparsam"` | `"abo"` | deutlich weniger Kontingent je Lauf |
| **kein Abo, aber einen API-Schlüssel** | Schlüssel unter console.anthropic.com anlegen, als Umgebungsvariable `ANTHROPIC_API_KEY` setzen oder in `config.toml` als `api_key` eintragen | `"api"` | pro Aufruf auf deine Anthropic-Rechnung |
| **weder noch** | nichts | `"aus"` | keine |

**Wichtig für Entwickler:innen:** Ist auf deinem Rechner `ANTHROPIC_API_KEY` gesetzt, würde Claude Code diesen Schlüssel
statt deines Abos nehmen und pro Aufruf abrechnen. Mit `zugang = "abo"` blendet der Jobradar die Variable (und
`ANTHROPIC_AUTH_TOKEN`, `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX`) für seine eigenen Aufrufe aus. Dein Terminal
bleibt davon unberührt. Mit `zugang = "api"` wird sie bewusst genutzt, Bedrock oder Vertex gehen dann ebenfalls.

**Sparmodus** (`umfang = "sparsam"`) für kleine Abos: Sonnet statt Opus, keine zusätzliche Websuche, höchstens sechs
geöffnete Anzeigen und zwei Anschreiben pro Lauf. Einzeln einstellbar über `modell` und `max_entwuerfe_je_lauf`.
Zusammen mit einem Lauf an Werktagen oder dem Beobachtungsmodus reicht das für Pro gut.

**Kontingent aufgebraucht?** Meldet Claude Code ein erreichtes Nutzungslimit, ein leeres API-Guthaben oder eine fehlende
Anmeldung, bricht der Lauf mit einer klaren Meldung ab (in `data/taeglich.log` bzw. auf der Seite) und ändert nichts.
Angestoßene Anschreiben bleiben in der Warteschlange, der nächste Lauf holt sie nach.

**Ganz ohne KI** (`zugang = "aus"`): Der tägliche Lauf sammelt Stellen, sortiert sie nach deinen Suchbegriffen und
Gewichten vor (`python jobradar.py vorsortieren`, Passung höchstens 4, alles als „ungeprüft“ markiert) und baut die
Übersicht. Stammdaten trägst du selbst ein, Anschreiben schreibst du in der Mappe selbst, die PDFs baut der Jobradar wie gewohnt.

**Wo steht, was gerade gilt?** Die Einrichtung (`/start`, Schritt 2) zeigt den Zugang an. Der tägliche Lauf schreibt ihn in
die erste Zeile seines Protokolls.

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
Unterlagen hochladen, auswerten lassen, prüfen, Suche festlegen, ersten Lauf starten (siehe [README](../README.md#was-du-bekommst)).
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
nach `TAGESLAUF.md` (mit `zugang = "aus"` sammelt und sortiert der Jobradar allein). Drei Wege, von bequem bis manuell:

1. **Geplante Aufgabe in der Claude-Desktop-App** (Windows und macOS): neue geplante Aufgabe, täglich z. B. 8:00,
   Arbeitsordner = dieser Ordner, Auftrag: *„Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus.“*
2. **Windows-Aufgabenplanung** mit `taeglich.ps1`. Es ruft `taeglich.py` auf, das Zugang, Sparmodus und
   Kostenzähler beachtet. Von Hand: `python taeglich.py`.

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

`http://localhost:8765/mappe`, siehe auch [mappe/LIESMICH.md](../mappe/LIESMICH.md).
Für Stellen mit Passung ≥ 4 schreibt der tägliche Lauf selbst einen Entwurf (nicht im Beobachtungsmodus). Der Knopf „Neu entwerfen lassen“ ruft
das `claude`-CLI direkt auf (`mappe.py entwurf`). Ist es nicht angemeldet, landet der Auftrag in einer Warteschlange,
die der nächste tägliche Lauf abarbeitet. Die Schreibregeln stehen in `mappe/ANLEITUNG.md`. `mappe.py pdf` prüft Länge
(Anschreiben 1 Seite, Lebenslauf max. 2) und verbotene Floskeln. **Abgeschickt wird nie etwas automatisch.**

## Kosten

Standard ist dein **Claude-Abo** (Pro/Max) über Claude Code bzw. die Desktop-App, ein API-Schlüssel ist nicht nötig.
Andere Wege stehen unter [Claude verbinden](#claude-verbinden). Ein täglicher Lauf mit Websuche und ein paar Anschreiben
verbraucht spürbar Kontingent. Bei Pro `umfang = "sparsam"` setzen, den Lauf seltener planen oder den Beobachtungsmodus
nutzen. Die Jobquellen selbst sind kostenlos.

**Kostenzähler:** Jeder Aufruf, den der Jobradar selbst startet (Einrichtung, „Neu entwerfen lassen“, erster Lauf,
`taeglich.ps1` / `taeglich.sh`), landet mit Betrag und Tokens in `data/kosten.jsonl`. Der Betrag ist das, was Claude Code
als Kosten meldet. Mit Pro oder Max zahlst du nicht pro Aufruf; dann ist es der API-Gegenwert, also ein Maß dafür, wie viel
Kontingent verbraucht wurde. Mit `zugang = "api"` sind es echte Kosten. **Nicht erfasst** werden Läufe über geplante Aufgaben der Desktop-App, weil die ihre Kosten nicht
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

## Bilder für die README neu bauen

```bash
python tools/demo_daten.py              # erfundene Beispieldaten, ohne KI und ohne Netz
python server.py                         # in einem zweiten Fenster laufen lassen
python tools/screenshots.py              # docs/screenshots/*.png
python tools/grafiken.py                 # docs/banner.png und docs/ablauf.png aus docs/grafik/*.html
python tools/demo_daten.py --entfernen   # Beispieldaten wieder weg
```

`docs/banner.png` hat das Format 1280×640 und passt als Social-Preview (GitHub: Settings → General → Social preview).
