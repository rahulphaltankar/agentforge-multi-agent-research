"""Integration tests: run the real CrewAI Flow with deterministic executors.

Demo-executor runs prove the whole pipeline end to end. Scripted-executor runs break one gate at a
time and check that the run halts, the retry limits hold, and no report is published from a
failed gate.
"""

from __future__ import annotations

import json

import pytest

from agentforge.crews.demo import DemoExecutor
from agentforge.flows.research_flow import ResearchFlow, RunConfig
from agentforge.models import (
    EvidenceAnalysisOutput,
    ReviewFinding,
    ReviewReport,
    SourceClass,
    SourceClassificationItem,
    SynthesisClaim,
    SynthesisDraft,
    SynthesisSection,
)

QUESTION = "Analyse the commercial opportunities of an AI-native security startup in Europe."


def _run_flow(executor, run_dir, max_research_rounds=2, max_revision_rounds=2):
    run_dir.mkdir(parents=True, exist_ok=True)
    flow = ResearchFlow()
    flow.configure(
        executor,
        RunConfig(run_dir=run_dir, mode=executor.mode, provider_label=executor.provider_label),
    )
    flow.state.question = QUESTION
    flow.state.max_research_rounds = max_research_rounds
    flow.state.max_revision_rounds = max_revision_rounds
    flow.kickoff()
    flow.write_status()
    return flow.state


def _events(run_dir):
    return [
        json.loads(line)
        for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]


# ----- full demo path ------------------------------------------------------------------


def test_demo_pipeline_completes_with_both_retry_loops(tmp_path):
    run_dir = tmp_path / "demo"
    state = _run_flow(DemoExecutor(), run_dir)

    assert state.status == "completed"
    # Fixture round 1 has only commentary for regulation: the evidence gate must fail, then pass.
    assert state.research_round == 2
    # Fixture draft 1 has an unsourced fact and an unaddressed high finding: revision must run.
    assert state.revision_round == 2
    assert (run_dir / "report.md").is_file()

    gate_events = [e for e in _events(run_dir) if "gate" in e["message"]]
    outcomes = [(e["step"], "PASSED" in e["message"]) for e in gate_events]
    assert ("evidence", False) in outcomes and ("evidence", True) in outcomes
    assert ("synthesis", False) in outcomes and ("synthesis", True) in outcomes
    assert ("review", False) in outcomes and ("review", True) in outcomes


def test_demo_report_is_labelled_and_has_no_unsupported_claims(tmp_path):
    run_dir = tmp_path / "demo"
    _run_flow(DemoExecutor(), run_dir)
    report = (run_dir / "report.md").read_text(encoding="utf-8")
    assert "DEMO MODE" in report
    assert "[UNSUPPORTED" not in report
    assert "## References and Source Register" in report
    for heading in ["Executive Summary", "Market Analysis", "Regulatory Analysis", "Conclusion"]:
        assert f"## {heading}" in report


def test_demo_report_source_register_lists_every_citation(tmp_path):
    run_dir = tmp_path / "demo"
    _run_flow(DemoExecutor(), run_dir)
    report = (run_dir / "report.md").read_text(encoding="utf-8")
    register_part = report.split("## References and Source Register")[1]
    for sid in ["S01", "S03", "S08"]:
        assert f"| {sid} |" in register_part
    assert "https://example.com/demo/reg/primary-text" in register_part


def test_demo_run_status_file_is_written(tmp_path):
    run_dir = tmp_path / "demo"
    _run_flow(DemoExecutor(), run_dir)
    status = json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "completed"
    assert status["mode"] == "demo"
    assert status["report_path"].endswith("report.md")


# ----- failure paths: scripted executors -------------------------------------------------


class PlanWithUnknownObjective(DemoExecutor):
    def plan(self, question):
        plan = super().plan(question)
        broken = plan.workstreams[0].model_copy(update={"objective_ids": ["O9"]})
        return plan.model_copy(update={"workstreams": [broken, *plan.workstreams[1:]]})


class EvidenceNeverSufficient(DemoExecutor):
    """Every source is classified as unverified, so the deterministic evidence gate can never pass."""

    def assess(self, plan, results, round_no) -> EvidenceAnalysisOutput:
        base = super().assess(plan, results, round_no)
        unverified = [
            SourceClassificationItem(source_id=s.id, classification=SourceClass.UNVERIFIED)
            for s in self.ledger.all()
        ]
        return base.model_copy(
            update={"classifications": unverified, "gaps": [f"gap persists in round {round_no}"]}
        )


class SynthesisCitesUnknownSource(DemoExecutor):
    def synthesise(self, plan, results, feedback, revision_no):
        return SynthesisDraft(
            sections=[
                SynthesisSection(
                    heading="Executive Summary",
                    claims=[SynthesisClaim(text="fabricated", kind="fact", source_ids=["S99"])],
                ),
                *[
                    SynthesisSection(
                        heading=h, claims=[SynthesisClaim(text="ok", kind="interpretation")]
                    )
                    for h in plan.report_sections
                    if h != "Executive Summary"
                ],
            ]
        )


class ReviewNeverAddressed(DemoExecutor):
    def review(self, plan, draft, revision_no) -> ReviewReport:
        return ReviewReport(
            answers_question=True,
            findings=[
                ReviewFinding(id="R9", severity="high", summary="still wrong", addressed=False)
            ],
        )


def test_invalid_plan_halts_before_any_research(tmp_path):
    run_dir = tmp_path / "plan"
    state = _run_flow(PlanWithUnknownObjective(), run_dir)
    assert state.status == "failed"
    assert state.research_round == 0
    assert "plan gate failed" in state.halt_reason
    assert not (run_dir / "report.md").exists()


def test_evidence_gate_stops_at_research_round_limit(tmp_path):
    run_dir = tmp_path / "evidence"
    state = _run_flow(EvidenceNeverSufficient(), run_dir, max_research_rounds=2)
    assert state.status == "failed"
    assert state.research_round == 2  # bounded: never exceeds the configured limit
    assert state.revision_round == 0  # no synthesis happens on insufficient evidence
    assert "evidence gate failed after 2 research round(s) (limit 2)" in state.halt_reason
    assert not (run_dir / "report.md").exists()


def test_quick_depth_allows_no_re_research(tmp_path):
    run_dir = tmp_path / "quick"
    state = _run_flow(EvidenceNeverSufficient(), run_dir, max_research_rounds=1)
    assert state.research_round == 1
    assert state.status == "failed"


def test_unregistered_citation_never_reaches_the_report(tmp_path):
    run_dir = tmp_path / "citation"
    state = _run_flow(SynthesisCitesUnknownSource(), run_dir, max_revision_rounds=2)
    assert state.status == "failed"
    assert state.revision_round == 2  # revision loop ran to its bound
    assert "synthesis/review gates failed after bounded revision" in state.halt_reason
    assert not (run_dir / "report.md").exists()


def test_unaddressed_high_review_finding_blocks_publication(tmp_path):
    run_dir = tmp_path / "review"
    state = _run_flow(ReviewNeverAddressed(), run_dir, max_revision_rounds=2)
    assert state.status == "failed"
    assert state.revision_round == 2
    assert not (run_dir / "report.md").exists()


def test_run_status_records_failure_reason(tmp_path):
    run_dir = tmp_path / "status"
    _run_flow(EvidenceNeverSufficient(), run_dir)
    status = json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "failed"
    assert status["report_path"] is None
    assert status["halt_reason"]


@pytest.mark.parametrize("cls", [PlanWithUnknownObjective, EvidenceNeverSufficient])
def test_failed_runs_leave_no_report_file(tmp_path, cls):
    run_dir = tmp_path / cls.__name__
    _run_flow(cls(), run_dir)
    assert list(run_dir.glob("report*.md")) == []
