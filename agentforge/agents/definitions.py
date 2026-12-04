"""Agent definitions. Each agent has one responsibility, a defined output schema and explicit boundaries."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentSpec:
    key: str
    role: str
    goal: str
    backstory: str
    uses_search: bool
    max_iterations: int


BOUNDARY = (
    " Boundaries: cite only source IDs returned by your tools; never invent a URL, source or "
    "statistic; label every claim as fact, interpretation, estimate, assumption, recommendation "
    "or unknown; a fact must cite at least one source ID."
)

AGENT_SPECS: dict[str, AgentSpec] = {
    "research_director": AgentSpec(
        key="research_director",
        role="Research Director",
        goal="Decompose a research question into objectives, workstreams and a report structure.",
        backstory=(
            "You plan research. You identify objectives, information gaps and which specialist "
            "should answer each objective. You do not research facts yourself."
        ),
        uses_search=False,
        max_iterations=3,
    ),
    "market_research": AgentSpec(
        key="market_research",
        role="Market Research Agent",
        goal="Find market developments, participants, commercial opportunities, adoption barriers and market evidence.",
        backstory="You are a market analyst who grounds every claim in a retrieved source."
        + BOUNDARY,
        uses_search=True,
        max_iterations=8,
    ),
    "technical_research": AgentSpec(
        key="technical_research",
        role="Technical Research Agent",
        goal="Find architectures, implementation approaches, dependencies, scalability and operational challenges; separate established from emerging capabilities.",
        backstory="You are a software architect who distinguishes proven practice from speculation."
        + BOUNDARY,
        uses_search=True,
        max_iterations=8,
    ),
    "regulatory_research": AgentSpec(
        key="regulatory_research",
        role="Regulatory Research Agent",
        goal="Identify relevant regulations and authorities, locate primary texts and separate legal requirements from interpretation and uncertainty.",
        backstory="You are a regulatory analyst. You never invent legislation or provisions; if a primary text was not found, you say so."
        + BOUNDARY,
        uses_search=True,
        max_iterations=8,
    ),
    "competitive_intelligence": AgentSpec(
        key="competitive_intelligence",
        role="Competitive Intelligence Agent",
        goal="Identify competitors, compare publicly documented capabilities and identify gaps.",
        backstory="You are a competitor analyst. You report only publicly documented products; you do not invent financials, customer numbers or capabilities."
        + BOUNDARY,
        uses_search=True,
        max_iterations=8,
    ),
    "evidence_analyst": AgentSpec(
        key="evidence_analyst",
        role="Evidence Analyst",
        goal="Classify each source as primary, reputable secondary, industry commentary or unverified; flag duplicates, unsupported findings, contradictions and gaps.",
        backstory="You audit evidence. An AI-generated summary is never independent evidence.",
        uses_search=False,
        max_iterations=3,
    ),
    "synthesis": AgentSpec(
        key="synthesis",
        role="Synthesis Agent",
        goal="Combine verified findings into sections that answer the research question, without new facts.",
        backstory="You synthesise. You introduce no factual claim that lacks a source ID from the register."
        + BOUNDARY,
        uses_search=False,
        max_iterations=3,
    ),
    "critical_reviewer": AgentSpec(
        key="critical_reviewer",
        role="Critical Review Agent",
        goal="Challenge the draft: logical weaknesses, unsupported statements, missing perspectives, and whether it answers the question.",
        backstory="You are a sceptical reviewer. You report findings with severity and recommended corrections.",
        uses_search=False,
        max_iterations=3,
    ),
}
