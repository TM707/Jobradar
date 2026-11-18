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

```
jobradar.py        Stellen sammeln (fetch) und Übersicht bauen (render)
server.py          lokaler Webserver, Markierungen, Weiche zur Mappe
archiv.py          Ausschreibungen sichern
gemeinsam.py       Konfiguration, Chrome/Edge- und Claude-Suche
template.html      Oberfläche des Jobradars
TAGESLAUF.md       Anleitung für den täglichen Claude-Lauf
config.example.toml, profil.example.md   Vorlagen für deine Einstellungen
mappe/             Bewerbungsmappe (mappe.py, Vorlagen, Schreibregeln in ANLEITUNG.md)
```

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
entstehen deine eigenen Dateien. Danach öffnet sich die Übersicht im Browser. Die Konsole offen lassen, Beenden mit Strg+C.
Vor dem ersten echten Lauf diese Dateien anpassen:

| Datei | Inhalt |
|---|---|
| `config.toml` | Port, Suchbegriffe je Quelle, Ort und Umkreis, Wunschorte, Ausschlüsse, Gewichte der Vorsortierung |
| `profil.md` | Dein Suchprofil in Worten: was passt, harte Kriterien, formale Fakten, schon beworben. Danach bewertet Claude. |
| `mappe/stammdaten.json` | Lebenslauf, Kontaktdaten, Skills, Anhänge, **`fakten`** (das Einzige, was die KI über dich behaupten darf), eigene Schreibregeln. Bequemer im Browser: `http://localhost:8765/mappe/stammdaten` |

Die Beispiele beschreiben eine erfundene Person („Max Mustermann“, Backend-Entwickler in Berlin).

**Foto:** eigenes Bild z. B. als `mappe/foto.jpg` ablegen und in den Stammdaten `person.foto` auf `foto.jpg` setzen.
Leer lassen = Lebenslauf ohne Foto. **Anhänge** (Zeugnisse) als PDF nach `mappe/anhaenge/` legen und in `anhaenge` eintragen.

**Ausprobieren ohne echte Daten:**

```bash
.venv/bin/python mappe/mappe.py demo          # Windows: .venv\Scripts\python.exe mappe\mappe.py demo
```

baut eine Beispiel-Mappe; sie erscheint unter `http://localhost:8765/mappe`.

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

Nur sammeln, ohne Claude: `python jobradar.py fetch` schreibt die vorsortierten Kandidaten nach `data/kandidaten/`.
Die Übersicht zeigt aber nur, was in `data/bewertungen/` steht. Das Format steht in `TAGESLAUF.md`, Schritt 5.

## Bewerbungsmappe

`http://localhost:8765/mappe`, siehe auch [mappe/LIESMICH.md](mappe/LIESMICH.md).
Für Stellen mit Passung ≥ 4 schreibt der tägliche Lauf selbst einen Entwurf. Der Knopf „Neu entwerfen lassen“ ruft
das `claude`-CLI direkt auf (`mappe.py entwurf`). Ist es nicht angemeldet, landet der Auftrag in einer Warteschlange,
die der nächste tägliche Lauf abarbeitet. Die Schreibregeln stehen in `mappe/ANLEITUNG.md`. `mappe.py pdf` prüft Länge
(Anschreiben 1 Seite, Lebenslauf max. 2) und verbotene Floskeln. **Abgeschickt wird nie etwas automatisch.**

## Kosten

Alles läuft über dein **Claude-Abo** (Pro/Max) über Claude Code bzw. die Desktop-App, ein API-Schlüssel ist nicht nötig.
Ein täglicher Lauf mit Websuche und ein paar Anschreiben verbraucht spürbar Kontingent. Bei Pro kann das Limit knapp werden,
dann den Lauf seltener planen oder in `config.toml` → `[ki] modell = "sonnet"` setzen. Die Jobquellen selbst sind kostenlos.

## Datenschutz

- Deine persönlichen Daten (`config.toml`, `profil.md`, `mappe/stammdaten.json`, `data/`, `mappe/bewerbungen/`,
  `mappe/anhaenge/`, Fotos) bleiben lokal und stehen in `.gitignore`. Vor einem Push trotzdem `git status` ansehen.
- Der Server hört nur auf `127.0.0.1` und ist im Netz nicht erreichbar.
- Beim Bewerten und Schreiben liest Claude Profil, Stammdaten und Anzeigen, das läuft über dein Claude-Konto.
- Indeed und LinkedIn werden über `python-jobspy` abgefragt. Das ist inoffiziell und kann zeitweise blockiert werden oder
  ausfallen. Die Arbeitsagentur-API ist offiziell und öffentlich.

## Anpassen

- **Andere Suche:** nur `config.toml` und `profil.md` ändern, der Code bleibt gleich.
- **Weitere Quelle:** in `jobradar.py` eine Funktion nach dem Muster von `fetch_arbeitnow()` schreiben, die `mk(...)`-Einträge
  liefert, und in `fetch()` bei `quellen` eintragen.
- **Layout der PDFs:** `mappe/vorlagen/stil.css` (A4, Druck über Chrome/Edge headless).
