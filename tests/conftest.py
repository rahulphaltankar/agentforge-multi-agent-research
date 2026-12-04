from __future__ import annotations

import pytest

from agentforge.config import Settings


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        provider="mistral", model="mistral-small-latest", serper_api_key=None, output_dir=tmp_path
    )


@pytest.fixture(autouse=True)
def _isolated_working_directory(tmp_path, monkeypatch):
    """Run each test from an empty directory so the developer's real .env is never read."""
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def clean_env(monkeypatch):
    """Remove every AgentForge-relevant variable so tests never read a developer's real .env."""
    for name in [
        "LLM_PROVIDER",
        "LLM_MODEL",
        "SERPER_API_KEY",
        "MISTRAL_API_KEY",
        "DEEPSEEK_API_KEY",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "AGENTFORGE_OUTPUT_DIR",
    ]:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch
