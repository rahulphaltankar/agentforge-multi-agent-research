# Configuration

Configuration comes from environment variables. A `.env` file in the working directory is loaded if present; real environment variables take precedence.

## Variables

| Variable | Required for | Default | Notes |
|---|---|---|---|
| `LLM_PROVIDER` | live | none | one of `gemini`, `mistral`, `deepseek`, `openai`, `anthropic` |
| `LLM_MODEL` | live | none | exact model identifier served by the provider. Not defaulted. |
| `GEMINI_API_KEY` | live with `gemini` | none | |
| `MISTRAL_API_KEY` | live with `mistral` | none | |
| `DEEPSEEK_API_KEY` | live with `deepseek` | none | |
| `OPENAI_API_KEY` | live with `openai` | none | |
| `ANTHROPIC_API_KEY` | live with `anthropic` | none | |
| `SERPER_API_KEY` | live | none | web search; live mode cannot run without it |
| `AGENTFORGE_OUTPUT_DIR` | optional | `output` | where run folders are created |
| `AGENTFORGE_AGENT_TIMEOUT_SECONDS` | optional | `600` | minimum 60 |

## Validation

Live mode checks every requirement before it starts and lists all missing variables by name. It never prints values. `python -m agentforge doctor` shows the same checks with OK or MISSING, and reports whether each key is set without showing it.

## Providers

The model is called through LiteLLM (`is_litellm=True`). The identifier is `<provider>/<model>`.

Verified live: `gemini` with `gemini-3.1-flash-lite` (one end-to-end run).

Configured but not verified live: `mistral` (the key used during development returned HTTP 402 for chat calls until billing was set up), `deepseek`, `openai`, `anthropic`.

Gemini requires the Google GenAI extra: `pip install "crewai[google-genai]==1.15.49"`. `scripts/setup.ps1` installs it.

Some Gemini models are retired for new users (for example `gemini-2.5-flash-lite` returned HTTP 404). Check that a model answers one request before you set it as `LLM_MODEL`.

## Adding a provider

1. Add its key variable to `PROVIDER_KEY_VARIABLES` in `agentforge/config.py`.
2. Confirm LiteLLM supports the model string with one direct call.
3. Add it to the documentation above after a live call succeeds.
