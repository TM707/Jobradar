#!/usr/bin/env python3
"""Kleiner lokaler Server für den Jobradar: http://localhost:8765 (Port in config.toml)
Liefert web/ aus, speichert Markierungen (Merken/Beworben/Passt nicht) in data/status.json
und reicht /mappe an mappe/mappe.py weiter. Hört nur auf 127.0.0.1.

  server.py [--oeffnen]   startet den Server (und öffnet die Übersicht im Browser)
"""
import importlib.util
import json
import re
import sys
import threading
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import webbrowser

from gemeinsam import ROOT, einrichten, port, utf8_ausgabe

STATUS = ROOT / "data" / "status.json"
LOCK = threading.Lock()
MAPPE = ROOT / "mappe" / "mappe.py"
EINRICHTUNG = ROOT / "einrichtung.py"
ARCHIV_PY = ROOT / "archiv.py"
ARCHIV = ROOT / "data" / "ausschreibungen"
ARCHIV_DATEIEN = {"ausschreibung.pdf": "application/pdf", "text.txt": "text/plain; charset=utf-8",
                  "zusammenfassung.txt": "text/plain; charset=utf-8", "seite.html": "text/html; charset=utf-8"}


def archiv_modul():
    spec = importlib.util.spec_from_file_location("archiv_live", ARCHIV_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def archivieren(jid, url):
    """Läuft im Hintergrund, sobald „Beworben“ markiert wird: sichert die Ausschreibung (siehe archiv.py)."""
    try:
        info = archiv_modul().sichern(jid, url)
        print(f"archiv {jid}: pdf={info.get('pdf')} text={info.get('text')} {info.get('fehler') or ''}", file=sys.stderr, flush=True)
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def mappe_weiche(handler):
    """Reicht /mappe/… und /api/mappe/… an mappe/mappe.py (Sitzung „Bewerbungen“) weiter.
    Das Modul wird pro Anfrage frisch geladen, damit Änderungen ohne Server-Neustart greifen."""
    if not (handler.path.startswith("/mappe") or handler.path.startswith("/api/mappe")):
        return False
    if not MAPPE.exists():
        handler._json(503, {"fehler": "mappe/mappe.py fehlt noch"})
        return True
    try:
        spec = importlib.util.spec_from_file_location("mappe_live", MAPPE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return bool(mod.handle(handler))
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        handler._json(500, {"fehler": "mappe.py hat einen Fehler, siehe Server-Ausgabe"})
        return True


def einrichtung_weiche(handler):
    """Reicht /start (Einrichtung), /api/einrichtung/… und /api/kosten an einrichtung.py weiter (frisch geladen wie die Mappe)."""
    p = handler.path.split("?")[0]
    if not (p == "/start" or p.startswith("/start/") or p.startswith("/api/einrichtung") or p == "/api/kosten"):
        return False
    try:
        spec = importlib.util.spec_from_file_location("einrichtung_live", EINRICHTUNG)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if mod.handle(handler):
            return True
        handler._json(404, {"fehler": "unbekannt"})
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        handler._json(500, {"fehler": "einrichtung.py hat einen Fehler, siehe Server-Ausgabe"})
    return True


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT / "web"), **kw)

    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if mappe_weiche(self) or einrichtung_weiche(self):
            return None
        if self.path.startswith("/api/status"):
            return self._json(200, json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {})
        if self.path.startswith("/api/ausschreibungen"):
            return self._json(200, archiv_modul().liste())
        if self.path.startswith("/ausschreibung/"):
            return self._archivdatei()
        return super().do_GET()

    def _archivdatei(self):
        teile = self.path.split("?")[0].split("/")  # ['', 'ausschreibung', id, datei]
        if len(teile) != 4 or teile[3] not in ARCHIV_DATEIEN or not re.fullmatch(r"[\w.-]{1,40}", teile[2]):
            return self._json(404, {})
        f = ARCHIV / teile[2] / teile[3]
        if not f.is_file():
            return self._json(404, {})
        body = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ARCHIV_DATEIEN[teile[3]])
        self.send_header("Content-Length", str(len(body)))
        if teile[3] == "seite.html":  # Original-HTML ohne Skripte anzeigen
            self.send_header("Content-Security-Policy", "script-src 'none'")
        self.end_headers()
        self.wfile.write(body)
        return None

    def do_POST(self):
        if mappe_weiche(self) or einrichtung_weiche(self):
            return None
        if not self.path.startswith("/api/status"):
            return self._json(404, {})
        n = int(self.headers.get("Content-Length", 0))
        if n > 100_000:
            return self._json(413, {})
        try:
            d = json.loads(self.rfile.read(n))
            jid = str(d["id"])[:40]
        except (ValueError, KeyError):
            return self._json(400, {})
        with LOCK:
            cur = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
            if d.get("eintrag"):
                cur[jid] = d["eintrag"]
            else:
                cur.pop(jid, None)
            STATUS.parent.mkdir(exist_ok=True)
            STATUS.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"status {jid} -> {(d.get('eintrag') or {}).get('s', 'entfernt')}", file=sys.stderr, flush=True)
        if (d.get("eintrag") or {}).get("s") == "beworben" and ARCHIV_PY.exists():
            threading.Thread(target=archivieren, args=(jid, d["eintrag"].get("url")), daemon=True).start()
        return self._json(200, {"ok": True})


if __name__ == "__main__":
    utf8_ausgabe()
    erster_start = "config.toml" in einrichten()
    import jobradar
    jobradar.render()  # bei jedem Start neu bauen, damit Änderungen an Vorlage und Daten sofort sichtbar sind
    p = port()
    srv = ThreadingHTTPServer(("127.0.0.1", p), H)
    print(f"Jobradar läuft: http://localhost:{p}/  (Mappe: http://localhost:{p}/mappe) – beenden mit Strg+C", flush=True)
    if "--oeffnen" in sys.argv:
        webbrowser.open(f"http://localhost:{p}/{'start' if erster_start else ''}")  # beim ersten Start gleich zur Einrichtung
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
