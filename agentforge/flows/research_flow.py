"""The research workflow as a CrewAI Flow.

The Flow owns deterministic orchestration: state transitions, gate-based routing and bounded
retry loops. The executor it calls owns the agent work (CrewAI crews in live mode, fixtures in
demo mode). Every gate is code in ``agentforge.evaluation``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel, Field

from agentforge.crews.base import AgentExecutionError, ResearchExecutor
from agentforge.evaluation import (
    GateResult,
    check_agent_results,
    check_evidence,
    check_plan,
    check_report,
    check_review,
    check_synthesis,
)
from agentforge.models import (
    AgentResult,
    ResearchPlan,
    ReviewReport,
    SynthesisDraft,
)
from agentforge.reporting import render_report
from agentforge.tools.search import SearchError
from agentforge.utils.redact import redact
from agentforge.utils.run_log import RunLog


class ResearchState(BaseModel):
    question: str = ""
    max_research_rounds: int = 2
    max_revision_rounds: int = 2
    research_round: int = 0
    revision_round: int = 0
    status: str = "running"
    plan: ResearchPlan | None = None
    results: list[AgentResult] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    evidence_failures: list[str] = Field(default_factory=list)
    disclosed_gaps: list[str] = Field(default_factory=list)
    draft: SynthesisDraft | None = None
    review: ReviewReport | None = None
    synthesis_failures: list[str] = Field(default_factory=list)
    review_failures: list[str] = Field(default_factory=list)
    report_path: str | None = None
    halt_reason: str | None = None


@dataclass
class RunConfig:
    run_dir: Path
    mode: str
    provider_label: str
    secrets: tuple[str, ...] = ()  # redacted from every log, status file and halt reason


class ResearchFlow(Flow[ResearchState]):
    """Plan -> research -> evidence gate -> (bounded re-research) -> synthesis -> review gate
    -> (bounded revision) -> report gate -> publish. Failed gates halt the run; nothing is published
    from a failed gate."""

    def configure(self, executor: ResearchExecutor, run: RunConfig) -> None:
        self._executor = executor
        self._run = run
        self._log = RunLog(run.run_dir / "events.jsonl", secrets=run.secrets)

    # ----- planning -----------------------------------------------------------------

    @start()
    def plan_step(self):
        self._log.event("plan", "Research Director decomposing the question", mode=self._run.mode)
        try:
            plan = self._executor.plan(self.state.question)
        except (AgentExecutionError, SearchError) as exc:
            return self._halt(f"planning failed: {exc}")
        gate = check_plan(plan)
        self.state.plan = plan
        if not gate.passed:
            return self._halt("plan gate failed: " + "; ".join(gate.failures))
        self._log.event(
            "plan",
            "Plan accepted",
            objectives=len(plan.objectives),
            workstreams=[w.agent for w in plan.workstreams],
        )
        return plan

    # ----- research (specialist crew) --------------------------------------------------

    @listen(or_(plan_step, "research_again"))
    def research_step(self, _=None):
        if self.state.status != "running":
            return None
        self.state.research_round += 1
        round_no = self.state.research_round
        results: list[AgentResult] = []
        for workstream in self.state.plan.workstreams:
            self._log.event("research", "Agent started", agent=workstream.agent, round=round_no)
            try:
                result = self._executor.research(
                    self.state.plan, workstream, self.state.gaps, round_no
                )
            except (AgentExecutionError, SearchError) as exc:
                return self._halt(f"research failed for {workstream.agent}: {exc}")
            self._log.event(
                "research",
                "Agent finished",
                agent=workstream.agent,
                round=round_no,
                findings=len(result.findings),
                sources=len(result.sources),
            )
            results.append(result)
        self.state.results = results
        gate = check_agent_results(results)
        if not gate.passed:
            return self._halt("agent output gate failed: " + "; ".join(gate.failures))
        return results

    # ----- evidence analysis and gate ----------------------------------------------------

    @listen(research_step)
    def evidence_step(self, _=None):
        if self.state.status != "running":
            return None
        round_no = self.state.research_round
        self._log.event("evidence", "Evidence Analyst classifying sources", round=round_no)
        try:
            output = self._executor.assess(self.state.plan, self.state.results, round_no)
        except AgentExecutionError as exc:
            return self._halt(f"evidence analysis failed: {exc}")
        ledger = self._executor.ledger
        known_ids = {s.id for s in ledger.all()}
        unknown = sorted(
            {c.source_id for c in output.classifications if c.source_id not in known_ids}
        )
        for item in output.classifications:
            if item.source_id in known_ids:
                ledger.set_classification(item.source_id, item.classification)

        # The ledger holds the classifications just applied; the per-agent snapshots do not.
        register = ledger.all()
        deterministic_unsupported = [
            f.id
            for r in self.state.results
            for f in r.findings
            if f.kind == "fact" and not f.source_ids
        ]
        # Analyst notes are judgements: they guide re-research and are disclosed in the report.
        disclosed = list(output.gaps)
        disclosed += [
            f"evidence analyst flagged finding {fid} as unsupported"
            for fid in output.unsupported_finding_ids
        ]
        disclosed += output.contradictions
        if unknown:
            disclosed.append(f"classifications cite unknown source ids {unknown}")
        self.state.gaps = disclosed
        self.state.disclosed_gaps = disclosed

        # Blocking checks are deterministic code only.
        gate: GateResult = check_evidence(register, [w.agent for w in self.state.plan.workstreams])
        if deterministic_unsupported:
            gate.failures.append("facts without a source: " + ", ".join(deterministic_unsupported))
        self.state.evidence_failures = gate.failures
        self._log.event(
            "evidence",
            "Evidence gate " + ("PASSED" if gate.passed else "FAILED"),
            round=round_no,
            unique_sources=len(register),
            failures=gate.failures,
        )
        return register

    @router(evidence_step)
    def route_after_evidence(self, _=None):
        if self.state.status != "running":
            return "halt"
        if not self.state.evidence_failures:
            return "synthesise"
        if self.state.research_round < self.state.max_research_rounds:
            self._log.event(
                "evidence", "Targeted re-research", next_round=self.state.research_round + 1
            )
            return "research_again"
        return self._halt(
            f"evidence gate failed after {self.state.research_round} research round(s) "
            f"(limit {self.state.max_research_rounds}): " + "; ".join(self.state.evidence_failures)
        )

    # ----- synthesis, review and revision loop -----------------------------------------------

    @listen(or_("synthesise", "revise_synthesis"))
    def synthesise_step(self, _=None):
        if self.state.status != "running":
            return None
        self.state.revision_round += 1
        feedback = self.state.synthesis_failures + self.state.review_failures
        self._log.event(
            "synthesis",
            "Synthesis Agent drafting",
            revision=self.state.revision_round,
            feedback=len(feedback),
        )
        try:
            draft = self._executor.synthesise(
                self.state.plan, self.state.results, feedback, self.state.revision_round
            )
        except AgentExecutionError as exc:
            return self._halt(f"synthesis failed: {exc}")
        self.state.draft = draft
        gate = check_synthesis(draft, self._executor.ledger.all())
        self.state.synthesis_failures = gate.failures
        self._log.event(
            "synthesis",
            "Synthesis citation gate " + ("PASSED" if gate.passed else "FAILED"),
            failures=gate.failures,
        )
        return draft

    @listen(synthesise_step)
    def review_step(self, _=None):
        if self.state.status != "running":
            return None
        self._log.event(
            "review",
            "Critical Review Agent challenging the draft",
            revision=self.state.revision_round,
        )
        try:
            review = self._executor.review(
                self.state.plan, self.state.draft, self.state.revision_round
            )
        except AgentExecutionError as exc:
            return self._halt(f"review failed: {exc}")
        self.state.review = review
        gate = check_review(review)
        self.state.review_failures = gate.failures
        self._log.event(
            "review",
            "Review gate " + ("PASSED" if gate.passed else "FAILED"),
            findings=len(review.findings),
            failures=gate.failures,
            review_findings=[
                f"{f.id} ({f.severity}, {'addressed' if f.addressed else 'open'}): {f.summary}"
                for f in review.findings
            ],
        )
        return review

    @router(review_step)
    def route_after_review(self, _=None):
        if self.state.status != "running":
            return "halt"
        if not self.state.synthesis_failures and not self.state.review_failures:
            return "render"
        if self.state.revision_round < self.state.max_revision_rounds:
            self._log.event(
                "review",
                "Returning draft for revision",
                next_revision=self.state.revision_round + 1,
            )
            return "revise_synthesis"
        return self._halt(
            "synthesis/review gates failed after bounded revision: "
            + "; ".join(self.state.synthesis_failures + self.state.review_failures)
        )

    # ----- publication ----------------------------------------------------------------------

    @listen("render")
    def render_step(self, _=None):
        if self.state.status != "running":
            return None
        register = self._executor.ledger.all()
        markdown = render_report(
            plan=self.state.plan,
            synthesis=self.state.draft,
            review=self.state.review,
            register=register,
            mode=self._run.mode,
            provider_label=self._run.provider_label,
            disclosed_gaps=self.state.disclosed_gaps,
        )
        gate = check_report(markdown, self.state.plan.report_sections)
        self._log.event(
            "report",
            "Report gate " + ("PASSED" if gate.passed else "FAILED"),
            failures=gate.failures,
        )
        if not gate.passed:
            return self._halt("report gate failed: " + "; ".join(gate.failures))
        report_file = self._run.run_dir / "report.md"
        report_file.write_text(markdown, encoding="utf-8")
        self.state.report_path = str(report_file)
        self.state.status = "completed"
        self._log.event("report", "Report written", path=str(report_file))
        return report_file

    @listen("halt")
    def halt_step(self, _=None):
        self._log.event("halt", "Run halted; no report published", reason=self.state.halt_reason)
        return self.state.halt_reason

    # ----- helpers -----------------------------------------------------------------------

    def _halt(self, reason: str) -> str:
        self.state.status = "failed"
        self.state.halt_reason = redact(reason, self._run.secrets)
        return "halt"

    def write_status(self) -> None:
        """Called by the driver after kickoff, so the status file exists whichever step stopped the run."""
        status = {
            "status": self.state.status,
            "mode": self._run.mode,
            "provider": self._run.provider_label,
            "research_rounds": self.state.research_round,
            "revision_rounds": self.state.revision_round,
            "report_path": self.state.report_path,
            "halt_reason": self.state.halt_reason,
            "sources": len(self._executor.ledger.all()),
        }
        (self._run.run_dir / "run_status.json").write_text(
            json.dumps(status, indent=2), encoding="utf-8"
        )
