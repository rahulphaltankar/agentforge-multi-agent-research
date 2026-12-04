"""A provider error that echoes a key must not reach the run log, the status file or the halt reason."""

import json

from agentforge.crews.base import AgentExecutionError
from agentforge.crews.demo import DemoExecutor
from agentforge.flows.research_flow import ResearchFlow, RunConfig

LEAKED_KEY = "TEST-ONLY-LEAK-KEY-9876543210"


class LeakyPlanner(DemoExecutor):
    def plan(self, question):
        raise AgentExecutionError(f"provider echoed the key {LEAKED_KEY} in an error")


def test_failure_message_with_key_is_redacted_everywhere(tmp_path):
    run_dir = tmp_path / "leak"
    run_dir.mkdir()
    flow = ResearchFlow()
    flow.configure(
        LeakyPlanner(),
        RunConfig(
            run_dir=run_dir,
            mode="demo",
            provider_label="test",
            secrets=(LEAKED_KEY,),
        ),
    )
    flow.state.question = "A question that is long enough to pass validation"
    flow.kickoff()
    flow.write_status()

    assert flow.state.status == "failed"
    assert LEAKED_KEY not in (flow.state.halt_reason or "")
    assert "[REDACTED]" in flow.state.halt_reason
    for name in ("events.jsonl", "run_status.json"):
        assert LEAKED_KEY not in (run_dir / name).read_text(encoding="utf-8"), name
    status = json.loads((run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "failed"
