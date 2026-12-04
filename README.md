# AgentForge

An extensible multi-agent research application built with [CrewAI](https://github.com/crewAIInc/crewAI). It takes a research question, splits it into workstreams, runs specialist agents that search the web, checks the evidence and citations with deterministic quality gates, and writes a structured Markdown report with a source register.

## Problem statement

A single LLM prompt that "writes a research article" produces fluent text with unverifiable claims. AgentForge separates the work: a planner decomposes the question, specialists gather sources, an evidence analyst classifies them, a synthesiser drafts, and a reviewer challenges the draft. Code, not the model, decides whether a stage passed.

## Features

- Multi-agent workflow: Research Director, four research specialists, Evidence Analyst, Synthesis Agent, Critical Review Agent.
- CrewAI Crews for agent work and a CrewAI Flow for orchestration, routing and bounded retries.
- Citation discipline: search results are recorded in a source ledger with IDs (S01, S02, ...). Agents cite IDs; the code resolves them. An agent cannot cite a URL that no search returned.
- Deterministic quality gates for plan, agent output, evidence, synthesis, review and report structure.
- Disclosed evidence gaps: the evidence analyst's notes are printed in the report rather than blocking it.
- A demo mode that runs the same pipeline on clearly labelled synthetic fixtures, with no keys and no network.
- Structured run logs (`events.jsonl`) and a run status file (`run_status.json`) for every run.
- Windows PowerShell scripts for setup, demo, live research and tests.

## Use it in your browser (no coding needed)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
.\.venv\Scripts\python.exe -m agentforge web
```

Then open the address it prints (usually http://localhost:8501).

- **Try the demo** first: it needs no keys and uses made-up example data.
- **Run live research** with your own keys: a free Gemini API key and a free Serper key for web search. The app walks you through getting both.
- Your keys are used only for the run you start, are held in memory, are never saved to disk or logs, and are removed from the run folder when it finishes.

## Architecture

```mermaid
flowchart TD
    U[User question] --> F[ResearchFlow - CrewAI Flow]
    F --> P[Research Director crew]
    P --> G0{Plan gate}
    G0 --> R[Specialist research crew]
    R --> M[Market] & T[Technical] & L[Regulatory] & C[Competitive]
    M & T & L & C --> SL[(Source ledger)]
    R --> E[Evidence Analyst crew]
    E --> G1{Evidence gate - deterministic}
    G1 -- fail, rounds left --> R
    G1 -- pass --> S[Synthesis crew]
    S --> G2{Citation gate}
    G2 --> V[Critical Review crew]
    V --> G3{Review gate}
    G3 -- fail, revisions left --> S
    G3 -- pass --> RP[Report renderer]
    RP --> G4{Report gate}
    G4 -- pass --> OUT[(report.md)]
    G0 & G1 & G2 & G3 & G4 -. fail with no retries left .-> H[Halt: run_status.json, no report]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/WORKFLOW.md](docs/WORKFLOW.md) and [docs/AGENT_DESIGN.md](docs/AGENT_DESIGN.md).

## Why CrewAI Crews and Flows

- **Crews** hold collaborative, language-model-driven work: a research specialist that searches and reasons, a synthesiser that writes. Each crew run is bounded by an iteration limit and a timeout.
- **Flows** hold deterministic orchestration: which step runs next, which gate decides, how many rounds are allowed. Keeping control flow in code makes retries bounded and auditable.

## Agent responsibilities

| Agent | Responsibility | Tools | Output |
|---|---|---|---|
| Research Director | Decompose the question into objectives and workstreams | none | `ResearchPlan` |
| Market Research | Market developments, participants, barriers | web search | findings with source IDs |
| Technical Research | Architectures, dependencies, operational challenges | web search | findings with source IDs |
| Regulatory Research | Regulations, primary texts, uncertainty | web search | findings with source IDs |
| Competitive Intelligence | Competitors, documented capabilities, gaps | web search | findings with source IDs |
| Evidence Analyst | Classify sources; flag duplicates, unsupported findings, gaps | none | `EvidenceAnalysisOutput` |
| Synthesis | Write sections that answer the question | none | `SynthesisDraft` |
| Critical Review | Challenge the draft; severity-rated findings | none | `ReviewReport` |

Full boundaries are in [docs/AGENT_DESIGN.md](docs/AGENT_DESIGN.md).

## Technology stack

- Python 3.11 (3.10 to 3.13 supported by CrewAI; this project was run on 3.11.9)
- CrewAI 1.15.49 and crewai-tools 1.15.49, LiteLLM for provider routing
- Pydantic 2 for every structured hand-off
- Serper (Google search API) for web search
- pytest, ruff

## Installation (Windows PowerShell)

```powershell
git clone https://github.com/rahulphaltankar/agentforge-multi-agent-research.git
cd agentforge-multi-agent-research
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

The setup script creates a project-local `.venv`, installs the package and development tools into it, and checks that the key imports work. It does not change any global PowerShell policy. Details and troubleshooting are in [docs/INSTALLATION.md](docs/INSTALLATION.md).

## API configuration

Copy `.env.example` to `.env` and fill in the values you need. Never commit `.env`.

| Variable | Needed for |
|---|---|
| `LLM_PROVIDER`, `LLM_MODEL` | live mode |
| `GEMINI_API_KEY` (or the key for another provider) | live mode |
| `SERPER_API_KEY` | live mode (web search) |

Demo mode needs none of these. Full reference: [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Usage

```powershell
.\.venv\Scripts\python.exe -m agentforge --help
.\.venv\Scripts\python.exe -m agentforge doctor
.\.venv\Scripts\python.exe -m agentforge demo
.\.venv\Scripts\python.exe -m agentforge research --topic "AI cybersecurity startups in Europe" --depth standard
```

Depths: `quick` (one research round), `standard` (two), `deep` (three). Revision rounds are capped at two.

## Demo

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_demo.ps1
```

The demo runs the whole pipeline on synthetic fixtures under `example.com`. Its report is labelled **DEMO MODE** and its sources are not evidence. A sample is in [output/demo](output/demo/). The demo exercises both retry loops: the evidence gate fails on round 1 (regulatory sources are only commentary) and passes on round 2; the review gate fails on draft 1 and passes on draft 2.

## Live research

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_research.ps1 -Topic "AI cybersecurity startups in Europe" -Depth standard
```

Live mode checks its configuration first and refuses to start if a key or model is missing. It never falls back to another model or to mock data.

Live output from the sample question is not committed; live runs can contain sensitive research and are excluded by `.gitignore`.

## Testing

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1
```

Runs ruff lint, ruff format check, byte-compilation, and pytest. The 64 tests need no API keys or network access. See [docs/TESTING.md](docs/TESTING.md).

## Sample report

The demo report at [output/demo](output/demo/) shows the report structure: labelled claims, inline source IDs, disclosed gaps, a critical review section and a source register.

## Limitations

- Live research has been run once end to end (Gemini, sample question). Results vary between runs.
- The system checks that citations resolve to retrieved URLs. It does not read the pages, so it cannot confirm that a source supports a claim.
- Search coverage depends on Serper's index and the query wording.
- Only Gemini has been exercised live. Other providers are configured but untested.
- The evidence analyst's labels (primary, reputable, etc.) are model judgements, not verified source metadata.
- No cost tracking is implemented.
- Docker files are provided but the Docker build has not been verified (see [docs/DECISIONS.md](docs/DECISIONS.md)).

## Roadmap

- Read retrieved pages and check claims against their text.
- Retry individual failed agents without restarting the flow.
- Provider cost and token tracking where usage metadata is available.
- More search tools (for example, a fetch tool for specific documents).
- Verified Docker build and CI.

## Security considerations

Secrets are read from environment variables and `.env`, never from source. The doctor command reports whether a variable is set, not its value. Search results and model output are treated as untrusted data. Generated outputs are excluded from version control. See [docs/SECURITY.md](docs/SECURITY.md).

## Adding a new agent

1. Add an `AgentSpec` in `agentforge/agents/definitions.py`.
2. Add a task builder in `agentforge/tasks/definitions.py` that states its inputs and citation rules.
3. For a research specialist, add its key to the `Workstream.agent` literal in `agentforge/models/schemas.py` and to the planner's list in the task description.
4. Add a gate check if the agent's output needs one, in `agentforge/evaluation/gates.py`.
5. Add tests in `tests/unit/` and extend the demo fixture if the agent should appear in demo mode.

## Adding a new research tool

1. Implement the search or fetch call in `agentforge/tools/` (a client with a timeout and bounded retries).
2. Record each result in the `SourceLedger`, so it receives an ID. Tools must not return citations the ledger does not know.
3. Wrap it in a CrewAI tool (see `build_search_tool` in `agentforge/tools/search.py`) and attach it to the agents that need it.

## Configuring a different LLM provider

Set `LLM_PROVIDER` to a supported value (`gemini`, `mistral`, `deepseek`, `openai`, `anthropic`), set `LLM_MODEL` to an exact model identifier that the provider serves, and set that provider's key variable. The LiteLLM route is used (`is_litellm=True`), so any LiteLLM-supported model string works once it is added to the provider mapping in `agentforge/config.py`. Verify the model with a single test call first. See [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Project status

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for what is verified, what is not, and what remains.

## License

MIT. See [LICENSE](LICENSE).
