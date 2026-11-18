#!/usr/bin/env python3
"""Jobradar: sammelt täglich Stellen, filtert vor und baut die Browser-Übersicht.

  jobradar.py fetch [tage]  -> data/kandidaten/YYYY-MM-DD.json (nur neue, vorsortiert)
  jobradar.py render        -> web/index.html aus data/bewertungen/*.json
  jobradar.py oeffnen       -> Übersicht im Standardbrowser öffnen
  jobradar.py modus         -> "aktiv" oder "beobachten" (config.toml -> [suche] modus)
  jobradar.py vorsortieren  -> data/bewertungen/YYYY-MM-DD.json aus den Kandidaten, ohne KI ([ki] zugang = "aus")

Suchbegriffe, Orte und Gewichte stehen in config.toml (Vorlage: config.example.toml).
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import webbrowser

from gemeinsam import DATA, ROOT, config, einrichten, fakten_stand, modus, port, utf8_ausgabe

WEB = ROOT / "web"
TODAY = dt.date.today().isoformat()

# --------------------------------------------------------------------------- Einstellungen (config.toml)
CFG = config()
SUCHE = CFG.get("suche", {})


def regex(muster, leer_trifft_nie=True):
    """Mehrzeilige Muster aus TOML zusammenziehen; leeres Muster trifft nie."""
    m = re.sub(r"\s*\n\s*", "", muster or "")
    return re.compile(m or (r"(?!x)x" if leer_trifft_nie else ""), re.I)


FILTER = CFG.get("filter", {})
EXCLUDE_TITLE = regex(FILTER.get("ausschluss_titel"))
EXCLUDE_COMPANY = regex(FILTER.get("ausschluss_firma"))
WEIGHTS = [(g["muster"], int(g["punkte"])) for g in CFG.get("gewichte", [])]
NEAR = regex(SUCHE.get("wunschorte"))


def http_json(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Jobradar", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def job_id(title, company):
    key = re.sub(r"\(.*?\)|[^a-z0-9äöüß]+", " ", f"{title}|{company}".lower())
    key = re.sub(r"\s+", " ", key).strip()
    return hashlib.sha1(key.encode()).hexdigest()[:12]


def mk(source, title, company, location, url, remote=None, date=None, desc="", salary=""):
    return {
        "id": job_id(title or "", company or ""), "quelle": source, "titel": (title or "").strip(),
        "firma": (company or "").strip(), "ort": (location or "").strip(), "url": url, "remote": remote,
        "datum": date or "", "beschreibung": re.sub(r"\s+", " ", desc or "")[:1500], "gehalt": salary or "",
    }


# --------------------------------------------------------------------------- Quellen
def fetch_ba(days):
    """Bundesagentur für Arbeit (offizielle Jobbörse, inkl. vieler Firmen- und öffentlicher Stellen)."""
    c = CFG.get("arbeitsagentur", {})
    varianten = []
    if c.get("ort"):
        varianten.append({"wo": c["ort"], "umkreis": str(c.get("umkreis_km", 25))})
    if c.get("auch_homeoffice", True) or not varianten:
        varianten.append({"arbeitszeit": "ho"})
    out = []
    base = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
    for q in c.get("begriffe", []):
        for extra in varianten:
            params = {"was": q, "size": "50", "page": "1", "veroeffentlichtseit": str(days), "angebotsart": "1", **extra}
            try:
                d = http_json(base + "?" + urllib.parse.urlencode(params), {"X-API-Key": "jobboerse-jobsuche"})
            except Exception as e:  # noqa: BLE001
                print(f"  BA {q} {extra}: {e}", file=sys.stderr)
                continue
            for j in d.get("ergebnisliste", []) or []:
                loc = (j.get("stellenlokationen") or [{}])[0].get("adresse", {})
                ref = j.get("referenznummer", "")
                url = f"https://www.arbeitsagentur.de/jobsuche/jobdetail/{ref}"
                out.append(mk("Arbeitsagentur", j.get("stellenangebotsTitel"), j.get("firma"),
                              f"{loc.get('plz','')} {loc.get('ort','')}".strip(), url,
                              remote=True if extra.get("arbeitszeit") == "ho" or j.get("homeofficemoeglich") else None,
                              date=j.get("datumErsteVeroeffentlichung"),
                              desc=f"Vertrag: {j.get('vertragsdauer','')}; extern: {j.get('externeURL','')}"))
                if j.get("externeURL"):
                    out[-1]["url_extern"] = j["externeURL"]
            time.sleep(0.3)
    return out


def fetch_jobspy(days):
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("  JobSpy nicht installiert", file=sys.stderr)
        return []
    c = CFG.get("jobspy", {})
    runs = [(r["seite"], r.get("ort", ""), r.get("extra", {})) for r in c.get("laeufe", [])]
    out = []
    for q in c.get("begriffe", []):
        for site, loc, kw in runs:
            try:
                df = scrape_jobs(site_name=[site], search_term=q, location=loc,
                                 results_wanted=int(c.get("ergebnisse_je_suche", 25)),
                                 hours_old=days * 24, verbose=0, **kw)
            except Exception as e:  # noqa: BLE001
                print(f"  {site} {q}: {e}", file=sys.stderr)
                continue
            for _, r in df.iterrows():
                sal = ""
                if str(r.get("min_amount", "")) not in ("", "nan", "None"):
                    sal = f"{r.get('min_amount')}–{r.get('max_amount')} {r.get('currency','')}/{r.get('interval','')}"
                out.append(mk(site.capitalize(), r.get("title"), r.get("company"), str(r.get("location") or ""),
                              r.get("job_url_direct") if str(r.get("job_url_direct")) not in ("", "nan", "None") else r.get("job_url"),
                              remote=bool(r.get("is_remote")) if str(r.get("is_remote")) != "nan" else None,
                              date=str(r.get("date_posted") or ""), desc=str(r.get("description") or ""), salary=sal))
            time.sleep(3 if site == "linkedin" else 1.5)
    return out


def fetch_arbeitnow():
    out = []
    for page in range(1, int(CFG.get("arbeitnow", {}).get("seiten", 3)) + 1):
        try:
            d = http_json(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        except Exception as e:  # noqa: BLE001
            print(f"  arbeitnow: {e}", file=sys.stderr)
            break
        for j in d.get("data", []):
            if not (j.get("remote") or NEAR.search(j.get("location", ""))):
                continue
            out.append(mk("Arbeitnow", j.get("title"), j.get("company_name"), j.get("location"), j.get("url"),
                          remote=j.get("remote"), date=dt.datetime.fromtimestamp(j.get("created_at", 0)).date().isoformat(),
                          desc=re.sub("<[^>]+>", " ", j.get("description", ""))))
    return out


# --------------------------------------------------------------------------- Filter + Score
def english_heavy(text):
    words = re.findall(r"[a-zäöüß]+", text.lower())
    if len(words) < 40:
        return False
    en = sum(w in {"the", "and", "you", "with", "our", "your", "will", "for", "are", "we"} for w in words)
    de = sum(w in {"der", "die", "und", "du", "sie", "mit", "wir", "für", "das", "ist", "deine", "ihre"} for w in words)
    return en > de * 1.5


def prescore(j):
    text = f"{j['titel']} {j['titel']} {j['beschreibung'][:800]}"
    s = sum(w for pat, w in WEIGHTS if re.search(pat, text, re.I))
    if j.get("remote"):
        s += 2
    if NEAR.search(j["ort"]):
        s += 2
    return s


def fetch(days=3):
    (DATA / "kandidaten").mkdir(parents=True, exist_ok=True)
    seen_path = DATA / "seen.json"
    seen = json.loads(seen_path.read_text(encoding="utf-8")) if seen_path.exists() else {}
    allj = []
    quellen = [("Arbeitsagentur", "arbeitsagentur", lambda: fetch_ba(days)),
               ("Indeed/LinkedIn", "jobspy", lambda: fetch_jobspy(days)),
               ("Arbeitnow", "arbeitnow", fetch_arbeitnow)]
    for name, key, fn in quellen:
        if not CFG.get(key, {}).get("aktiv", True):
            continue
        t = time.time()
        res = fn()
        print(f"{name}: {len(res)} Treffer ({time.time()-t:.0f}s)")
        allj += res
    merged = {}
    for j in allj:
        if not j["titel"] or EXCLUDE_TITLE.search(j["titel"]) or EXCLUDE_COMPANY.search(j["firma"]):
            continue
        if english_heavy(j["beschreibung"]):
            j["englisch"] = True
        if j["remote"] is not True and j["ort"] and not NEAR.search(j["ort"]) and "deutschland" not in j["ort"].lower():
            if not re.search(r"remote|homeoffice|home-office|mobil", j["titel"] + j["beschreibung"][:400], re.I):
                continue
        prev = merged.get(j["id"])
        if prev:
            prev["quellen"] = sorted(set(prev["quellen"] + [j["quelle"]]))
            if len(j["beschreibung"]) > len(prev["beschreibung"]):
                prev["beschreibung"] = j["beschreibung"]
            continue
        j["quellen"] = [j["quelle"]]
        merged[j["id"]] = j
    new = []
    for j in merged.values():
        j["vorscore"] = prescore(j) - (int(SUCHE.get("englisch_abzug", 0)) if j.get("englisch") else 0)
        if j["id"] in seen:
            continue
        seen[j["id"]] = TODAY
        if j["vorscore"] >= int(SUCHE.get("mindest_vorscore", 4)):
            new.append(j)
    out = DATA / "kandidaten" / f"{TODAY}.json"
    if out.exists():  # zweiter Lauf am selben Tag: bisherige Kandidaten behalten (sie stehen schon in seen.json)
        known = {j["id"] for j in new}
        new += [j for j in json.loads(out.read_text(encoding="utf-8")) if j["id"] not in known]
    new.sort(key=lambda j: -j["vorscore"])
    out.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    seen_path.write_text(json.dumps(seen, indent=0), encoding="utf-8")
    print(f"Gesamt {len(allj)}, eindeutig {len(merged)}, neu & relevant {len(new)} -> {out} ")


# --------------------------------------------------------------------------- Render
# --------------------------------------------------------------------------- Ohne KI
def vorsortieren(max_stellen=25):
    """Macht aus den heutigen Kandidaten eine Tagesübersicht, ganz ohne KI: Passung geschätzt aus dem Vorscore
    (höchstens 4, nie 5), alles als „ungeprüft“ markiert. Eine schon vorhandene Bewertung von heute bleibt unangetastet."""
    ziel = DATA / "bewertungen" / f"{TODAY}.json"
    if ziel.exists():
        print(f"{ziel.name} gibt es schon, nichts geändert")
        return
    quelle = DATA / "kandidaten" / f"{TODAY}.json"
    kand = json.loads(quelle.read_text(encoding="utf-8")) if quelle.exists() else []
    stellen, aussortiert = [], []
    for j in sorted(kand, key=lambda x: -x.get("vorscore", 0)):
        v = j.get("vorscore", 0)
        fit = 4 if v >= 12 else 3 if v >= 8 else 2
        if fit < 3 or len(stellen) >= max_stellen:
            aussortiert.append(f"{j['titel']} – {j['firma']} (Vorscore {v})")
            continue
        stellen.append({
            "id": j["id"], "titel": j["titel"], "firma": j["firma"], "ort": j.get("ort", ""),
            "arbeitsmodell": "remote" if j.get("remote") else "", "gehalt": j.get("gehalt") or "k. A.",
            "url": j.get("url_extern") or j.get("url"), "fit": fit, "geprueft": False,
            "warum": [f"Vorscore {v} aus deinen Suchbegriffen", f"Quelle: {', '.join(j.get('quellen') or [j.get('quelle', '')])}"],
            "haken": ["ohne KI vorsortiert, Anzeige selbst prüfen"] + (["überwiegend Englisch"] if j.get("englisch") else []),
            "naechster_schritt": "Anzeige öffnen und selbst einschätzen", "anzeige_text": j.get("beschreibung", "")})
    fazit = (f"Ohne KI vorsortiert: {len(stellen)} Anzeigen nach deinen Suchbegriffen. Die Passung ist nur eine Schätzung."
             if stellen else "Heute keine neuen Anzeigen über der Schwelle.")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps({"datum": TODAY, "gesichtet": len(kand), "quellen": ["Arbeitsagentur", "Indeed", "LinkedIn",
                                "Arbeitnow"], "fazit": fazit, "ohne_ki": True, "stellen": stellen,
                                "aussortiert": aussortiert[:40]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{ziel.name}: {len(stellen)} Stellen vorsortiert, {len(aussortiert)} darunter")


def esc(s):
    return html.escape(str(s or ""))


def render():
    WEB.mkdir(exist_ok=True)
    days = {}
    for f in sorted((DATA / "bewertungen").glob("*.json")):
        try:
            days[f.stem] = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"Kaputt: {f}: {e}", file=sys.stderr)
    bf = DATA / "bewerbungen.json"
    bew = json.loads(bf.read_text(encoding="utf-8")) if bf.exists() else []
    # modus: "beobachten" macht die Übersicht ruhiger. fakten: nur Anzahl und Datum, nie die Texte selbst.
    payload = json.dumps({"tage": days, "bewerbungen": bew, "erzeugt": dt.datetime.now().strftime("%d.%m.%Y %H:%M"),
                          "port": port(), "modus": modus(), "fakten": fakten_stand()}, ensure_ascii=False)
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    # Gemeinsames Aussehen und Symbole (auch von der Mappe genutzt) einbetten: index.html funktioniert so auch als Datei.
    for marke, datei in (("/*__UI_CSS__*/", "ui.css"), ("/*__UI_JS__*/", "ui.js")):
        tpl = tpl.replace(marke, (ROOT / "mappe" / "vorlagen" / datei).read_text(encoding="utf-8"))
    (WEB / "index.html").write_text(tpl.replace("/*__DATA__*/null", payload.replace("</", "<\\/")), encoding="utf-8")
    print(f"web/index.html mit {len(days)} Tagen geschrieben" + (" (Beobachtungsmodus)" if modus() == "beobachten" else ""))


if __name__ == "__main__":
    utf8_ausgabe()
    einrichten()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "fetch"
    if cmd == "fetch":
        # Im Beobachtungsmodus läuft die Suche seltener (wöchentlich), also weiter zurückschauen.
        standard = SUCHE.get("tage_beobachten", 8) if modus() == "beobachten" else SUCHE.get("tage", 3)
        fetch(int(sys.argv[2]) if len(sys.argv) > 2 else int(standard))
    elif cmd == "modus":
        print(modus())
    elif cmd == "render":
        render()
    elif cmd == "vorsortieren":
        vorsortieren()
    elif cmd == "oeffnen":
        webbrowser.open(f"http://localhost:{port()}/")
    else:
        print(__doc__)
