"""LIVE executor: CrewAI agents, tasks and crews calling the configured LLM and the Serper search API.

Every crew run is bounded: a per-agent timeout, a fixed number of attempts, and an explicit error
when an agent does not return schema-valid output. Nothing is replaced by mock data.
"""

from __future__ import annotations

import logging
import time

from pydantic import BaseModel

from agentforge.agents.definitions import AGENT_SPECS, AgentSpec
from agentforge.config import Settings
from agentforge.crews.base import AgentExecutionError
from agentforge.models import (
    AgentFindings,
    AgentResult,
    EvidenceAnalysisOutput,
    ResearchPlan,
    ReviewReport,
    Source,
    SynthesisDraft,
    Workstream,
)
from agentforge.tasks import definitions as tasks
from agentforge.tools.search import SearchError, SerperClient, SourceLedger, build_search_tool

log = logging.getLogger("agentforge.live")

LLM_TIMEOUT_SECONDS = 120
LLM_TEMPERATURE = 0.1
RETRY_BACKOFF_SECONDS = 20


class LiveExecutor:
    mode = "live"

    def __init__(self, settings: Settings) -> None:
        from crewai import LLM

        self._settings = settings
        self.provider_label = f"{settings.provider} / {settings.model}"
        self.ledger = SourceLedger()
        # Built only when a key exists. Planning and reviewing need no search; research requires it.
        self._search = SerperClient(settings.serper_api_key) if settings.serper_api_key else None
        # The key is passed per call, never written to os.environ, so concurrent web users cannot
        # see each other's keys. Verified: a bogus key is rejected by the provider, not ignored.
        # is_litellm=True forces the LiteLLM route. Without it, CrewAI 1.15 sends "mistral/..."
        # through its native-provider layer, which resolves the wrong provider (verified in this repo).
        # Gemini uses CrewAI's native Google GenAI client, which takes the key explicitly. On a
        # hosted Python 3.14 host, LiteLLM's Gemini route ignored the per-call key and failed with
        # "Missing Gemini API key". Other providers keep the LiteLLM route.
        llm_kwargs = {
            "model": settings.llm_identifier,
            "temperature": LLM_TEMPERATURE,
            "timeout": LLM_TIMEOUT_SECONDS,
        }
        if settings.provider != "gemini":
            llm_kwargs["is_litellm"] = True
        if settings.llm_api_key:
            llm_kwargs["api_key"] = settings.llm_api_key
        self._llm = LLM(**llm_kwargs)

    # ----- internal helpers -------------------------------------------------------------

    def _agent(self, key: str, tools: list | None = None):
        from crewai import Agent

        spec: AgentSpec = AGENT_SPECS[key]
        return Agent(
            role=spec.role,
            goal=spec.goal,
            backstory=spec.backstory,
            llm=self._llm,
            tools=tools or [],
            allow_delegation=False,
            max_iter=spec.max_iterations,
            max_execution_time=self._settings.max_agent_timeout_seconds,
            verbose=True,
        )

    def _run(
        self, key: str, description: str, expected: str, output_model: type[BaseModel], tools=None
    ):
        """Run one agent on one task, with bounded attempts and explicit schema validation."""
        from crewai import Crew, Process, Task

        attempts = self._settings.max_retries_per_agent + 1
        last_error = "no attempt"
        for attempt in range(1, attempts + 1):
            if attempt > 1:
                # Gemini returns 503 "high demand" in bursts; a growing pause gives it time to clear.
                time.sleep(RETRY_BACKOFF_SECONDS * (attempt - 1))
            agent = self._agent(key, tools=tools)
            task = Task(
                description=description,
                expected_output=expected,
                agent=agent,
                output_pydantic=output_model,
            )
            crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=True)
            try:
                output = crew.kickoff()
            except (
                Exception
            ) as exc:  # surfaced below after bounded attempts; never silently swallowed
                last_error = f"{type(exc).__name__}: {exc}"
                log.warning("agent=%s attempt=%d failed: %s", key, attempt, last_error)
                continue
            parsed = getattr(output, "pydantic", None)
            if isinstance(parsed, output_model):
                return parsed
            last_error = "output did not match the required schema"
            log.warning("agent=%s attempt=%d: %s", key, attempt, last_error)
        raise AgentExecutionError(f"{key} failed after {attempts} attempts: {last_error}")

    # ----- executor interface -----------------------------------------------------------

    def plan(self, question: str) -> ResearchPlan:
        description, expected = tasks.plan_task(question)
        plan = self._run("research_director", description, expected, ResearchPlan)
        return plan.model_copy(update={"question": question})

    def research(
        self, plan: ResearchPlan, workstream: Workstream, gaps: list[str], round_no: int
    ) -> AgentResult:
        if self._search is None:
            raise SearchError("SERPER_API_KEY is not set; live research cannot search the web.")
        search_tool = build_search_tool(self._search, self.ledger, workstream.agent)
        description, expected = tasks.research_task(workstream, plan, gaps, round_no)
        out = self._run(workstream.agent, description, expected, AgentFindings, tools=[search_tool])
        # Citations resolve against the whole ledger: the same URL can be found by several agents.
        sources = self.ledger.all()
        return AgentResult(
            agent=workstream.agent, summary=out.summary, findings=out.findings, sources=sources
        )

    def assess(
        self, plan: ResearchPlan, results: list[AgentResult], round_no: int
    ) -> EvidenceAnalysisOutput:
        sources: list[Source] = self.ledger.all()
        findings_summary = tasks.findings_as_json(results)
        description, expected = tasks.evidence_task(sources, findings_summary, plan)
        return self._run("evidence_analyst", description, expected, EvidenceAnalysisOutput)

    def synthesise(
        self,
        plan: ResearchPlan,
        results: list[AgentResult],
        feedback: list[str],
        revision_no: int,
    ) -> SynthesisDraft:
        description, expected = tasks.synthesis_task(
            plan, tasks.findings_as_json(results), self.ledger.all(), feedback
        )
        return self._run("synthesis", description, expected, SynthesisDraft)

    def review(self, plan: ResearchPlan, draft: SynthesisDraft, revision_no: int) -> ReviewReport:
        description, expected = tasks.review_task(plan, draft)
        return self._run("critical_reviewer", description, expected, ReviewReport)


__all__ = ["AgentExecutionError", "LiveExecutor", "SearchError"]
