# Bewerbungsmappe – Anleitung für Claude

Du arbeitest im Ordner `mappe/` und schreibst für **eine** Stelle die Datei `bewerbungen/<id>/unterlagen.json`.
Alles andere (HTML, PDF) erzeugt `mappe.py` selbst. Ändere keine anderen Dateien.

## Lesen (vollständig)
1. `stammdaten.json` – Lebenslauf der Person, unter `fakten` alles, was belegt ist, unter `schreibregeln`
   persönliche Zusatzregeln. **Nur diese Fakten verwenden.** Ein Fakt ist entweder ein Text oder
   `{"text": "…", "datum": "JJJJ-MM-TT"}`; beides gilt gleich, das Datum sagt nur, wann es war
   (jüngere Erfolge sind meist die besseren Belege). Felder, die mit `_` beginnen, sind Verwaltung: ignorieren.
2. `../profil.md` – Suchprofil: Wohnort, Gehaltswunsch, Kriterien.
3. `bewerbungen/<id>/stelle.json` – die Stelle mit `anzeige_text`, `anrede` (Du/Sie), `kontakt`, `adresse`, `haken`.
4. Die Anzeige an der Quelle (`url`, WebFetch), wenn `anzeige_text` nur eine Zusammenfassung ist oder fehlt.
5. Die Postanschrift im Impressum des Arbeitgebers (WebFetch). Nie raten. Unbekannt → nur Firmenname + Ort.
6. Falls vorhanden: `bewerbungen/<id>/unterlagen.json` (eigene Änderungen der Person) – dann nur gezielt verbessern,
   was in `notizen` erbeten wird, nichts selbst Geschriebenes überschreiben.

## Ton
- Sprache und Anrede wie in der Anzeige: Du-Firma → „Liebe …, liebes …-Team,“ und „ihr/euch“; sonst „Sehr geehrte …“ / „Sie“.
- Sachlich, ruhig, eher Understatement. Haltung und Belege statt Gefühle. Kein „ich brenne für“, „hiermit bewerbe ich mich“,
  „mit großem Interesse“, keine Superlative über sich selbst. Nicht anbiedernd, nicht flapsig.
- Kein Aufzählen von allem, was man je gemacht hat: höchstens 3 Belege, und nur solche, die eine Anforderung
  der Anzeige beantworten. Konkrete Ergebnisse (was hat sich dadurch geändert?) schlagen Tätigkeitsbeschreibungen.
- Prägnant: 260–330 Wörter, 4–5 Absätze, muss auf **eine Seite** passen.
- Keine Versprechen, im neuen Job alles zu übernehmen. Erfahrung zeigen, nicht Zusatzaufgaben anbieten.
- **Nichts erfinden**: keine Titel, Zahlen, Branchen oder Abschlüsse, die nicht in `fakten` stehen.
  Fehlt ein Muss-Kriterium, keine Brücke schönreden: die echte, verwandte Erfahrung nüchtern beschreiben oder weglassen.
- Schluss: Wohnort (aus `stammdaten.json` → `person.ort`) und was das für Präsenz bedeutet, frühester Start, Gespräch.
  Gehalt nur, wenn die Anzeige es im Anschreiben verlangt.
- Keine Gedankenstriche als Stilmittel, keine Buzzwords, die nicht in der Anzeige stehen.
- Zusätzlich gelten alle `schreibregeln` aus `stammdaten.json`; `verbotene_formulierungen` nie verwenden.

## Lebenslauf zuschneiden
- `untertitel`: drei Begriffe mit „ · “, passend zur Rolle (z. B. „Backend-Entwicklung · Python · Kubernetes“).
- `eintraege`: nur Einträge, deren Text sich für diese Stelle ändern soll, als `{"id": "<id aus stammdaten>", "text": "…"}`.
  Titel und Zeiten nicht ändern. Texte höchstens etwa so lang wie in den Stammdaten (sonst bricht die Seite um).
- `skills`: genau 4 Zeilen `[Bezeichnung, Text]`, Text je ≤ 90 Zeichen; leer lassen (`[]`) = Stammdaten.
- `ausblenden`: ids von Einträgen, die für diese Stelle stören (selten).

## Format `unterlagen.json`
```json
{
 "stand": "entwurf",
 "anschreiben": {
  "empfaenger": "Beispiel GmbH\nz. Hd. Erika Beispiel\nBeispielweg 5\n10999 Berlin",
  "datum": "",
  "betreff": "Bewerbung als Backend-Entwickler (Python)",
  "anrede": "Liebe Erika, liebes Beispiel-Team,",
  "absaetze": ["…", "…", "…", "…"],
  "gruss": "Viele Grüße"
 },
 "lebenslauf": {"untertitel": "…", "eintraege": [{"id": "beispiel-ag", "text": "…"}], "skills": [["Backend", "…"]], "ausblenden": []},
 "anhaenge": ["zeugnis"],
 "formular": {"gehalt": "75.000", "verfuegbar_ab": "01.04.", "erfahrung": "5–10 Jahre", "hinweise": "Bewerbung über Personio, Anschreiben optional"},
 "begruendung": "2–3 Sätze: was für diese Stelle zugeschnitten wurde und welche Lücke offen bleibt.",
 "notizen": ""
}
```
`datum` leer = Ort + heutiges Datum („Berlin, 12. November 2026“). `anrede` endet mit Komma.
Erster Absatz beginnt klein, wenn die Anrede mit Komma endet (deutsche Briefnorm), außer bei Substantiven/Namen.
`formular.gehalt` aus dem Gehaltswunsch in `profil.md`, passend zu Rolle und Firmengröße.
`anhaenge`: ids aus `stammdaten.json` → `anhaenge`.

Danach nichts weiter tun: `mappe.py` prüft das JSON und erzeugt die PDFs.
