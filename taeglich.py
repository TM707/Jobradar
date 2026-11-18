#!/usr/bin/env python3
"""Der tägliche Lauf für Aufgabenplanung, cron oder von Hand:  python taeglich.py

Je nach config.toml -> [ki] zugang:
  "abo" / "api"  Claude Code arbeitet TAGESLAUF.md ab (sammeln, prüfen, bewerten, Entwürfe schreiben).
                 Der Verbrauch landet im Kostenzähler.
  "aus"          ohne KI: Stellen sammeln, nach config.toml vorsortieren, Übersicht bauen.

Ist das Claude-Kontingent gerade leer oder Claude nicht angemeldet, endet der Lauf mit einer klaren Meldung
(Rückgabewert 2) und ändert nichts. Der nächste Lauf holt alles nach.
"""
import datetime as dt
import subprocess
import sys

from gemeinsam import DATA, ROOT, WINDOWS, einrichten, ki, utf8_ausgabe, venv_python

AUFTRAG = "Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus."


def werkzeuge():
    """Was Claude im Lauf darf: Dateien lesen/schreiben, im Netz suchen und das Python des Projekts aufrufen."""
    py = ".venv/Scripts/python.exe" if WINDOWS else ".venv/bin/python"
    return ("Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch", f"Bash({py}:*)")


def ohne_ki():
    for schritt in (["fetch"], ["vorsortieren"], ["render"]):
        subprocess.run([venv_python(), str(ROOT / "jobradar.py"), *schritt], cwd=ROOT, check=True)


def lauf(log=None):
    """Ein Lauf. Wirft kosten.KiNichtVerfuegbar, wenn Claude gerade nicht nutzbar ist."""
    if ki()["zugang"] == "aus":
        ohne_ki()
        return {"result": "Ohne KI: gesammelt, vorsortiert, Übersicht gebaut."}
    import kosten
    return kosten.ki_aufruf(AUFTRAG, "tageslauf", log=log or DATA / "taeglich-claude.log", timeout=3600,
                            tools=werkzeuge())


if __name__ == "__main__":
    utf8_ausgabe()
    einrichten()
    import kosten
    k = ki()
    print(f"[{dt.datetime.now():%Y-%m-%d %H:%M}] Jobradar-Lauf · Zugang {k['zugang']} · Umfang {k['umfang']}"
          + ("" if k["zugang"] == "aus" else f" · Modell {k['modell']}"), flush=True)
    try:
        a = lauf()
    except kosten.KiNichtVerfuegbar as ex:
        print(f"Nicht gelaufen: {ex}")
        sys.exit(2)
    print(str(a.get("result") or "").strip())
    if a.get("total_cost_usd") is not None:
        print(f"Verbrauch: {float(a['total_cost_usd']):.2f} $ ({'Rechnung' if k['zugang'] == 'api' else 'API-Gegenwert, über dein Abo'})")
