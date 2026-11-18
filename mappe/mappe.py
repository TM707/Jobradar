#!/usr/bin/env python3
"""Bewerbungsmappe für den Jobradar.

Befehle:
  mappe.py entwurf <id> [--neu]   Stelle übernehmen, Texte per Claude zuschneiden (falls noch keine), PDFs bauen
  mappe.py vorbereiten <id>       nur Ordner + stelle.json anlegen (für eine Claude-Sitzung, die selbst schreibt)
  mappe.py pdf <id>               PDFs aus unterlagen.json neu bauen
  mappe.py liste                  Übersicht
  mappe.py offen                  ids, für die eine Claude-Sitzung einen Entwurf schreiben soll
                                  (im Beobachtungsmodus nur, was per Knopf angestoßen wurde)
  mappe.py demo                   Beispiel-Mappe aus mappe/beispiel/ anlegen und PDFs bauen (zum Ausprobieren)

Web (über server.py): /mappe, /mappe/<id>, /mappe/<id>/gespraech, /mappe/stammdaten, /api/mappe/…
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from gemeinsam import (einrichten, fakt_text, fakten_stand, finde_chrome,  # noqa: E402
                       hintergrund_kwargs, ki, modus, utf8_ausgabe, venv_python)
from kosten import KiNichtVerfuegbar, ki_aufruf  # noqa: E402

BEW = HERE / "bewerbungen"
STAMM = HERE / "stammdaten.json"
STAMM_BEISPIEL = HERE / "stammdaten.example.json"
VORL = HERE / "vorlagen"
FONTS = VORL / "fonts"
# Immer verboten, egal für wen (zusätzlich: stammdaten.json -> verbotene_formulierungen)
VERBOTEN = ["hiermit bewerbe", "brenne für", "mit großem Interesse"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,59}$")
MAX_BODY = 1_000_000


# --------------------------------------------------------------------------- Daten
def lies(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def schreib(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def stamm():
    return lies(STAMM) or lies(STAMM_BEISPIEL, {})


def fakten_ordnen(neu, alt):
    """Bringt `fakten` vor dem Speichern in Form: Text, oder {"text", "datum"} wenn ein Datum dabei ist.
    Reine Texte bleiben gültig. Kommt ein Fakt dazu, merkt sich _fakten_stand den Tag (für den Hinweis im Jobradar)."""
    sauber = []
    for f in neu.get("fakten") or []:
        text = fakt_text(f)
        if not text:
            continue
        rest = {k: v for k, v in f.items() if k != "text" and v not in ("", None)} if isinstance(f, dict) else {}
        sauber.append({"text": text, **rest} if rest else text)
    neu["fakten"] = sauber
    if len(sauber) > sum(1 for f in (alt or {}).get("fakten") or [] if fakt_text(f)):
        neu["_fakten_stand"] = dt.date.today().isoformat()


def foto_datei(sd=None):
    """Pfad zum Bewerbungsfoto (relativ zu mappe/ in stammdaten.json -> person.foto) oder None."""
    f = ((sd or stamm()).get("person") or {}).get("foto") or ""
    p = HERE / f if f else None
    return p if p and p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else None


def namensteil(sd=None):
    name = ((sd or stamm()).get("person") or {}).get("name") or "Bewerbung"
    return firmenkurz(name) if name else "Bewerbung"



def ordner(jid):
    if not ID_RE.match(jid or ""):
        raise ValueError(f"ungültige id: {jid!r}")
    return BEW / jid


def stelle_aus_jobradar(jid):
    """Neueste Bewertungsdatei, in der die id vorkommt."""
    for f in sorted((ROOT / "data" / "bewertungen").glob("*.json"), reverse=True):
        for s in (lies(f, {}) or {}).get("stellen", []):
            if str(s.get("id")) == jid:
                return dict(s, _quelle=f.name)
    return None


def stelle(jid):
    return lies(ordner(jid) / "stelle.json") or stelle_aus_jobradar(jid)


def unterlagen(jid):
    return lies(ordner(jid) / "unterlagen.json")


def status(jid):
    return lies(ordner(jid) / "status.json", {}) or {}


def setze_status(jid, **kw):
    st = status(jid)
    st.update(kw)
    schreib(ordner(jid) / "status.json", st)


def firmenkurz(firma):
    f = re.sub(r"\(.*?\)", " ", firma or "Firma")
    f = re.sub(r"\b(gGmbH|GmbH|AG|SE|UG|KG|e\.\s?V\.|mbH|Co\.|&|haftungsbeschränkt|Germany|Deutschland)\b", " ", f)
    teile = re.findall(r"[A-Za-zÄÖÜäöüß0-9]+", f)[:3]
    s = "_".join(teile) or "Firma"
    return s.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}))


def dateinamen(jid):
    st = stelle(jid) or {}
    k = firmenkurz(st.get("firma"))
    n = namensteil()
    return {"anschreiben": f"Anschreiben_{n}_{k}.pdf", "lebenslauf": f"Lebenslauf_{n}_{k}.pdf",
            "komplett": f"Bewerbung_{n}_{k}_komplett.pdf"}


def heute_lang():
    d = dt.date.today()
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


# --------------------------------------------------------------------------- HTML-Vorlagen
def e(s):
    return html.escape(str(s or ""))


def kopf_html(titel, basis, screen, brief=False):
    extra = "<style>@page { margin: 25mm 25mm 18mm 25mm; }</style>" if brief else ""
    return (f'<!doctype html><html lang="de"><head><meta charset="utf-8"><title>{e(titel)}</title>'
            f'<link rel="stylesheet" href="{basis}stil.css">{extra}</head><body class="{"screen" if screen else ""}">'
            f'<div class="blatt{" brief-blatt" if brief else ""}">')


def eintrag_html(x):
    t = f'<div class="text">{e(x.get("text"))}</div>' if x.get("text") else ""
    f = f'<div class="firma">{e(x.get("firma"))}</div>' if x.get("firma") else ""
    return (f'<div class="eintrag"><div class="zeit">{e(x.get("zeit"))}</div><div class="inhalt">'
            f'<div class="titel">{e(x.get("titel"))}</div>{f}{t}</div></div>')


def zeilen_html(rows):
    return "".join(f'<div class="eintrag zeile"><div class="zeit">{e(a)}</div><div class="inhalt">{e(b)}</div></div>'
                   for a, b in rows)


def lebenslauf_html(sd, u, basis="", screen=False):
    ll = (u or {}).get("lebenslauf", {}) or {}
    p = sd["person"]
    aus = set(ll.get("ausblenden") or [])
    over = {x.get("id"): x for x in (ll.get("eintraege") or []) if isinstance(x, dict)}

    def liste(xs):
        out = []
        for x in xs:
            if x.get("id") in aus:
                continue
            o = over.get(x.get("id"), {})
            out.append(eintrag_html({**x, **{k: v for k, v in o.items() if v and k in ("text", "titel", "firma")}}))
        return "".join(out)

    skills = [r for r in (ll.get("skills") or []) if isinstance(r, list) and len(r) == 2 and r[0]] or sd["skills"]
    sprachen = "<br>".join(e(z) for z in sd.get("sprachen", "").split("\n"))
    fd = foto_datei(sd)
    foto = f'<img src="{basis}foto{fd.suffix.lower()}" alt="">' if fd else ""
    ut = [x.strip() for x in str(ll.get("untertitel") or p["untertitel"]).split("·") if x.strip()]
    ut_html = " ".join(f'<span class="nw">{e(x)}{" ·" if i < len(ut) - 1 else ""}</span>' for i, x in enumerate(ut))
    teile = [kopf_html("Lebenslauf " + p["name"], basis, screen),
             f'<div class="kopf"><div><h1>{e(p["name"])}</h1><div class="unter">{ut_html}</div>'
             f'<div class="kontakt">{e(p["adresse"])}<br>{e(p["email"])} · {e(p["telefon"])}</div></div>'
             f'{foto}</div>',
             f'<div class="abschnitt"><h2>Berufserfahrung</h2>{liste(sd["berufserfahrung"])}</div>',
             f'<div class="abschnitt"><h2>Ausbildung</h2>{liste(sd["ausbildung"])}</div>',
             f'<div class="abschnitt"><h2>Skills</h2>{zeilen_html(skills)}</div>',
             f'<div class="abschnitt"><h2>Weiterbildungen</h2>{liste(sd["weiterbildungen"])}</div>',
             f'<div class="abschnitt"><h2>Sprachen</h2><div class="eintrag zeile"><div class="zeit"></div><div class="inhalt">{sprachen}</div></div></div>']
    if sd.get("ehrenamt"):
        teile.append(f'<div class="abschnitt"><h2>Ehrenamt</h2>{liste(sd["ehrenamt"])}</div>')
    if sd.get("hobbys"):
        teile.append(f'<div class="abschnitt"><h2>Hobbys &amp; Lizenzen</h2>{zeilen_html(sd["hobbys"])}</div>')
    teile.append("</div></body></html>")
    return "".join(teile)


def anschreiben_html(sd, u, basis="", screen=False):
    a = (u or {}).get("anschreiben", {}) or {}
    p = sd["person"]
    datum = a.get("datum") or ", ".join(x for x in (p.get("ort"), heute_lang()) if x)
    absaetze = "".join(f"<p>{e(x)}</p>" for x in (a.get("absaetze") or []) if str(x).strip())
    return (kopf_html("Anschreiben " + p["name"], basis, screen, brief=True) +
            f'<div class="brief"><div class="absender"><b>{e(p["name"])}</b><div>{e(p["adresse"])}<br>{e(p["email"])}<br>{e(p["telefon"])}</div></div>'
            f'<div class="empf">{e(a.get("empfaenger"))}</div><div class="datum">{e(datum)}</div>'
            f'<h3>{e(a.get("betreff"))}</h3><p>{e(a.get("anrede"))}</p>{absaetze}'
            f'<div class="gruss">{e(a.get("gruss") or "Viele Grüße")}<br>{e(p["name"])}</div></div></div></body></html>')


# --------------------------------------------------------------------------- PDF
def seiten(pdf):
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(pdf)).pages)
    except Exception:  # noqa: BLE001
        return None


def chrome_pdf(html_file, pdf_file):
    chrome = finde_chrome()
    if not chrome:
        raise RuntimeError("Chrome/Edge nicht gefunden. Pfad in config.toml [werkzeuge] chrome oder "
                           "Umgebungsvariable CHROME_PATH eintragen.")
    prof = HERE / ".chrome-profil"
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
           f"--user-data-dir={prof}", "--no-pdf-header-footer", "--virtual-time-budget=3000",
           f"--print-to-pdf={pdf_file}", html_file.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if not pdf_file.exists():
        raise RuntimeError("Chrome hat kein PDF erzeugt: " + (r.stderr or "")[-400:])


def baue_pdfs(jid):
    d = ordner(jid)
    u = unterlagen(jid)
    if not u:
        raise RuntimeError("keine unterlagen.json")
    sd = stamm()
    druck = d / "druck"
    druck.mkdir(parents=True, exist_ok=True)
    shutil.copy(VORL / "stil.css", druck / "stil.css")
    shutil.copytree(FONTS, druck / "fonts", dirs_exist_ok=True)
    if fd := foto_datei(sd):
        shutil.copy(fd, druck / f"foto{fd.suffix.lower()}")
    (druck / "lebenslauf.html").write_text(lebenslauf_html(sd, u), encoding="utf-8")
    (druck / "anschreiben.html").write_text(anschreiben_html(sd, u), encoding="utf-8")
    n = dateinamen(jid)
    for f in n.values():
        (d / f).unlink(missing_ok=True)
    chrome_pdf(druck / "anschreiben.html", d / n["anschreiben"])
    chrome_pdf(druck / "lebenslauf.html", d / n["lebenslauf"])
    hinweise = []
    sa, sl = seiten(d / n["anschreiben"]), seiten(d / n["lebenslauf"])
    if sa and sa > 1:
        hinweise.append(f"Anschreiben hat {sa} Seiten – bitte kürzen.")
    if sl and sl > 2:
        hinweise.append(f"Lebenslauf hat {sl} Seiten – Texte kürzen.")
    try:
        from pypdf import PdfWriter
        w = PdfWriter()
        teile = [d / n["anschreiben"], d / n["lebenslauf"]]
        anh = {a["id"]: a for a in sd.get("anhaenge", [])}
        for aid in u.get("anhaenge") or []:
            if aid in anh and (HERE / anh[aid]["datei"]).exists():
                teile.append(HERE / anh[aid]["datei"])
        for t in teile:
            w.append(str(t))
        with open(d / n["komplett"], "wb") as fh:
            w.write(fh)
    except Exception as ex:  # noqa: BLE001
        hinweise.append(f"Gesamt-PDF fehlt: {ex}")
    setze_status(jid, pdf_stand=time.strftime("%Y-%m-%d %H:%M"), hinweise=hinweise, seiten={"anschreiben": sa, "lebenslauf": sl})
    return hinweise


# --------------------------------------------------------------------------- Entwurf per Claude
def vorbereiten(jid, stelle_obj=None):
    d = ordner(jid)
    d.mkdir(parents=True, exist_ok=True)
    s = stelle_obj or stelle_aus_jobradar(jid) or lies(d / "stelle.json")
    if not s:
        raise RuntimeError(f"Stelle {jid} weder im Jobradar noch in der Mappe gefunden")
    schreib(d / "stelle.json", s)
    return s


def pruefe_unterlagen(u):
    fehler = []
    a = u.get("anschreiben") or {}
    if not a.get("betreff"):
        fehler.append("betreff fehlt")
    if not a.get("anrede"):
        fehler.append("anrede fehlt")
    if len([x for x in a.get("absaetze") or [] if str(x).strip()]) < 3:
        fehler.append("zu wenige Absätze")
    w = sum(len(str(x).split()) for x in a.get("absaetze") or [])
    if w > 380:
        fehler.append(f"Anschreiben zu lang ({w} Wörter)")
    text = json.dumps(u, ensure_ascii=False).lower()
    for bad in VERBOTEN + list(stamm().get("verbotene_formulierungen") or []):
        if bad and bad.lower() in text:
            fehler.append(f"verbotene Formulierung: {bad}")
    return fehler


def entwurf(jid, neu=False):
    d = ordner(jid)
    vorbereiten(jid)
    if (d / "unterlagen.json").exists() and not neu:
        print("unterlagen.json existiert schon – nur PDFs neu (für neuen Entwurf: --neu)")
        return baue_pdfs(jid)
    setze_status(jid, laeuft=True, start=time.strftime("%H:%M:%S"), fehler="")
    alt = d / "unterlagen.json"
    vorher = alt.read_text(encoding="utf-8") if alt.exists() else None
    prompt = (f"Lies ANLEITUNG.md in diesem Ordner vollständig und befolge sie für die Stelle mit der id {jid}. "
              f"Die Stelle steht in bewerbungen/{jid}/stelle.json. Schreibe ausschließlich bewerbungen/{jid}/unterlagen.json. "
              "Antworte am Ende mit einem Satz, was du zugeschnitten hast.")
    log = d / "entwurf.log"
    try:
        try:  # kosten.ki_aufruf ruft das claude-CLI mit JSON-Ausgabe auf und erfasst den Verbrauch für den Zähler
            ki_aufruf(prompt, "entwurf", cwd=HERE, log=log, timeout=900,
                      tools=("Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch"))
        except KiNichtVerfuegbar as ex:
            if ki()["zugang"] == "aus":
                raise RuntimeError(f"{ex} Den Entwurf schreibst du dann selbst: links in die Felder, "
                                   "dann „Speichern & PDFs bauen“.") from ex
            in_warteschlange(jid, str(ex)[:120])
            raise RuntimeError(f"{ex} Der Auftrag liegt in der Warteschlange, der nächste Lauf schreibt ihn.") from ex
        u = unterlagen(jid)
        if not u or (vorher is not None and alt.read_text(encoding="utf-8") == vorher):
            raise RuntimeError("Claude hat keine neuen Unterlagen geschrieben, siehe entwurf.log")
        fehler = pruefe_unterlagen(u)
        u.setdefault("stand", "entwurf")
        u["erstellt"] = time.strftime("%Y-%m-%d %H:%M")
        schreib(alt, u)
        hinweise = baue_pdfs(jid)
        aus_warteschlange(jid)
        setze_status(jid, laeuft=False, fehler="", pruefung=fehler)
        return fehler + hinweise
    except Exception as ex:
        setze_status(jid, laeuft=False, fehler=str(ex))
        raise


WARTE = HERE / "warteschlange.json"


def in_warteschlange(jid, grund=""):
    w = lies(WARTE, {}) or {}
    w[jid] = {"seit": time.strftime("%Y-%m-%d %H:%M"), "grund": grund}
    schreib(WARTE, w)


def aus_warteschlange(jid):
    w = lies(WARTE, {}) or {}
    if w.pop(jid, None) is not None:
        schreib(WARTE, w)


def offen():
    """ids, für die eine Claude-Sitzung einen Entwurf schreiben soll: Warteschlange + Jobradar-Stellen mit fit >= 4 ohne Mappe.
    Im Beobachtungsmodus nur die Warteschlange: Entwürfe entstehen dann nur, wenn die Person sie selbst anstößt."""
    ids = list((lies(WARTE, {}) or {}).keys())
    grenze = ki()["max_entwuerfe_je_lauf"]  # 0 = alle; bei [ki] umfang = "sparsam" standardmäßig 2
    if modus() != "beobachten":
        kand = []
        for f in sorted((ROOT / "data" / "bewertungen").glob("*.json"), reverse=True)[:7]:
            for st in (lies(f, {}) or {}).get("stellen", []):
                jid = str(st.get("id", ""))
                if (st.get("fit") or 0) >= 4 and ID_RE.match(jid) and jid not in ids and jid not in [k for _, k in kand] \
                        and not (BEW / jid / "unterlagen.json").exists():
                    kand.append((-(st.get("fit") or 0), jid))
        ids += [jid for _, jid in sorted(kand, key=lambda x: x[0])]  # beste Passung zuerst, stabil nach Datum
    return ids[:grenze] if grenze else ids


def jobradar_markierung(jid):
    return ((lies(ROOT / "data" / "status.json", {}) or {}).get(jid) or {}).get("s")


def liste():
    out = {}
    if not BEW.exists():
        return out
    for d in sorted(BEW.iterdir()):
        if not d.is_dir() or not (d / "stelle.json").exists():
            continue
        u = lies(d / "unterlagen.json") or {}
        st = lies(d / "status.json", {}) or {}
        s = lies(d / "stelle.json", {}) or {}
        n = dateinamen(d.name)
        stand = "läuft" if st.get("laeuft") else (u.get("stand") or ("fehler" if st.get("fehler") else "vorbereitet"))
        if jobradar_markierung(d.name) == "beworben":
            stand = "beworben"
        pdf = {k: f"/mappe/{d.name}/pdf/{urllib.parse.quote(f)}" if (d / f).exists() else None for k, f in n.items()}
        out[d.name] = {"stand": stand, "firma": s.get("firma"), "titel": s.get("titel"), "pdf_stand": st.get("pdf_stand"),
                       "pdf_lebenslauf": pdf["lebenslauf"], "pdf_anschreiben": pdf["anschreiben"], "pdf_komplett": pdf["komplett"],
                       "gespraech": (d / "gespraech.json").exists()}
    return out


# --------------------------------------------------------------------------- Gesprächsvorbereitung
# Stellt zusammen, was schon da ist (Anzeige, Bewertung, Anschreiben, Fakten). Eigene Notizen liegen in
# bewerbungen/<id>/gespraech.json. Hier wird keine KI aufgerufen; der tägliche Lauf darf Fragen vorschlagen (TAGESLAUF.md).
GESPRAECH_RE = re.compile(r"gespräch|gespraech|interview|termin|einladung|kennenlernen", re.I)
WORT_RE = re.compile(r"[0-9A-Za-zÄÖÜäöüß]+")
# Wörter, die in fast jeder Anzeige stehen und deshalb nichts über die Passung sagen
FUELLWOERTER = set("""aber alle allem allen aller alles als also auch auf aus außer bei beim bereich bieten bis bist bringen bringst
    bringt dabei damit danach dann das dass dein deine deinem deinen deiner dem den denn der des die dies diese diesem diesen
    dieser dort durch ein eine einem einen einer eines erfahrung erfahrungen euch euer eure für gegen gern gerne gmbh haben hast hat
    hier ihr ihre ihrem ihren ihrer immer ins ist jahr jahre jahren jede jedem jeden jeder kann kein keine keinen kenntnisse können
    lust machen machst macht man mehr mehrere mehrjährige mehrmals mindestens mit nach nicht noch nur oder ohne pro sehr seit
    sich sie sind sowie suchen sucht tag tage tagen team teams über und uns unser unsere unserem unseren unserer unter viel viele
    vom von vor wenn werden wie wir wird wöchentlich woche wochen zum zur zwei drei vier fünf sechs sieben acht neun zehn
    aufgaben profil stelle anzeige senior junior developer engineer entwickler entwicklerin entwicklung entwickelst entwickeln
    arbeit arbeiten arbeitet innen wünschenswert vorteil idealerweise beispiel beispielanzeige fiktiv fiktive muster""".split())


def gespraech(jid):
    g = lies(ordner(jid) / "gespraech.json", {})
    return g if isinstance(g, dict) else {}


def gespraech_stempel(jid):
    """Änderungszeit der Notizdatei. Damit merkt das Speichern, ob der tägliche Lauf inzwischen Vorschläge ergänzt hat."""
    try:
        return str((ordner(jid) / "gespraech.json").stat().st_mtime_ns)
    except OSError:
        return ""


def bewerbung(jid):
    """Eintrag aus data/bewerbungen.json (Stand, Datum), sonst die Markierung „beworben“ aus data/status.json."""
    for b in lies(ROOT / "data" / "bewerbungen.json", []) or []:
        if isinstance(b, dict) and str(b.get("id")) == jid:
            return b
    st = (lies(ROOT / "data" / "status.json", {}) or {}).get(jid) or {}
    if st.get("s") == "beworben":
        return {"id": jid, "firma": st.get("firma"), "stelle": st.get("titel"), "datum": str(st.get("t") or "")[:10],
                "stand": "", "url": st.get("url")}
    return None


def stelle_fuer_gespraech(jid):
    """Stelle aus der Mappe oder dem Jobradar; für Bewerbungen ohne beides genügen Firma und Titel aus bewerbungen.json."""
    s = stelle(jid)
    if s:
        return s
    b = bewerbung(jid)
    return {"id": jid, "firma": b.get("firma"), "titel": b.get("stelle"), "url": b.get("url")} if b else None


def termin_aus_stand(stand):
    """„Erstgespräch am 20.11.“ -> „2026-11-20“. Ohne Jahr: das nächste passende Datum (wie in der Übersicht)."""
    m = re.search(r"(\d{1,2})\.\s?(\d{1,2})\.(\d{4}|\d{2})?", stand or "")
    if not m or not GESPRAECH_RE.search(stand):
        return ""
    heute = dt.date.today()
    jahr = int(m.group(3)) + (2000 if m.group(3) and len(m.group(3)) == 2 else 0) if m.group(3) else heute.year
    try:
        d = dt.date(jahr, int(m.group(2)), int(m.group(1)))
        if not m.group(3) and (d - heute).days < -180:
            d = d.replace(year=jahr + 1)
    except ValueError:
        return ""
    return d.isoformat()


def anzeige(jid, s):
    """Anzeigentext: aus der Stelle, sonst aus der gesicherten Ausschreibung (data/ausschreibungen/<id>/, siehe archiv.py)."""
    aid = re.sub(r"[^\w.-]", "_", jid)[:40]
    arch = ROOT / "data" / "ausschreibungen" / aid
    info = lies(arch / "info.json", {}) or {}
    dateien = {k: f"/ausschreibung/{aid}/{f}" for k, f in (("pdf", "ausschreibung.pdf"), ("text", "text.txt"),
                                                           ("zusammenfassung", "zusammenfassung.txt")) if (arch / f).is_file()}
    text, quelle = str((s or {}).get("anzeige_text") or "").strip(), "stelle"
    if not text:
        for f in ("zusammenfassung.txt", "text.txt"):
            try:
                text, quelle = (arch / f).read_text(encoding="utf-8", errors="replace").strip()[:12000], "archiv"
            except OSError:
                continue
            if text:
                break
    return {"text": text, "quelle": quelle if text else "", "gesichert": str(info.get("gesichert") or "")[:10], "dateien": dateien}


def _stamm_wort(w):
    w = w.lower()
    for endung in ("innen", "ern", "en", "er", "es", "e", "s", "n"):
        if w.endswith(endung) and len(w) - len(endung) >= 4:
            return w[:-len(endung)]
    return w


def _verwandt(a, b):
    """Gleicher Wortstamm, gemeinsamer Anfang oder Anfang/Ende eines zusammengesetzten Worts (Tests ~ Testautomatisierung)."""
    if a == b:
        return True
    if len(a) < 4 or len(b) < 4:
        return False
    kurz, lang = sorted((a, b), key=len)
    gemeinsam = len(os.path.commonprefix([a, b]))
    return lang.startswith(kurz) or (len(kurz) >= 6 and lang.endswith(kurz)) or gemeinsam >= max(5, round(len(kurz) * 0.7))


def passende_fakten(fakten, text):
    """Ordnet die Fakten aus den Stammdaten danach, wie viele ihrer Begriffe in der Anzeige vorkommen.
    Reiner Wortvergleich ohne KI. Rückgabe: [{"text", "treffer": [Begriffe aus dem Fakt]}], beste zuerst."""
    def begriffe(t):
        return [(w, _stamm_wort(w)) for w in WORT_RE.findall(t or "")
                if w.lower() not in FUELLWOERTER and (len(w) >= 4 or (len(w) >= 2 and w.isupper()) or w == "Go")]
    anz = {st for _, st in begriffe(text)}
    kurz = {w for w in WORT_RE.findall(text or "") if len(w) < 4}  # Go, SQL, CI: nur bei genau gleicher Schreibweise
    out = []
    for i, f in enumerate(x for x in fakten or [] if str(x).strip()):
        treffer, gesehen = [], set()
        for w, st in begriffe(str(f)):
            passt = w in kurz if len(w) < 4 else any(_verwandt(st, a) for a in anz)
            if passt and st not in gesehen:
                gesehen.add(st)
                treffer.append(w)
        out.append({"text": str(f), "treffer": treffer, "_i": i})
    out.sort(key=lambda x: (-len(x["treffer"]), x["_i"]))
    return [{"text": x["text"], "treffer": x["treffer"]} for x in out]


def gespraech_daten(jid):
    s = stelle_fuer_gespraech(jid)
    if not s:
        return None
    u = unterlagen(jid) or {}
    b = bewerbung(jid) or {}
    sd = stamm()
    a = anzeige(jid, s)
    n = dateinamen(jid)["anschreiben"]
    vergleich = f'{a["text"]} {s.get("titel") or ""}'
    return {"stelle": s, "bewerbung": b, "anzeige": a, "notizen": gespraech(jid), "stempel": gespraech_stempel(jid),
            "mappe": (ordner(jid) / "stelle.json").exists(), "stand": u.get("stand") or "",
            "anschreiben": u.get("anschreiben") or {}, "formular": u.get("formular") or {},
            "anschreiben_pdf": f"/mappe/{jid}/pdf/{urllib.parse.quote(n)}" if (ordner(jid) / n).exists() else "",
            "fakten": passende_fakten(sd.get("fakten"), vergleich), "person": (sd.get("person") or {}).get("name") or "",
            "vorschlag": {"termin": termin_aus_stand(b.get("stand")),
                          "partner": [{"name": k.get("name"), "rolle": k.get("rolle") or ""}
                                      for k in [s.get("kontakt") or {}] if k.get("name")]}}


def _kurz(x, n):
    return str(x or "").strip()[:n]


def gespraech_speichern(jid, d):
    """Übernimmt nur bekannte Felder (mit Längengrenzen) und schreibt gespraech.json. Hat der tägliche Lauf seit dem
    Laden der Seite Fragen vorgeschlagen, bleiben sie erhalten. Rückgabe: (gespeicherte Notizen, Zahl ergänzter Vorschläge)."""
    t = d.get("termin") if isinstance(d.get("termin"), dict) else {}
    datum = _kurz(t.get("datum"), 10)
    uhrzeit = _kurz(t.get("uhrzeit"), 5)

    def zeilen(key, felder, pflicht):
        out = []
        for x in (d.get(key) if isinstance(d.get(key), list) else [])[:40]:
            if isinstance(x, dict):
                z = {k: _kurz(x.get(k), n) for k, n in felder.items()}
                if z[pflicht]:
                    out.append(z)
        return out
    g = {"termin": {"datum": datum if re.fullmatch(r"\d{4}-\d{2}-\d{2}", datum) else "",
                    "uhrzeit": uhrzeit if re.fullmatch(r"\d{2}:\d{2}", uhrzeit) else "", "ort": _kurz(t.get("ort"), 200)},
         "partner": zeilen("partner", {"name": 120, "rolle": 120, "notiz": 600}, "name"),
         "haken": zeilen("haken", {"haken": 300, "antwort": 2000, "quelle": 10}, "haken"),
         "fragen_an_firma": [_kurz(x, 400) for x in (d.get("fragen_an_firma") if isinstance(d.get("fragen_an_firma"), list)
                                                     else [])[:40] if _kurz(x, 400)],
         "wahrscheinliche_fragen": zeilen("wahrscheinliche_fragen", {"frage": 400, "notiz": 2000, "quelle": 10, "bezug": 300},
                                          "frage"),
         "nachher": _kurz(d.get("nachher"), 8000), "geaendert": time.strftime("%Y-%m-%d %H:%M")}
    ergaenzt = 0
    if gespraech_stempel(jid) != str(d.get("stempel") or ""):
        bekannt = {x["frage"] for x in g["wahrscheinliche_fragen"]}
        for x in gespraech(jid).get("wahrscheinliche_fragen") or []:
            if isinstance(x, dict) and x.get("quelle") == "ki" and _kurz(x.get("frage"), 400) not in bekannt | {""}:
                g["wahrscheinliche_fragen"].append({"frage": _kurz(x.get("frage"), 400), "notiz": _kurz(x.get("notiz"), 2000),
                                                    "quelle": "ki", "bezug": _kurz(x.get("bezug"), 300)})
                ergaenzt += 1
    schreib(ordner(jid) / "gespraech.json", g)
    return g, ergaenzt



# --------------------------------------------------------------------------- Web
def antwort(h, code, body, ctype="text/html; charset=utf-8", extra=None):
    if isinstance(body, str):
        body = body.encode()
    h.send_response(code)
    h.send_header("Content-Type", ctype)
    h.send_header("Content-Length", str(len(body)))
    for k, v in (extra or {}).items():
        h.send_header(k, v)
    h.end_headers()
    h.wfile.write(body)
    return True


def body_json(h):
    n = int(h.headers.get("Content-Length", 0) or 0)
    if n > MAX_BODY:
        raise ValueError("zu groß")
    return json.loads(h.rfile.read(n) or b"{}")


def starte_entwurf_hintergrund(jid, neu=True):
    d = ordner(jid)
    setze_status(jid, laeuft=True, start=time.strftime("%H:%M:%S"), fehler="")
    args = [venv_python(), str(HERE / "mappe.py"), "entwurf", jid] + (["--neu"] if neu else [])
    env = dict(os.environ, PYTHONUTF8="1")
    with open(d / "hintergrund.log", "w", encoding="utf-8") as lf:
        subprocess.Popen(args, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT, env=env, **hintergrund_kwargs())


def neue_id(firma, titel):
    base = re.sub(r"[^a-z0-9]+", "-", f"{firmenkurz(firma)}-{titel}".lower()
                  .translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))).strip("-")[:40] or "stelle"
    jid, i = base, 2
    while (BEW / jid).exists():
        jid, i = f"{base}-{i}", i + 1
    return jid


def handle(h):
    path = urllib.parse.urlparse(h.path).path.rstrip("/") or "/"
    meth = h.command
    try:
        if path == "/api/mappe/liste":
            return h._json(200, liste())
        if path == "/api/mappe/stammdaten":
            if meth == "POST":
                d = body_json(h)
                if not isinstance(d, dict) or "person" not in d or "berufserfahrung" not in d:
                    return h._json(400, {"fehler": "Stammdaten unvollständig"})
                fakten_ordnen(d, lies(STAMM))
                if STAMM.exists():
                    shutil.copy(STAMM, HERE / "stammdaten.vorher.json")
                schreib(STAMM, d)
                return h._json(200, {"ok": True})
            return h._json(200, stamm())
        if path == "/api/mappe/fakten":
            return h._json(200, fakten_stand())
        if path == "/api/mappe/neu" and meth == "POST":
            d = body_json(h)
            firma, titel = str(d.get("firma", "")).strip()[:120], str(d.get("titel", "")).strip()[:160]
            if not firma or not titel:
                return h._json(400, {"fehler": "Firma und Stelle angeben"})
            jid = neue_id(firma, titel)
            vorbereiten(jid, {"id": jid, "titel": titel, "firma": firma, "url": str(d.get("url", ""))[:500],
                              "anzeige_text": str(d.get("text", ""))[:30000], "anrede": d.get("anrede") or "",
                              "kontakt": {}, "adresse": "", "_quelle": "manuell"})
            starte_entwurf_hintergrund(jid)
            return h._json(200, {"id": jid})
        m = re.match(r"^/api/mappe/([a-z0-9-]+)(?:/(\w+))?$", path)
        if m:
            jid, aktion = m.group(1), m.group(2) or ""
            ordner(jid)
            if aktion == "" and meth == "GET":
                u0 = unterlagen(jid)
                if u0 is not None and jobradar_markierung(jid) == "beworben" and u0.get("stand") != "beworben":
                    u0["stand"] = "beworben"
                    schreib(ordner(jid) / "unterlagen.json", u0)
                return h._json(200, {"stelle": stelle(jid), "unterlagen": u0, "status": status(jid),
                                     "dateien": dateinamen(jid), "stamm": stamm()})
            if aktion == "speichern" and meth == "POST":
                d = body_json(h)
                if not isinstance(d, dict) or "anschreiben" not in d:
                    return h._json(400, {"fehler": "unterlagen unvollständig"})
                vorbereiten(jid)
                schreib(ordner(jid) / "unterlagen.json", d)
                hinweise = baue_pdfs(jid)
                return h._json(200, {"ok": True, "hinweise": hinweise, "pruefung": pruefe_unterlagen(d)})
            if aktion == "vorschau" and meth == "POST":
                d = body_json(h)
                u = d.get("unterlagen") or {}
                fn = lebenslauf_html if d.get("art") == "lebenslauf" else anschreiben_html
                return antwort(h, 200, fn(stamm(), u, basis="/mappe/", screen=True))
            if aktion == "entwurf" and meth == "POST":
                if status(jid).get("laeuft") and (ordner(jid) / "hintergrund.log").exists() and \
                        time.time() - (ordner(jid) / "hintergrund.log").stat().st_mtime < 900:
                    return h._json(409, {"fehler": "Entwurf läuft schon"})
                vorbereiten(jid)
                d = body_json(h)
                u = unterlagen(jid)
                if u is not None and d.get("notizen") is not None:
                    u["notizen"] = str(d["notizen"])[:4000]
                    schreib(ordner(jid) / "unterlagen.json", u)
                starte_entwurf_hintergrund(jid)
                return h._json(200, {"ok": True})
            if aktion == "gespraech":
                if meth == "POST":
                    d = body_json(h)
                    if not isinstance(d, dict) or not stelle_fuer_gespraech(jid):
                        return h._json(400, {"fehler": "Notizen unvollständig oder Bewerbung unbekannt"})
                    g, ergaenzt = gespraech_speichern(jid, d)
                    return h._json(200, {"ok": True, "notizen": g, "stempel": gespraech_stempel(jid), "ergaenzt": ergaenzt})
                daten = gespraech_daten(jid)
                return h._json(200, daten) if daten else h._json(404, {"fehler": "Diese Bewerbung kenne ich nicht."})
            return h._json(404, {"fehler": "unbekannt"})
        # Seiten
        if path in ("/mappe", "/mappe/index.html"):
            return antwort(h, 200, (VORL / "uebersicht.html").read_text(encoding="utf-8"))
        if path == "/mappe/stammdaten":
            return antwort(h, 200, (VORL / "stammdaten.html").read_text(encoding="utf-8"))
        typen = {"css": "text/css; charset=utf-8", "js": "text/javascript; charset=utf-8", "jpg": "image/jpeg",
                 "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "ttf": "font/ttf"}
        if path in ("/mappe/stil.css", "/mappe/editor.js", "/mappe/gespraech.js", "/mappe/ui.css", "/mappe/ui.js"):
            f = VORL / path.rsplit("/", 1)[1]
            return antwort(h, 200, f.read_bytes(), typen[f.suffix[1:]])
        m = re.match(r"^/mappe/fonts/([\w.-]+\.ttf)$", path)
        if m and (FONTS / m.group(1)).is_file():
            return antwort(h, 200, (FONTS / m.group(1)).read_bytes(), typen["ttf"])
        if re.match(r"^/mappe/foto\.\w+$", path):
            fd = foto_datei()
            if not fd:
                return antwort(h, 404, "kein Foto", "text/plain; charset=utf-8")
            return antwort(h, 200, fd.read_bytes(), typen[fd.suffix[1:].lower()])
        m = re.match(r"^/mappe/([a-z0-9-]+)/gespraech$", path)
        if m:
            ordner(m.group(1))
            return antwort(h, 200, (VORL / "gespraech.html").read_text(encoding="utf-8"))
        m = re.match(r"^/mappe/([a-z0-9-]+)(?:/(vorschau|pdf)/([^/]+))?$", path)
        if m:
            jid, art, datei = m.group(1), m.group(2), urllib.parse.unquote(m.group(3) or "")
            ordner(jid)
            if not art:
                return antwort(h, 200, (VORL / "editor.html").read_text(encoding="utf-8"))
            if art == "vorschau":
                sd, u = stamm(), unterlagen(jid) or {}
                if datei == "lebenslauf":
                    return antwort(h, 200, lebenslauf_html(sd, u, basis="/mappe/", screen=True))
                if datei == "anschreiben":
                    return antwort(h, 200, anschreiben_html(sd, u, basis="/mappe/", screen=True))
            if art == "pdf" and datei in dateinamen(jid).values():
                f = ordner(jid) / datei
                if f.exists():
                    disp = "inline" if "ansehen" in (urllib.parse.urlparse(h.path).query or "") else "attachment"
                    return antwort(h, 200, f.read_bytes(), "application/pdf",
                                   {"Content-Disposition": f'{disp}; filename="{datei}"'})
            return antwort(h, 404, "nicht gefunden", "text/plain; charset=utf-8")
    except ValueError as ex:
        return h._json(400, {"fehler": str(ex)})
    return False


def demo():
    """Legt die Beispiel-Mappe aus mappe/beispiel/ an (überschreibt nichts Eigenes) und baut die PDFs."""
    jid = "beispiel"
    d = ordner(jid)
    d.mkdir(parents=True, exist_ok=True)
    for f in ("stelle.json", "unterlagen.json"):
        if not (d / f).exists():
            shutil.copyfile(HERE / "beispiel" / f, d / f)
    return jid, baue_pdfs(jid)


# --------------------------------------------------------------------------- CLI
if __name__ == "__main__":
    utf8_ausgabe()
    einrichten()
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "entwurf" and len(a) > 1:
        r = entwurf(a[1], neu="--neu" in a)
        print("fertig", dateinamen(a[1]), "Hinweise:", r or "keine")
    elif a[0] == "vorbereiten" and len(a) > 1:
        vorbereiten(a[1])
        print("vorbereitet:", ordner(a[1]))
    elif a[0] == "pdf" and len(a) > 1:
        u0 = unterlagen(a[1]) or {}
        p0 = pruefe_unterlagen(u0) if u0 else ["keine unterlagen.json"]
        h0 = baue_pdfs(a[1])
        aus_warteschlange(a[1])
        setze_status(a[1], laeuft=False, fehler="", pruefung=p0)
        print("Prüfung:", p0 or "ok", "| Hinweise:", h0 or "keine", "|", dateinamen(a[1]))
    elif a[0] == "offen":
        print("\n".join(offen()) or "nichts offen")
    elif a[0] == "demo":
        jid, h0 = demo()
        print("Beispiel-Mappe:", ordner(jid), "| Hinweise:", h0 or "keine", "|", dateinamen(jid))
    elif a[0] == "liste":
        print(json.dumps(liste(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
