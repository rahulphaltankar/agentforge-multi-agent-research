"""The executor interface shared by demo and live modes.

The Flow depends only on this interface, so gates, retries and reporting behave identically in
both modes. The only difference is where agent output comes from: a fixture (demo) or CrewAI
agents calling an LLM and a search API (live).
"""

from __future__ import annotations

from typing import Protocol

from agentforge.models import (
    AgentResult,
    EvidenceAnalysisOutput,
    ResearchPlan,
    ReviewReport,
    SynthesisDraft,
    Workstream,
)
from agentforge.tools.search import SourceLedger


class AgentExecutionError(RuntimeError):
    """An agent failed to return schema-valid output after its bounded attempts."""


class ResearchExecutor(Protocol):
    mode: str
    provider_label: str
    ledger: SourceLedger

    def plan(self, question: str) -> ResearchPlan: ...

    def research(
        self, plan: ResearchPlan, workstream: Workstream, gaps: list[str], round_no: int
    ) -> AgentResult: ...

    def assess(
        self, plan: ResearchPlan, results: list[AgentResult], round_no: int
    ) -> EvidenceAnalysisOutput: ...

    def synthesise(
        self,
        plan: ResearchPlan,
        results: list[AgentResult],
        feedback: list[str],
        revision_no: int,
    ) -> SynthesisDraft: ...

    def review(
        self, plan: ResearchPlan, draft: SynthesisDraft, revision_no: int
    ) -> ReviewReport: ...
