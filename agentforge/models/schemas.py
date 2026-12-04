"""Pydantic models for every structured hand-off in the research workflow."""

from __future__ import annotations

from enum import Enum
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator


class SourceClass(str, Enum):
    PRIMARY = "primary"
    REPUTABLE_SECONDARY = "reputable_secondary"
    INDUSTRY_COMMENTARY = "industry_commentary"
    UNVERIFIED = "unverified_claim"


class SourceOrigin(str, Enum):
    LIVE_SEARCH = "live_search"
    DEMO_FIXTURE = "demo_fixture"


ClaimKind = Literal["fact", "interpretation", "estimate", "assumption", "recommendation", "unknown"]


class Source(BaseModel):
    id: str = Field(pattern=r"^S\d{2,4}$")
    url: str
    title: str = ""
    retrieved_at: str | None = None
    origin: SourceOrigin
    classification: SourceClass = SourceClass.UNVERIFIED
    found_by: str = ""

    @field_validator("url")
    @classmethod
    def _usable_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"source URL is not usable: {value!r}")
        return value


class Finding(BaseModel):
    id: str = Field(pattern=r"^F\d{2,4}$")
    claim: str = Field(min_length=1)
    kind: ClaimKind
    source_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _facts_need_sources(self) -> Finding:
        # A verified fact must be traceable to at least one retrieved source.
        if self.kind == "fact" and not self.source_ids:
            raise ValueError(f"finding {self.id} is a fact but cites no source")
        return self


class Objective(BaseModel):
    id: str = Field(pattern=r"^O\d{1,2}$")
    text: str = Field(min_length=3)


class Workstream(BaseModel):
    agent: Literal[
        "market_research",
        "technical_research",
        "regulatory_research",
        "competitive_intelligence",
    ]
    objective_ids: list[str] = Field(min_length=1)
    questions: list[str] = Field(min_length=1)


class ResearchPlan(BaseModel):
    question: str = Field(min_length=10)
    objectives: list[Objective] = Field(min_length=1)
    workstreams: list[Workstream] = Field(min_length=1)
    report_sections: list[str] = Field(min_length=1)


class AgentResult(BaseModel):
    agent: str
    summary: str = ""
    findings: list[Finding] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)


class EvidenceAssessment(BaseModel):
    sources: list[Source] = Field(default_factory=list)
    duplicate_source_groups: list[list[str]] = Field(default_factory=list)
    unsupported_finding_ids: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class SynthesisClaim(BaseModel):
    text: str = Field(min_length=1)
    kind: ClaimKind
    source_ids: list[str] = Field(default_factory=list)


class SynthesisSection(BaseModel):
    heading: str
    claims: list[SynthesisClaim] = Field(default_factory=list)


class SynthesisDraft(BaseModel):
    sections: list[SynthesisSection] = Field(min_length=1)


class ReviewFinding(BaseModel):
    id: str
    severity: Literal["high", "medium", "low"]
    summary: str
    recommended_correction: str = ""
    addressed: bool = False


class ReviewReport(BaseModel):
    answers_question: bool
    findings: list[ReviewFinding] = Field(default_factory=list)


# ----- Output schemas requested from LLM agents. They carry no URLs or ledger IDs. -----


class AgentFindings(BaseModel):
    """What a specialist agent returns. Citations are source IDs from the search ledger only."""

    summary: str = ""
    findings: list[Finding] = Field(default_factory=list)


class SourceClassificationItem(BaseModel):
    source_id: str = Field(pattern=r"^S\d{2,4}$")
    classification: SourceClass


class EvidenceAnalysisOutput(BaseModel):
    classifications: list[SourceClassificationItem] = Field(default_factory=list)
    duplicate_source_groups: list[list[str]] = Field(default_factory=list)
    unsupported_finding_ids: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
