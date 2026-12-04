"""Builds the executor and Flow for a run, executes it and reports where the outputs are."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from agentforge.config import DEPTH_ROUNDS, Settings, require_live_configuration
from agentforge.crews.base import ResearchExecutor
from agentforge.flows.research_flow import ResearchFlow, RunConfig
from agentforge.models import ResearchPlan  # noqa: F401  (re-exported for callers' typing)

DEMO_QUESTION = (
    "Analyse the commercial opportunities, technical architecture, competitive landscape, "
    "market risks and regulatory implications of building an AI-native cybersecurity startup in Europe."
)


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class RunOutcome:
    status: str
    run_dir: Path
    report_path: Path | None
    halt_reason: str | None
    research_rounds: int
    revision_rounds: int


def validate_question(question: str) -> str:
    cleaned = " ".join(question.split())
    if len(cleaned) < 10:
        raise InputError("The research question must be at least 10 characters.")
    if len(cleaned) > 1000:
        raise InputError("The research question must be at most 1000 characters.")
    return cleaned


def slugify(text: str, max_length: int = 48) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (slug[:max_length] or "run").rstrip("-")


def make_run_dir(output_root: Path, question: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir = output_root / f"{stamp}-{slugify(question)}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def build_executor(mode: str, settings: Settings) -> ResearchExecutor:
    if mode == "demo":
        from agentforge.crews.demo import DemoExecutor

        return DemoExecutor()
    if mode == "live":
        require_live_configuration(settings)
        from agentforge.crews.live import LiveExecutor

        return LiveExecutor(settings)
    raise InputError(f"mode must be 'demo' or 'live'; got {mode!r}")


def run_research(
    *,
    question: str,
    mode: str,
    depth: str,
    settings: Settings,
    output_root: Path | None = None,
) -> RunOutcome:
    if depth not in DEPTH_ROUNDS:
        raise InputError(f"depth must be one of {sorted(DEPTH_ROUNDS)}")
    question = validate_question(question)
    executor = build_executor(mode, settings)
    run_dir = make_run_dir(output_root or settings.output_dir, question)
    run = RunConfig(
        run_dir=run_dir,
        mode=mode,
        provider_label=executor.provider_label,
        secrets=tuple(settings.secrets()),
    )

    flow = ResearchFlow()
    flow.configure(executor, run)
    flow.state.question = question
    flow.state.max_research_rounds = DEPTH_ROUNDS[depth]
    flow.state.max_revision_rounds = 2

    logging.getLogger("agentforge").info(
        "run started mode=%s depth=%s dir=%s", mode, depth, run_dir
    )
    flow.kickoff()
    flow.write_status()
    state = flow.state
    return RunOutcome(
        status=state.status,
        run_dir=run_dir,
        report_path=Path(state.report_path) if state.report_path else None,
        halt_reason=state.halt_reason,
        research_rounds=state.research_round,
        revision_rounds=state.revision_round,
    )
