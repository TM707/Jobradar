#!/usr/bin/env python3
"""Erzeugt die Screenshots für README und Handbuch neu (docs/screenshots/*.png) – mit Chrome/Edge headless, ohne weitere Pakete.

Vorher:  python tools/demo_daten.py   und den Server starten (start.ps1 / start.sh).
Für die Einrichtungsbilder vorher Unterlagen hochladen und auswerten lassen (Testbetrieb: JOBRADAR_KI_ATTRAPPE=1).
Dann:    python tools/screenshots.py [bildname …]
Der Port kommt aus config.toml bzw. der Umgebungsvariable JOBRADAR_PORT.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gemeinsam import finde_chrome, port, utf8_ausgabe  # noqa: E402

ZIEL = ROOT / "docs" / "screenshots"
# Name, Pfad, Breite, Höhe, dunkel?
BILDER = [
    ("tagesuebersicht", "/", 1280, 1130, False),
    ("tagesuebersicht-dunkel", "/", 1280, 800, True),
    ("beobachten", "/?modus=beobachten", 1280, 850, False),  # Vorschau des Beobachtungsmodus, ohne config.toml zu ändern
    ("bewerbungen", "/#bew", 1280, 668, False),
    ("mappen", "/mappe", 1280, 520, False),
    ("mappe-editor", "/mappe/kranich-pay-senior-backend", 1440, 940, False),
    ("gespraech", "/mappe/blaupause-senior-python/gespraech", 1440, 1000, False),
    ("stammdaten", "/mappe/stammdaten", 1280, 860, False),
    ("einrichtung-unterlagen", "/start#1", 1280, 980, False),
    ("einrichtung-suche", "/start#4", 1280, 1150, False),
    ("kosten", "/?kosten=offen", 1280, 520, False),
    ("schmal", "/", 520, 900, False),  # schmaler als 500 px macht Chrome kein Fenster
]


def aufnehmen(chrome, name, pfad, breite, hoehe, dunkel, profil):
    datei = ZIEL / f"{name}.png"
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
           f"--user-data-dir={profil}", "--hide-scrollbars", f"--window-size={breite},{hoehe}",
           "--force-device-scale-factor=2", "--virtual-time-budget=8000",
           f"--blink-settings=preferredColorScheme={0 if dunkel else 1}",
           f"--screenshot={datei}", f"http://127.0.0.1:{port()}{pfad}"]  # 127.0.0.1: der Server hört nur auf IPv4
    subprocess.run(cmd, capture_output=True, timeout=120)
    print(f"{datei.relative_to(ROOT).as_posix()}: {'ok' if datei.exists() else 'FEHLT'}")


if __name__ == "__main__":
    utf8_ausgabe()
    chrome = finde_chrome()
    if not chrome:
        sys.exit("Chrome/Edge nicht gefunden (config.toml [werkzeuge] chrome oder CHROME_PATH).")
    ZIEL.mkdir(parents=True, exist_ok=True)
    nur = set(sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="jobradar-bilder-") as profil:
        for bild in BILDER:
            if not nur or bild[0] in nur:
                aufnehmen(chrome, *bild, profil)
