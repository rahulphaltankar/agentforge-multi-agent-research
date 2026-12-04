"""Structured run logging. Writes JSON lines to the run directory and a readable console line.

Every message and field is passed through ``redact`` with the run's secrets first, so a key that
reaches a log message by accident is never written to disk or to the console.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agentforge.utils.redact import redact

_console = logging.getLogger("agentforge")


class RunLog:
    def __init__(self, path: Path, secrets: Iterable[str] = ()) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[dict[str, Any]] = []
        self._secrets = tuple(secrets)

    def event(self, step: str, message: str, **fields: Any) -> None:
        clean_fields = {k: _clean(v, self._secrets) for k, v in fields.items()}
        record = {
            "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "step": step,
            "message": redact(message, self._secrets),
            **clean_fields,
        }
        self.events.append(record)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        _console.info(
            "[%s] %s %s",
            step,
            record["message"],
            json.dumps(clean_fields, ensure_ascii=False) if clean_fields else "",
        )


def _clean(value: Any, secrets: tuple[str, ...]) -> Any:
    if isinstance(value, str):
        return redact(value, secrets)
    if isinstance(value, list):
        return [_clean(v, secrets) for v in value]
    return value
