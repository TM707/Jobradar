#!/usr/bin/env python3
"""KI-Verbrauch des Jobradars: jeder Aufruf des claude-CLI landet mit Kosten und Tokens in data/kosten.jsonl.

  kosten.py                      Übersicht: dieser Monat, gesamt, je Zweck
  kosten.py erfassen <zweck>     liest die JSON-Ausgabe von `claude -p --output-format json` von stdin,
                                 erfasst die Kosten und schreibt eine lesbare Zeile nach stdout (für Protokolle)

Die Beträge sind das, was Claude Code selbst als `total_cost_usd` meldet. Mit einem Pro- oder Max-Abo zahlst du
nicht pro Aufruf; dann zeigt der Betrag den API-Gegenwert, also wie viel Kontingent ein Lauf ungefähr verbraucht.
Mit [ki] zugang = "api" sind es echte Kosten auf deiner Anthropic-Rechnung.
"""
import datetime as dt
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from gemeinsam import DATA, config, finde_claude, ki, ki_umgebung, utf8_ausgabe  # noqa: E402

DATEI = DATA / "kosten.jsonl"
ZWECKE = {"tageslauf": "Täglicher Lauf", "entwurf": "Anschreiben-Entwürfe", "einrichtung": "Einrichtung", "demo": "Beispiel"}
_LOCK = threading.Lock()


def erfassen(zweck, antwort, extra=None):
    """Einen Aufruf festhalten. antwort = geparste JSON-Ausgabe des CLI (oder {} bei Fehlern)."""
    a = antwort or {}
    u = a.get("usage") or {}
    eintrag = {
        "t": dt.datetime.now().isoformat(timespec="seconds"), "zweck": zweck,
        "usd": round(float(a.get("total_cost_usd", a.get("cost_usd", 0)) or 0), 4),
        "ein": int(u.get("input_tokens", 0) or 0) + int(u.get("cache_creation_input_tokens", 0) or 0)
        + int(u.get("cache_read_input_tokens", 0) or 0),
        "aus": int(u.get("output_tokens", 0) or 0),
        "sek": round((a.get("duration_ms") or 0) / 1000), "ok": not a.get("is_error", False), **(extra or {}),
    }
    with _LOCK:
        DATEI.parent.mkdir(parents=True, exist_ok=True)
        with open(DATEI, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
    return eintrag


def eintraege():
    out = []
    try:
        for z in DATEI.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(z))
            except ValueError:
                pass
    except FileNotFoundError:
        pass
    return out


def uebersicht():
    """Für die Kopfzeile: dieser Monat, gesamt, letzte 6 Monate, je Zweck (dieser Monat)."""
    heute = dt.date.today()
    monat = heute.strftime("%Y-%m")
    monate, zwecke, gesamt, n = {}, {}, 0.0, 0
    for e in eintraege():
        m, usd = str(e.get("t", ""))[:7], float(e.get("usd") or 0)
        monate[m] = monate.get(m, 0) + usd
        gesamt += usd
        n += 1
        if m == monat:
            zwecke[e.get("zweck", "?")] = zwecke.get(e.get("zweck", "?"), 0) + usd
    letzte = []
    j, mo = heute.year, heute.month
    for _ in range(6):
        k = f"{j:04d}-{mo:02d}"
        letzte.append({"monat": k, "usd": round(monate.get(k, 0), 2)})
        j, mo = (j, mo - 1) if mo > 1 else (j - 1, 12)
    kc = config().get("ki", {})
    return {"monat": round(monate.get(monat, 0), 2), "gesamt": round(gesamt, 2), "aufrufe": n, "zugang": ki()["zugang"],
            "budget_monat": float(kc.get("budget_monat_usd", 0) or 0), "letzte": list(reversed(letzte)),
            "zwecke": [{"zweck": k, "name": ZWECKE.get(k, k), "usd": round(v, 2)} for k, v in
                       sorted(zwecke.items(), key=lambda x: -x[1])]}


class KiNichtVerfuegbar(RuntimeError):
    """Claude ist gerade nicht nutzbar (aus, nicht angemeldet, Kontingent leer). Aufträge sollen später nachgeholt werden."""


HILFE = "Mehr dazu: docs/HANDBUCH.md, Abschnitt „Claude verbinden“."


def _fehler_deuten(text, zugang, umfang="voll"):
    t = str(text or "")
    if re.search(r"credit balance is too low|insufficient.{0,20}credit", t, re.I):
        return KiNichtVerfuegbar("Das Guthaben deines API-Kontos ist aufgebraucht (console.anthropic.com, Billing). " + HILFE)
    # Ohne Anmeldung meldet Claude Code oft „Invalid API key · Please run /login“, auch im Abo-Betrieb
    if re.search(r"not logged in|/login|invalid api key|invalid x-api-key|authentication_error|oauth", t, re.I):
        if zugang == "api":
            return KiNichtVerfuegbar("Der API-Schlüssel wird nicht angenommen. " + HILFE)
        return KiNichtVerfuegbar("Claude Code ist nicht angemeldet. Einmal `claude` starten und /login eingeben "
                                 "(claude.ai-Konto mit Pro oder Max). Ohne Abo geht es mit einem API-Schlüssel. " + HILFE)
    if re.search(r"usage limit|limit reached|hit your (usage )?limit|reached your .{0,30}limit|rate.?limit|"
                 r"overloaded|resets? (at|in|um)\b", t, re.I):
        return KiNichtVerfuegbar("Dein Claude-Kontingent ist gerade aufgebraucht oder ausgelastet. Es füllt sich nach "
                                 "einigen Stunden wieder auf; offene Aufträge holt der nächste Lauf nach. "
                                 + ("" if umfang == "sparsam" or zugang == "api"
                                    else "Bei einem kleinen Abo hilft [ki] umfang = \"sparsam\". ") + HILFE)
    return None


def ki_aufruf(prompt, zweck, *, cwd=ROOT, tools=("Read", "Write", "Edit", "Glob", "Grep"), log=None, timeout=900,
              max_usd=None, extra_args=()):
    """claude -p mit JSON-Ausgabe aufrufen, Kosten erfassen. Gibt die Antwort (dict) zurück.
    Wirft KiNichtVerfuegbar (später nachholen) oder RuntimeError (echter Fehler).
    Zugang (Abo, API-Schlüssel, aus) und Umfang kommen aus config.toml -> [ki], siehe gemeinsam.ki().
    Testbetrieb ohne Kosten: Umgebungsvariable JOBRADAR_KI_ATTRAPPE=1 – dann ruft der Aufrufer seine Attrappe auf."""
    k = ki()
    if k["zugang"] == "aus":
        raise KiNichtVerfuegbar("Die KI ist ausgeschaltet ([ki] zugang = \"aus\" in config.toml). " + HILFE)
    cb = finde_claude()
    if not cb:
        raise KiNichtVerfuegbar("Claude Code wurde nicht gefunden (installieren oder CLAUDE_PATH setzen). " + HILFE)
    try:
        env = ki_umgebung()
    except RuntimeError as ex:
        raise KiNichtVerfuegbar(f"{ex} {HILFE}") from ex
    kc = config().get("ki", {})
    cmd = [cb, "-p", prompt, "--output-format", "json", "--model", k["modell"],
           "--permission-mode", "acceptEdits", "--add-dir", str(ROOT), "--allowedTools", *tools, *extra_args]
    grenze = max_usd if max_usd is not None else kc.get("max_usd_je_aufruf")
    if grenze:
        cmd += ["--max-budget-usd", str(grenze)]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, env=env)
    try:
        antwort = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    except ValueError:
        antwort = {}
    if log:
        Path(log).write_text((r.stdout or "") + ("\n" + r.stderr if r.stderr else ""), encoding="utf-8")
    if antwort:
        antwort.setdefault("duration_ms", int((time.time() - t0) * 1000))
        erfassen(zweck, antwort)
    text = (antwort.get("result") or r.stdout or r.stderr or "")
    if r.returncode != 0 or antwort.get("is_error"):
        gedeutet = _fehler_deuten(f"{text}\n{r.stderr or ''}", k["zugang"], k["umfang"])
        if gedeutet:
            raise gedeutet
        raise RuntimeError(f"Claude hat abgebrochen (Code {r.returncode}): {str(text)[-300:]}")
    return antwort


def _cli_erfassen(zweck):
    roh = sys.stdin.read()
    try:
        a = json.loads(roh.strip().splitlines()[-1])
    except (ValueError, IndexError):
        print(roh)
        return
    e = erfassen(zweck, a)
    print(f"[{e['t']}] {ZWECKE.get(zweck, zweck)}: {e['usd']:.2f} $ · {e['ein'] + e['aus']} Tokens · {e['sek']} s")
    print(str(a.get("result") or "").strip())


if __name__ == "__main__":
    utf8_ausgabe()
    a = sys.argv[1:]
    if a[:1] == ["erfassen"]:
        _cli_erfassen(a[1] if len(a) > 1 else "tageslauf")
    else:
        u = uebersicht()
        print(f"Dieser Monat: {u['monat']:.2f} $ · gesamt: {u['gesamt']:.2f} $ · {u['aufrufe']} Aufrufe")
        for z in u["zwecke"]:
            print(f"  {z['name']}: {z['usd']:.2f} $")
