"""Deterministic quality gates.

Every gate is plain code. A gate passes only when its checks pass. No gate
accepts an LLM's own statement that it passed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agentforge.models import (
    AgentResult,
    ResearchPlan,
    ReviewReport,
    Source,
    SourceClass,
    SynthesisDraft,
)

MIN_SOURCES_FOR_EVIDENCE = 3


@dataclass
class GateResult:
    name: str
    failures: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.failures


def check_plan(plan: ResearchPlan) -> GateResult:
    result = GateResult("research_plan")
    objective_ids = {o.id for o in plan.objectives}
    if len(objective_ids) != len(plan.objectives):
        result.failures.append("objective ids are not unique")
    for workstream in plan.workstreams:
        unknown = [oid for oid in workstream.objective_ids if oid not in objective_ids]
        if unknown:
            result.failures.append(
                f"workstream {workstream.agent} references unknown objectives {unknown}"
            )
    if not plan.report_sections:
        result.failures.append("plan defines no report sections")
    return result


def check_agent_results(results: list[AgentResult]) -> GateResult:
    """Each agent must return structured output whose citations resolve inside its own results."""
    result = GateResult("agent_outputs")
    if not results:
        result.failures.append("no agent results were returned")
    for agent_result in results:
        known = {s.id for s in agent_result.sources}
        for finding in agent_result.findings:
            missing = [sid for sid in finding.source_ids if sid not in known]
            if missing:
                result.failures.append(
                    f"{agent_result.agent} finding {finding.id} cites unknown sources {missing}"
                )
    return result


def source_register(results: list[AgentResult]) -> list[Source]:
    """Merge agent sources, dropping exact URL duplicates and keeping the first id."""
    seen: dict[str, Source] = {}
    for agent_result in results:
        for source in agent_result.sources:
            seen.setdefault(source.url, source)
    return list(seen.values())


def check_evidence(register: list[Source], workstream_agents: list[str]) -> GateResult:
    """Deterministic evidence checks.

    Blocks on: source count, a primary or reputable source overall, and a primary or reputable
    source for each research workstream. Evidence-analyst gap notes are LLM judgements, so they
    never block a run; the workflow records them and the report discloses them.
    """
    result = GateResult("evidence")
    usable_classes = {SourceClass.PRIMARY, SourceClass.REPUTABLE_SECONDARY}
    if len(register) < MIN_SOURCES_FOR_EVIDENCE:
        result.failures.append(
            f"only {len(register)} unique sources retrieved; at least {MIN_SOURCES_FOR_EVIDENCE} required"
        )
    if not any(s.classification in usable_classes for s in register):
        result.failures.append("no primary or reputable secondary source in the register")
    for agent in workstream_agents:
        own = [s for s in register if s.found_by == agent]
        if not any(s.classification in usable_classes for s in own):
            result.failures.append(f"{agent} has no primary or reputable source")
    return result


def check_synthesis(draft: SynthesisDraft, register: list[Source]) -> GateResult:
    result = GateResult("synthesis")
    known = {s.id for s in register}
    for section in draft.sections:
        for claim in section.claims:
            if claim.kind == "fact" and not claim.source_ids:
                result.failures.append(
                    f"[{section.heading}] fact without a source: {claim.text[:80]!r}"
                )
            unknown = [sid for sid in claim.source_ids if sid not in known]
            if unknown:
                result.failures.append(f"[{section.heading}] claim cites unknown sources {unknown}")
    return result


def check_review(review: ReviewReport) -> GateResult:
    result = GateResult("critical_review")
    if not review.answers_question:
        result.failures.append("reviewer reports the draft does not answer the research question")
    for finding in review.findings:
        if finding.severity == "high" and not finding.addressed:
            result.failures.append(f"unaddressed high-severity review finding {finding.id}")
    return result


def check_report(markdown: str, required_sections: list[str]) -> GateResult:
    result = GateResult("report")
    if not markdown.strip():
        result.failures.append("report output is empty")
        return result
    for heading in required_sections:
        if f"## {heading}" not in markdown:
            result.failures.append(f"missing required section: {heading}")
    if "## References and Source Register" not in markdown:
        result.failures.append("report has no source register")
    if "[UNSUPPORTED" in markdown:
        result.failures.append("report contains unsupported claims")
    return result
