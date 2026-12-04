# Workflow

The workflow is a CrewAI Flow (`agentforge/flows/research_flow.py`). Each step is a method; routers decide the next step from gate results.

## Steps

1. **plan** (start): the Research Director produces a `ResearchPlan`. Plan gate: objectives exist and every workstream references one. On failure, the run halts.
2. **research**: each specialist runs in turn and returns findings and sources. Output gate: every finding's source IDs resolve in the ledger. Runs again on re-research.
3. **evidence**: the Evidence Analyst classifies sources, which are applied to the ledger. Deterministic evidence gate:
   - at least 3 unique sources;
   - at least one primary or reputable source overall;
   - at least one primary or reputable source for each research workstream;
   - no fact without a source.
   Analyst gap notes are disclosed and passed to re-research.
4. **route after evidence**: pass goes to synthesis. Fail with research rounds left goes back to research. Fail with no rounds left halts the run.
5. **synthesis**: the Synthesis Agent drafts sections. Citation gate: facts have sources and every cited ID is registered.
6. **review**: the Critical Review Agent challenges the draft. Review gate: the draft answers the question and no high-severity finding is unaddressed.
7. **route after review**: passes go to render. Failures go back to synthesis (feedback included) while revision rounds remain; otherwise the run halts.
8. **render**: the Markdown report is built. Report gate: every planned section present, a source register present, no unsupported-claim markers. Only then is `report.md` written.

## Bounds

| Limit | Default | Where set |
|---|---|---|
| Research rounds | 2 (standard) | `--depth`: quick 1, standard 2, deep 3 |
| Revision rounds | 2 | `ResearchState.max_revision_rounds` |
| Attempts per agent | 3 | `AGENTFORGE_*` / `Settings.max_retries_per_agent` |
| Agent timeout | 600 s | `AGENTFORGE_AGENT_TIMEOUT_SECONDS` |
| Search attempts | 3 with backoff | `SerperClient` |
| Tool iterations per agent | 8 (research), 3 (others) | `agents/definitions.py` |

## Halting

A halt sets the run status to `failed`, records the reason, and writes `run_status.json`. No report is written. The reason names the gate and the failures, for example `evidence gate failed after 2 research round(s) (limit 2): ...`.
