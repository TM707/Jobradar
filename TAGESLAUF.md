# Täglicher Jobradar-Lauf (Anleitung für Claude)

Arbeitsordner: der Ordner, in dem diese Datei liegt. Alles auf Deutsch, knapp: Stichworte statt Fließtext.

**Python des Projekts** (unten `PY`): Windows `.venv\Scripts\python.exe`, macOS/Linux `.venv/bin/python`.

0. **Modus prüfen:** `PY jobradar.py modus` gibt `aktiv` oder `beobachten` aus (Schalter: `config.toml` → `[suche] modus`).
   Bei `beobachten` hat die Person einen Job und will nur von außergewöhnlichen Stellen hören. Dann gilt zusätzlich
   der Abschnitt „Beobachtungsmodus“ unten; er geht den Schritten 4, 5b und 7 vor.
   Steht in `config.toml` unter `[ki]` `umfang = "sparsam"`, gilt zusätzlich der Abschnitt „Sparmodus“ unten:
   Die Person hat ein kleines Claude-Abo, jeder Lauf soll mit wenig Kontingent auskommen.
1. **Kontext lesen:** `profil.md` (Kriterien, schon beworben/abgelehnt), `data/status.json` (Markierungen der Person:
   `nein` = passt nicht → ähnliche Stellen künftig strenger bewerten; `merken`/`beworben` = so etwas mag sie),
   `data/bewerbungen.json` (falls vorhanden).
2. **Sammeln:** `PY jobradar.py fetch` (dauert einige Minuten, im Hintergrund laufen lassen).
   Ergebnis: `data/kandidaten/<heute>.json` – nur neue, grob vorsortierte Anzeigen (Feld `vorscore`).
   Suchbegriffe, Orte und Gewichte stehen in `config.toml`.
3. **Ergänzen per Websuche** (3–5 gezielte Suchen passend zu `profil.md`, z. B. Rolle + Ort, Rolle + „remote“,
   Karriereseiten passender Arbeitgeber, öffentliche Stellen über service.bund.de/interamt). Nur Anzeigen der letzten ~2 Wochen.
4. **Bewerten:** Jede plausible Anzeige (vorscore hoch oder Titel passt) gegen `profil.md` prüfen. Für alles mit möglicher Passung ≥ 3
   die Anzeige öffnen (WebFetch) – möglichst an der **Quelle** (Karriereseite/ATS des Arbeitgebers, `url_extern` bei der Arbeitsagentur).
   Prüfen: noch online? Ort/Remote-Anteil, Sprache, Gehalt, Befristung, Frist.
   **Muss-Kriterien-Check (Pflicht, vor jeder Note):** den Abschnitt „Das bringen Sie mit / Dein Profil“ Punkt für Punkt
   gegen „Formale Fakten“ in `profil.md` legen. Wird ein Studienfach, Branchenerfahrung, Führung, eine Mindestzahl an Jahren,
   eine Technik oder eine Sprache verlangt, die laut Profil fehlt → `muss_ok: false` und **höchstens Note 3**.
   Bei zwei oder mehr verfehlten Muss-Punkten nur in `aussortiert`, mit dem Grund „Muss: …“.
   „Wünschenswert/idealerweise/von Vorteil“ zählt nicht als Muss. Keine Brücken schönreden.
   Passung: 5 = sofort bewerben · 4 = starkes Match · 3 = vielleicht, mit klarem Haken · ≤ 2 nicht aufnehmen (nur in `aussortiert`).
   Keine Duplikate zu bereits bewerteten Stellen (alle Dateien in `data/bewertungen/` durchsuchen) und zu „schon beworben/abgelehnt“.
5. **Schreiben:** `data/bewertungen/<heute>.json`:
   ```json
   {"datum":"YYYY-MM-DD","gesichtet":123,"quellen":["Arbeitsagentur","Indeed","LinkedIn","Websuche"],
    "fazit":"1–2 kurze Sätze: was heute wirklich zählt.",
    "stellen":[{"id":"<id aus kandidaten oder eigener kurzer slug>","titel":"…","firma":"…","ort":"Berlin-Mitte",
      "arbeitsmodell":"remote | hybrid 2 Tage Büro | vor Ort","gehalt":"60–70 k (Anzeige) | k. A.","url":"<Quelle beim Arbeitgeber>",
      "fit":5,"muss_ok":true,"warum":["max. 3 Stichpunkte, je ≤ 10 Wörter, konkret zur Erfahrung laut Profil"],"haken":["max. 2"],
      "naechster_schritt":"z. B. Bewerben bis 30.11. über Personio, Du-Anrede","frist":"30.11.","geprueft":true,
      "anzeige_text":"Aufgaben + Anforderungen + Benefits aus der Originalanzeige, wörtlich, max. 5000 Zeichen (für fit ≥ 4 Pflicht)",
      "anrede":"Du | Sie","kontakt":{"name":"…","rolle":"…","email":"…"},
      "adresse":"Firmenanschrift laut Anzeige/Impressum","bewerbungsweg":"Personio-Formular | E-Mail | Portal (Link)"}],
    "aussortiert":["Titel – Firma (Grund in 2–4 Wörtern)"]}
   ```
   `id`: nur Kleinbuchstaben, Ziffern und Bindestriche. Lieber 3 ehrliche Treffer als 15 schwache.
   Wenn heute nichts passt: `stellen` leer, Fazit sagt das.
5b. **Bewerbungsmappe:** `PY mappe/mappe.py offen` listet die ids, die einen Entwurf brauchen
   (fit ≥ 4 ohne Mappe aus den letzten 7 Tagen + Aufträge aus `mappe/warteschlange.json`, die per Knopf angestoßen wurden).
   Für jede id schreibst du die Texte selbst:
   1. `PY mappe/mappe.py vorbereiten <id>`
   2. `mappe/ANLEITUNG.md` vollständig lesen, dann `mappe/bewerbungen/<id>/unterlagen.json` selbst schreiben
      (Impressum-Anschrift per WebFetch prüfen). Existiert die Datei schon: nur nach `notizen` überarbeiten, der Text
      der Person bleibt Grundlage. Muss-Kriterien-Regel gilt auch hier: nichts behaupten, was nicht in `fakten` steht.
   3. `PY mappe/mappe.py pdf <id>` – baut die PDFs, prüft Länge und verbotene Wörter, nimmt die id aus der Warteschlange.
      Meldet es „Anschreiben hat 2 Seiten“: kürzen und Schritt 3 wiederholen.
   Nichts abschicken. Im Kurzbericht erwähnen, welche Mappen neu sind.
5c. **Gesprächsvorbereitung (optional):** Nennt `data/bewerbungen.json` im `stand` ein Gespräch mit Datum in den nächsten
   sieben Tagen (oder steht in `mappe/bewerbungen/<id>/gespraech.json` ein `termin.datum` in diesem Zeitraum), darfst du in
   dieser `gespraech.json` unter `wahrscheinliche_fragen` drei bis fünf Fragen vorschlagen, mit denen die Person rechnen sollte:
   `{"frage":"…","bezug":"Anzeige: „wörtliche Stelle“ | Fakt: „…“","notiz":"","quelle":"ki"}`
   Nur aus dem Anzeigentext (`stelle.json` → `anzeige_text`, sonst `data/ausschreibungen/<id>/`) und aus `fakten` in
   `mappe/stammdaten.json` ableiten. Nichts erfinden: keine Namen, Zahlen oder Firmeninterna, keine vorformulierten Antworten.
   `notiz` bleibt leer, die Antwort schreibt die Person selbst. Alles andere in der Datei unverändert lassen
   (Termin, Notizen, eigene Fragen), nichts löschen, keine Frage doppelt vorschlagen. Fehlt die Datei: nur
   `{"wahrscheinliche_fragen":[…]}` anlegen. Stehen schon Fragen mit `"quelle":"ki"` drin: nichts tun.
   Die Person sieht die Vorschläge unter `/mappe/<id>/gespraech`. Im Kurzbericht erwähnen.
6. **Anzeigen:** `PY jobradar.py render`, danach `PY jobradar.py oeffnen` (öffnet http://localhost:<port>/;
   antwortet der Server nicht, `web/index.html` direkt öffnen und auf `start.ps1` / `start.sh` hinweisen).
7. **Kurzbericht** als Abschluss: Anzahl starke Treffer + die Top 3 in je einer Zeile.

## Beobachtungsmodus
Der Lauf kommt dann meist nur einmal pro Woche; `PY jobradar.py fetch` schaut von selbst entsprechend weiter zurück.
- **Schritt 3:** höchstens 2 Websuchen.
- **Schritt 4:** In `stellen` kommt nur, was **Passung 5** hat: jedes Muss-Kriterium erfüllt, an der Quelle geprüft und
  klar besser als das, was die Person laut `profil.md` heute hat. Im Zweifel ist es keine 5. Anzeigen nur öffnen,
  wenn eine 5 nach Titel und Vorscore möglich ist. Alles andere, auch eine 4, kommt nur in `aussortiert`
  (Grund z. B. „Passung 4, nur beobachten“). Ein Lauf ohne Treffer ist der Normalfall: `stellen` leer,
  Fazit ein ruhiger Satz ohne Aufforderung.
- **Schritt 5b:** Keine Entwürfe von dir aus. `PY mappe/mappe.py offen` listet dann nur noch Aufträge, die die Person
  selbst per Knopf angestoßen hat; nur diese schreibst du.
- **Schritt 7:** Ein Satz genügt. Gibt es eine 5, die Stelle in einer Zeile.

## Sparmodus
Für kleine Abos. Gleiche Sorgfalt bei dem, was du bewertest, aber weniger davon:
- **Schritt 3:** keine Websuche, nur die gesammelten Kandidaten.
- **Schritt 4:** nur die 15 Kandidaten mit dem höchsten `vorscore` ansehen und höchstens 6 Anzeigen öffnen,
  die besten zuerst. Den Rest ohne Öffnen nach Titel einordnen oder in `aussortiert`.
- **Schritt 5:** `anzeige_text` nur für Passung ≥ 4, höchstens 3000 Zeichen.
- **Schritt 5b:** `PY mappe/mappe.py offen` liefert schon höchstens zwei ids; mehr nicht schreiben. Impressum nur prüfen,
  wenn `adresse` fehlt.
- **Schritt 5c:** auslassen.
- **Schritt 7:** drei Zeilen genügen.

## Gesicherte Ausschreibungen
Wird in der Übersicht „Beworben“ geklickt, sichert der Server die Anzeige automatisch nach `data/ausschreibungen/<id>/`
(PDF, Text, Zusammenfassung). Nachträglich sichern: `PY archiv.py alle`. Gesicherte Dateien nie überschreiben oder löschen.
