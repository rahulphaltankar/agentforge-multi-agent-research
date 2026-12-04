# Architecture

## Layers

| Layer | Package | Responsibility |
|---|---|---|
| Entry points | `agentforge/cli.py`, `agentforge/__main__.py` | argument parsing, console output |
| Services | `agentforge/services/` | run creation, executor selection, environment doctor |
| Orchestration | `agentforge/flows/research_flow.py` | CrewAI Flow: state, routing, bounded loops |
| Execution | `agentforge/crews/` | `ResearchExecutor` interface; `DemoExecutor` (fixtures) and `LiveExecutor` (CrewAI crews) |
| Agents and tasks | `agentforge/agents/`, `agentforge/tasks/` | role definitions and task prompts |
| Tools | `agentforge/tools/search.py` | Serper client, source ledger, CrewAI search tool |
| Evaluation | `agentforge/evaluation/gates.py` | deterministic quality gates |
| Reporting | `agentforge/reporting/report.py` | Markdown report and source register |
| Data | `agentforge/models/schemas.py` | Pydantic models for every hand-off |
| Configuration | `agentforge/config.py` | environment loading and validation |

## Dependency direction

Entry points depend on services. Services depend on the Flow and on executors. The Flow depends only on the `ResearchExecutor` protocol and on gates, models and reporting. Executors depend on agents, tasks and tools. Nothing below the Flow imports the Flow, so there are no cycles.

## Key design points

- **One pipeline, two executors.** Demo and live modes share the Flow, the gates, the retries and the report code. Only the source of agent output differs.
- **The ledger is the source of truth for sources.** Every search result passes through `SourceLedger.add`, which assigns the ID and URL. Agents never supply URLs.
- **Structured hand-offs.** Each agent returns a Pydantic model. Output schemas used with CrewAI (`AgentFindings`, `EvidenceAnalysisOutput`) carry no URLs or ledger IDs.
- **Explicit failure.** Configuration errors, search failures and agent failures stop the run with a recorded reason. There is no silent fallback to another model or to mock data.

## Run artefacts

Each run creates `output/<mode-folder>/<timestamp>-<slug>/` containing:

- `events.jsonl`: one JSON line per step, including every gate outcome.
- `run_status.json`: final status, rounds used, report path and halt reason.
- `report.md`: only when every gate has passed.
