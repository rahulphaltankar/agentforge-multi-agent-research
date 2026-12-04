from typing import get_args

from agentforge.agents.definitions import AGENT_SPECS
from agentforge.models import ResearchPlan, Workstream
from agentforge.tasks.definitions import research_task

WORKSTREAM_AGENTS = {
    "market_research",
    "technical_research",
    "regulatory_research",
    "competitive_intelligence",
}


def test_every_workstream_agent_has_a_spec_with_search_and_bounded_iterations():
    for key in WORKSTREAM_AGENTS:
        spec = AGENT_SPECS[key]
        assert spec.uses_search is True
        assert 1 <= spec.max_iterations <= 10


def test_workflow_agents_without_search_have_no_search_tool_flag():
    for key in ("research_director", "evidence_analyst", "synthesis", "critical_reviewer"):
        assert AGENT_SPECS[key].uses_search is False


def test_research_specialists_are_bound_by_citation_rules():
    for key in WORKSTREAM_AGENTS:
        assert "never invent" in AGENT_SPECS[key].backstory.lower()


def test_workstream_literal_matches_agent_specs():
    # The Workstream.agent Literal must only name agents that have specs.
    literal_values = set(get_args(Workstream.model_fields["agent"].annotation))
    assert literal_values == WORKSTREAM_AGENTS
    assert literal_values <= set(AGENT_SPECS)


def test_research_task_includes_objectives_questions_and_gaps():
    plan = ResearchPlan.model_validate(
        {
            "question": "A sufficiently long research question",
            "objectives": [{"id": "O1", "text": "Measure demand"}],
            "workstreams": [
                {"agent": "market_research", "objective_ids": ["O1"], "questions": ["Who buys?"]}
            ],
            "report_sections": ["Conclusion"],
        }
    )
    description, expected = research_task(plan.workstreams[0], plan, ["missing primary text"], 2)
    assert "O1: Measure demand" in description
    assert "Who buys?" in description
    assert "missing primary text" in description
    assert "Do not invent URLs" in description
    assert expected
