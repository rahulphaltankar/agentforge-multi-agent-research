# Runs lint, format check, compile check and the test suite. No keys or network are needed.
$ErrorActionPreference = 'Continue'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) { Write-Host "Run scripts\setup.ps1 first." -ForegroundColor Red; exit 1 }
$failed = $false

Write-Host "== ruff check" ; & $venvPython -m ruff check .
if ($LASTEXITCODE -ne 0) { $failed = $true }
Write-Host "== ruff format --check" ; & $venvPython -m ruff format --check .
if ($LASTEXITCODE -ne 0) { $failed = $true }
Write-Host "== compile check" ; & $venvPython -m compileall -q agentforge tests
if ($LASTEXITCODE -ne 0) { $failed = $true }
Write-Host "== pytest" ; & $venvPython -m pytest -q
if ($LASTEXITCODE -ne 0) { $failed = $true }

if ($failed) { Write-Host "One or more checks failed." -ForegroundColor Red; exit 1 }
Write-Host "All checks passed." -ForegroundColor Green
