# Täglicher Lauf für die Windows-Aufgabenplanung (Ablauf und Zugang: taeglich.py, config.toml -> [ki]).
# Protokoll in data\taeglich.log, Verbrauch im Kostenzähler oben in der Übersicht.
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
New-Item -ItemType Directory -Force data | Out-Null
& .\.venv\Scripts\python.exe taeglich.py *>> data\taeglich.log
