import httpx
import pytest

from agentforge.models import SourceOrigin
from agentforge.tools.search import SearchError, SerperClient, SourceLedger

SECRET = "TEST-ONLY-KEY-do-not-log"


def _client(handler, attempts=3):
    transport = httpx.MockTransport(handler)
    return SerperClient(SECRET, max_attempts=attempts, backoff_seconds=0, transport=transport)


def test_ledger_assigns_sequential_ids_and_dedups_urls():
    ledger = SourceLedger()
    a = ledger.add(
        url="https://example.com/a", title="A", origin=SourceOrigin.LIVE_SEARCH, found_by="x"
    )
    b = ledger.add(
        url="https://example.com/b", title="B", origin=SourceOrigin.LIVE_SEARCH, found_by="x"
    )
    again = ledger.add(
        url="https://example.com/a", title="A2", origin=SourceOrigin.LIVE_SEARCH, found_by="y"
    )
    assert (a.id, b.id) == ("S01", "S02")
    assert again.id == "S01"
    assert len(ledger.all()) == 2


def test_ledger_classification_update_is_visible_to_later_reads():
    from agentforge.models import SourceClass

    ledger = SourceLedger()
    s = ledger.add(
        url="https://example.com/a", title="A", origin=SourceOrigin.LIVE_SEARCH, found_by="x"
    )
    ledger.set_classification(s.id, SourceClass.PRIMARY)
    assert ledger.get(s.id).classification == SourceClass.PRIMARY


def test_serper_parses_organic_results_and_sends_key_in_header_only():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["key"] = request.headers.get("X-API-KEY")
        seen["body"] = request.content.decode()
        return httpx.Response(
            200,
            json={
                "organic": [
                    {"link": "https://example.com/x", "title": "X", "snippet": "s"},
                    {"title": "no link"},
                ]
            },
        )

    results = _client(handler).search("ai security europe", num_results=3)
    assert results == [{"url": "https://example.com/x", "title": "X", "snippet": "s"}]
    assert seen["key"] == SECRET
    assert SECRET not in seen["body"]  # key never appears in the request payload


def test_serper_retries_transient_errors_then_succeeds():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503)
        return httpx.Response(200, json={"organic": []})

    assert _client(handler, attempts=3).search("q") == []
    assert calls["n"] == 3


def test_serper_gives_up_after_bounded_attempts():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(429)

    with pytest.raises(SearchError, match="failed after 3 attempts"):
        _client(handler, attempts=3).search("q")
    assert calls["n"] == 3  # bounded: exactly max_attempts calls


def test_serper_does_not_retry_client_errors():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(401)

    with pytest.raises(SearchError, match="HTTP 401"):
        _client(handler).search("q")
    assert calls["n"] == 1


def test_serper_refuses_empty_key():
    with pytest.raises(SearchError, match="SERPER_API_KEY is empty"):
        SerperClient("")
