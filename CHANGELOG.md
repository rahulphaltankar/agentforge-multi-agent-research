# Changelog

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
