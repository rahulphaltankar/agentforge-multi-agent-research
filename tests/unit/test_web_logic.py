import os

from agentforge.config import Settings
from agentforge.crews.live import LiveExecutor
from agentforge.utils.redact import REDACTED, redact
from agentforge.utils.run_log import RunLog
from agentforge.web import logic
from agentforge.web.logic import WebRequest, run_web_request, validate_request

GOOD_QUESTION = "Analyse the market for AI-native cybersecurity startups in Europe."
FAKE_GEMINI = "TEST-ONLY-GEMINI-KEY-0123456789"
FAKE_SERPER = "TEST-ONLY-SERPER-0123456789"


# ----- validation -----


def test_demo_request_needs_no_keys():
    assert validate_request(WebRequest(mode="demo", question=GOOD_QUESTION)) == []


def test_live_request_requires_both_keys_with_plain_language():
    problems = validate_request(WebRequest(mode="live", question=GOOD_QUESTION))
    text = " ".join(problems)
    assert "Gemini API key" in text
    assert "Serper API key" in text


def test_live_request_rejects_unoffered_model():
    request = WebRequest(
        mode="live",
        question=GOOD_QUESTION,
        model="some-other-model",
        gemini_key=FAKE_GEMINI,
        serper_key=FAKE_SERPER,
    )
    assert any("offered models" in p for p in validate_request(request))


def test_question_length_is_checked():
    assert validate_request(WebRequest(mode="demo", question="short"))


def test_unknown_depth_is_rejected():
    assert validate_request(WebRequest(mode="demo", question=GOOD_QUESTION, depth="forever"))


def test_invalid_request_never_starts_a_run():
    result = run_web_request(WebRequest(mode="live", question=GOOD_QUESTION))
    assert result.status == "invalid"
    assert "Gemini API key" in result.error


# ----- concurrency and key handling -----


def test_busy_service_refuses_live_run_without_calling_any_provider():
    slots = [logic._live_slots.acquire() for _ in range(logic.MAX_CONCURRENT_LIVE_RUNS)]
    try:
        result = run_web_request(
            WebRequest(
                mode="live",
                question=GOOD_QUESTION,
                gemini_key=FAKE_GEMINI,
                serper_key=FAKE_SERPER,
            )
        )
        assert result.status == "busy"
    finally:
        for _ in slots:
            logic._live_slots.release()


def test_concurrency_limit_is_bounded():
    assert logic.MAX_CONCURRENT_LIVE_RUNS == 2


def test_demo_completes_at_the_default_depth_the_app_shows():
    # Regression: the demo once shipped with a depth that could not pass its own gate.
    assert logic.DEFAULT_DEPTH in logic.DEPTH_ROUNDS
    result = run_web_request(
        WebRequest(mode="demo", question=GOOD_QUESTION, depth=logic.DEFAULT_DEPTH)
    )
    assert result.status == "completed", result.halt_reason


def test_demo_run_returns_labelled_report_and_deletes_run_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(logic.tempfile, "mkdtemp", lambda prefix: str(tmp_path / "work"))
    result = run_web_request(WebRequest(mode="demo", question=GOOD_QUESTION))
    assert result.status == "completed"
    assert "DEMO MODE" in result.report_markdown
    assert result.events, "step log should be returned"
    assert not (tmp_path / "work").exists(), "run folder must be deleted after the run"


def test_live_key_is_not_written_to_the_environment():
    # The machine may already have its own GEMINI_API_KEY; the property is that the app
    # does not change it, and never stores the per-run key anywhere in the environment.
    before = os.environ.get("GEMINI_API_KEY")
    settings = Settings(
        provider="gemini",
        model="gemini-3.1-flash-lite",
        serper_api_key=FAKE_SERPER,
        llm_api_key=FAKE_GEMINI,
    )
    LiveExecutor(settings)  # builds the model client; makes no network call
    assert os.environ.get("GEMINI_API_KEY") == before
    assert FAKE_GEMINI not in os.environ.values()
    assert FAKE_SERPER not in os.environ.values()


def test_settings_repr_hides_both_keys():
    settings = Settings(
        provider="gemini",
        model="m",
        serper_api_key=FAKE_SERPER,
        llm_api_key=FAKE_GEMINI,
    )
    text = repr(settings)
    assert FAKE_GEMINI not in text and FAKE_SERPER not in text
    assert set(settings.secrets()) == {FAKE_GEMINI, FAKE_SERPER}


# ----- redaction -----


def test_redact_replaces_secret_values():
    assert redact(f"key={FAKE_GEMINI}!", [FAKE_GEMINI]) == f"key={REDACTED}!"


def test_redact_ignores_very_short_values():
    assert redact("abc abc", ["abc"]) == "abc abc"


def test_run_log_never_writes_a_secret(tmp_path):
    log = RunLog(tmp_path / "events.jsonl", secrets=[FAKE_GEMINI])
    log.event("evidence", f"oops {FAKE_GEMINI}", detail=[FAKE_GEMINI, "ok"])
    text = (tmp_path / "events.jsonl").read_text(encoding="utf-8")
    assert FAKE_GEMINI not in text
    assert REDACTED in text
