"""DEMO executor: replays the synthetic fixture through the same ledger, gates and flow as live mode.

It makes no network or LLM calls. Its output is always labelled DEMO in the report.
"""

from __future__ import annotations

import json
from importlib import resources

from agentforge.models import (
    AgentResult,
    EvidenceAnalysisOutput,
    Finding,
    ResearchPlan,
    ReviewReport,
    SourceClass,
    SourceClassificationItem,
    SourceOrigin,
    SynthesisClaim,
    SynthesisDraft,
    SynthesisSection,
    Workstream,
)
from agentforge.tools.search import SourceLedger


def _pick(rounds: list[dict], round_no: int) -> dict:
    """Round N uses the N-th fixture entry, or the last one if the fixture has fewer."""
    return rounds[min(round_no, len(rounds)) - 1]


class DemoExecutor:
    mode = "demo"
    provider_label = "none (synthetic fixtures)"

    def __init__(self) -> None:
        text = (
            resources.files("agentforge")
            .joinpath("fixtures/demo_research.json")
            .read_text(encoding="utf-8")
        )
        self._data = json.loads(text)
        self.ledger = SourceLedger()
        self._classification_by_url: dict[str, SourceClass] = {}

    def plan(self, question: str) -> ResearchPlan:
        base = ResearchPlan.model_validate(self._data["plan"])
        # The fixture plan is written for the sample question. A different question keeps the
        # fixture's objectives, and the report says so in its scope section.
        return base.model_copy(update={"question": question})

    def research(
        self, plan: ResearchPlan, workstream: Workstream, gaps: list[str], round_no: int
    ) -> AgentResult:
        entry = _pick(self._data["agents"][workstream.agent]["rounds"], round_no)
        ids_by_url: dict[str, str] = {}
        sources = []
        for item in entry["sources"]:
            source = self.ledger.add(
                url=item["url"],
                title=item["title"],
                origin=SourceOrigin.DEMO_FIXTURE,
                found_by=workstream.agent,
            )
            ids_by_url[item["url"]] = source.id
            self._classification_by_url[item["url"]] = SourceClass(item["classification"])
            sources.append(source)
        findings = [
            Finding(
                id=item["id"],
                claim=item["claim"],
                kind=item["kind"],
                source_ids=[ids_by_url[u] for u in item["source_refs"]],
            )
            for item in entry["findings"]
        ]
        return AgentResult(
            agent=workstream.agent, summary=entry["summary"], findings=findings, sources=sources
        )

    def assess(
        self, plan: ResearchPlan, results: list[AgentResult], round_no: int
    ) -> EvidenceAnalysisOutput:
        classifications = [
            SourceClassificationItem(
                source_id=s.id, classification=self._classification_by_url[s.url]
            )
            for s in self.ledger.all()
        ]
        for item in classifications:
            self.ledger.set_classification(item.source_id, item.classification)
        gap_key = "round_1_gaps" if round_no == 1 else "round_2_gaps"
        return EvidenceAnalysisOutput(
            classifications=classifications,
            gaps=list(self._data["evidence"][gap_key]),
        )

    def synthesise(
        self,
        plan: ResearchPlan,
        results: list[AgentResult],
        feedback: list[str],
        revision_no: int,
    ) -> SynthesisDraft:
        entry = self._data["synthesis"][min(revision_no, len(self._data["synthesis"])) - 1]
        ids_by_url = {s.url: s.id for s in self.ledger.all()}
        sections = []
        for section in entry["sections"]:
            claims = []
            for claim in section["claims"]:
                refs = claim.get("source_ids", claim.get("source_refs", []))
                claims.append(
                    SynthesisClaim(
                        text=claim["text"],
                        kind=claim["kind"],
                        source_ids=[ids_by_url[u] for u in refs if u in ids_by_url]
                        + [sid for sid in refs if sid.startswith("S")],
                    )
                )
            sections.append(SynthesisSection(heading=section["heading"], claims=claims))
        return SynthesisDraft(sections=sections)

    def review(self, plan: ResearchPlan, draft: SynthesisDraft, revision_no: int) -> ReviewReport:
        entry = self._data["reviews"][min(revision_no, len(self._data["reviews"])) - 1]
        return ReviewReport.model_validate(entry)
