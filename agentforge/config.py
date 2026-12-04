"""Environment-based configuration with explicit validation.

Secret values are read from the environment, or passed in directly by the web app for one run.
They are held in ``repr=False`` fields, so they never appear in reprs, logs or saved files.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# provider name -> environment variable holding its API key
PROVIDER_KEY_VARIABLES: dict[str, str] = {
    "gemini": "GEMINI_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}

# Providers whose live path has been exercised against the real API in this repository.
LIVE_VERIFIED_PROVIDERS: frozenset[str] = frozenset({"gemini"})

DEPTH_ROUNDS: dict[str, int] = {"quick": 1, "standard": 2, "deep": 3}

DEFAULT_AGENT_TIMEOUT_SECONDS = 600
MIN_AGENT_TIMEOUT_SECONDS = 60


class ConfigError(ValueError):
    """Raised when configuration is missing or invalid. Messages name variables, never values."""


@dataclass(frozen=True)
class Settings:
    provider: str
    model: str
    serper_api_key: str | None = field(default=None, repr=False)
    llm_api_key: str | None = field(default=None, repr=False)
    output_dir: Path = Path("output")
    max_agent_timeout_seconds: int = DEFAULT_AGENT_TIMEOUT_SECONDS
    max_retries_per_agent: int = 2

    @property
    def llm_identifier(self) -> str:
        """LiteLLM-style identifier, e.g. ``gemini/gemini-3.1-flash-lite``."""
        return f"{self.provider}/{self.model}"

    @property
    def provider_key_variable(self) -> str:
        return PROVIDER_KEY_VARIABLES[self.provider]

    def secrets(self) -> list[str]:
        """Every secret value this run holds, for redaction. Empty values are excluded."""
        return [value for value in (self.llm_api_key, self.serper_api_key) if value]


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Load settings from the environment, optionally seeded from a ``.env`` file."""
    if env_file is not None and Path(env_file).is_file():
        # override=False: real environment variables win over the file.
        load_dotenv(dotenv_path=env_file, override=False)

    provider = (os.environ.get("LLM_PROVIDER") or "").strip().lower()
    model = (os.environ.get("LLM_MODEL") or "").strip()
    serper = (os.environ.get("SERPER_API_KEY") or "").strip() or None
    llm_key = None
    if provider in PROVIDER_KEY_VARIABLES:
        llm_key = (os.environ.get(PROVIDER_KEY_VARIABLES[provider]) or "").strip() or None
    output_dir = Path(os.environ.get("AGENTFORGE_OUTPUT_DIR") or "output")

    if provider and provider not in PROVIDER_KEY_VARIABLES:
        raise ConfigError(
            f"LLM_PROVIDER must be one of {sorted(PROVIDER_KEY_VARIABLES)}; got {provider!r}."
        )

    timeout_raw = (os.environ.get("AGENTFORGE_AGENT_TIMEOUT_SECONDS") or "").strip()
    if timeout_raw:
        try:
            agent_timeout = int(timeout_raw)
        except ValueError as exc:
            raise ConfigError("AGENTFORGE_AGENT_TIMEOUT_SECONDS must be an integer.") from exc
    else:
        agent_timeout = DEFAULT_AGENT_TIMEOUT_SECONDS
    if agent_timeout < MIN_AGENT_TIMEOUT_SECONDS:
        raise ConfigError(
            f"AGENTFORGE_AGENT_TIMEOUT_SECONDS must be at least {MIN_AGENT_TIMEOUT_SECONDS}."
        )
    return Settings(
        provider=provider,
        model=model,
        serper_api_key=serper,
        llm_api_key=llm_key,
        output_dir=output_dir,
        max_agent_timeout_seconds=agent_timeout,
    )


def require_live_configuration(settings: Settings) -> None:
    """Fail loudly if live research cannot run. Never falls back to another model or to mock data."""
    problems: list[str] = []
    if not settings.provider:
        problems.append(
            "LLM_PROVIDER is not set (expected one of: " + ", ".join(PROVIDER_KEY_VARIABLES) + ")."
        )
    if not settings.model:
        problems.append(
            "LLM_MODEL is not set. Set it to an exact model identifier for your provider."
        )
    if settings.provider and not settings.llm_api_key:
        problems.append(f"{settings.provider_key_variable} is not set.")
    if not settings.serper_api_key:
        problems.append("SERPER_API_KEY is not set; live web research cannot run without it.")
    if problems:
        raise ConfigError("Live mode is not configured:\n  - " + "\n  - ".join(problems))
