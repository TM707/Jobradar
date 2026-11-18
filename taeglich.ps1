# Täglicher Lauf ohne Claude-Desktop: Claude Code arbeitet TAGESLAUF.md ab (nutzt dein Claude-Abo).
# Für die Windows-Aufgabenplanung gedacht; Protokoll in data\taeglich.log
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
New-Item -ItemType Directory -Force data | Out-Null
claude -p "Lies TAGESLAUF.md vollständig und führe den täglichen Jobradar-Lauf für heute aus." `
  --permission-mode acceptEdits `
  --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "WebFetch" "WebSearch" "Bash(.venv/Scripts/python.exe:*)" `
  *>> data\taeglich.log
