"""Web-app logic, kept separate from the Streamlit UI so it can be tested without a browser.

Keys are used for one run, held in memory, and never written to disk: the run folder is deleted
once its outputs have been read. Run logs are redacted with the run's own keys.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentforge.config import DEPTH_ROUNDS, ConfigError, Settings
from agentforge.services.runner import InputError, run_research, validate_question
from agentforge.utils.redact import redact

# Models offered in the web app. Each was checked with a live call before listing.
ALLOWED_MODELS: tuple[str, ...] = ("gemini-3.1-flash-lite", "gemma-4-26b-a4b-it")
DEFAULT_MODEL = "gemini-3.1-flash-lite"
# The demo needs two research rounds to pass its evidence gate, so "standard" is the default.
DEFAULT_DEPTH = "standard"

MIN_GEMINI_KEY_LENGTH = 20
MIN_SERPER_KEY_LENGTH = 16

# At most this many live runs at once, so one busy period cannot exhaust the free quotas.
MAX_CONCURRENT_LIVE_RUNS = 2
_live_slots = threading.BoundedSemaphore(MAX_CONCURRENT_LIVE_RUNS)


@dataclass(frozen=True)
class WebRequest:
    mode: str  # "demo" or "live"
    question: str
    depth: str = DEFAULT_DEPTH
    model: str = DEFAULT_MODEL
    gemini_key: str = field(default="", repr=False)
    serper_key: str = field(default="", repr=False)


@dataclass
class WebResult:
    status: str
    mode: str
    report_markdown: str | None = None
    halt_reason: str | None = None
    error: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    research_rounds: int = 0
    revision_rounds: int = 0


def validate_request(request: WebRequest) -> list[str]:
    """Return a list of plain-English problems. An empty list means the request can run."""
    problems: list[str] = []
    if request.mode not in ("demo", "live"):
        problems.append("Choose demo or live research.")
    try:
        validate_question(request.question)
    except InputError as exc:
        problems.append(str(exc))
    if request.depth not in DEPTH_ROUNDS:
        problems.append("Choose a depth: quick, standard or deep.")
    if request.mode == "live":
        if request.model not in ALLOWED_MODELS:
            problems.append("Choose one of the offered models.")
        if len(request.gemini_key.strip()) < MIN_GEMINI_KEY_LENGTH:
            problems.append("Enter your Gemini API key (it looks too short).")
        if len(request.serper_key.strip()) < MIN_SERPER_KEY_LENGTH:
            problems.append("Enter your Serper API key (it looks too short).")
    return problems


def run_web_request(request: WebRequest) -> WebResult:
    """Run one research request. Keys stay in memory; the run folder is deleted before returning."""
    problems = validate_request(request)
    if problems:
        return WebResult(status="invalid", mode=request.mode, error=" ".join(problems))

    settings = _settings_for(request)
    temp_root = Path(tempfile.mkdtemp(prefix="agentforge-run-"))
    acquired = False
    try:
        if request.mode == "live":
            acquired = _live_slots.acquire(blocking=False)
            if not acquired:
                return WebResult(
                    status="busy",
                    mode="live",
                    error="The service is busy with other research runs. Please try again in a few minutes.",
                )
        outcome = run_research(
            question=request.question,
            mode=request.mode,
            depth=request.depth,
            settings=settings,
            output_root=temp_root,
        )
        return _collect(outcome, request.mode, settings.secrets())
    except (ConfigError, InputError) as exc:
        return WebResult(status="error", mode=request.mode, error=_clean(str(exc), settings))
    except Exception as exc:  # reported to the user with keys removed; details stay in the run log
        return WebResult(
            status="error",
            mode=request.mode,
            error=_clean(f"Unexpected error: {type(exc).__name__}: {exc}", settings),
        )
    finally:
        if acquired:
            _live_slots.release()
        shutil.rmtree(temp_root, ignore_errors=True)


def _settings_for(request: WebRequest) -> Settings:
    if request.mode == "demo":
        return Settings(provider="", model="", output_dir=Path("."))
    return Settings(
        provider="gemini",
        model=request.model,
        serper_api_key=request.serper_key.strip(),
        llm_api_key=request.gemini_key.strip(),
        output_dir=Path("."),
    )


def _collect(outcome, mode: str, secrets: list[str]) -> WebResult:
    events: list[dict[str, Any]] = []
    events_file = outcome.run_dir / "events.jsonl"
    if events_file.is_file():
        for line in events_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                events.append(json.loads(line))
    report = None
    if outcome.report_path and outcome.report_path.is_file():
        report = redact(outcome.report_path.read_text(encoding="utf-8"), secrets)
    halt = redact(outcome.halt_reason, secrets) if outcome.halt_reason else None
    return WebResult(
        status=outcome.status,
        mode=mode,
        report_markdown=report,
        halt_reason=halt,
        events=events,
        research_rounds=outcome.research_rounds,
        revision_rounds=outcome.revision_rounds,
    )


def _clean(text: str, settings: Settings) -> str:
    return redact(text, settings.secrets())
