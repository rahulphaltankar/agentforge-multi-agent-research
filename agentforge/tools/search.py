"""Web search with a source ledger.

Sources exist only when a search returned them. The ledger assigns IDs (S01, S02, ...) and
keeps the URL and title. Agents cite IDs, and the workflow resolves IDs back to URLs. A model
therefore cannot cite a URL that no search returned.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx
from pydantic import BaseModel, Field

from agentforge.models import Source, SourceOrigin

SERPER_URL = "https://google.serper.dev/search"


class SearchError(RuntimeError):
    """Raised when the search API fails after bounded retries. Never replaced by fabricated results."""


@dataclass
class SourceLedger:
    """Authoritative store of every source returned during a run."""

    _by_url: dict[str, Source] = field(default_factory=dict)
    _by_id: dict[str, Source] = field(default_factory=dict)

    def add(
        self,
        *,
        url: str,
        title: str,
        origin: SourceOrigin,
        found_by: str,
    ) -> Source:
        existing = self._by_url.get(url)
        if existing is not None:
            return existing
        source_id = f"S{len(self._by_id) + 1:02d}"
        source = Source(
            id=source_id,
            url=url,
            title=title,
            retrieved_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            origin=origin,
            found_by=found_by,
        )
        self._by_url[url] = source
        self._by_id[source_id] = source
        return source

    def get(self, source_id: str) -> Source | None:
        return self._by_id.get(source_id)

    def all(self) -> list[Source]:
        return list(self._by_id.values())

    def set_classification(self, source_id: str, classification: Any) -> None:
        source = self._by_id[source_id]
        self._by_id[source_id] = source.model_copy(update={"classification": classification})
        self._by_url[source.url] = self._by_id[source_id]


class SerperClient:
    """Thin Serper client with a timeout and bounded retries. The key is never logged."""

    def __init__(
        self,
        api_key: str,
        *,
        timeout_seconds: float = 20.0,
        max_attempts: int = 3,
        backoff_seconds: float = 2.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise SearchError("SERPER_API_KEY is empty; live search cannot run.")
        self._api_key = api_key
        self._max_attempts = max_attempts
        self._backoff = backoff_seconds
        self._client = httpx.Client(timeout=timeout_seconds, transport=transport)

    def search(self, query: str, num_results: int = 5) -> list[dict[str, str]]:
        payload = {"q": query, "num": num_results}
        headers = {"X-API-KEY": self._api_key, "Content-Type": "application/json"}
        last_error = "no attempt made"
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = self._client.post(SERPER_URL, json=payload, headers=headers)
            except httpx.HTTPError as exc:
                last_error = f"transport error ({type(exc).__name__})"
            else:
                if response.status_code == 200:
                    organic = response.json().get("organic", [])
                    return [
                        {
                            "url": item.get("link", ""),
                            "title": item.get("title", ""),
                            "snippet": item.get("snippet", ""),
                        }
                        for item in organic
                        if item.get("link")
                    ]
                if response.status_code in (408, 429) or response.status_code >= 500:
                    last_error = f"HTTP {response.status_code}"
                else:
                    raise SearchError(
                        f"Serper rejected the request with HTTP {response.status_code}"
                    )
            if attempt < self._max_attempts:
                time.sleep(self._backoff * attempt)
        raise SearchError(f"Serper search failed after {self._max_attempts} attempts: {last_error}")


class _SearchInput(BaseModel):
    query: str = Field(description="A focused web search query.")


def build_search_tool(
    client: SerperClient, ledger: SourceLedger, agent_name: str, max_results: int = 5
):
    """Return a CrewAI tool bound to a Serper client and the shared source ledger."""
    from crewai.tools import BaseTool

    class WebSearchTool(BaseTool):
        name: str = "web_search"
        description: str = (
            "Search the web. Returns numbered results with a source ID (e.g. S03), title and "
            "snippet. Cite source IDs in your findings. Do not invent URLs."
        )
        args_schema: type[BaseModel] = _SearchInput

        def _run(self, query: str) -> str:
            results = client.search(query, num_results=max_results)
            if not results:
                return "No results."
            lines = []
            for item in results:
                source = ledger.add(
                    url=item["url"],
                    title=item["title"],
                    origin=SourceOrigin.LIVE_SEARCH,
                    found_by=agent_name,
                )
                lines.append(f"[{source.id}] {item['title']} | {item['url']} | {item['snippet']}")
            return "\n".join(lines)

    return WebSearchTool()
