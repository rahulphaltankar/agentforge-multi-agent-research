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

## Web app key handling (bring your own keys)

- A visitor's keys are passed to one research run and kept in memory for that run only.
- Keys are never placed in `os.environ`, so simultaneous visitors cannot see each other's keys. A test checks this.
- Keys are never written to a file, a log or a status record. Every log line, saved file and error message passes through a redactor that removes the run's own key values. A test checks a provider error that echoes a key.
- The run folder is deleted when the run ends; the report is kept only in the visitor's browser session.
- The server operator can see keys in memory while a run is active. This is stated in the app and in the README. Visitors should use keys they can revoke, and revoke them after use if unsure.
- No visitor data is stored. The app keeps no database.
- Live runs are limited to two at a time so one busy period cannot exhaust shared resources. Per-visitor rate limits are not implemented (see PROJECT_STATUS.md).

## Reporting a problem

Open an issue on the repository. Do not include API keys or live research output in the issue.
