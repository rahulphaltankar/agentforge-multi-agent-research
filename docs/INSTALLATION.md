# Installation (Windows, PowerShell)

## Requirements

- Windows 10 or 11, PowerShell 5.1 or later.
- Python 3.11 (3.10 to 3.13 are supported by CrewAI; do not use 3.14, which CrewAI does not support yet). Install from python.org or use the `py` launcher.
- Git (optional, for cloning).

## Setup

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

The script:

1. finds Python 3.10 to 3.13 through the `py` launcher, or uses `python` if it is a supported version;
2. creates `.venv` in the project folder;
3. installs AgentForge and its development tools into `.venv` (not globally);
4. installs the Gemini extra used by the default provider;
5. imports the key packages to confirm the install.

## Execution policy

Windows blocks unsigned scripts under the default policy. Running a script with `-ExecutionPolicy Bypass` applies only to that one process and does not change any setting. Do not run `Set-ExecutionPolicy` with `Unrestricted` to fix this.

If you prefer, you can run the commands directly without the scripts:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pip install "crewai[google-genai]==1.15.49"
```

## Configure

```powershell
Copy-Item .env.example .env
notepad .env
```

Set `LLM_PROVIDER`, `LLM_MODEL`, the provider key, and `SERPER_API_KEY` for live research. Demo mode needs none of them.

## Check

```powershell
.\.venv\Scripts\python.exe -m agentforge doctor
```

## Troubleshooting

- **`ModuleNotFoundError`**: run setup again, or check that you are using `.\.venv\Scripts\python.exe`, not a global Python.
- **`ImportError: Google Gen AI native provider not available`**: install `crewai[google-genai]==1.15.49` in `.venv`.
- **HTTP 503 "high demand"** from Gemini: a temporary provider overload. Retry later or choose another model.
- **HTTP 402 "subscription"** from Mistral: the account needs billing or a budget configured in the provider console.
- **Console shows garbled symbols**: run from Windows Terminal, or set `$env:PYTHONIOENCODING = "utf-8"` for the session.
