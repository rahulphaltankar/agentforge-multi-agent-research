# Decisions

Each entry records a decision, why it was made, and what it costs.

## D1. CrewAI Crews for agent work, a CrewAI Flow for orchestration

Crews run the language-model work. The Flow owns step order, routing and retry bounds in ordinary code. Putting control flow in the Flow makes the retry limits explicit and testable. The cost is two concepts to understand.

## D2. Deterministic gates, not LLM self-assessment

A gate passes only when code checks pass. This is slower to get right and stricter than asking a model whether it is satisfied. The result is that a model cannot approve its own output.

## D3. Source IDs from a ledger, not from the model

Search results are recorded with IDs when they arrive. Agents cite IDs, and code resolves them. This stops a model from citing invented URLs. It does not stop a page from being misread, which is why the report says claim support is not checked.

## D4. Evidence-analyst gap notes are disclosed, not blocking

The first live attempt blocked every report on the analyst's own gap notes, because a model always finds something to call a gap. Blocking now relies only on code checks: source count, primary or reputable sources overall and per workstream, and facts with sources. Gap notes are printed in the report and guide re-research. Trade-off: a report can pass with open gaps. Those gaps are visible in the report.

## D5. Demo mode uses the same pipeline

Demo mode replays fixtures through the same ledger, gates and Flow. This lets the demo show the retry loops working. Its report is labelled DEMO and its sources use `example.com`.

## D6. LiteLLM route for model calls

CrewAI 1.15 routes some provider prefixes through native provider classes that resolve the wrong provider or need extras. `is_litellm=True` forces the LiteLLM route, which was verified for Gemini and Mistral.

## D7. Gemini with Gemma 4 was not used for the live run

`gemma-4-26b-a4b-it` was tried first. Planning timed out on every attempt during provider overload, so the live run used `gemini-3.1-flash-lite`.

## D8. Docker files are provided but not verified

Docker Desktop's engine was not running on the development machine, so the image has not been built. The Dockerfile and compose file are included for reference. Treat them as unverified until a build succeeds.

## D9. No Makefile

The PowerShell scripts cover setup, demo, live research and tests. A Makefile would need make on Windows, which is not part of a default install.
