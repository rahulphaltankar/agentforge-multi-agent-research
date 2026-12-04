# Environment Audit

Date: 2026-12-04. Audit performed by reading command output; no values of secrets were printed.

| Item | Result |
|---|---|
| OS | Windows 11 Pro 10.0.26300, 64-bit |
| PowerShell | 5.1.26100.10068 |
| Python (system default) | 3.14.5 at C:\Python314 (not used: CrewAI requires <3.14) |
| Python used for project | 3.11.9 via `py -3.11` (Python311 install found in launcher list) |
| pip | 26.1.1 (system); project uses .venv pip |
| uv | 0.11.14 (available, not used) |
| Git | 2.53.0.windows.1 |
| GitHub CLI | 2.92.0; logged in to github.com (account name omitted from this document), scopes gist, read:org, repo, workflow |
| Docker | Client 29.4.0 installed; Docker Desktop engine NOT running (pipe not found). Docker build NOT verified. |
| Ollama | 0.30.2 installed; no models pulled |
| Disk | 149.1 GB free on C: |
| RAM / CPU | 15.3 GB; AMD Ryzen 5 PRO 5675U (no discrete GPU) |
| Target directory | C:\AI-Projects did not exist; created; C:\AI-Projects\agentforge created by this run (was empty) |
| Git repo in target | None |
| Remote repo name conflict | No repository with the target name existed under the authenticated account |
| SERPER_API_KEY | Not set |
| LLM keys (OpenAI, Anthropic, DeepSeek, Mistral, others) | Not set |
| Execution policy (CurrentUser) | RemoteSigned; Process Bypass for this session |

Notes:
- Python 3.14 is the default interpreter but the CrewAI package declares requires-python `>=3.10,<3.14`, so the project venv uses 3.11.
- No secret values exist in the project folder. `.env` is not created by this run.
