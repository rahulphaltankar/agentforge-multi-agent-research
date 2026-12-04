# AgentForge setup: creates .venv in the project folder and installs the package into it.
# Run with: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Does not change any execution policy and does not install packages globally.

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

function Find-Python {
    # Prefer the py launcher with an explicitly supported version (CrewAI requires >=3.10,<3.14).
    foreach ($v in @('-3.11', '-3.12', '-3.13', '-3.10')) {
        try {
            $exe = & py $v -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { return @{ Exe = $exe.Trim(); Label = $v } }
        } catch { }
    }
    $fallback = Get-Command python -ErrorAction SilentlyContinue
    if ($fallback) {
        $ver = & python -c "import sys; print('%d.%d' % sys.version_info[:2])"
        if ($ver -in @('3.10', '3.11', '3.12', '3.13')) { return @{ Exe = $fallback.Source; Label = $ver } }
    }
    return $null
}

$python = Find-Python
if (-not $python) {
    Write-Host "No supported Python found. Install Python 3.11 from https://www.python.org/downloads/ and run this script again." -ForegroundColor Red
    exit 1
}
Write-Host "Using Python $($python.Label): $($python.Exe)"

$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating .venv ..."
    & $python.Exe -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "Could not create .venv." -ForegroundColor Red; exit 1 }
}

Write-Host "Installing AgentForge and development tools into .venv ..."
& $venvPython -m pip install --quiet --upgrade pip
& $venvPython -m pip install --quiet -e ".[dev]"
if ($LASTEXITCODE -ne 0) { Write-Host "pip install failed. See the messages above." -ForegroundColor Red; exit 1 }

Write-Host "Installing the Gemini extra used by the default provider ..."
& $venvPython -m pip install --quiet "crewai[google-genai]==1.15.49"
if ($LASTEXITCODE -ne 0) { Write-Host "Gemini extra failed to install." -ForegroundColor Red; exit 1 }

Write-Host "Checking imports ..."
& $venvPython -c "import crewai, crewai_tools, pydantic, httpx, dotenv, agentforge; print('imports OK')"
if ($LASTEXITCODE -ne 0) { Write-Host "Import check failed." -ForegroundColor Red; exit 1 }

if (-not (Test-Path '.env')) {
    Write-Host "Next: copy .env.example to .env and add your keys (see docs\INSTALLATION.md)."
}
Write-Host "Setup complete. Try: .\.venv\Scripts\python.exe -m agentforge demo" -ForegroundColor Green
