from pathlib import Path

import pytest

from agentforge.config import (
    ConfigError,
    Settings,
    load_settings,
    require_live_configuration,
)


def test_settings_repr_never_shows_serper_key(clean_env):
    settings = Settings(provider="mistral", model="m", serper_api_key="SECRET-VALUE-123")
    assert "SECRET-VALUE-123" not in repr(settings)


def test_llm_identifier_uses_provider_prefix():
    settings = Settings(provider="mistral", model="mistral-small-latest")
    assert settings.llm_identifier == "mistral/mistral-small-latest"


def test_unknown_provider_is_rejected(clean_env):
    clean_env.setenv("LLM_PROVIDER", "unrelated-model-host")
    with pytest.raises(ConfigError, match="LLM_PROVIDER must be one of"):
        load_settings(env_file=None)


def test_load_settings_reads_environment(clean_env):
    clean_env.setenv("LLM_PROVIDER", "Mistral")
    clean_env.setenv("LLM_MODEL", "mistral-small-latest")
    clean_env.setenv("SERPER_API_KEY", "abc")
    settings = load_settings(env_file=None)
    assert settings.provider == "mistral"
    assert settings.model == "mistral-small-latest"
    assert settings.serper_api_key == "abc"


def test_empty_serper_key_is_none(clean_env):
    clean_env.setenv("SERPER_API_KEY", "   ")
    assert load_settings(env_file=None).serper_api_key is None


def test_live_configuration_names_every_missing_variable(clean_env):
    settings = Settings(provider="", model="", serper_api_key=None)
    with pytest.raises(ConfigError) as info:
        require_live_configuration(settings)
    message = str(info.value)
    assert "LLM_PROVIDER" in message
    assert "LLM_MODEL" in message
    assert "SERPER_API_KEY" in message


def test_live_configuration_requires_provider_key(clean_env):
    settings = Settings(provider="mistral", model="mistral-small-latest", serper_api_key="x")
    with pytest.raises(ConfigError, match="MISTRAL_API_KEY is not set"):
        require_live_configuration(settings)


def test_live_configuration_passes_when_complete(clean_env):
    settings = Settings(
        provider="mistral",
        model="mistral-small-latest",
        serper_api_key="x" * 20,
        llm_api_key="placeholder-for-test-value",
    )
    require_live_configuration(settings)  # no exception


def test_missing_env_file_is_ignored(clean_env, tmp_path: Path):
    settings = load_settings(env_file=tmp_path / "absent.env")
    assert settings.provider == ""
