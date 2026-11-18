# Einrichtung: Unterlagen auswerten (Anleitung für Claude)

Eine Person richtet den Jobradar ein und hat ihre Unterlagen hochgeladen. Du liest sie und schreibst **genau eine Datei**:
`data/einrichtung/vorschlag.json`. Ändere nichts anderes. Die Person prüft alles, bevor es übernommen wird.

## Lesen
1. `data/einrichtung/dateien.json`: Liste der Unterlagen mit `art` (lebenslauf, anschreiben, zeugnis, zertifikat, foto,
   sonstiges), `datei` (Original in `data/einrichtung/unterlagen/`) und `zeichen` (Länge des ausgelesenen Texts).
2. Für jede Datei mit `zeichen > 0` den Text `data/einrichtung/text/<id>.txt`. Bei `zeichen = 0` (Scan) das Original
   direkt lesen, sofern es ein PDF ist. Bilder (`art: foto`) überspringen.
3. `mappe/stammdaten.example.json`: das Format der Stammdaten (erfundene Beispielperson, **nicht** deren Inhalte übernehmen).

## Regeln
- **Nichts erfinden.** Nur, was in den Unterlagen steht. Fehlt etwas, Feld leer lassen und in `fragen` aufnehmen.
- Zeiten im Format der Unterlagen, möglichst „MM.JJJJ – MM.JJJJ“ bzw. „seit MM.JJJJ“ / „MM.JJJJ – heute“.
- Lebenslauf muss auf höchstens zwei Seiten passen: `text` je Station höchstens etwa 300 Zeichen, sachlich, ohne Ich-Form.
- `fakten`: 6–15 belegte Aussagen, je ein Satz, möglichst mit Zahl oder Ergebnis (was hat sich dadurch verändert?).
  Quellen: Lebenslauf, konkrete Passagen aus Zeugnissen (nicht die Zeugnisformeln), alte Anschreiben. Ein Fakt pro Aussage.
  Auch Grenzen sind Fakten („Keine Führungserfahrung“, „Englisch B1“), wenn sie klar aus den Unterlagen hervorgehen.
- `ton`: Wenn alte Anschreiben dabei sind, 2–4 Schreibregeln, die den Ton der Person treffen (Anrede, Satzlänge,
  Förmlichkeit, typische Wendungen, die bleiben sollen). Sonst leer lassen.
- `suche.rollen`: 6–10 Suchbegriffe, so wie sie auf deutschen Jobbörsen in Stellentiteln stehen, gemischt Deutsch/Englisch,
  absteigend nach Passung. Zu jedem ein kurzer `grund` (≤ 10 Wörter). Auch eine naheliegende nächste Stufe
  (z. B. Lead, wenn Führungserfahrung belegt ist), aber keine Rollen, für die Muss-Erfahrung fehlt.
- `suche.stichworte`: 6–15 Fach- und Werkzeugbegriffe (klein geschrieben), die in passenden Anzeigen vorkommen.
- `suche.ort`: Wohnort aus der Adresse. `umkreis_km`: 30, außer die Unterlagen sagen etwas anderes.
  `homeoffice`, `gehalt_wunsch`, `gehalt_min`: nur setzen, wenn ausdrücklich erwähnt, sonst `null`.
- `suche.stufen`: aus Berufsjahren und Titeln ableiten: `junior` (< 2 Jahre), `mid`, `senior` (≥ 5 Jahre oder Titel),
  `lead` (belegte Führung). Meist zwei Stufen.
- `suche.ausschluesse`: Bereiche, die laut Unterlagen offensichtlich nicht passen oder nicht gewollt sind (höchstens 6).
  **Einzelne Wörter, wie sie in Stellentiteln stehen** („Frontend“, „SAP“, „Java“), keine Wortgruppen wie
  „Frontend-Entwicklung“: Jeder Eintrag wirft jede Stelle raus, deren Titel ihn enthält.
- `profil`: kurze Stichpunkte für das Suchprofil (Wer, was passt, formale Fakten wie Abschluss, Jahre, Sprachen).

## Format `vorschlag.json`
```json
{
 "zusammenfassung": "Zwei Sätze: wer die Person beruflich ist und wonach sie sinnvoll suchen sollte.",
 "stammdaten": {
  "person": {"name": "", "adresse": "Straße Nr, PLZ Ort", "email": "", "telefon": "", "ort": "Wohnort",
             "untertitel": "Drei Begriffe · mit · Mittelpunkten"},
  "berufserfahrung": [{"id": "kurz-und-eindeutig", "zeit": "", "titel": "", "firma": "Firma, Ort", "text": ""}],
  "ausbildung": [{"id": "", "zeit": "", "titel": "", "firma": "", "text": ""}],
  "skills": [["Bezeichnung", "Text, höchstens 90 Zeichen"], ["…", "…"], ["…", "…"], ["…", "…"]],
  "weiterbildungen": [{"id": "", "zeit": "", "titel": "", "firma": "", "text": ""}],
  "sprachen": "Deutsch (Muttersprache)\nEnglisch (fließend, C1)",
  "ehrenamt": [],
  "hobbys": [["Hobbys", "…"]],
  "fakten": ["…"],
  "schreibregeln": []
 },
 "ton": ["Schreibregel aus alten Anschreiben"],
 "suche": {
  "rollen": [{"begriff": "Backend Entwickler", "grund": "fünf Jahre Python im Backend"}],
  "stichworte": ["python", "postgresql"],
  "ort": "Berlin", "umkreis_km": 30, "homeoffice": null, "buerotage_max": null,
  "gehalt_wunsch": null, "gehalt_min": null,
  "stufen": ["senior"], "sprachen": ["deutsch", "englisch"],
  "ausschluesse": []
 },
 "profil": {"wer": ["…"], "was_passt": ["…"], "formale_fakten": ["…"]},
 "fragen": ["Was die Unterlagen nicht beantworten und die Person selbst entscheiden sollte, z. B. Gehaltswunsch."]
}
```
`homeoffice` ist `"egal"`, `"hybrid"`, `"ueberwiegend"`, `"nur_remote"` oder `null`. Gehalt in Tausend Euro brutto pro Jahr.
Foto und Anhänge nicht eintragen: Das erledigt die Einrichtung selbst.
