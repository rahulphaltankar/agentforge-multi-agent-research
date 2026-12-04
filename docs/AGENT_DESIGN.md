# Agent design

Each agent has one responsibility, a defined output, and written boundaries. The definitions live in `agentforge/agents/definitions.py`; task prompts live in `agentforge/tasks/definitions.py`.

## Research Director

- **Input:** the research question.
- **Output:** `ResearchPlan`: objectives (O1, O2, ...), workstreams (one per specialist, referencing objective IDs), report sections.
- **Boundaries:** plans only; does not research facts. The plan gate checks that every workstream references a real objective.
- **Tools:** none.

## Market, Technical, Regulatory and Competitive research agents

- **Input:** their objectives, questions, and evidence gaps from the previous round.
- **Output:** `AgentFindings`: a summary and findings. Each finding has a kind (fact, interpretation, estimate, assumption, recommendation, unknown) and source IDs.
- **Tools:** web search. Results are recorded in the ledger and returned as numbered source IDs.
- **Boundaries:** cite only returned IDs; never invent a URL, statistic or source. A fact must cite at least one source (enforced by the `Finding` model).
- **Bounds:** at most 8 tool iterations per run; a timeout per attempt; up to three attempts with backoff.

The regulatory agent is told to say when a primary text was not found rather than inventing legislation.

## Evidence Analyst

- **Input:** all sources and the specialists' findings.
- **Output:** `EvidenceAnalysisOutput`: a classification for each source (primary, reputable secondary, industry commentary, unverified), duplicate groups, unsupported finding IDs, contradictions and gaps.
- **Note:** classifications are applied to the ledger. Gap notes and unsupported flags are disclosed in the report and guide re-research. They do not block a run on their own.

## Synthesis Agent

- **Input:** findings and the source register.
- **Output:** `SynthesisDraft`: sections with claims, each with a kind and source IDs.
- **Boundaries:** no factual claim without a registered source. The citation gate rejects any fact without a source or with an unknown ID.

## Critical Review Agent

- **Input:** the draft.
- **Output:** `ReviewReport`: whether the draft answers the question, and findings with severity (high, medium, low) and a recommended correction.
- **Gate:** the draft fails review if it does not answer the question, or if any high-severity finding is unaddressed.

## Adding an agent

See the README section "Adding a new agent". Every new agent needs a spec with boundaries, a task that states its citation rules, and a gate or test that checks its output.
