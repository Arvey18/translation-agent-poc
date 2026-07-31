# Translation Automation - Phase 0

Phase 0 proof of concept for reusable repository, change-analysis, and
translation tools. The patterns compose the tools directly so each capability
can be demonstrated and verified independently.

## Project structure

```text
src/
|-- tools/
|   |-- git/               Generic Git and GitHub operations
|   |   `-- utils/         Git execution, authentication, and reviewer settings
|   |-- branch_analysis/   Translation change detection and scenario analysis
|   |   `-- utils/         Scenario rules and branch naming
|   `-- translation/       Translation generation and JSON content writing
|       `-- utils/         Supported locale configuration
|-- patterns/              Phase 0 smoke-test workflows (0A-0F)
|-- shared/                Environment and translation-file helpers
`-- runner.py              Pattern CLI entry point
```

The `tools/` packages contain reusable functions. The `patterns/` package proves
how those functions work together without introducing an orchestration layer.

## Supported scenario

The current deterministic detector supports:

`new_keys_in_existing_component`

This means one or more keys were added to an existing component's `en.json`
file, with no other semantic changes. Formatting-only JSON differences are
ignored.

Scenario processing uses two gates:

1. Groq proposes a scenario from the key-level diff.
2. A deterministic rule confirms it before branch creation or translation.

If there are no relevant changes or both gates do not pass, processing stops
without creating a branch.

## Patterns

- **0A - Repository access:** clone or reuse the repository, fetch and check out
  the target branch, and list translation files.
- **0B - Change detection:** compare source and target branches and report
  translation-file changes.
- **0C - Git delivery smoke test:** analyse changes, create a run branch, write a
  marker file, commit, push, and create a PR.
- **0D - Translation preview:** analyse changes and generate grouped translations
  without creating a branch or writing files.
- **0E - Translation write test:** create a run branch and write translations to
  existing locale files, leaving the working tree uncommitted for inspection.
- **0F - Full deterministic delivery:** create a run branch, write translations,
  commit, push, and create a PR.

Pattern 0D keeps output grouped by component source file:

```text
{
  "component/en.json": {
    "en": {"key.name": "English value"},
    "de": {"key.name": "Translated value"},
    "la": {"key.name": "key.name"}
  }
}
```

This prevents identical key names in different components from colliding.
`la.json` is deterministic: each value equals its key and never uses AI
translation.

## First-time setup

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with your own credentials and repository settings. Never commit
`.env`.

### Credentials

- `GITHUB_TOKEN`: repository access, branch push, and PR creation.
- `GROQ_API_KEY`: AI scenario classification and translation generation.

For a read-only 0A test, a fine-grained GitHub token needs:

- Contents: Read-only
- Metadata: Read-only

For 0C or 0F delivery, it needs:

- Contents: Read and write
- Pull requests: Read and write
- Metadata: Read-only

Create tokens from GitHub Settings -> Developer settings -> Personal access
tokens. Restrict repository access and set an expiration.

### Creating your Groq API key

1. Create or sign in to a GroqCloud account.
2. Open `https://console.groq.com/keys`.
3. Create an API key and copy it immediately.
4. Add it to `.env` as `GROQ_API_KEY=...`.
5. Keep the default `GROQ_MODEL` and `GROQ_BASE_URL` from `.env.example` unless
   you intentionally want to test another supported model.

Groq's free plan has request and token limits. It is suitable for this Phase 0
workshop and testing, but production usage may require a paid plan.

## Run patterns

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0a.ps1
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0b.ps1
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0c.ps1
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0d.ps1
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0e.ps1
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0f.ps1
```

The PR tool uses the GitHub REST API directly. The GitHub CLI (`gh`) is not
required.

## Delivery safety

- Never push directly to `dev`, `test`, or `master`.
- Never force-push.
- Check working-tree status before committing.
- One run should produce one dedicated branch and one PR.
- Preserve commits and provide recovery information if push or PR creation fails.

## Troubleshooting

If cloning fails with an authentication error, regenerate `GITHUB_TOKEN` and
confirm repository access.

If pushing succeeds but PR creation returns 403 or 404, ensure the token also has
Pull requests: Read and write.

If Groq reports a rate limit, wait for the account quota window to reset before
rerunning classification or translation.
