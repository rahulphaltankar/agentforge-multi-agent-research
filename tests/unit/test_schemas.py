import pytest
from pydantic import ValidationError

from agentforge.models import Finding, ResearchPlan, Source, SourceOrigin


def _source(url: str = "https://example.com/a", sid: str = "S01") -> Source:
    return Source(id=sid, url=url, origin=SourceOrigin.LIVE_SEARCH)


def test_fact_without_source_is_rejected():
    with pytest.raises(ValidationError, match="cites no source"):
        Finding(id="F01", claim="A fact", kind="fact", source_ids=[])


def test_interpretation_without_source_is_allowed():
    finding = Finding(id="F01", claim="An opinion", kind="interpretation", source_ids=[])
    assert finding.source_ids == []


@pytest.mark.parametrize("bad_url", ["ftp://example.com/x", "not a url", "https://"])
def test_unusable_urls_are_rejected(bad_url):
    with pytest.raises(ValidationError):
        _source(url=bad_url)


def test_source_id_format_is_enforced():
    with pytest.raises(ValidationError):
        Source(id="X1", url="https://example.com", origin=SourceOrigin.LIVE_SEARCH)


def test_plan_requires_objectives_and_workstreams():
    with pytest.raises(ValidationError):
        ResearchPlan(
            question="A sufficiently long research question",
            objectives=[],
            workstreams=[],
            report_sections=["Conclusion"],
        )


def test_plan_rejects_unknown_workstream_agent():
    with pytest.raises(ValidationError):
        ResearchPlan.model_validate(
            {
                "question": "A sufficiently long research question",
                "objectives": [{"id": "O1", "text": "Do a thing"}],
                "workstreams": [
                    {"agent": "gardening", "objective_ids": ["O1"], "questions": ["q"]}
                ],
                "report_sections": ["Conclusion"],
            }
        )
