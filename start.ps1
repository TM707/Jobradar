# Jobradar starten (Windows PowerShell): legt beim ersten Mal die virtuelle Umgebung an und öffnet den Browser.
# Aufruf:  powershell -ExecutionPolicy Bypass -File .\start.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PYTHONUTF8 = "1"
$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Erster Start: richte .venv ein ..."
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv .venv } else { python -m venv .venv }
    & $py -m pip install --upgrade pip | Out-Null
    & $py -m pip install -r requirements.txt
}
& $py server.py --oeffnen @args
