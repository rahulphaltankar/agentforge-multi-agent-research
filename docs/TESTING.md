# Testing

## Layers

| Layer | Location | What it proves | Network or keys |
|---|---|---|---|
| Unit | `tests/unit/` | models, configuration, gates, search client with a mock transport, agent and task definitions, report rendering | none |
| Integration | `tests/integration/` | the real CrewAI Flow runs end to end with the demo executor; scripted executors force each gate to fail and check the halt; CLI behaviour | none |
| Live (manual) | `scripts/run_research.ps1` | real LLM and search calls | keys and network required; not part of the automated suite |

Unit and integration tests never call a paid API. A live run is a manual check and is recorded in `PROJECT_STATUS.md`.

## Running

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1
```

The script runs:

- `ruff check .`
- `ruff format --check .`
- `python -m compileall` on the package and tests
- `pytest -q`

## Current results

64 tests pass (unit and integration). Ruff check and format check pass.

## What the tests deliberately check

- Gates fail on: missing sources, no primary or reputable source for a workstream, facts without sources, unknown citation IDs, unaddressed high review findings, missing report sections.
- Retry limits: research rounds never exceed the configured limit; revision rounds stop at two; the Serper client makes exactly `max_attempts` calls when every attempt fails.
- No failed run writes `report.md`.
- The doctor command never prints secret values.
- The live command refuses to start, and writes nothing, when configuration is missing.

## Not covered by automated tests

- Live model behaviour and output quality. Run `scripts/run_research.ps1` and read the report.
- Claim support: whether cited pages support their claims.
- Docker build (see `docs/DECISIONS.md`).
