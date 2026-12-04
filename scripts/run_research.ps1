# Runs live research. Needs LLM_PROVIDER, LLM_MODEL, the provider key and SERPER_API_KEY in .env.
param(
    [Parameter(Mandatory = $true)][string]$Topic,
    [ValidateSet('quick', 'standard', 'deep')][string]$Depth = 'standard'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) { Write-Host "Run scripts\setup.ps1 first." -ForegroundColor Red; exit 1 }
& $venvPython -m agentforge research --topic $Topic --depth $Depth --output output\live
exit $LASTEXITCODE
