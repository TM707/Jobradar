"""Gemeinsame Helfer für Jobradar und Bewerbungsmappe: Konfiguration, Pfade, Chrome/Edge, Claude-CLI.

Läuft unter Windows, macOS und Linux (Python ≥ 3.11).
"""
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAPPE = ROOT / "mappe"
DATA = ROOT / "data"
WINDOWS = os.name == "nt"

# Beim ersten Start werden die Beispieldateien kopiert, damit sofort alles läuft.
# Die echten Dateien stehen in .gitignore und verlassen den Rechner nie.
BEISPIELE = {
    ROOT / "config.toml": ROOT / "config.example.toml",
    ROOT / "profil.md": ROOT / "profil.example.md",
    MAPPE / "stammdaten.json": MAPPE / "stammdaten.example.json",
}


def utf8_ausgabe():
    """Windows schreibt in Umleitungen sonst cp1252 und stolpert über „–“ oder Umlaute."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def einrichten():
    """Kopiert fehlende persönliche Dateien aus den Beispielen. Bestehende werden nie überschrieben."""
    neu = []
    for ziel, quelle in BEISPIELE.items():
        if not ziel.exists() and quelle.exists():
            shutil.copyfile(quelle, ziel)
            neu.append(ziel.relative_to(ROOT).as_posix())
    for d in (DATA / "kandidaten", DATA / "bewertungen", MAPPE / "bewerbungen"):
        d.mkdir(parents=True, exist_ok=True)
    if neu:
        print("Aus den Beispielen angelegt (bitte anpassen):", ", ".join(neu), file=sys.stderr)
    return neu


_CONFIG = None


def config():
    """config.toml (eigene Einstellungen), sonst config.example.toml."""
    global _CONFIG
    if _CONFIG is None:
        p = ROOT / "config.toml"
        if not p.exists():
            p = ROOT / "config.example.toml"
        with open(p, "rb") as fh:
            _CONFIG = tomllib.load(fh)
    return _CONFIG


def port():
    return int(os.environ.get("JOBRADAR_PORT") or config().get("server", {}).get("port", 8765))


def modus():
    """Suchmodus aus config.toml -> [suche] modus: "aktiv" (Standard) oder "beobachten".
    Beobachten heißt: Man hat einen Job und will nur von außergewöhnlichen Stellen hören."""
    m = str(config().get("suche", {}).get("modus", "aktiv")).strip().lower()
    return "beobachten" if m.startswith("beobacht") else "aktiv"


# Umgebungsvariablen, mit denen Claude Code statt der Abo-Anmeldung einen anderen, pro Aufruf bezahlten Zugang nimmt
FREMDZUGANG = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")


def ki():
    """Wie der Jobradar Claude nutzt, aus config.toml -> [ki]. Siehe docs/HANDBUCH.md, „Claude verbinden“.

    zugang  "abo" (Standard): Anmeldung von Claude Code mit einem claude.ai-Konto (Pro/Max). Ein gesetzter
                              ANTHROPIC_API_KEY wird für Jobradar-Aufrufe ausgeblendet, damit nichts pro Aufruf kostet.
            "api":            Anthropic-API-Schlüssel (ANTHROPIC_API_KEY oder api_key in config.toml), bezahlt pro Aufruf.
            "aus":            ohne KI. Der Jobradar sammelt und sortiert nur vor, Entwürfe schreibst du selbst.
    umfang  "voll" (Standard) oder "sparsam" für kleine Abos: Sonnet statt Opus, kürzere Läufe, wenige Entwürfe."""
    c = config().get("ki", {})
    zugang = str(c.get("zugang", "abo")).strip().lower()
    zugang = zugang if zugang in ("abo", "api", "aus") else "abo"
    umfang = "sparsam" if str(c.get("umfang", "voll")).strip().lower().startswith("spar") else "voll"
    modell = str(c.get("modell") or "").strip() or ("sonnet" if umfang == "sparsam" else "opus")
    std_entwuerfe = 2 if umfang == "sparsam" else 0
    return {"zugang": zugang, "umfang": umfang, "modell": modell,
            "max_entwuerfe_je_lauf": int(c.get("max_entwuerfe_je_lauf", std_entwuerfe) or 0),
            "api_key_gesetzt": bool(os.environ.get("ANTHROPIC_API_KEY") or str(c.get("api_key") or "").strip())}


def ki_umgebung():
    """Umgebung für einen Aufruf des claude-CLI passend zu [ki] zugang."""
    env = dict(os.environ, PYTHONUTF8="1")
    env.pop("CLAUDECODE", None)  # sonst hält sich das CLI für eine verschachtelte Sitzung
    k = ki()
    if k["zugang"] == "abo":
        for v in FREMDZUGANG:
            env.pop(v, None)
    elif k["zugang"] == "api":
        schluessel = str(config().get("ki", {}).get("api_key") or "").strip()
        if schluessel:
            env["ANTHROPIC_API_KEY"] = schluessel
        if not env.get("ANTHROPIC_API_KEY") and not any(env.get(v) for v in FREMDZUGANG[1:]):
            raise RuntimeError("[ki] zugang = \"api\", aber kein API-Schlüssel: ANTHROPIC_API_KEY setzen "
                               "oder api_key in config.toml eintragen.")
    return env


def fakt_text(f):
    """Ein Eintrag in stammdaten.json -> fakten ist ein Text oder {"text": …, "datum": "JJJJ-MM-TT"}."""
    return str(f.get("text") or "").strip() if isinstance(f, dict) else str(f or "").strip()


def fakten_stand():
    """Wie viele Fakten in den Stammdaten stehen und wann zuletzt einer dazukam (für den Hinweis „Halt es fest“).
    zuletzt = jüngstes Datum eines Fakts oder der Tag, an dem zuletzt einer eingetragen wurde (_fakten_stand).
    Gibt es beides nicht, zählt der Tag der letzten Änderung der Datei; dann ist genau = False."""
    p = MAPPE / "stammdaten.json"
    try:
        sd = json.loads(p.read_text(encoding="utf-8"))
        fakten = sd.get("fakten") or []
    except (OSError, ValueError, AttributeError):
        return {"anzahl": 0, "zuletzt": None, "genau": False}
    roh = [sd.get("_fakten_stand")] + [f.get("datum") for f in fakten if isinstance(f, dict)]
    heute = dt.date.today().isoformat()
    tage = []
    for d in roh:  # "2026", "2026-03" und "2026-03-14" gelten alle
        d = str(d or "").strip()[:10]
        if re.fullmatch(r"\d{4}(-\d{2}){0,2}", d):
            tage.append(min((d + "-01-01")[:10] if len(d) == 4 else (d + "-01")[:10], heute))
    zuletzt = max(tage) if tage else dt.date.fromtimestamp(p.stat().st_mtime).isoformat()
    return {"anzahl": sum(1 for f in fakten if fakt_text(f)), "zuletzt": zuletzt, "genau": bool(tage)}


def venv_python():
    """Python der virtuellen Umgebung, sonst das aktuell laufende."""
    p = ROOT / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
    return str(p if p.exists() else sys.executable)


def finde_chrome():
    """Chrome, Chromium oder Edge für den PDF-Druck (headless).
    Reihenfolge: Umgebungsvariable CHROME_PATH, config.toml [werkzeuge].chrome, PATH, übliche Installationsorte."""
    eigen = os.environ.get("CHROME_PATH") or config().get("werkzeuge", {}).get("chrome", "")
    if eigen:
        return eigen if Path(eigen).exists() else None
    for name in ("chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge",
                 "microsoft-edge"):
        if p := shutil.which(name):
            return p
    orte = []
    if WINDOWS:
        for basis in filter(None, (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"),
                                   os.environ.get("LOCALAPPDATA"))):
            orte += [Path(basis, "Google/Chrome/Application/chrome.exe"),
                     Path(basis, "Microsoft/Edge/Application/msedge.exe"),
                     Path(basis, "Chromium/Application/chrome.exe")]
    else:
        for app in ("Google Chrome", "Chromium", "Microsoft Edge"):
            orte += [Path(f"/Applications/{app}.app/Contents/MacOS/{app}"),
                     Path.home() / f"Applications/{app}.app/Contents/MacOS/{app}"]
    for p in orte:
        if p.exists():
            return str(p)
    return None


def finde_claude():
    """Claude-Code-CLI: Umgebungsvariable CLAUDE_PATH, PATH, ~/.local/bin, zuletzt die Kopie der Claude-Desktop-App (macOS)."""
    if p := os.environ.get("CLAUDE_PATH"):
        return p if Path(p).exists() else None
    if p := shutil.which("claude"):
        return p
    lokal = Path.home() / ".local" / "bin" / ("claude.exe" if WINDOWS else "claude")
    if lokal.exists():
        return str(lokal)
    if sys.platform == "darwin":
        kand = sorted(glob.glob(os.path.expanduser(
            "~/Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude")),
            key=os.path.getmtime)
        for c in reversed(kand):
            if os.access(c, os.X_OK):
                return c
    return None


def hintergrund_kwargs():
    """Startet einen Kindprozess losgelöst vom Server (Windows und POSIX)."""
    if WINDOWS:
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    return {"start_new_session": True}
