#!/usr/bin/env python3
"""Baut die README-Grafiken aus docs/grafik/*.html (Chrome/Edge headless, ohne Server):

  docs/banner.png   1280×640, Titelbild der README (passt auch als Social-Preview auf GitHub)
  docs/ablauf.png   1280×380, „So funktioniert's“

Die Grafiken verwenden die Screenshots aus docs/screenshots/. Erst tools/screenshots.py, dann dieses Skript.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gemeinsam import finde_chrome, utf8_ausgabe  # noqa: E402

GRAFIKEN = [("banner", 1280, 640), ("ablauf", 1280, 380)]

if __name__ == "__main__":
    utf8_ausgabe()
    chrome = finde_chrome()
    if not chrome:
        sys.exit("Chrome/Edge nicht gefunden (config.toml [werkzeuge] chrome oder CHROME_PATH).")
    with tempfile.TemporaryDirectory(prefix="jobradar-grafik-") as profil:
        for name, breite, hoehe in GRAFIKEN:
            ziel = ROOT / "docs" / f"{name}.png"
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={profil}", "--hide-scrollbars", f"--window-size={breite},{hoehe}",
                            "--force-device-scale-factor=2", "--allow-file-access-from-files",
                            "--virtual-time-budget=3000", f"--screenshot={ziel}",
                            (ROOT / "docs" / "grafik" / f"{name}.html").as_uri()], capture_output=True, timeout=120)
            print(f"docs/{name}.png: {'ok' if ziel.exists() else 'FEHLT'}")
