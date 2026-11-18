#!/usr/bin/env python3
"""Einrichtung: aus eigenen Unterlagen (Lebenslauf, alte Anschreiben, Zeugnisse) Stammdaten und Suche ableiten.

Ablauf im Browser unter http://localhost:8765/start
  1. Unterlagen hochladen. Text und Fotos werden sofort lokal ausgelesen (PDF, Word, OpenDocument, Text, Bild).
  2. Auswerten: Claude liest alles nach EINRICHTUNG.md und schreibt einen Vorschlag (data/einrichtung/vorschlag.json).
  3. Über dich: Vorschlag prüfen und in mappe/stammdaten.json übernehmen (Zeugnisse werden Anhänge).
  4. Suche: Rollen, Ort, Umkreis, Homeoffice, Gehalt, Ausschlüsse festlegen -> config.toml und profil.md.

Befehle:
  einrichtung.py auswerten   Schritt 2 im Vordergrund (sonst startet ihn der Server im Hintergrund)
  einrichtung.py lauf        ersten täglichen Lauf starten
Testbetrieb ohne KI-Kosten: Umgebungsvariable JOBRADAR_KI_ATTRAPPE=1 (nimmt tools/attrappe_einrichtung.json).
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import tomllib
import urllib.parse
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import gemeinsam  # noqa: E402
import kosten  # noqa: E402
from gemeinsam import DATA, MAPPE, finde_claude, hintergrund_kwargs, utf8_ausgabe, venv_python  # noqa: E402

EIN = DATA / "einrichtung"
ABLAGE, TEXTE, BILDER = EIN / "unterlagen", EIN / "text", EIN / "bilder"
INDEX, VORSCHLAG, STATUS = EIN / "dateien.json", EIN / "vorschlag.json", EIN / "status.json"
VORL = MAPPE / "vorlagen"
STAMM, STAMM_BEISPIEL = MAPPE / "stammdaten.json", MAPPE / "stammdaten.example.json"
CONFIG, CONFIG_BEISPIEL = ROOT / "config.toml", ROOT / "config.example.toml"
PROFIL, PROFIL_BEISPIEL = ROOT / "profil.md", ROOT / "profil.example.md"
ATTRAPPE = ROOT / "tools" / "attrappe_einrichtung.json"
ENDUNGEN = {".pdf", ".docx", ".odt", ".txt", ".md", ".jpg", ".jpeg", ".png", ".webp"}
BILDENDUNGEN = {".jpg", ".jpeg", ".png", ".webp"}
MAX_DATEI = 30 * 1024 * 1024
ARTEN = ("lebenslauf", "anschreiben", "zeugnis", "zertifikat", "foto", "sonstiges")


# --------------------------------------------------------------------------- kleine Helfer
def lies(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def schreib(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def lies_toml(p):
    try:
        with open(p, "rb") as fh:
            return tomllib.load(fh)
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        return None


def slug(s, laenge=40):
    s = str(s or "").lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:laenge] or "x"


def jetzt():
    return dt.datetime.now().isoformat(timespec="seconds")


def attrappe():
    return bool(os.environ.get("JOBRADAR_KI_ATTRAPPE"))


def status(**kw):
    st = lies(STATUS, {}) or {}
    if kw:
        st.update(kw)
        schreib(STATUS, st)
    return st


def index():
    return lies(INDEX, []) or []


# --------------------------------------------------------------------------- Bilder
def bildmasse(b):
    """(Breite, Höhe) für PNG und JPEG, sonst (0, 0)."""
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) > 24:
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            laenge = struct.unpack(">H", b[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + laenge
    return 0, 0


def png(breite, hoehe, kanaele, roh):
    """Rohe 8-Bit-Pixel (Grau oder RGB) als PNG – ohne Pillow."""
    zeile = breite * kanaele
    daten = b"".join(b"\x00" + roh[y * zeile:(y + 1) * zeile] for y in range(hoehe))

    def chunk(typ, d):
        return struct.pack(">I", len(d)) + typ + d + struct.pack(">I", zlib.crc32(typ + d) & 0xFFFFFFFF)

    kopf = struct.pack(">IIBBBBB", breite, hoehe, 8, 0 if kanaele == 1 else 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", kopf) + chunk(b"IDAT", zlib.compress(daten, 6)) + chunk(b"IEND", b"")


def passt_als_foto(w, h):
    return w >= 100 and h >= 100 and w * h >= 20000 and 0.55 <= w / h <= 1.8


def _kanaele(cs):
    cs = cs.get_object() if hasattr(cs, "get_object") else cs
    if isinstance(cs, list) and cs:
        art = str(cs[0])
        if art == "/ICCBased":
            return int(cs[1].get_object().get("/N", 3)), None
        if art == "/Indexed":
            basis, _ = _kanaele(cs[1])
            lk = cs[3].get_object()
            lk = getattr(lk, "original_bytes", None) or (lk.get_data() if hasattr(lk, "get_data") else bytes(lk))
            return 1, (basis, lk)
        return None, None
    return {"/DeviceRGB": 3, "/DeviceGray": 1, "/DeviceCMYK": 4}.get(str(cs)), None


def _bild_aus_xobjekt(x):
    """Bild-XObjekt -> (endung, bytes, w, h) oder None. JPEG unverändert, sonst PNG aus Rohpixeln."""
    w, h = int(x.get("/Width", 0)), int(x.get("/Height", 0))
    if not passt_als_foto(w, h):
        return None
    f = x.get("/Filter")
    filter_ = [str(a) for a in f] if isinstance(f, list) else ([str(f)] if f else [])
    if "/DCTDecode" in filter_:
        return "jpg", x.get_data(), w, h
    if set(filter_) - {"/FlateDecode"} or int(x.get("/BitsPerComponent", 8)) != 8:
        return None
    n, palette = _kanaele(x.get("/ColorSpace"))
    roh = x.get_data()
    if palette:
        nb, lk = palette
        if nb not in (1, 3) or len(roh) < w * h:
            return None
        roh = b"".join(lk[i * nb:(i + 1) * nb] for i in roh[:w * h])
        n = nb
    if n not in (1, 3, 4) or len(roh) < w * h * n:
        return None
    if n == 4:  # CMYK grob nach RGB
        rgb = bytearray(w * h * 3)
        for i in range(w * h):
            c, m, y, k = roh[i * 4:i * 4 + 4]
            rgb[i * 3:i * 3 + 3] = bytes((255 - min(255, c + k), 255 - min(255, m + k), 255 - min(255, y + k)))
        roh, n = bytes(rgb), 3
    return "png", png(w, h, n, roh[:w * h * n]), w, h


def _xobjekte(res, tiefe=0):
    if not res or tiefe > 3:
        return
    xo = res.get_object().get("/XObject")
    if not xo:
        return
    for ref in xo.get_object().values():
        x = ref.get_object()
        if x.get("/Subtype") == "/Image":
            yield ref, x
        elif x.get("/Subtype") == "/Form":
            yield from _xobjekte(x.get("/Resources"), tiefe + 1)


def pdf_auslesen(pfad, stamm):
    from pypdf import PdfReader
    r = PdfReader(str(pfad))
    text = "\n\n".join((p.extract_text() or "").strip() for p in r.pages)
    bilder, gesehen = [], set()
    for seite in r.pages[:3]:
        for ref, x in _xobjekte(seite.get("/Resources")):
            schluessel = getattr(ref, "idnum", id(x))
            if schluessel in gesehen or len(bilder) >= 4:
                continue
            gesehen.add(schluessel)
            try:
                b = _bild_aus_xobjekt(x)
            except Exception:  # noqa: BLE001 – ein seltsames Bild soll den Rest nicht aufhalten
                b = None
            if b:
                name = f"{stamm}-{len(bilder) + 1}.{b[0]}"
                (BILDER / name).write_bytes(b[1])
                bilder.append({"name": name, "w": b[2], "h": b[3]})
    return text, len(r.pages), bilder


def zip_auslesen(pfad, stamm, xml, absatz, medien):
    """Word (.docx) und OpenDocument (.odt): Text aus dem XML, Bilder aus dem Medienordner."""
    with zipfile.ZipFile(pfad) as z:
        roh = z.read(xml).decode("utf-8", errors="replace")
        roh = re.sub(absatz, "\n", roh)
        roh = re.sub(r"<w:tab/>|<text:tab/>", "\t", roh)
        text = html.unescape(re.sub(r"<[^>]+>", "", roh))
        bilder = []
        for n in z.namelist():
            if n.startswith(medien) and Path(n).suffix.lower() in (".jpg", ".jpeg", ".png") and len(bilder) < 4:
                b = z.read(n)
                w, h = bildmasse(b)
                if passt_als_foto(w, h):
                    name = f"{stamm}-{len(bilder) + 1}{Path(n).suffix.lower()}"
                    (BILDER / name).write_bytes(b)
                    bilder.append({"name": name, "w": w, "h": h})
    return re.sub(r"\n{3,}", "\n\n", text).strip(), bilder


def art_erkennen(name, text, ist_bild):
    if ist_bild:
        return "foto"
    n, t = name.lower(), (text or "")[:6000].lower()
    if re.search(r"lebenslauf|\bcv\b|resume|curriculum", n):
        return "lebenslauf"
    if re.search(r"zeugnis|referenz|beurteilung", n):
        return "zeugnis"
    if re.search(r"anschreiben|cover|motivation|bewerbung", n) and "lebenslauf" not in t[:300]:
        return "anschreiben"
    if re.search(r"zertifikat|certificate|bescheinigung|teilnahme", n):
        return "zertifikat"
    if re.search(r"lebenslauf|curriculum vitae|beruflicher werdegang", t):
        return "lebenslauf"
    if re.search(r"(arbeits|zwischen)zeugnis|wir bestätigen|verlässt unser unternehmen|scheidet .* aus", t):
        return "zeugnis"
    if re.search(r"sehr geehrte|liebe[rs]? .{2,40},|mit freundlichen grüßen|viele grüße", t) and len(t) < 5000:
        return "anschreiben"
    if re.search(r"zertifikat|certificate|hat erfolgreich teilgenommen", t):
        return "zertifikat"
    if re.search(r"berufserfahrung|ausbildung|kenntnisse|experience", t):
        return "lebenslauf"
    return "sonstiges"


def datei_aufnehmen(name, daten):
    name = Path(str(name or "datei")).name[:120]
    ext = Path(name).suffix.lower()
    if ext not in ENDUNGEN:
        raise ValueError(f"{ext or 'Diese Datei'} wird nicht unterstützt. Möglich: PDF, Word, OpenDocument, Text, JPG, PNG.")
    if len(daten) > MAX_DATEI:
        raise ValueError("Die Datei ist größer als 30 MB.")
    for d in (ABLAGE, TEXTE, BILDER):
        d.mkdir(parents=True, exist_ok=True)
    liste = index()
    nr = max([e.get("nr", 0) for e in liste], default=0) + 1
    stamm = f"{nr:02d}-{slug(Path(name).stem, 36)}"
    (ABLAGE / (stamm + ext)).write_bytes(daten)
    e = {"nr": nr, "id": stamm, "name": name, "datei": stamm + ext, "groesse": len(daten), "seiten": None,
         "zeichen": 0, "bilder": [], "hinweis": "", "hochgeladen": jetzt()}
    text, ist_bild = "", ext in BILDENDUNGEN
    try:
        if ext == ".pdf":
            text, e["seiten"], e["bilder"] = pdf_auslesen(ABLAGE / (stamm + ext), stamm)
        elif ext == ".docx":
            text, e["bilder"] = zip_auslesen(ABLAGE / (stamm + ext), stamm, "word/document.xml", r"</w:p>", "word/media/")
        elif ext == ".odt":
            text, e["bilder"] = zip_auslesen(ABLAGE / (stamm + ext), stamm, "content.xml", r"</text:(p|h)>", "Pictures/")
        elif ext in (".txt", ".md"):
            try:
                text = daten.decode("utf-8")
            except UnicodeDecodeError:
                text = daten.decode("cp1252", errors="replace")
        else:
            w, h = bildmasse(daten)
            (BILDER / (stamm + ext)).write_bytes(daten)
            e["bilder"] = [{"name": stamm + ext, "w": w, "h": h}]
    except Exception as ex:  # noqa: BLE001
        e["hinweis"] = f"Ließ sich nicht lesen ({type(ex).__name__}). Claude versucht es beim Auswerten direkt."
    if text.strip():
        (TEXTE / f"{stamm}.txt").write_text(text, encoding="utf-8")
        e["zeichen"] = len(text)
    elif not ist_bild and not e["hinweis"]:
        e["hinweis"] = "Kein Text gefunden, vermutlich ein Scan. Claude liest die Datei beim Auswerten direkt."
    e["art"] = art_erkennen(name, text, ist_bild)
    liste.append(e)
    schreib(INDEX, liste)
    return e


def datei_loeschen(did):
    liste = index()
    for e in [x for x in liste if x["id"] == did]:
        (ABLAGE / e["datei"]).unlink(missing_ok=True)
        (TEXTE / f"{e['id']}.txt").unlink(missing_ok=True)
        for b in e.get("bilder", []):
            (BILDER / b["name"]).unlink(missing_ok=True)
    schreib(INDEX, [x for x in liste if x["id"] != did])


def foto_kandidaten():
    out = []
    for e in index():
        for b in e.get("bilder", []):
            hochkant = 0.6 <= (b["w"] / b["h"] if b.get("h") else 0) <= 0.95
            punkte = (3 if e.get("art") in ("foto", "lebenslauf") else 0) + (2 if hochkant else 0) + min(2, b["w"] * b["h"] / 250000)
            out.append({"name": b["name"], "url": f"/start/bild/{urllib.parse.quote(b['name'])}", "w": b["w"], "h": b["h"],
                        "quelle": e["name"], "punkte": round(punkte, 2)})
    return sorted(out, key=lambda b: -b["punkte"])


# --------------------------------------------------------------------------- Stammdaten
def _ohne_foto(sd):
    sd = json.loads(json.dumps(sd or {}))
    (sd.get("person") or {}).pop("foto", None)
    sd.pop("_hinweis", None)
    return sd


def stammdaten():
    return lies(STAMM) or lies(STAMM_BEISPIEL, {}) or {}


def stamm_eigen():
    """Stehen schon eigene Daten drin (nicht nur das Beispiel)? Das Foto zählt nicht."""
    return STAMM.exists() and _ohne_foto(lies(STAMM)) != _ohne_foto(lies(STAMM_BEISPIEL))


def foto_aktuell():
    f = (stammdaten().get("person") or {}).get("foto") or ""
    p = MAPPE / f if f else None
    if not p or not p.is_file() or f.startswith("vorlagen/"):
        return None
    return f"/mappe/foto{p.suffix.lower()}?v={int(p.stat().st_mtime)}"


def foto_speichern(daten):
    sd = stammdaten()
    sd.setdefault("person", {})
    if daten:
        for alt in MAPPE.glob("foto.*"):
            alt.unlink()
        endung = ".png" if daten[:4] == b"\x89PNG" else ".jpg"
        (MAPPE / f"foto{endung}").write_bytes(daten)
        sd["person"]["foto"] = f"foto{endung}"
    else:
        sd["person"]["foto"] = ""
    schreib(STAMM, sd)


def _eintraege(xs, praefix):
    out, ids = [], set()
    for x in xs or []:
        if not isinstance(x, dict):
            continue
        x = {"id": "", "zeit": "", "titel": "", "firma": "", "text": "", **{k: str(v or "") for k, v in x.items()}}
        i = slug(x["id"] or f"{praefix}-{x['firma'] or x['titel']}", 30)
        while i in ids:
            i += "-2"
        ids.add(i)
        x["id"] = i
        out.append(x)
    return out


def vorschlag_pruefen(v):
    if not isinstance(v, dict) or not isinstance(v.get("stammdaten"), dict):
        raise ValueError("Vorschlag ohne Stammdaten")
    sd = v["stammdaten"]
    if not isinstance(sd.get("person"), dict) or not (sd["person"].get("name") or "").strip():
        raise ValueError("Vorschlag ohne Namen")
    for k, p in (("berufserfahrung", "job"), ("ausbildung", "ausb"), ("weiterbildungen", "wb"), ("ehrenamt", "ehr")):
        sd[k] = _eintraege(sd.get(k), p)
    sd["skills"] = [[str(a), str(b)] for a, b in (r for r in sd.get("skills") or [] if isinstance(r, list) and len(r) == 2)]
    sd["hobbys"] = [[str(a), str(b)] for a, b in (r for r in sd.get("hobbys") or [] if isinstance(r, list) and len(r) == 2)]
    if isinstance(sd.get("sprachen"), list):
        sd["sprachen"] = "\n".join(map(str, sd["sprachen"]))
    sd["fakten"] = [f for f in sd.get("fakten") or [] if (f.get("text") if isinstance(f, dict) else str(f)).strip()]
    s = v.setdefault("suche", {})
    s["rollen"] = [r if isinstance(r, dict) else {"begriff": str(r)} for r in s.get("rollen") or []]
    s["rollen"] = [r for r in s["rollen"] if str(r.get("begriff", "")).strip()]
    for k in ("stichworte", "ausschluesse", "stufen", "sprachen", "wunschorte"):
        s[k] = [str(x) for x in s.get(k) or [] if str(x).strip()]
    s["ausschluesse"] = ausschluesse_kuerzen(s["ausschluesse"])
    v["ton"] = [str(x) for x in v.get("ton") or [] if str(x).strip()]
    v["fragen"] = [str(x) for x in v.get("fragen") or [] if str(x).strip()]
    return v


def ausschluesse_kuerzen(xs):
    """Ausschlüsse greifen auf Stellentitel. „Frontend-Entwicklung“ oder „Werkstudent und Praktikum“ träfen dort nie,
    deshalb: Aufzählungen trennen und Bindestrich-Zusätze kappen („SAP-Beratung“ -> „SAP“)."""
    out = []
    for x in xs:
        for teil in re.split(r"\s+(?:und|oder)\s+|[,/;]", str(x)):
            teil = teil.strip()
            teil = re.sub(r"-(entwicklung|beratung|systeme?|bereich|stellen?|positionen?|rollen?|themen|branche|umfeld|jobs?)$", "",
                          teil, flags=re.I)
            if teil and teil.lower() not in (o.lower() for o in out):
                out.append(teil)
    return out


def zeugnisse_als_anhaenge():
    out = []
    for e in index():
        if e.get("art") in ("zeugnis", "zertifikat") and e["datei"].endswith(".pdf"):
            ziel = MAPPE / "anhaenge" / f"{slug(Path(e['name']).stem)}.pdf"
            ziel.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ABLAGE / e["datei"], ziel)
            titel = re.sub(r"[_-]+", " ", Path(e["name"]).stem).strip()
            out.append({"id": slug(titel, 30), "titel": titel[:80], "datei": f"anhaenge/{ziel.name}", "standard": e["art"] == "zeugnis"})
    return out


def stammdaten_uebernehmen(auswahl):
    v = vorschlag_pruefen(lies(VORSCHLAG))
    neu, alt, eigen = v["stammdaten"], stammdaten(), stamm_eigen()
    person = {k: "" for k in ("name", "adresse", "email", "telefon", "ort", "foto", "untertitel")}
    person.update({k: str(x or "") for k, x in neu["person"].items()})
    foto = (alt.get("person") or {}).get("foto") or ""
    person["foto"] = "" if foto.startswith("vorlagen/") else foto
    fakten = auswahl.get("fakten") if isinstance(auswahl.get("fakten"), list) else neu["fakten"]
    regeln = auswahl.get("schreibregeln") if isinstance(auswahl.get("schreibregeln"), list) \
        else list(neu.get("schreibregeln") or []) + v["ton"]
    anh = list(alt.get("anhaenge") or []) if eigen else []
    for a in zeugnisse_als_anhaenge():
        if a["datei"] not in {x.get("datei") for x in anh}:
            anh.append(a)
    sd = {"person": person, "berufserfahrung": neu["berufserfahrung"], "ausbildung": neu["ausbildung"],
          "skills": neu["skills"][:6], "weiterbildungen": neu["weiterbildungen"], "sprachen": neu.get("sprachen") or "",
          "ehrenamt": neu["ehrenamt"], "hobbys": neu["hobbys"], "anhaenge": anh, "fakten": fakten,
          "schreibregeln": regeln, "verbotene_formulierungen": list(alt.get("verbotene_formulierungen") or []) if eigen else []}
    if STAMM.exists() and eigen:
        shutil.copyfile(STAMM, MAPPE / "stammdaten.vorher.json")
    schreib(STAMM, sd)
    status(stammdaten_uebernommen=jetzt())
    return sd


# --------------------------------------------------------------------------- Suche -> config.toml + profil.md
STANDARD = {"rollen": [], "stichworte": [], "ort": "", "umkreis_km": 30, "remote_bundesweit": True, "wunschorte": [],
            "homeoffice": "hybrid", "buerotage_max": 2, "gehalt_wunsch": None, "gehalt_min": None,
            "stufen": ["mid", "senior"], "sprachen": ["deutsch", "englisch"], "vollzeit": True, "teilzeit": False,
            "festanstellung": True, "ausschluesse": [],
            "quellen": {"arbeitsagentur": True, "indeed": True, "linkedin": True, "arbeitnow": True}}
HOMEOFFICE = {"egal": "egal, auch vor Ort", "hybrid": "hybrid", "ueberwiegend": "überwiegend remote", "nur_remote": "nur remote"}
STUFEN = {"junior": "Junior", "mid": "mit Berufserfahrung", "senior": "Senior", "lead": "Leitung / Lead"}
GRUND_AUSSCHLUSS = ("ausbildung|azubi|auszubildende|praktik|werkstudent|working student|intern\\b|internship|minijob|aushilfe|"
                    "duales studium|trainee|bachelorand|masterand|abschlussarbeit|umschulung")


def config_eigen():
    return CONFIG.exists() and lies_toml(CONFIG) != lies_toml(CONFIG_BEISPIEL)


def formular():
    """Was die Suchmaske anzeigt: gespeicherte Einrichtung, sonst der KI-Vorschlag, sonst die bisherige config.toml."""
    cfg = lies_toml(CONFIG) or {}
    if (cfg.get("einrichtung") or {}).get("rollen"):
        f = {**STANDARD, **cfg["einrichtung"]}
        f["quellen"] = {**STANDARD["quellen"], **(f.get("quellen") or {})}
        return f
    f = json.loads(json.dumps(STANDARD))
    s = (lies(VORSCHLAG) or {}).get("suche") or {}
    if s:
        f["rollen"] = [r["begriff"] if isinstance(r, dict) else str(r) for r in s.get("rollen") or []][:12]
        for k in ("stichworte", "ausschluesse", "wunschorte"):
            f[k] = list(s.get(k) or [])
        for k in ("ort", "umkreis_km", "homeoffice", "buerotage_max", "gehalt_wunsch", "gehalt_min"):
            if s.get(k) not in (None, ""):
                f[k] = s[k]
        for k in ("stufen", "sprachen"):
            if s.get(k):
                f[k] = list(s[k])
    elif config_eigen():
        aa = cfg.get("arbeitsagentur") or {}
        f.update(rollen=list(aa.get("begriffe") or []), ort=aa.get("ort", ""), umkreis_km=aa.get("umkreis_km", 30))
    if not f["ort"]:
        f["ort"] = (stammdaten().get("person") or {}).get("ort", "") if stamm_eigen() else ""
    return f


def _muster(woerter):
    teile = [r"[\s-]*".join(re.escape(w) for w in str(x).lower().split()) for x in woerter if str(x).strip()]
    return "|".join(dict.fromkeys(teile))


def _toml_wert(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if v is None:
        return '""'
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{_toml_schluessel(k)} = {_toml_wert(x)}" for k, x in v.items() if x is not None) + " }"
    if isinstance(v, list):
        if any(isinstance(x, dict) for x in v):
            return "[\n" + "".join(f"  {_toml_wert(x)},\n" for x in v) + "]"
        return "[" + ", ".join(_toml_wert(x) for x in v) + "]"
    s = str(v)
    if "'" not in s and "\n" not in s and "\\" in s:
        return f"'{s}'"  # Literal-String: reguläre Ausdrücke ohne doppelte Backslashes
    return json.dumps(s, ensure_ascii=False)


def _toml_schluessel(k):
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else json.dumps(k, ensure_ascii=False)


KOMMENTARE = {
    "server": "Port des lokalen Servers (alternativ Umgebungsvariable JOBRADAR_PORT)",
    "werkzeuge": "chrome leer = automatisch suchen (Chrome, Chromium, Edge)",
    "ki": "Modell für Entwürfe und Einrichtung; budget_monat_usd färbt den Kostenzähler, max_usd_je_aufruf deckelt jeden Aufruf",
    "suche": "Wunschorte, Vorsortierung, Zeitraum",
    "arbeitsagentur": "Bundesagentur für Arbeit (offizielle Jobbörse)",
    "jobspy": "Indeed + LinkedIn über python-jobspy; jeder Begriff läuft auf jedem Lauf",
    "arbeitnow": "Arbeitnow (Remote- und Englisch-lastige Startups)",
    "filter": "Titel und Firmen, die nie passen (reguläre Ausdrücke, Groß-/Kleinschreibung egal)",
    "einrichtung": "Deine Antworten aus der Einrichtung (/start). Von dort aus ändern, dann passt alles zusammen.",
}


def toml_text(cfg):
    port = (cfg.get("server") or {}).get("port", 8765)
    zeilen = ["# Jobradar – Einstellungen",
              f"# Zuletzt von der Einrichtung geschrieben am {dt.datetime.now():%d.%m.%Y %H:%M}. Die vorige Fassung liegt in config.vorher.toml.",
              f"# Bequemer ändern: http://localhost:{port}/start (Schritt „Suche“). Vorlage mit allen Erklärungen: config.example.toml", ""]
    reihenfolge = ["server", "werkzeuge", "ki", "suche", "arbeitsagentur", "jobspy", "arbeitnow", "filter"]
    tabellen = [k for k in reihenfolge if isinstance(cfg.get(k), dict)] + \
        [k for k, v in cfg.items() if isinstance(v, dict) and k not in reihenfolge and k != "einrichtung"]
    if isinstance(cfg.get("einrichtung"), dict):
        tabellen.append("einrichtung")
    for k in tabellen:
        if k in KOMMENTARE:
            zeilen.append(f"# {KOMMENTARE[k]}")
        zeilen.append(f"[{_toml_schluessel(k)}]")
        zeilen += [f"{_toml_schluessel(a)} = {_toml_wert(b)}" for a, b in cfg[k].items() if b is not None]
        zeilen.append("")
    for k, v in cfg.items():
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            zeilen.append("# Vorsortierung: Muster im Titel und Anfang der Beschreibung -> Punkte" if k == "gewichte" else "")
            for x in v:
                zeilen.append(f"[[{_toml_schluessel(k)}]]")
                zeilen += [f"{_toml_schluessel(a)} = {_toml_wert(b)}" for a, b in x.items()]
            zeilen.append("")
    return "\n".join(zeilen)


def formular_pruefen(f):
    f = {**STANDARD, **{k: v for k, v in (f or {}).items() if k in STANDARD}}
    f["quellen"] = {k: bool((f.get("quellen") or {}).get(k, True)) for k in STANDARD["quellen"]}
    for k in ("rollen", "stichworte", "wunschorte", "ausschluesse", "stufen", "sprachen"):
        f[k] = list(dict.fromkeys(str(x).strip()[:80] for x in f.get(k) or [] if str(x).strip()))[:40]
    f["ort"] = str(f.get("ort") or "").strip()[:80]
    f["homeoffice"] = f["homeoffice"] if f["homeoffice"] in HOMEOFFICE else "hybrid"
    f["umkreis_km"] = max(0, min(200, int(f.get("umkreis_km") or 0)))
    f["buerotage_max"] = max(0, min(5, int(f.get("buerotage_max") or 0)))
    for k in ("gehalt_wunsch", "gehalt_min"):
        try:
            f[k] = int(f[k]) if f.get(k) not in (None, "") else None
        except (TypeError, ValueError):
            f[k] = None
    for k in ("remote_bundesweit", "vollzeit", "teilzeit", "festanstellung"):
        f[k] = bool(f.get(k))
    if not f["rollen"]:
        raise ValueError("Bitte mindestens eine Rolle angeben, nach der gesucht werden soll.")
    if not f["ort"] and f["homeoffice"] != "nur_remote":
        raise ValueError("Bitte einen Ort angeben (oder „nur remote“ wählen).")
    if not any(f["quellen"].values()):
        raise ValueError("Bitte mindestens eine Quelle einschalten.")
    return f


def config_bauen(f):
    cfg = lies_toml(CONFIG) or lies_toml(CONFIG_BEISPIEL) or {}
    q, remote = f["quellen"], f["homeoffice"] in ("ueberwiegend", "nur_remote") or f["remote_bundesweit"]
    nur_remote = f["homeoffice"] == "nur_remote"
    cfg.setdefault("ki", {}).setdefault("budget_monat_usd", 0)
    cfg["arbeitsagentur"] = {**(cfg.get("arbeitsagentur") or {}), "aktiv": q["arbeitsagentur"],
                             "ort": "" if nur_remote else f["ort"], "umkreis_km": f["umkreis_km"],
                             "auch_homeoffice": remote, "begriffe": f["rollen"]}
    laeufe = []
    if q["indeed"] and not nur_remote:
        laeufe.append({"seite": "indeed", "ort": f["ort"], "extra": {"country_indeed": "germany", "distance": f["umkreis_km"]}})
    if q["indeed"] and remote:
        laeufe.append({"seite": "indeed", "ort": "Deutschland", "extra": {"country_indeed": "germany", "is_remote": True}})
    if q["linkedin"] and not nur_remote:
        laeufe.append({"seite": "linkedin", "ort": f"{f['ort']}, Germany", "extra": {}})
    if q["linkedin"] and remote:
        laeufe.append({"seite": "linkedin", "ort": "Germany", "extra": {"is_remote": True}})
    cfg["jobspy"] = {**(cfg.get("jobspy") or {}), "aktiv": bool(laeufe), "begriffe": f["rollen"], "laeufe": laeufe}
    cfg["arbeitnow"] = {**(cfg.get("arbeitnow") or {}), "aktiv": q["arbeitnow"]}
    orte = [o for o in [f["ort"], *f["wunschorte"]] if o]
    cfg["suche"] = {**(cfg.get("suche") or {}), "wunschorte": _muster(orte) or "deutschland",
                    "englisch_abzug": 0 if "englisch" in f["sprachen"] else 4}
    aus = [GRUND_AUSSCHLUSS]
    if "junior" not in f["stufen"]:
        aus.append("junior|berufseinstieg|ohne berufserfahrung|quereinst")
    if f["ausschluesse"]:  # nur ganze Wörter: „Java“ soll „JavaScript“ nicht treffen
        aus.append(f"(?:{_muster(f['ausschluesse'])})\\b")
    filt = cfg.get("filter") or {}
    firma = filt.get("ausschluss_firma", "")
    if firma == (lies_toml(CONFIG_BEISPIEL) or {}).get("filter", {}).get("ausschluss_firma"):
        firma = ""
    if f["festanstellung"] and "zeitarbeit" not in firma:
        firma = "|".join(x for x in (firma, "zeitarbeit|personaldienst|personalservice|personalvermittlung") if x)
    cfg["filter"] = {**filt, "ausschluss_titel": "\\b(" + "|".join(aus) + ")", "ausschluss_firma": firma or "(?!x)x"}
    gew = [{"muster": _muster(f["rollen"]), "punkte": 5}]
    if f["stichworte"]:
        gew.append({"muster": _muster(f["stichworte"]), "punkte": 3})
    if {"senior", "lead"} & set(f["stufen"]):
        gew.append({"muster": "senior|lead|staff|principal|leitung|head of", "punkte": 1})
    if "junior" not in f["stufen"]:
        gew.append({"muster": "junior", "punkte": -3})
    if f["homeoffice"] != "egal":
        gew.append({"muster": "remote|homeoffice|home-office|mobiles arbeiten|ortsunabhängig", "punkte": 2})
    if not f["teilzeit"]:
        gew.append({"muster": "teilzeit|part[\\s-]?time", "punkte": -2})
    gew.append({"muster": "befristet", "punkte": -1})
    cfg["gewichte"] = gew
    cfg["einrichtung"] = {**f, "gespeichert": jetzt()}
    return cfg


def _abschnitt(md, titel):
    m = re.search(rf"^## {re.escape(titel)}.*?\n(.*?)(?=^## |\Z)", md or "", re.S | re.M)
    return m.group(1).strip() if m else ""


def profil_text(f):
    v = lies(VORSCHLAG) or {}
    p, sd = v.get("profil") or {}, stammdaten()
    alt = PROFIL.read_text(encoding="utf-8") if PROFIL.exists() else ""
    eigenes_profil = alt and alt != (PROFIL_BEISPIEL.read_text(encoding="utf-8") if PROFIL_BEISPIEL.exists() else "")
    name = (sd.get("person") or {}).get("name") or "dich"
    tage = f"{f['buerotage_max']} Bürotag{'' if f['buerotage_max'] == 1 else 'e'}"
    ho = {"egal": f"{f['ort']} oder Umgebung, Präsenz egal", "hybrid": f"{f['ort']} + {f['umkreis_km']} km, hybrid mit höchstens {tage} pro Woche",
          "ueberwiegend": f"überwiegend remote, {f['ort']} + {f['umkreis_km']} km mit höchstens {tage} pro Woche",
          "nur_remote": "nur remote (Deutschland)"}[f["homeoffice"]]
    if f["remote_bundesweit"] and f["homeoffice"] != "nur_remote":
        ho += ", oder remote aus ganz Deutschland"
    if f["wunschorte"]:
        ho += "; ebenfalls gern: " + ", ".join(f["wunschorte"])
    sprachen = {"deutsch": "Deutsch", "englisch": "Englisch"}
    gehalt = "nicht festgelegt"
    if f["gehalt_wunsch"] or f["gehalt_min"]:
        gehalt = ", ".join(x for x in (f"Wunsch {f['gehalt_wunsch']} k" if f["gehalt_wunsch"] else "",
                                         f"Minimum {f['gehalt_min']} k" if f["gehalt_min"] else "") if x)
    keine = list(f["ausschluesse"]) + ([] if "junior" in f["stufen"] else ["Junior-Stellen"])
    zeilen = [f"# Suchprofil: {name}", "",
              f"Von der Einrichtung am {dt.date.today():%d.%m.%Y} geschrieben. Ändern ausdrücklich erwünscht: Je ehrlicher und",
              "konkreter, desto besser die Bewertung. Die harten Kriterien kommen aus der Einrichtung (/start, Schritt „Suche“).", "",
              "## Wer"]
    zeilen += [f"- {x}" for x in p.get("wer") or []] or [f"- Wohnt in {f['ort'] or (sd.get('person') or {}).get('ort', '?')}."]
    zeilen += ["", "## Was passt (absteigend)"]
    zeilen += [f"{i}. {x}" for i, x in enumerate(p.get("was_passt") or f["rollen"], 1)]
    zeilen += ["", "## Formale Fakten (für den Abgleich mit „Das bringen Sie mit“)"]
    zeilen += [f"- {x}" for x in p.get("formale_fakten") or []]
    zeilen += ["- Weitere belegte Fakten: `mappe/stammdaten.json` → `fakten`.", "", "## Harte Kriterien",
               f"- Ort: {ho}.",
               f"- Stufe: {', '.join(STUFEN[s] for s in f['stufen'] if s in STUFEN) or 'egal'}.",
               f"- Sprache der Stelle: {' oder '.join(sprachen[s] for s in f['sprachen'] if s in sprachen) or 'egal'}.",
               f"- Gehalt: {gehalt}.",
               f"- Umfang: {' oder '.join(x for x, an in (('Vollzeit', f['vollzeit']), ('Teilzeit', f['teilzeit'])) if an) or 'egal'}."]
    if f["festanstellung"]:
        zeilen.append("- Festanstellung. Keine Zeitarbeit, keine Agenturen, die nur weitervermitteln.")
    if keine:
        zeilen.append(f"- Keine: {', '.join(keine)}.")
    zeilen += ["", "## Quellenregel",
               "Jede empfohlene Stelle wird an der Quelle geprüft (Karriereseite/ATS des Arbeitgebers, Datum, Impressum).",
               "Aggregatoren nur als Hinweis. Tote oder zweifelhafte Anzeigen nicht empfehlen.", "",
               "## Schon beworben / bekannt (nicht erneut vorschlagen)",
               (_abschnitt(alt, "Schon beworben") if eigenes_profil else "") or "- noch nichts", ""]
    return "\n".join(zeilen), eigenes_profil


def suche_speichern(f):
    f = formular_pruefen(f)
    cfg = config_bauen(f)
    text = toml_text(cfg)
    tomllib.loads(text)  # wirft, bevor etwas Kaputtes auf der Platte landet
    if CONFIG.exists():
        shutil.copyfile(CONFIG, ROOT / "config.vorher.toml")
    CONFIG.write_text(text, encoding="utf-8")
    gemeinsam._CONFIG = None
    ptext, eigen = profil_text(f)
    if PROFIL.exists() and eigen:
        shutil.copyfile(PROFIL, ROOT / "profil.vorher.md")
    PROFIL.write_text(ptext, encoding="utf-8")
    status(suche_gespeichert=jetzt())
    return f


# --------------------------------------------------------------------------- KI im Hintergrund
AUFTRAG = ("Lies EINRICHTUNG.md vollständig und befolge sie. Die Unterlagen der Person sind in data/einrichtung/dateien.json "
           "aufgelistet (ausgelesene Texte in data/einrichtung/text/, Originale in data/einrichtung/unterlagen/). "
           "Schreibe ausschließlich data/einrichtung/vorschlag.json. Antworte am Ende mit einem Satz.")


def auswerten():
    status(laeuft=True, start=jetzt(), fehler="", fertig=False, usd=None)
    t0 = time.time()
    try:
        if attrappe():
            time.sleep(4)
            shutil.copyfile(ATTRAPPE, VORSCHLAG)
            e = kosten.erfassen("einrichtung", {"total_cost_usd": 0.87, "duration_ms": 4000,
                                                "usage": {"input_tokens": 38500, "output_tokens": 5200}}, {"attrappe": True})
            usd = e["usd"]
        else:
            alt = VORSCHLAG.read_text(encoding="utf-8") if VORSCHLAG.exists() else None
            VORSCHLAG.unlink(missing_ok=True)
            max_usd = float(gemeinsam.config().get("ki", {}).get("max_usd_einrichtung", 3) or 3)
            try:
                a = kosten.ki_aufruf(AUFTRAG, "einrichtung", log=EIN / "auswerten.log", timeout=1200, max_usd=max_usd,
                                     tools=("Read", "Write", "Glob", "Grep"))
            finally:
                if not VORSCHLAG.exists() and alt:
                    VORSCHLAG.write_text(alt, encoding="utf-8")
            usd = round(float(a.get("total_cost_usd", 0) or 0), 2)
        v = vorschlag_pruefen(lies(VORSCHLAG))
        schreib(VORSCHLAG, v)
        status(laeuft=False, fertig=True, ende=jetzt(), usd=usd, sek=round(time.time() - t0))
    except Exception as ex:  # noqa: BLE001
        status(laeuft=False, fertig=False, fehler=str(ex)[:400], ende=jetzt())
        raise


def erster_lauf():
    status(lauf={"laeuft": True, "start": jetzt()})
    try:
        if attrappe():
            time.sleep(3)
            kosten.erfassen("tageslauf", {"total_cost_usd": 1.12, "duration_ms": 3000,
                                          "usage": {"input_tokens": 120000, "output_tokens": 9000}}, {"attrappe": True})
        else:
            import taeglich
            taeglich.lauf(log=DATA / "erster_lauf.log")
        status(lauf={"laeuft": False, "ende": jetzt()})
    except Exception as ex:  # noqa: BLE001
        status(lauf={"laeuft": False, "ende": jetzt(), "fehler": str(ex)[:400]})
        raise


def hintergrund(befehl):
    EIN.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1")
    with open(EIN / f"{befehl}.hintergrund.log", "w", encoding="utf-8") as lf:
        subprocess.Popen([venv_python(), str(ROOT / "einrichtung.py"), befehl], cwd=ROOT, stdout=lf,
                         stderr=subprocess.STDOUT, env=env, **hintergrund_kwargs())


def laeuft_noch(st, grenze=1500):
    if not st.get("laeuft"):
        return False
    try:
        return (dt.datetime.now() - dt.datetime.fromisoformat(st["start"])).total_seconds() < grenze
    except (KeyError, ValueError):
        return False


def _ki_info():
    k = gemeinsam.ki()
    return {"zugang": k["zugang"], "umfang": k["umfang"], "modell": k["modell"], "api_key": k["api_key_gesetzt"]}


def zustand():
    st = status()
    if st.get("laeuft") and not laeuft_noch(st):
        st = status(laeuft=False, fehler="Die Auswertung wurde unterbrochen. Bitte noch einmal starten.")
    if (st.get("lauf") or {}).get("laeuft") and not laeuft_noch(st["lauf"], 4000):
        st = status(lauf={"laeuft": False, "fehler": "Der Lauf wurde unterbrochen. Protokoll: data/erster_lauf.log"})
    v = lies(VORSCHLAG)
    vs = (v or {}).get("suche") or {}
    return {"dateien": index(), "fotos": foto_kandidaten(), "foto_aktuell": foto_aktuell(), "status": st, "vorschlag": v,
            "formular": formular(), "vorschlaege": {"rollen": vs.get("rollen") or [], "stichworte": vs.get("stichworte") or []},
            "stand": {"stammdaten_eigen": stamm_eigen(), "stammdaten_uebernommen": st.get("stammdaten_uebernommen"),
                      "suche_gespeichert": bool((lies_toml(CONFIG) or {}).get("einrichtung", {}).get("rollen")),
                      "profil_vorhanden": PROFIL.exists()},
            "ki": {"claude": bool(finde_claude()) or attrappe(), "attrappe": attrappe(), **_ki_info(),
                   "max_usd": float(gemeinsam.config().get("ki", {}).get("max_usd_einrichtung", 3) or 3)}}


# --------------------------------------------------------------------------- Web
def _antwort(h, code, body, ctype):
    if isinstance(body, str):
        body = body.encode()
    h.send_response(code)
    h.send_header("Content-Type", ctype)
    h.send_header("Content-Length", str(len(body)))
    h.end_headers()
    h.wfile.write(body)
    return True


def _body(h, grenze=1_000_000):
    n = int(h.headers.get("Content-Length", 0) or 0)
    if n > grenze:
        raise ValueError("zu groß")
    return h.rfile.read(n)


def handle(h):
    pfad = urllib.parse.urlparse(h.path).path.rstrip("/") or "/"
    post = h.command == "POST"
    try:
        if pfad == "/api/kosten":
            return h._json(200, kosten.uebersicht())
        if pfad == "/start" and not post:
            return _antwort(h, 200, (VORL / "einrichtung.html").read_text(encoding="utf-8"), "text/html; charset=utf-8")
        if pfad == "/start/einrichtung.js":
            return _antwort(h, 200, (VORL / "einrichtung.js").read_bytes(), "text/javascript; charset=utf-8")
        m = re.match(r"^/start/bild/([\w.-]+)$", pfad)
        if m and (BILDER / m.group(1)).is_file():
            typ = {".png": "image/png", ".webp": "image/webp"}.get(Path(m.group(1)).suffix.lower(), "image/jpeg")
            return _antwort(h, 200, (BILDER / m.group(1)).read_bytes(), typ)
        if pfad == "/api/einrichtung" and not post:
            return h._json(200, zustand())
        if not post or not pfad.startswith("/api/einrichtung/"):
            return False
        aktion = pfad[len("/api/einrichtung/"):]
        if aktion == "datei":
            name = urllib.parse.unquote(h.headers.get("X-Dateiname", "datei"))
            return h._json(200, datei_aufnehmen(name, _body(h, MAX_DATEI)))
        m = re.match(r"^datei/([\w-]+)/(art|loeschen)$", aktion)
        if m:
            if m.group(2) == "loeschen":
                datei_loeschen(m.group(1))
            else:
                art = json.loads(_body(h) or b"{}").get("art")
                if art not in ARTEN:
                    raise ValueError("unbekannte Art")
                schreib(INDEX, [dict(e, art=art) if e["id"] == m.group(1) else e for e in index()])
            return h._json(200, {"ok": True})
        if aktion == "foto":
            foto_speichern(_body(h, 10_000_000))
            return h._json(200, {"ok": True, "foto": foto_aktuell()})
        if aktion == "auswerten":
            if laeuft_noch(status()):
                return h._json(409, {"fehler": "Die Auswertung läuft schon."})
            if not index():
                raise ValueError("Bitte zuerst Unterlagen hochladen.")
            if gemeinsam.ki()["zugang"] == "aus" and not attrappe():
                raise ValueError("Die KI ist ausgeschaltet ([ki] zugang = \"aus\"). Trag deine Daten unter Stammdaten selbst ein.")
            if not (finde_claude() or attrappe()):
                raise ValueError("Claude Code ist nicht installiert. Siehe docs/HANDBUCH.md, Abschnitt „Claude verbinden“.")
            status(laeuft=True, start=jetzt(), fehler="", fertig=False)
            hintergrund("auswerten")
            return h._json(200, {"ok": True})
        if aktion == "stammdaten":
            sd = stammdaten_uebernehmen(json.loads(_body(h) or b"{}"))
            return h._json(200, {"ok": True, "name": sd["person"]["name"]})
        if aktion == "suche":
            return h._json(200, {"ok": True, "formular": suche_speichern(json.loads(_body(h) or b"{}"))})
        if aktion == "lauf":
            if laeuft_noch(status().get("lauf") or {}):
                return h._json(409, {"fehler": "Der Lauf läuft schon."})
            if not (finde_claude() or attrappe() or gemeinsam.ki()["zugang"] == "aus"):
                raise ValueError("Claude Code ist nicht installiert. Siehe docs/HANDBUCH.md, Abschnitt „Claude verbinden“.")
            status(lauf={"laeuft": True, "start": jetzt()})
            hintergrund("lauf")
            return h._json(200, {"ok": True})
        return h._json(404, {"fehler": "unbekannt"})
    except (ValueError, tomllib.TOMLDecodeError) as ex:
        return h._json(400, {"fehler": str(ex)})


if __name__ == "__main__":
    utf8_ausgabe()
    gemeinsam.einrichten()
    a = sys.argv[1:]
    if a[:1] == ["auswerten"]:
        auswerten()
        print("Vorschlag:", VORSCHLAG)
    elif a[:1] == ["lauf"]:
        erster_lauf()
    else:
        print(__doc__)
