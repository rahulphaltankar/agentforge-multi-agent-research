"""Markdown report rendering. Claims are labelled by type and every fact is traceable to a source."""

from __future__ import annotations

from datetime import datetime, timezone

from agentforge.models import ResearchPlan, ReviewReport, Source, SynthesisDraft, SynthesisSection

CLAIM_LABELS = {
    "fact": "Verified fact",
    "interpretation": "Interpretation",
    "estimate": "Estimate",
    "assumption": "Assumption",
    "recommendation": "Recommendation",
    "unknown": "Unknown",
}

DEMO_BANNER = (
    "> **DEMO MODE: synthetic fixture data.** The sources, facts and URLs in this report are "
    "hand-written test fixtures under `example.com`. They are not live research and must not "
    "be cited as evidence."
)
LIVE_BANNER = (
    "> **LIVE MODE.** Sources were retrieved by the Serper search API during this run. Each "
    "source's retrieval time is recorded in the source register. A source being listed does not "
    "by itself prove that its content supports a claim."
)


def render_report(
    *,
    plan: ResearchPlan,
    synthesis: SynthesisDraft,
    review: ReviewReport,
    register: list[Source],
    mode: str,
    provider_label: str,
    disclosed_gaps: list[str] | None = None,
    generated_at: datetime | None = None,
) -> str:
    when = (generated_at or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M UTC")
    banner = DEMO_BANNER if mode == "demo" else LIVE_BANNER
    sections = synthesis.sections
    summary = [s for s in sections if s.heading == "Executive Summary"]
    body = [s for s in sections if s.heading != "Executive Summary"]

    lines: list[str] = ["# Research Report", "", banner, ""]
    lines += [
        f"_Generated {when}. Run mode: **{mode}**. Model provider: {provider_label}._",
        "",
    ]
    for section in summary:
        lines += _render_section(section)
    lines += [
        "## Research Question and Scope",
        "",
        f"**Question:** {plan.question}",
        "",
        "**Objectives:**",
        *[f"- {o.id}: {o.text}" for o in plan.objectives],
        "",
        "## Research Methodology",
        "",
        "A research director decomposed the question into workstreams. Specialist agents gathered "
        "sources, an evidence analyst classified them, a synthesis agent drafted the findings, and a "
        "critical reviewer challenged the draft. Deterministic quality gates checked citations, "
        "evidence sufficiency and report structure after each step.",
        "",
    ]
    for section in body:
        lines += _render_section(section)

    lines += ["## Evidence Assessment", "", f"{len(register)} unique sources were recorded.", ""]
    if disclosed_gaps:
        lines += [
            "**Disclosed evidence gaps and analyst notes (not resolved; treat related claims with caution):**",
            "",
            *[f"- {gap}" for gap in disclosed_gaps],
            "",
        ]
    lines += ["## Critical Review", ""]
    if review.findings:
        for finding in review.findings:
            state = "addressed" if finding.addressed else "open"
            correction = (
                f" Correction: {finding.recommended_correction}"
                if finding.recommended_correction
                else ""
            )
            lines.append(
                f"- **{finding.id} ({finding.severity}, {state}):** {finding.summary}{correction}"
            )
    else:
        lines.append("The critical reviewer raised no findings.")
    lines.append("")

    lines += [
        "## References and Source Register",
        "",
        "| ID | Title | URL | Classification | Origin | Retrieved |",
        "|---|---|---|---|---|---|",
    ]
    for source in register:
        title = (source.title or "(untitled)").replace("|", "/")
        lines.append(
            f"| {source.id} | {title} | {source.url} | {source.classification.value} | "
            f"{source.origin.value} | {source.retrieved_at or 'n/a'} |"
        )
    lines.append("")
    return "\n".join(lines)


def _render_section(section: SynthesisSection) -> list[str]:
    out = [f"## {section.heading}", ""]
    for claim in section.claims:
        label = CLAIM_LABELS.get(claim.kind, "Unknown")
        cites = " ".join(f"[{sid}]" for sid in claim.source_ids)
        unsupported = (
            " [UNSUPPORTED: no source]" if claim.kind == "fact" and not claim.source_ids else ""
        )
        out.append(f"- **{label}:** {claim.text} {cites}{unsupported}".rstrip())
    out.append("")
    return out
