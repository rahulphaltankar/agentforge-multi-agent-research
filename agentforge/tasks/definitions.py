"""Task descriptions. Each task states inputs, the required output and the citation rules."""

from __future__ import annotations

import json

from agentforge.models import ResearchPlan, Source, SynthesisDraft, Workstream


def plan_task(question: str) -> tuple[str, str]:
    description = (
        f"Decompose this research question into 2-5 objectives (ids O1, O2, ...), one workstream per "
        f"specialist (market_research, technical_research, regulatory_research, competitive_intelligence) "
        f"referencing objective ids, specific questions per workstream, and report sections.\n\n"
        f"Question: {question}\n\nReturn JSON matching the ResearchPlan schema."
    )
    expected = (
        "A ResearchPlan JSON object with question, objectives, workstreams and report_sections."
    )
    return description, expected


def research_task(
    workstream: Workstream, plan: ResearchPlan, gaps: list[str], round_no: int
) -> tuple[str, str]:
    objectives = {o.id: o.text for o in plan.objectives}
    my_objectives = [
        f"{oid}: {objectives[oid]}" for oid in workstream.objective_ids if oid in objectives
    ]
    gap_text = "\n".join(f"- {g}" for g in gaps) if gaps else "None: this is the first round."
    description = (
        f"Research round {round_no}. Use the web_search tool to investigate the questions below. "
        f"Run focused queries; do not exceed what you need.\n\n"
        f"Objectives:\n" + "\n".join(f"- {o}" for o in my_objectives) + "\n\n"
        "Questions:\n" + "\n".join(f"- {q}" for q in workstream.questions) + "\n\n"
        f"Evidence gaps to address this round:\n{gap_text}\n\n"
        f"Return JSON with summary and findings. Each finding has id (F-number), claim, kind and "
        f"source_ids that are IDs such as S03 returned by web_search. Do not invent URLs."
    )
    expected = "An AgentFindings JSON object: summary and findings with source_ids."
    return description, expected


def evidence_task(
    sources: list[Source], findings_summary: str, plan: ResearchPlan
) -> tuple[str, str]:
    source_lines = "\n".join(f"- {s.id}: {s.title} ({s.url})" for s in sources)
    description = (
        "Classify every source listed below. Use exactly one classification per source: primary, "
        "reputable_secondary, industry_commentary or unverified_claim. Identify duplicate sources, "
        "findings that cite no valid source, contradictions and evidence gaps relative to the plan.\n\n"
        f"Question: {plan.question}\n\nSources:\n{source_lines}\n\nFindings from specialists:\n{findings_summary}\n\n"
        "Return JSON matching EvidenceAnalysisOutput."
    )
    expected = "An EvidenceAnalysisOutput JSON object."
    return description, expected


def synthesis_task(
    plan: ResearchPlan, findings_json: str, register: list[Source], feedback: list[str]
) -> tuple[str, str]:
    register_lines = "\n".join(f"- {s.id}: {s.title}" for s in register)
    feedback_text = "\n".join(f"- {f}" for f in feedback) if feedback else "None."
    sections = ", ".join(plan.report_sections)
    description = (
        f"Write report sections answering: {plan.question}\n\n"
        f"Use these section headings in this order: {sections}.\n"
        f"Every claim must have a kind (fact, interpretation, estimate, assumption, recommendation, unknown). "
        f"A fact must cite source IDs from the register only.\n\nRegister:\n{register_lines}\n\n"
        f"Findings (JSON):\n{findings_json}\n\nRevision feedback to address:\n{feedback_text}\n\n"
        "Return JSON matching SynthesisDraft."
    )
    expected = "A SynthesisDraft JSON object."
    return description, expected


def review_task(plan: ResearchPlan, draft: SynthesisDraft) -> tuple[str, str]:
    draft_json = draft.model_dump_json(indent=2)
    description = (
        f"Critically review this draft against the question: {plan.question}\n\n"
        f"Draft (JSON):\n{draft_json}\n\n"
        "Report whether it answers the question, and list findings with severity (high, medium, low), "
        "a summary and a recommended correction. Return JSON matching ReviewReport."
    )
    expected = "A ReviewReport JSON object."
    return description, expected


def findings_as_json(results) -> str:
    payload = [
        {
            "agent": r.agent,
            "summary": r.summary,
            "findings": [f.model_dump() for f in r.findings],
        }
        for r in results
    ]
    return json.dumps(payload, indent=2)
