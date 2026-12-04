"""Structured run logging. Writes JSON lines to the run directory and a readable console line.

Never pass secrets to this logger. Callers pass only step names, counts and public identifiers.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_console = logging.getLogger("agentforge")


class RunLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[dict[str, Any]] = []

    def event(self, step: str, message: str, **fields: Any) -> None:
        record = {
            "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "step": step,
            "message": message,
            **fields,
        }
        self.events.append(record)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        _console.info(
            "[%s] %s %s", step, message, json.dumps(fields, ensure_ascii=False) if fields else ""
        )
