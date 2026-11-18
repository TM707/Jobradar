#!/usr/bin/env python3
"""Sichert Stellenausschreibungen, auf die du dich beworben hast, dauerhaft in data/ausschreibungen/<id>/:
  ausschreibung.pdf  – Druckansicht der Seite (Chrome headless)
  seite.html         – Original-HTML
  text.txt           – reiner Text der Seite
  zusammenfassung.txt – anzeige_text aus der Bewertung (falls vorhanden)
  info.json          – URL, Firma, Stelle, Zeitpunkt, was geklappt hat

Aufruf:  archiv.py <id>          eine Stelle (URL aus Bewertungen/bewerbungen.json/status.json)
         archiv.py <id> <url>    mit fester URL
         archiv.py alle          alle als beworben markierten Stellen, die noch nicht gesichert sind
Der Server ruft sichern() automatisch auf, sobald in der Übersicht „Beworben“ geklickt wird."""
import datetime as dt
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from gemeinsam import DATA, finde_chrome, utf8_ausgabe

ARCHIV = DATA / "ausschreibungen"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def _json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def stelle_finden(jid):
    """Sucht Metadaten zur Stelle: Bewertungen (neueste zuerst), bewerbungen.json, status.json."""
    for f in sorted((DATA / "bewertungen").glob("*.json"), reverse=True):
        for j in _json(f, {}).get("stellen", []):
            if j.get("id") == jid:
                return {"url": j.get("url"), "firma": j.get("firma"), "titel": j.get("titel"),
                        "anzeige_text": j.get("anzeige_text") or ""}
    for b in _json(DATA / "bewerbungen.json", []):
        if b.get("id") == jid:
            return {"url": b.get("url"), "firma": b.get("firma"), "titel": b.get("stelle"), "anzeige_text": ""}
    s = _json(DATA / "status.json", {}).get(jid)
    if s:
        return {"url": s.get("url"), "firma": s.get("firma"), "titel": s.get("titel"), "anzeige_text": ""}
    return None


def html_zu_text(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg|head|nav|header|footer)\b.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|section|ul|ol)>", "\n", h)
    h = re.sub(r"(?i)<li\b[^>]*>", "\n• ", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", "\n".join(z.strip() for z in t.splitlines()))
    return t.strip()


def _pdf(url, ziel):
    chrome = finde_chrome()
    if not chrome:
        return "Chrome/Edge nicht gefunden (CHROME_PATH setzen)"
    profil = tempfile.mkdtemp(prefix="jobradar-chrome-")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={profil}", "--no-pdf-header-footer", "--virtual-time-budget=10000",
                            f"--print-to-pdf={ziel}", url], capture_output=True, timeout=90)
        if ziel.exists() and ziel.stat().st_size > 2000:
            return None
        return f"PDF leer (rc {r.returncode})"
    except subprocess.TimeoutExpired:
        return "PDF Zeitüberschreitung"
    finally:
        shutil.rmtree(profil, ignore_errors=True)


def sichern(jid, url=None, neu=False):
    """Sichert eine Ausschreibung. Gibt info-Dict zurück. Bereits vollständig Gesichertes wird nicht überschrieben
    (die Stelle könnte inzwischen offline sein), außer neu=True."""
    jid = re.sub(r"[^\w.-]", "_", str(jid))[:40]
    meta = stelle_finden(jid) or {}
    url = url or meta.get("url")
    d = ARCHIV / jid
    alt = _json(d / "info.json", {})
    if alt.get("pdf") and alt.get("text") and not neu:
        return alt
    d.mkdir(parents=True, exist_ok=True)
    info = {"id": jid, "url": url, "firma": meta.get("firma"), "titel": meta.get("titel"),
            "gesichert": dt.datetime.now().isoformat(timespec="seconds"), "pdf": False, "html": False, "text": False,
            "zusammenfassung": False, "fehler": []}
    if meta.get("anzeige_text"):
        (d / "zusammenfassung.txt").write_text(meta["anzeige_text"], encoding="utf-8")
        info["zusammenfassung"] = True
    if not url:
        info["fehler"].append("keine URL bekannt")
    else:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "de-DE,de;q=0.9"})
            with urllib.request.urlopen(req, timeout=30) as r:
                roh = r.read()
                cs = r.headers.get_content_charset() or "utf-8"
            h = roh.decode(cs, errors="replace")
            (d / "seite.html").write_text(h, encoding="utf-8")
            info["html"] = True
            t = html_zu_text(h)
            if len(t) > 300:
                (d / "text.txt").write_text(f"{info['titel'] or ''} – {info['firma'] or ''}\n{url}\nGesichert: {info['gesichert']}\n\n{t}\n", encoding="utf-8")
                info["text"] = True
            else:
                info["fehler"].append("Seite enthält kaum Text (evtl. per JavaScript geladen)")
        except Exception as ex:  # noqa: BLE001
            info["fehler"].append(f"Abruf: {ex}")
        offline = any("HTTP Error 404" in x or "HTTP Error 410" in x for x in info["fehler"])
        f = "Seite nicht mehr online, kein PDF" if offline else _pdf(url, d / "ausschreibung.pdf")
        if f:
            info["fehler"].append(f)
        else:
            info["pdf"] = True
    # Teilerfolge eines früheren Laufs nicht verlieren
    for k in ("pdf", "html", "text", "zusammenfassung"):
        info[k] = info[k] or bool(alt.get(k))
    (d / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info


def liste():
    out = {}
    for f in ARCHIV.glob("*/info.json"):
        i = _json(f, {})
        out[f.parent.name] = {k: i.get(k) for k in ("pdf", "text", "zusammenfassung", "gesichert", "fehler")}
    return out


def beworbene_ids():
    ids = [b["id"] for b in _json(DATA / "bewerbungen.json", []) if b.get("id")]
    ids += [k for k, v in _json(DATA / "status.json", {}).items() if v.get("s") == "beworben" and k not in ids]
    return ids


if __name__ == "__main__":
    utf8_ausgabe()
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    ziele = [(i, None) for i in beworbene_ids()] if a[0] == "alle" else [(a[0], a[1] if len(a) > 1 else None)]
    for jid, url in ziele:
        i = sichern(jid, url)
        ok = [k for k in ("pdf", "text", "zusammenfassung") if i.get(k)]
        print(f"{jid}: {', '.join(ok) or 'nichts'}{' | ' + '; '.join(i['fehler']) if i.get('fehler') else ''}")
