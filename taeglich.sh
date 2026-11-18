#!/usr/bin/env bash
# Täglicher Lauf ohne Claude-Desktop: Claude Code arbeitet TAGESLAUF.md ab (nutzt dein Claude-Abo).
# Für cron/launchd gedacht; Protokoll in data/taeglich.log, Verbrauch in data/kosten.jsonl (Zähler oben in der Übersicht).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
claude -p "Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus." \
  --output-format json \
  --permission-mode acceptEdits \
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "WebFetch" "WebSearch" "Bash(.venv/bin/python:*)" \
  | .venv/bin/python kosten.py erfassen tageslauf >> data/taeglich.log 2>&1
