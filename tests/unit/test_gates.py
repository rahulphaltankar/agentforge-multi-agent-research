from agentforge.evaluation import (
    check_agent_results,
    check_evidence,
    check_plan,
    check_report,
    check_review,
    check_synthesis,
    source_register,
)
from agentforge.models import (
    AgentResult,
    Finding,
    Objective,
    ResearchPlan,
    ReviewFinding,
    ReviewReport,
    Source,
    SourceClass,
    SourceOrigin,
    SynthesisClaim,
    SynthesisDraft,
    SynthesisSection,
    Workstream,
)

AGENTS = ["market_research", "regulatory_research"]


def _src(
    i: int, cls: SourceClass = SourceClass.REPUTABLE_SECONDARY, found_by: str = "market_research"
) -> Source:
    return Source(
        id=f"S{i:02d}",
        url=f"https://example.com/s{i}",
        origin=SourceOrigin.LIVE_SEARCH,
        classification=cls,
        found_by=found_by,
    )


def _plan(objective_ids=("O1",), workstream_refs=("O1",)) -> ResearchPlan:
    return ResearchPlan(
        question="A sufficiently long research question",
        objectives=[Objective(id=o, text=f"Objective {o}") for o in objective_ids],
        workstreams=[
            Workstream(
                agent="market_research", objective_ids=list(workstream_refs), questions=["q1"]
            )
        ],
        report_sections=["Executive Summary", "Conclusion"],
    )


# ----- plan -----


def test_plan_gate_passes_for_consistent_plan():
    assert check_plan(_plan()).passed


def test_plan_gate_fails_when_workstream_references_unknown_objective():
    result = check_plan(_plan(objective_ids=("O1",), workstream_refs=("O9",)))
    assert not result.passed
    assert any("unknown objectives" in f for f in result.failures)


# ----- agent outputs -----


def test_agent_output_citing_unknown_source_fails():
    finding = Finding(id="F01", claim="c", kind="fact", source_ids=["S99"])
    result = check_agent_results(
        [AgentResult(agent="market_research", findings=[finding], sources=[_src(1)])]
    )
    assert not result.passed


def test_no_agent_results_fails():
    assert not check_agent_results([]).passed


# ----- evidence: deterministic blocking checks only -----


def test_evidence_gate_requires_minimum_sources():
    register = [_src(1), _src(2, found_by="regulatory_research")]
    result = check_evidence(register, AGENTS)
    assert any("only 2 unique sources" in f for f in result.failures)


def test_evidence_gate_requires_primary_or_reputable_source_overall():
    register = [_src(i, SourceClass.INDUSTRY_COMMENTARY) for i in range(1, 4)]
    result = check_evidence(register, [])
    assert any("primary or reputable" in f for f in result.failures)


def test_evidence_gate_requires_a_usable_source_for_each_workstream():
    register = [
        _src(1, SourceClass.PRIMARY, found_by="market_research"),
        _src(2, SourceClass.PRIMARY, found_by="market_research"),
        _src(3, SourceClass.INDUSTRY_COMMENTARY, found_by="regulatory_research"),
    ]
    result = check_evidence(register, AGENTS)
    assert not result.passed
    assert any(
        "regulatory_research has no primary or reputable source" in f for f in result.failures
    )


def test_evidence_gate_passes_when_every_workstream_is_sourced():
    register = [
        _src(1, SourceClass.PRIMARY, found_by="market_research"),
        _src(2, SourceClass.REPUTABLE_SECONDARY, found_by="regulatory_research"),
        _src(3, SourceClass.INDUSTRY_COMMENTARY, found_by="market_research"),
    ]
    assert check_evidence(register, AGENTS).passed


def test_source_register_deduplicates_by_url():
    dup = _src(1)
    results = [
        AgentResult(agent="a", sources=[dup]),
        AgentResult(agent="b", sources=[dup.model_copy(update={"id": "S07"})]),
    ]
    assert len(source_register(results)) == 1


# ----- synthesis -----


def test_fact_claim_without_source_fails_synthesis_gate():
    draft = SynthesisDraft(
        sections=[
            SynthesisSection(
                heading="Regulatory Analysis",
                claims=[SynthesisClaim(text="unsourced", kind="fact", source_ids=[])],
            )
        ]
    )
    assert not check_synthesis(draft, [_src(1)]).passed


def test_synthesis_citing_unregistered_source_fails():
    draft = SynthesisDraft(
        sections=[
            SynthesisSection(
                heading="Market Analysis",
                claims=[SynthesisClaim(text="x", kind="fact", source_ids=["S42"])],
            )
        ]
    )
    assert not check_synthesis(draft, [_src(1)]).passed


def test_interpretation_without_source_is_allowed_by_synthesis_gate():
    draft = SynthesisDraft(
        sections=[
            SynthesisSection(
                heading="Conclusion",
                claims=[SynthesisClaim(text="opinion", kind="interpretation", source_ids=[])],
            )
        ]
    )
    assert check_synthesis(draft, [_src(1)]).passed


# ----- review -----


def test_review_gate_fails_on_unaddressed_high_finding():
    review = ReviewReport(
        answers_question=True,
        findings=[ReviewFinding(id="R1", severity="high", summary="s", addressed=False)],
    )
    assert not check_review(review).passed


def test_review_gate_passes_when_high_findings_addressed():
    review = ReviewReport(
        answers_question=True,
        findings=[
            ReviewFinding(id="R1", severity="high", summary="s", addressed=True),
            ReviewFinding(id="R2", severity="low", summary="s", addressed=False),
        ],
    )
    assert check_review(review).passed


def test_review_gate_fails_when_question_unanswered():
    assert not check_review(ReviewReport(answers_question=False)).passed


# ----- report -----


def test_report_gate_rejects_empty_output():
    assert not check_report("   ", ["Conclusion"]).passed


def test_report_gate_requires_every_section_and_register():
    markdown = "# T\n\n## Conclusion\n\nok\n"
    result = check_report(markdown, ["Conclusion", "Market Analysis"])
    assert any("Market Analysis" in f for f in result.failures)
    assert any("source register" in f for f in result.failures)


def test_report_gate_rejects_unsupported_marker():
    markdown = "## Conclusion\n\n[UNSUPPORTED: no source]\n\n## References and Source Register\n"
    assert not check_report(markdown, ["Conclusion"]).passed
