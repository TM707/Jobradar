#!/usr/bin/env bash
# Jobradar starten (macOS/Linux): legt beim ersten Mal die virtuelle Umgebung an und öffnet den Browser.
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Erster Start: richte .venv ein …"
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -r requirements.txt
fi
exec .venv/bin/python server.py --oeffnen "$@"
