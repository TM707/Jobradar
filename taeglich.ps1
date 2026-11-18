# Täglicher Lauf ohne Claude-Desktop: Claude Code arbeitet TAGESLAUF.md ab (nutzt dein Claude-Abo).
# Für die Windows-Aufgabenplanung gedacht; Protokoll in data\taeglich.log, Verbrauch in data\kosten.jsonl.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$OutputEncoding = [Console]::OutputEncoding = [System.Text.Encoding]::UTF8  # Umlaute heil durch die Pipe
New-Item -ItemType Directory -Force data | Out-Null
claude -p "Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus." `
  --output-format json `
  --permission-mode acceptEdits `
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "WebFetch" "WebSearch" "Bash(.venv/Scripts/python.exe:*)" `
  | .\.venv\Scripts\python.exe kosten.py erfassen tageslauf *>> data\taeglich.log
