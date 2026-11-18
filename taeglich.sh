#!/usr/bin/env bash
# Täglicher Lauf ohne Claude-Desktop: Claude Code arbeitet TAGESLAUF.md ab (nutzt dein Claude-Abo).
# Für cron/launchd gedacht; Protokoll in data/taeglich.log
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
claude -p "Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus." \
  --permission-mode acceptEdits \
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "WebFetch" "WebSearch" "Bash(.venv/bin/python:*)" \
  >> data/taeglich.log 2>&1
