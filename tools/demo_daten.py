#!/usr/bin/env python3
"""Legt erfundene Demo-Daten an, damit man Jobradar und Mappe ohne echten Lauf ausprobieren kann.

  tools/demo_daten.py              Bewertungstage, Markierungen, Bewerbungen, drei Mappen und Gesprächsnotizen anlegen
  tools/demo_daten.py --ohne-pdf   dasselbe, aber ohne PDFs zu bauen (braucht dann kein Chrome/Edge)
  tools/demo_daten.py --entfernen  alles wieder löschen, was dieses Skript angelegt hat

Alle Firmen, Personen, Adressen und Kosten sind erfunden (Domain example.com). Die Daten landen in data/ und
mappe/bewerbungen/ (beides in .gitignore). Eigene Daten werden nie überschrieben: Liegen dort schon echte
Bewertungen oder Markierungen, bricht das Skript ab. Die Texte passen zur Beispielperson „Max Mustermann“
aus mappe/stammdaten.example.json. Es wird keine KI aufgerufen und nichts aus dem Netz geladen.
"""
import datetime as dt
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gemeinsam import DATA, MAPPE, einrichten, utf8_ausgabe  # noqa: E402

MARKE = DATA / ".demo.json"
HEUTE = dt.date.today()
QUELLEN = ["Arbeitsagentur", "Indeed", "LinkedIn", "Arbeitnow", "Websuche"]


def werktag(n):
    """Der n-te Werktag vor heute (0 = heute bzw. der letzte Werktag)."""
    d = HEUTE
    while d.weekday() > 4:
        d -= dt.timedelta(days=1)
    while n > 0:
        d -= dt.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def in_tagen(n):
    return (HEUTE + dt.timedelta(days=n)).strftime("%d.%m.")


def stelle(sid, titel, firma, ort, modell, gehalt, fit, warum, haken, schritt, *, muss_ok=True, geprueft=True,
           frist="", anrede="Du", kontakt=None, adresse="", weg="Formular auf der Karriereseite", text=""):
    return {"id": sid, "titel": titel, "firma": firma, "ort": ort, "arbeitsmodell": modell, "gehalt": gehalt,
            "url": f"https://example.com/karriere/{sid}", "fit": fit, "muss_ok": muss_ok, "warum": warum, "haken": haken,
            "naechster_schritt": schritt, "frist": frist, "geprueft": geprueft, "anzeige_text": text, "anrede": anrede,
            "kontakt": kontakt or {}, "adresse": adresse, "bewerbungsweg": weg}


ANZEIGE_KRANICH = (
    "Fiktive Beispielanzeige. Deine Aufgaben: Du entwickelst unsere Zahlungs-APIs in Python (FastAPI) weiter, "
    "betreibst sie mit dem Team auf Kubernetes und machst Auszahlungen an Händler verlässlicher. Du übernimmst "
    "Verantwortung für Architekturentscheidungen und begleitest zwei jüngere Kolleg:innen fachlich. "
    "Das bringst du mit: mindestens fünf Jahre Backend-Entwicklung mit Python, PostgreSQL, Erfahrung mit Kubernetes "
    "und CI/CD, Lust auf Code-Reviews. Wünschenswert: Zahlungsverkehr, Go. "
    "Wir bieten: 78–88 k, 30 Tage Urlaub, ein Bürotag pro Woche in Berlin-Mitte, Bereitschaft alle sechs Wochen mit Ausgleich.")
ANZEIGE_FJORDWERK = (
    "Fiktive Beispielanzeige. Ihre Aufgaben: Sie bauen unsere interne Entwicklerplattform auf Kubernetes aus, "
    "pflegen die Infrastruktur als Code (Terraform) und beraten die Produktteams bei Deployments. "
    "Das bringen Sie mit: mehrjährige Erfahrung mit Kubernetes im Produktivbetrieb, Terraform, eine Skriptsprache "
    "(Python oder Go), CI/CD. Von Vorteil: Zertifizierung (CKA), Google Cloud. "
    "Wir bieten: 75–85 k, vollständig remote in Deutschland, vier Teamtreffen pro Jahr in Hamburg.")
ANZEIGE_BLAUPAUSE = (
    "Fiktive Beispielanzeige. Deine Aufgaben: Du entwickelst die Schnittstellen unserer Planungssoftware in Python, "
    "führst automatisierte Tests ein und verkürzt mit uns den Weg von der Idee bis zum Release. "
    "Das bringst du mit: sichere Python-Kenntnisse (Django oder FastAPI), SQL, Erfahrung mit Testautomatisierung und "
    "Continuous Delivery. Wir bieten: 76–84 k, hybrid mit zwei Bürotagen in Berlin-Friedrichshain.")


def tage():
    """Bewertungstage: (Werktage zurück, Inhalt). Format wie in TAGESLAUF.md, Schritt 5."""
    return [
        (0, {"gesichtet": 148, "quellen": QUELLEN,
             "fazit": "Zwei starke Treffer: Kranich Pay passt fast ideal, Fjordwerk ist vollständig remote. "
                      "Lumenfeld nur, wenn dort fachliche Führung reicht.",
             "stellen": [
                 stelle("kranich-pay-senior-backend", "Senior Backend Engineer Python (m/w/d)", "Kranich Pay GmbH",
                        "Berlin-Mitte", "hybrid, 1 Tag Büro", "78–88 k (Anzeige)", 5,
                        ["Zahlungs-APIs mit FastAPI wie heute", "Kubernetes-Betrieb, CKA vorhanden",
                         "Fachliche Begleitung von zwei Leuten"],
                        ["Bereitschaft alle sechs Wochen"],
                        f"Bewerben bis {in_tagen(9)} über das Formular, Du-Anrede", frist=in_tagen(9),
                        kontakt={"name": "Aylin Muster", "rolle": "Engineering Managerin", "email": "jobs@example.com"},
                        adresse="Kranich Pay GmbH, Beispielallee 12, 10117 Berlin", text=ANZEIGE_KRANICH),
                 stelle("fjordwerk-platform-engineer", "Platform Engineer Kubernetes (m/w/d)", "Fjordwerk Systems GmbH",
                        "Hamburg", "remote", "75–85 k (Anzeige)", 4,
                        ["Kubernetes-Umzug als Beleg", "Terraform und Google Cloud im Alltag", "Vollständig remote"],
                        ["Weniger Produktentwicklung als heute"],
                        "Bewerben per E-Mail, Sie-Anrede, CKA-Zertifikat anhängen", anrede="Sie",
                        kontakt={"name": "Jonas Fiktiv", "rolle": "Leiter Plattform", "email": "karriere@example.com"},
                        adresse="Fjordwerk Systems GmbH, Musterkai 3, 20457 Hamburg", weg="E-Mail", text=ANZEIGE_FJORDWERK),
                 stelle("lumenfeld-tech-lead-backend", "Tech Lead Backend (m/w/d)", "Lumenfeld Energie GmbH",
                        "Berlin-Adlershof", "hybrid, 2 Tage Büro", "85–95 k (Anzeige)", 3,
                        ["Python-Backend, Team aus fünf Leuten", "Gehalt über dem Wunsch"],
                        ["Disziplinarische Führung verlangt", "Anfahrt 50 Minuten"],
                        "Nur bewerben, wenn fachliche Führung genügt: vorher nachfragen", muss_ok=False,
                        frist=in_tagen(16), anrede="Sie"),
                 stelle("pixelmuehle-python-entwickler", "Python-Entwickler:in (m/w/d)", "Pixelmühle GmbH",
                        "Leipzig", "remote", "k. A.", 3,
                        ["Django und PostgreSQL passen"],
                        ["Gehalt unklar", "Anzeige nur beim Aggregator gefunden"],
                        "Karriereseite prüfen, ob die Stelle noch offen ist", geprueft=False),
             ],
             "aussortiert": ["Java Backend Developer – Muster AG (Muss: Java)",
                             "Frontend Engineer React – Beispiel Media (reines Frontend)",
                             "DevOps Engineer – Fiktiv KG (5 Tage Büro)",
                             "Junior Python Developer – Beispiel Labs (Junior-Stelle)",
                             "SAP-Entwickler – Musterwerke (Muss: ABAP)"]}),
        (1, {"gesichtet": 131, "quellen": QUELLEN[:4],
             "fazit": "Ein guter Treffer mit kurzer Frist: Hafenkante Data. Der Rest war zu frontend-lastig.",
             "stellen": [
                 stelle("hafenkante-data-platform", "Data Platform Engineer (m/w/d)", "Hafenkante Data GmbH",
                        "Hamburg", "remote", "72–82 k (Anzeige)", 4,
                        ["Python und PostgreSQL im Kern", "Kubernetes und Terraform gefragt"],
                        ["Datenpipelines bisher nur am Rand"],
                        f"Bewerben bis {in_tagen(3)}, Formular bei Personio", frist=in_tagen(3), weg="Personio-Formular"),
                 stelle("morgenrot-health-backend", "Backend Developer (m/w/d)", "Morgenrot Health GmbH",
                        "Berlin-Kreuzberg", "hybrid, 2 Tage Büro", "65–75 k (Anzeige)", 3,
                        ["FastAPI-Stack, kleines Team"],
                        ["Gehalt unter dem Wunsch"],
                        "Merken und Gehaltsspanne im Erstgespräch klären"),
             ],
             "aussortiert": ["Fullstack Developer – Beispiel Shop (70 % Frontend)",
                             "Cloud Architect – Musterbank (Muss: 3 Jahre Führung)"]}),
        (2, {"gesichtet": 97, "quellen": QUELLEN[:4],
             "fazit": "Heute nichts, was die harten Kriterien erfüllt. Viel Java und Stellen ganz vor Ort.",
             "stellen": [],
             "aussortiert": ["Backend Engineer – Beispiel Bau (vor Ort, Stuttgart)",
                             "Software Engineer Java – Fiktiv Versicherung (Muss: Java)",
                             "Python Developer – Vermittlung Beispiel (Zeitarbeit)"]}),
        (3, {"gesichtet": 156, "quellen": QUELLEN,
             "fazit": "Blaupause Software sucht genau die Mischung aus Python und Testautomatisierung. Sofort bewerben.",
             "stellen": [
                 stelle("blaupause-senior-python", "Senior Python Developer (m/w/d)", "Blaupause Software AG",
                        "Berlin-Friedrichshain", "hybrid, 2 Tage Büro", "76–84 k (Anzeige)", 5,
                        ["Tests und Continuous Delivery eingeführt", "Python, Django, FastAPI", "Berlin, zwei Bürotage"],
                        ["Django zuletzt 2021 im Alltag"], "Bewerben über das Formular, Du-Anrede",
                        kontakt={"name": "Erika Beispiel", "rolle": "Head of Engineering", "email": "jobs@example.com"},
                        adresse="Blaupause Software AG, Musterplatz 8, 10245 Berlin", text=ANZEIGE_BLAUPAUSE),
                 stelle("tannenzapfen-cloud-devops", "DevOps Engineer (m/w/d)", "Tannenzapfen Cloud GmbH",
                        "München", "remote", "70–80 k (Anzeige)", 4,
                        ["Kubernetes und GitLab CI passen", "Vollständig remote"],
                        ["Viel Kundenberatung"],
                        "Bewerben per E-Mail"),
             ],
             "aussortiert": ["Embedded Developer – Musterwerke (Muss: Embedded)"]}),
        (5, {"gesichtet": 120, "quellen": QUELLEN[:4],
             "fazit": "Ziegelrot Mobility ist solide, aber ohne Eile. Sonst wenig Neues.",
             "stellen": [
                 stelle("ziegelrot-mobility-backend", "Backend Engineer Python (m/w/d)", "Ziegelrot Mobility GmbH",
                        "Berlin-Schöneberg", "hybrid, 1 Tag Büro", "74–82 k (Anzeige)", 4,
                        ["Sendungs- und Buchungs-APIs wie heute", "PostgreSQL, Redis, Kubernetes"],
                        ["Schichtnahe Bereitschaft möglich"],
                        "Bewerben über das Formular, Du-Anrede"),
             ],
             "aussortiert": ["Data Scientist – Beispiel Analytics (anderes Profil)",
                             "Backend Developer PHP – Fiktiv Shop (Muss: PHP)"]}),
        (7, {"gesichtet": 142, "quellen": QUELLEN,
             "fazit": "Nordkap Logistik passt fachlich sehr gut: gleiche Branche, gleicher Stack.",
             "stellen": [
                 stelle("nordkap-logistik-api", "Senior Software Engineer API (m/w/d)", "Nordkap Logistik GmbH",
                        "Berlin-Moabit", "hybrid, 2 Tage Büro", "75–85 k (Anzeige)", 4,
                        ["Logistik-APIs für Partnerfirmen", "FastAPI und PostgreSQL"],
                        ["Zwei Bürotage sind die Obergrenze"],
                        "Bewerben über das Formular, Sie-Anrede", anrede="Sie"),
                 stelle("beispielwerk-plattform", "Software Engineer Plattform (m/w/d)", "Beispielwerk Digital GmbH",
                        "Berlin-Tempelhof", "hybrid, 2 Tage Büro", "k. A.", 3,
                        ["Kubernetes und Terraform"],
                        ["Gehalt unklar", "Go als Hauptsprache"],
                        "Nur bei Interesse an Go weiterverfolgen"),
             ],
             "aussortiert": ["IT-Projektleiter – Musterstadt (kein Entwickeln)"]}),
        (11, {"gesichtet": 163, "quellen": QUELLEN,
              "fazit": "Die Stadtwerke Musterstadt bauen eine neue Plattform auf, unbefristet und fast ganz remote.",
              "stellen": [
                  stelle("stadtwerke-musterstadt-plattform", "Plattform-Entwickler:in (m/w/d)", "Stadtwerke Musterstadt",
                         "Musterstadt", "remote, 2 Tage pro Monat vor Ort", "E 13 TVöD (ca. 70–78 k)", 4,
                         ["Kubernetes-Plattform im Aufbau", "Unbefristet, öffentlicher Dienst"],
                         ["Langsame Abläufe wahrscheinlich"],
                         "Bewerben über das Portal", anrede="Sie", weg="Bewerbungsportal"),
              ],
              "aussortiert": ["Systemadministrator – Kreis Beispiel (kein Entwickeln)"]}),
    ]


def markierungen(alle):
    """data/status.json: so, wie die Übersicht es beim Klicken schreibt."""
    def eintrag(sid, s, vor_werktagen):
        j = alle[sid]
        t = dt.datetime.combine(werktag(vor_werktagen), dt.time(18, 30)).isoformat() + ".000Z"
        return {"s": s, "t": t, "titel": j["titel"], "firma": j["firma"], "url": j["url"], "fit": j["fit"]}
    return {
        "hafenkante-data-platform": eintrag("hafenkante-data-platform", "merken", 1),
        "ziegelrot-mobility-backend": eintrag("ziegelrot-mobility-backend", "merken", 5),
        "blaupause-senior-python": eintrag("blaupause-senior-python", "beworben", 2),
        "stadtwerke-musterstadt-plattform": eintrag("stadtwerke-musterstadt-plattform", "beworben", 10),
        "tannenzapfen-cloud-devops": eintrag("tannenzapfen-cloud-devops", "nein", 3),
    }


def bewerbungen(alle):
    b = alle["blaupause-senior-python"]
    return [
        {"id": b["id"], "firma": b["firma"], "stelle": b["titel"], "datum": werktag(2).isoformat(),
         "stand": f"Erstgespräch am {in_tagen(2)}", "url": b["url"]},
        {"id": "beispiel-gmbh-senior-backend", "firma": "Beispiel GmbH", "stelle": "Senior Backend Engineer",
         "datum": (HEUTE - dt.timedelta(days=34)).isoformat(), "stand": "Absage nach Zweitgespräch",
         "url": "https://example.com/karriere/beispiel-gmbh-senior-backend"},
    ]


UNTERLAGEN = {
    "kranich-pay-senior-backend": {
        "stand": "entwurf",
        "anschreiben": {
            "empfaenger": "Kranich Pay GmbH\nz. Hd. Aylin Muster\nBeispielallee 12\n10117 Berlin", "datum": "",
            "betreff": "Bewerbung als Senior Backend Engineer (Python)",
            "anrede": "Liebe Aylin, liebes Team von Kranich Pay,",
            "absaetze": [
                "ihr sucht jemanden, der eure Zahlungs-APIs verlässlicher macht und sie auf Kubernetes mit betreibt. "
                "Das ist seit drei Jahren mein Alltag, nur mit Sendungen statt Händlerauszahlungen. Die Anzeige "
                "beschreibt ziemlich genau, was ich am liebsten mache: bestehende Systeme Stück für Stück stabiler "
                "machen, ohne den Betrieb anzuhalten.",
                "Bei der Beispiel Logistik AG verantworte ich Zahlungs- und Sendungs-APIs in Python, FastAPI und "
                "PostgreSQL, die 40 Partnerfirmen anbinden. Den Umzug dieser Plattform von virtuellen Maschinen auf "
                "Kubernetes habe ich geplant und in neun Monaten umgesetzt, ohne Ausfall im Live-Betrieb. "
                "Die Infrastruktur beschreibe ich mit Terraform auf Google Cloud, 2023 habe ich die Prüfung zum "
                "Certified Kubernetes Administrator abgelegt. Bereitschaftsdienst gehört dort dazu, alle sechs "
                "Wochen wie bei euch ist für mich in Ordnung.",
                "Bei Zahlungen zählt für mich vor allem Nachvollziehbarkeit: Änderungen in kleinen Schritten "
                "ausliefern, Tests bei jedem Commit laufen lassen und Fehler finden, bevor ein Händler sie bemerkt. "
                "So arbeite ich heute, und so würde ich auch eure Auszahlungen angehen.",
                "Seit 2022 leite ich fachlich ein Team aus vier Entwickler:innen. Zwei jüngere Kolleg:innen zu "
                "begleiten, wie es in der Anzeige steht, mache ich also schon. In Code-Reviews achte ich vor allem "
                "darauf, dass neuer Code testbar bleibt. Bei Muster Media habe ich davor automatisierte Tests und "
                "Continuous Delivery eingeführt, Releases kamen danach mehrmals pro Woche statt monatlich.",
                "Go wünscht ihr euch zusätzlich. Das kenne ich bisher nur in Grundlagen und würde mich einarbeiten, "
                "verspreche aber nichts, was ich noch nicht gezeigt habe.",
                "Ich wohne in Berlin, ein Bürotag in Mitte passt gut. Starten kann ich mit drei Monaten "
                "Kündigungsfrist. Über ein Gespräch freue ich mich.",
            ], "gruss": "Viele Grüße"},
        "lebenslauf": {"untertitel": "Backend-Entwicklung · Python · Zahlungs-APIs", "eintraege": [], "skills": [],
                       "ausblenden": ["werkstudent"]},
        "anhaenge": [],
        "formular": {"gehalt": "84.000", "verfuegbar_ab": "3 Monate Kündigungsfrist", "erfahrung": "8 Jahre",
                     "hinweise": "Formular auf der Karriereseite, Lebenslauf und Anschreiben einzeln hochladen"},
        "begruendung": "Auf Zahlungs-APIs, den Kubernetes-Umzug und die fachliche Teamleitung zugeschnitten. "
                       "Werkstudentenzeit ausgeblendet. Offene Lücke ehrlich benannt: Go nur Grundlagen.",
        "notizen": ""},
    "fjordwerk-platform-engineer": {
        "stand": "geprüft",
        "anschreiben": {
            "empfaenger": "Fjordwerk Systems GmbH\nHerrn Jonas Fiktiv\nMusterkai 3\n20457 Hamburg", "datum": "",
            "betreff": "Bewerbung als Platform Engineer Kubernetes",
            "anrede": "Sehr geehrter Herr Fiktiv,",
            "absaetze": [
                "Sie bauen eine interne Entwicklerplattform auf Kubernetes aus und suchen jemanden, der Infrastruktur "
                "als Code pflegt und Produktteams bei Deployments berät. Diese Arbeit kenne ich von beiden Seiten: "
                "als Entwickler, der auf eine Plattform angewiesen ist, und als derjenige, der sie umgezogen hat.",
                "Bei der Beispiel Logistik AG habe ich den Umzug unserer Zahlungs- und Sendungs-APIs von virtuellen "
                "Maschinen auf Kubernetes (GKE) geplant und in neun Monaten umgesetzt, ohne Ausfall im Live-Betrieb. "
                "Die Infrastruktur beschreibe ich seitdem mit Terraform, ausgeliefert wird über GitLab CI. 2023 habe "
                "ich die Prüfung zum Certified Kubernetes Administrator abgelegt.",
                "Beraten gehört heute schon zu meiner Rolle. Ich leite fachlich ein Team aus vier Entwickler:innen "
                "und habe bei Muster Media automatisierte Tests und Continuous Delivery eingeführt. Releases kamen "
                "danach mehrmals pro Woche statt monatlich. Was ich dabei gelernt habe: Eine Plattform wird nur "
                "genutzt, wenn der einfache Weg auch der richtige ist.",
                "Bei Ihnen würde ich deshalb zuerst mit den Produktteams sprechen: Wo dauert ein Deployment heute am "
                "längsten, und welche Schritte erledigt noch jemand von Hand? Aus den Antworten ergibt sich, in "
                "welcher Reihenfolge Vorlagen, Pipeline und Dokumentation wachsen sollten.",
                "Meine Skriptsprache ist Python, Go kenne ich in Grundlagen. Englisch spreche ich fließend. "
                "Vollständig remote zu arbeiten bin ich gewohnt, zu den Teamtreffen komme ich gern nach Hamburg. "
                "Starten kann ich mit drei Monaten Kündigungsfrist. Über ein Gespräch freue ich mich.",
            ], "gruss": "Mit freundlichen Grüßen"},
        "lebenslauf": {"untertitel": "Plattform · Kubernetes · Infrastruktur als Code", "eintraege": [],
                       "skills": [], "ausblenden": ["werkstudent"]},
        "anhaenge": [],
        "formular": {"gehalt": "82.000", "verfuegbar_ab": "3 Monate Kündigungsfrist", "erfahrung": "8 Jahre",
                     "hinweise": "Per E-Mail an karriere@example.com, Gesamt-PDF anhängen"},
        "begruendung": "Schwerpunkt auf Plattformarbeit: Kubernetes-Umzug, Terraform, CKA. Sie-Form laut Anzeige. "
                       "Produktentwicklung bewusst knapp gehalten.",
        "notizen": ""},
    "blaupause-senior-python": {
        "stand": "beworben",
        "anschreiben": {
            "empfaenger": "Blaupause Software AG\nz. Hd. Erika Beispiel\nMusterplatz 8\n10245 Berlin", "datum": "",
            "betreff": "Bewerbung als Senior Python Developer",
            "anrede": "Liebe Erika, liebes Team von Blaupause,",
            "absaetze": [
                "ihr wollt den Weg von der Idee bis zum Release verkürzen und dafür automatisierte Tests einführen. "
                "Genau das habe ich schon einmal gemacht und würde es gern bei euch wieder tun.",
                "Bei Muster Media habe ich für das Redaktionssystem in Python und Django automatisierte Tests und "
                "Continuous Delivery mit GitLab CI eingeführt. Vorher gab es ein Release im Monat, danach mehrere pro "
                "Woche. Am meisten geholfen hat, mit den Tests dort anzufangen, wo Fehler am teuersten waren, und "
                "die Redaktion früh einzubeziehen: Wer jeden Tag mit dem System arbeitet, weiß am besten, was auf "
                "keinen Fall kaputtgehen darf.",
                "Seit 2021 arbeite ich bei der Beispiel Logistik AG als Senior Backend Developer an Zahlungs- und "
                "Sendungs-APIs in FastAPI und PostgreSQL für 40 Partnerfirmen. Ich leite dort fachlich ein Team aus "
                "vier Entwickler:innen und habe den Umzug der Plattform auf Kubernetes in neun Monaten ohne Ausfall "
                "umgesetzt. In Code-Reviews achte ich darauf, dass neuer Code testbar bleibt und dass auch die "
                "Jüngeren im Team ihre Änderungen selbst ausliefern können.",
                "Bei euch würde ich genauso anfangen: erst verstehen, welche Teile der Planungssoftware am "
                "häufigsten geändert werden und wo ein Fehler am meisten kostet, dann dort die ersten Tests und "
                "eine Pipeline aufbauen, die jedes Release in Minuten statt Tagen prüft. SQL und relationale "
                "Datenbanken gehören für mich seit dem Studium dazu.",
                "Ich wohne in Berlin, zwei Bürotage in Friedrichshain passen gut. Starten kann ich mit drei Monaten "
                "Kündigungsfrist. Über ein Gespräch freue ich mich.",
            ], "gruss": "Viele Grüße"},
        "lebenslauf": {"untertitel": "Backend-Entwicklung · Python · Testautomatisierung", "eintraege": [],
                       "skills": [], "ausblenden": []},
        "anhaenge": [],
        "formular": {"gehalt": "82.000", "verfuegbar_ab": "3 Monate Kündigungsfrist", "erfahrung": "8 Jahre",
                     "hinweise": "Formular auf der Karriereseite"},
        "begruendung": "Einstieg über Testautomatisierung bei Muster Media, weil die Anzeige genau das sucht.",
        "notizen": ""},
}


def kosten_demo():
    """Erfundener KI-Verbrauch der letzten sechs Wochen, damit der Zähler oben etwas zeigt."""
    import random
    rnd = random.Random(7)
    zeilen = []
    start = HEUTE - dt.timedelta(days=44)
    zeilen.append({"t": f"{start}T19:12:00", "zweck": "einrichtung", "usd": 0.91, "ein": 41200, "aus": 5600, "sek": 96})
    d = start + dt.timedelta(days=1)
    while d <= HEUTE:
        if d.weekday() < 5:
            usd = round(rnd.uniform(0.55, 1.35), 2)
            zeilen.append({"t": f"{d}T08:{rnd.randint(2, 40):02d}:00", "zweck": "tageslauf", "usd": usd,
                           "ein": int(usd * 110000), "aus": int(usd * 7000), "sek": rnd.randint(600, 1500)})
            if rnd.random() < 0.18:
                usd = round(rnd.uniform(0.28, 0.6), 2)
                zeilen.append({"t": f"{d}T19:{rnd.randint(2, 55):02d}:00", "zweck": "entwurf", "usd": usd,
                               "ein": int(usd * 90000), "aus": int(usd * 9000), "sek": rnd.randint(90, 240)})
        d += dt.timedelta(days=1)
    return "".join(json.dumps(dict(z, ok=True, demo=True), ensure_ascii=False) + "\n" for z in zeilen)


def gespraech_notizen():
    """mappe/bewerbungen/blaupause-senior-python/gespraech.json: Notizen für das Erstgespräch in zwei Tagen.
    Die Fragen mit "quelle": "ki" zeigen, wie Vorschläge des täglichen Laufs aussehen (TAGESLAUF.md, Schritt 5c)."""
    return {
        "termin": {"datum": (HEUTE + dt.timedelta(days=2)).isoformat(), "uhrzeit": "10:00",
                   "ort": "Video, Link kommt per Mail"},
        "partner": [
            {"name": "Erika Beispiel", "rolle": "Head of Engineering", "notiz": "Hat die Stelle ausgeschrieben"},
            {"name": "Noah Muster", "rolle": "Senior Developer im Team", "notiz": ""}],
        "haken": [
            {"haken": "Django zuletzt 2021 im Alltag", "quelle": "bewertung",
             "antwort": "Dreieinhalb Jahre Django bei Muster Media, seit 2021 FastAPI. ORM, Migrationen und Tests "
                        "kenne ich, die Einarbeitung ist kurz."},
            {"haken": "Gehaltswunsch am oberen Rand der Spanne", "quelle": "eigen",
             "antwort": "82.000 nennen und begründen: fachliche Leitung von vier Leuten, Kubernetes-Umzug ohne Ausfall."}],
        "fragen_an_firma": [
            "Wie sieht ein Release heute aus, und wer gibt es frei?",
            "Welche Teile der Planungssoftware ändern sich am häufigsten?",
            "Wie sind die zwei Bürotage im Team geregelt?"],
        "wahrscheinliche_fragen": [
            {"frage": "Wie würdest du bei uns automatisierte Tests einführen?", "quelle": "ki",
             "bezug": "Anzeige: „führst automatisierte Tests ein“",
             "notiz": "Wie bei Muster Media: dort anfangen, wo Fehler am teuersten sind, und die Fachleute früh "
                      "einbeziehen. Ergebnis damals: Releases mehrmals pro Woche statt monatlich."},
            {"frage": "Was hat bei dir zuletzt den Weg von der Idee bis zum Release verkürzt?", "quelle": "ki",
             "bezug": "Anzeige: „verkürzt mit uns den Weg von der Idee bis zum Release“", "notiz": ""},
            {"frage": "Warum möchtest du wechseln?", "quelle": "eigen", "bezug": "",
             "notiz": "Näher am Produkt arbeiten, Tests und Auslieferung von Anfang an mitgestalten."}],
        "nachher": "",
        "geaendert": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}


def lade_mappe():
    spec = importlib.util.spec_from_file_location("mappe_demo", MAPPE / "mappe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def schreib(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def eigene_daten():
    """Gibt es schon Daten, die nicht von diesem Skript stammen?"""
    if MARKE.exists():
        return False
    if any((DATA / "bewertungen").glob("*.json")) or (DATA / "bewerbungen.json").exists():
        return True
    try:
        return bool(json.loads((DATA / "status.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return False


def entfernen():
    try:
        pfade = json.loads(MARKE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("Keine Demo-Daten gefunden (data/.demo.json fehlt).")
        return
    for rel in pfade:
        p = ROOT / rel
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            p.unlink(missing_ok=True)
    MARKE.unlink(missing_ok=True)
    print(f"{len(pfade)} Demo-Einträge entfernt.")


def anlegen(mit_pdf=True):
    einrichten()
    if eigene_daten():
        sys.exit("In data/ liegen schon eigene Bewertungen oder Markierungen. Die Demo-Daten würden sich damit "
                 "vermischen, deshalb passiert hier nichts. Zum Ausprobieren das Projekt in einen zweiten Ordner kopieren.")
    angelegt = []
    alle = {}
    for zurueck, tag in tage():
        datum = werktag(zurueck).isoformat()
        for s in tag["stellen"]:
            alle[s["id"]] = s
        f = DATA / "bewertungen" / f"{datum}.json"
        schreib(f, {"datum": datum, **tag})
        angelegt.append(f)
    for f, obj in ((DATA / "status.json", markierungen(alle)), (DATA / "bewerbungen.json", bewerbungen(alle))):
        schreib(f, obj)
        angelegt.append(f)
    if not (DATA / "kosten.jsonl").exists():
        (DATA / "kosten.jsonl").write_text(kosten_demo(), encoding="utf-8")
        angelegt.append(DATA / "kosten.jsonl")

    # Gesicherte Ausschreibung zur Bewerbung bei Blaupause (so, wie archiv.py sie ablegt)
    b = alle["blaupause-senior-python"]
    arch = DATA / "ausschreibungen" / b["id"]
    arch.mkdir(parents=True, exist_ok=True)
    gesichert = dt.datetime.combine(werktag(2), dt.time(18, 31)).isoformat(timespec="seconds")
    (arch / "zusammenfassung.txt").write_text(b["anzeige_text"], encoding="utf-8")
    (arch / "text.txt").write_text(f"{b['titel']} – {b['firma']}\n{b['url']}\nGesichert: {gesichert}\n\n{b['anzeige_text']}\n",
                                   encoding="utf-8")
    schreib(arch / "info.json", {"id": b["id"], "url": b["url"], "firma": b["firma"], "titel": b["titel"],
                                 "gesichert": gesichert, "pdf": False, "html": False, "text": True,
                                 "zusammenfassung": True, "fehler": []})
    angelegt.append(arch)

    mappe = lade_mappe()
    if mappe.STAMM.exists() and mappe.lies(mappe.STAMM) != mappe.lies(mappe.STAMM_BEISPIEL):
        print("Hinweis: mappe/stammdaten.json enthält eigene Daten. Die Demo-Anschreiben beschreiben trotzdem "
              "die Beispielperson aus stammdaten.example.json.")
    for sid, u in UNTERLAGEN.items():
        d = mappe.BEW / sid
        if d.exists() and d not in angelegt and not MARKE.exists():
            print(f"Mappe {sid} gibt es schon, übersprungen.")
            continue
        schreib(d / "stelle.json", dict(alle[sid], _quelle="demo"))
        schreib(d / "unterlagen.json", dict(u, erstellt=dt.datetime.now().strftime("%Y-%m-%d %H:%M")))
        if sid == "blaupause-senior-python":
            schreib(d / "gespraech.json", gespraech_notizen())
        angelegt.append(d)
        if mit_pdf:
            try:
                hinweise = mappe.baue_pdfs(sid)
                mappe.setze_status(sid, laeuft=False, fehler="", pruefung=mappe.pruefe_unterlagen(u))
                print(f"Mappe {sid}: PDFs gebaut", f"({'; '.join(hinweise)})" if hinweise else "")
            except RuntimeError as ex:
                print(f"Mappe {sid}: keine PDFs ({ex})")
    schreib(MARKE, sorted({p.relative_to(ROOT).as_posix() for p in angelegt}))

    import jobradar
    jobradar.render()
    print("Demo-Daten angelegt. Server starten (start.ps1 / start.sh) und die Übersicht öffnen.\n"
          "Wieder entfernen: python tools/demo_daten.py --entfernen")


if __name__ == "__main__":
    utf8_ausgabe()
    if "--entfernen" in sys.argv:
        entfernen()
    elif "--hilfe" in sys.argv or "-h" in sys.argv:
        print(__doc__)
    else:
        anlegen(mit_pdf="--ohne-pdf" not in sys.argv)
