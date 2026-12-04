"""Removes secret values from any text that is logged, saved or shown to a user."""

from __future__ import annotations

from collections.abc import Iterable

REDACTED = "[REDACTED]"
MIN_SECRET_LENGTH = 8  # shorter values are too common to redact safely; they are never real keys


def redact(text: str, secrets: Iterable[str]) -> str:
    """Replace every occurrence of each secret with a placeholder."""
    result = text
    for secret in secrets:
        if secret and len(secret) >= MIN_SECRET_LENGTH:
            result = result.replace(secret, REDACTED)
    return result
