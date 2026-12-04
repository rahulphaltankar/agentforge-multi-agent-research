# Runs the synthetic demo. No keys and no network are needed.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) { Write-Host "Run scripts\setup.ps1 first." -ForegroundColor Red; exit 1 }
& $venvPython -m agentforge demo --output output\demo
exit $LASTEXITCODE
