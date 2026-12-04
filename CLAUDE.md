# CLAUDE.md: working notes for this repository

## What this is

AgentForge: a CrewAI multi-agent research application. Crews run agent work; a Flow owns routing and bounded retries; deterministic gates decide whether a stage passed.

## Commands

- Setup: `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1`
- Tests: `.\.venv\Scripts\python.exe -m pytest -q`
- Lint: `.\.venv\Scripts\ruff.exe check .` and `.\.venv\Scripts\ruff.exe format --check .`
- Demo: `.\.venv\Scripts\python.exe -m agentforge demo`

## Rules for changes

- Gates are deterministic code. Never let a model's own statement that it passed decide a gate.
- Source IDs come only from the `SourceLedger`. Never let an agent or a test invent a URL.
- Blocking checks must be deterministic; LLM judgements are disclosed, not blocking.
- Never print, log or commit secret values. `.env` stays out of git.
- Demo output must stay labelled DEMO and use `example.com` fixtures only.
- Keep the Flow's retry loops bounded; add a test for any new loop.
- Any new LLM provider needs a verified single call before it is documented as working.
