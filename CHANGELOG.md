# Changelog

## 0.2.0 (unreleased)

- Web app (Streamlit) with a bring-your-own-keys form and a no-key demo: `python -m agentforge web`.
- Per-run API keys: keys are passed to the model client and search client, never written to the environment.
- Redaction of every run key from logs, status files, saved reports and error messages.
- Evidence gate now blocks only on deterministic checks; analyst gap notes are disclosed in the report.
- Agent citations resolve against the whole source ledger.
- Configurable agent timeout via `AGENTFORGE_AGENT_TIMEOUT_SECONDS` (default 600).
- Gemini `gemini-3.1-flash-lite` verified end to end, also through the web-app logic.

## 0.1.0 (2026-12-04)

First release.

- Research Flow (CrewAI Flow) with plan, research, evidence, synthesis, review and report stages.
- Crews for the research director, four research specialists, evidence analyst, synthesis and critical review.
- Source ledger: search results receive IDs; citations resolve against the ledger.
- Deterministic gates for plan, agent output, evidence, citations, review and report structure.
- Bounded retries: research rounds by depth, revision rounds capped at two, per-agent attempts with backoff.
- Demo mode on synthetic fixtures; live mode with Gemini (verified once end to end) and Serper search.
- CLI: `research`, `demo`, `doctor`.
- PowerShell scripts for setup, demo, live research and tests.
- 64 unit and integration tests.
