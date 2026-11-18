# Bewerbungsmappe

Öffnen: http://localhost:8765/mappe (oder im Jobradar bei einer Stelle „Bewerbung erstellen“).
Einrichtung und Überblick: [README im Hauptordner](../README.md).

## So läuft es
1. **Automatisch:** Der tägliche Jobradar-Lauf schreibt für jede Stelle mit Passung ≥ 4 einen Entwurf
   (Anschreiben + zugeschnittener Lebenslauf) und baut die PDFs. Nichts wird abgeschickt.
2. **Ergänzen:** In der Mappe alles direkt ändern, die Vorschau rechts zeigt das Ergebnis sofort.
   „Speichern & PDFs bauen“ (oder Strg/⌘+S) erzeugt die PDFs neu.
3. **Herunterladen:** Anschreiben, Lebenslauf und „Alles in einem PDF“ (mit Anhängen) je Anzeige.
4. **Neu entwerfen lassen:** Wünsche ins Feld schreiben, Knopf drücken. Deine Fassung bleibt die Grundlage.
   Braucht ein angemeldetes Claude Code (`claude`, einmal `/login`). Ohne Anmeldung landet der Auftrag in
   `warteschlange.json` und wird beim nächsten täglichen Lauf erledigt.
5. **Gespräch vorbereiten:** In der Mappe oben „Gespräch vorbereiten“ (oder im Jobradar unter „Bewerbungen“).
   Die Seite zeigt Anzeige, Bewertung, dein Anschreiben und die passenden Fakten und sammelt deine Notizen:
   Termin, Gesprächspartner, Antworten auf die Haken, erwartete und eigene Fragen, Notizen danach.
   „Drucken“ gibt einen Spickzettel auf einer A4-Seite aus. Kommt ohne KI aus.
6. **Stammdaten:** http://localhost:8765/mappe/stammdaten – Lebenslauf, Skills, Anhänge und die Fakten,
   die die KI über dich schreiben darf. Gilt für alle künftigen Mappen. Neue Erfolge trägst du unter
   „Fakten & Erfolge“ mit „Erfolg festhalten“ ein, auf Wunsch mit Datum.
7. **Anzeige von außerhalb:** Auf der Übersichtsseite Firma, Stelle, Link (und gern den Anzeigentext) eintragen.

## Dateien
- `stammdaten.json` – deine festen Daten (aus `stammdaten.example.json` angelegt, nicht im Git)
- `ANLEITUNG.md` – Schreibregeln für die KI. Persönliche Zusatzregeln besser in `stammdaten.json` → `schreibregeln`.
- `bewerbungen/<id>/` – `stelle.json`, `unterlagen.json`, `gespraech.json` (Notizen fürs Gespräch), PDFs, `entwurf.log` (nicht im Git)
- `anhaenge/` – z. B. Arbeitszeugnisse als PDF (nicht im Git), Pfad in den Stammdaten unter `anhaenge`
- `vorlagen/` – Layout, Schrift (Poppins), Platzhalterfoto, Bearbeitungsseiten
- `beispiel/` – Beispiel-Mappe für `mappe.py demo`
- Befehle (`PY` = Python im `.venv`): `PY mappe/mappe.py offen | vorbereiten <id> | pdf <id> | entwurf <id> [--neu] | liste | demo`
