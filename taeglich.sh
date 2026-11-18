#!/usr/bin/env bash
# Täglicher Lauf für cron/launchd (Ablauf und Zugang: taeglich.py, config.toml -> [ki]).
# Protokoll in data/taeglich.log, Verbrauch im Kostenzähler oben in der Übersicht.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p data
.venv/bin/python taeglich.py >> data/taeglich.log 2>&1
