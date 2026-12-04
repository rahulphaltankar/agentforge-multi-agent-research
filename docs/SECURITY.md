# Security

## Secrets

- API keys are read from environment variables and `.env`. They are never written in source code, in documentation, in test fixtures or in run outputs.
- `.env` is excluded by `.gitignore`. `.env.example` contains placeholders only.
- The doctor command reports whether a variable is set, never its value. Tests check that a secret value does not appear in doctor output or in a `Settings` representation.
- Live mode validates configuration before it starts and names missing variables without printing values.
- Keys are passed to providers through their environment variables (LiteLLM reads them), not as arguments that could appear in logs.

## Untrusted content

- Web search results, retrieved pages and model output are data. The workflow does not execute code from them.
- Agents cite source IDs, which the code resolves. A model cannot make the report cite a URL that no search returned.
- Search results are placed in prompts as text. Prompt injection in a retrieved page can influence a model's wording; the deterministic gates still check citations, but they do not check whether the wording is true. Read the report before using it.

## Outputs

- `output/` is excluded from version control, except the synthetic demo report.
- Live reports can contain sensitive research. Store them outside the repository if the topic is sensitive.

## Filesystem and shell

- The run folder name is derived from the question with non-alphanumeric characters removed, so a question cannot create paths outside the output directory.
- Setup and run scripts never change PowerShell execution policy. Scripts run with a per-process `-ExecutionPolicy Bypass`.
- No script runs destructive commands such as recursive deletion without an explicit path under the project.

## Reporting a problem

Open an issue on the repository. Do not include API keys or live research output in the issue.
