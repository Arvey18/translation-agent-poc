# translation-agent-poc

Local POC for a GitHub-focused ADK agent system that detects translation changes, classifies the scenario, and prepares a branch (eventually a PR) for a translation update.

## Project structure

- `src/runner.py` - CLI entrypoint dispatching jobs (Patterns 0A/0B/0C/0D/0E/0F)
- `src/shared/` - cross-agent domain logic (translation file detection, `.env` loading)
- `src/patterns/` - Pattern 0A/0B/0C/0D/0E/0F. 0A/0B are lightweight smoke checks; 0C calls the real Branch Analyser flow and delivers a real (marker-content) PR; 0D calls the same detection/classification plus a real translation preview (dry-run, no branch); 0E calls the real Branch Analyser flow (real branch, like 0C) then writes real translated content into each component's existing locale files - no commit, push, or PR; 0F combines 0E's real write with 0C's real commit/push/PR into one fully real, deterministic delivery path (no AI orchestration yet).
- `src/github_agent/` - Git Agent: generic, domain-agnostic git/GitHub operations. Registers as `git_agent` in ADK, run standalone via `adk run github_agent` (folder name). Tools: clone, pull, checkout, create branch, status, diff, read file (raw text), commit, push, create PR, rollback. `write_json_keys` used to live here but moved to Translator Agent (see below).
- `src/branch_analyser_agent/` - Branch Analyser: translation-specific change detection, key-level diff, scenario classification, and branch creation. The conductor/entry point for every run - delegates to Translator Agent and/or Git Agent as real ADK sub-agents rather than calling their tools itself.
- `src/translator_agent/` - Translator: AI-generated translations for real locales, deterministic handling for the `la` test locale, and writing that content into the right files (`write_json_keys`). Own credential (GitHub Models). Delegates to Git Agent as a real ADK sub-agent once writing succeeds.
- `src/adk_trigger.py` - runs Branch Analyser through ADK's real runtime (`InMemoryRunner`), the only way to exercise the actual agent-to-agent delegation - patterns can't, since they're plain Python tool composition with no LLM/ADK runtime involved.

## What this project does now

### Smoke-test patterns

Patterns 0A/0B are pure detection, no AI involved. 0C/0D/0E/0F all go through the real `analyse_and_branch`/`classify_new_keys`, which now includes live AI scenario classification (gate 1, GitHub Models) ahead of the deterministic confirmation (gate 2).

- **Pattern 0A** (`run_pattern_0a`): clone/open repo, fetch target branch, checkout detached `origin/<branch>`, list translation JSON files.
- **Pattern 0B** (`run_pattern_0b`): compare `source_branch` vs `target_branch` (`test`/`dev` by default), detect whether any translation-related change exists (`status: "changed"` or `"no_changes"`). Detection only - no scenario classification (uses the same detection logic as the real Branch Analyser flow, `detect_translation_changes`).
- **Pattern 0C** (`run_pattern_0c`): runs the real analyser (`analyse_and_branch` - detect, classify, create branch) itself, no separate 0B pre-check needed. If a branch was created, writes a placeholder marker file (`.ai-translations-marker.txt` - deliberately not real translation content, this pattern only proves the git delivery mechanism), commits, pushes, and opens a real PR to `dev` with the title/commit message built from the actual detected scenario/scope. If no branch was created (no changes, or changes exist but the scenario wasn't confirmed), returns a clear message and does nothing further.
- **Pattern 0D** (`run_pattern_0d`): translation dry-run. Classifies real detected changes via `classify_new_keys` (same detection/classification as `analyse_and_branch`, but **no branch is created**), then generates a real translation preview via Translator Agent - no files written, nothing committed, nothing pushed. Pure preview. Translation runs **per detected file** (not flattened together first), so two components adding a same-named key never collide or overwrite each other in the preview; the result is shaped `{file: {locale: {key: value}}}`. Each file's preview includes the original `en` key/value pairs that were translated, the 46 AI-translated locales (`translate_keys`), and the deterministic `la` locale (`generate_la_values`).
- **Pattern 0E** (`run_pattern_0e`, not in the original doc - added to prove the write mechanism before wiring real content into commit/push/PR): runs the real analyser (`analyse_and_branch` - detect, classify, create branch, same as 0C), then calls `generate_and_write_translations` (see below) to generate real translations for every detected file and write them straight into each component's existing per-locale JSON files (e.g. `container/en.json`'s new keys get written into `container/de.json`, `container/fr.json`, ..., `container/la.json`). No commit, no push, no PR - the branch is created but the working tree is left dirty for manual inspection. `write_json_keys` requires the target locale file to already exist (it merges keys in, it doesn't create new files), so this only works for locales that already have a file for that component.
- **Pattern 0F** (`run_pattern_0f`, not in the original doc - the first fully real, deterministic delivery path): runs the real analyser (real branch, same as 0C/0E), writes real translated content via `generate_and_write_translations` (same as 0E), then commits, pushes, and opens a real PR (same commit/push/PR logic as 0C) - the delivered PR actually contains real translated content instead of a placeholder marker. Still no AI orchestration (no ADK agent involved), so this is the last fully deterministic checkpoint before wiring the pipeline into an ADK agent flow.

### Translating and writing, deterministic path (`generate_and_write_translations`)

`generate_and_write_translations` (`src/patterns/pattern_0e.py`) is the **pattern-layer** translate+write helper used by Patterns 0E/0F (deterministic Python, no LLM involved) - not what the real ADK agent flow uses (see below). It used to live under `branch_analyser_agent/tools/` so it could double as a real ADK tool, but once the real delegation flow was built, Branch Analyser's own agent stopped calling it directly (that job moved to Translator Agent's own tool-calling), so it moved back to the pattern layer, the only place it's still used.

It takes `local_repo_path`/`source_branch`/`target_branch`/`sample_limit` - the same shape as `analyse_and_branch` - and re-runs `classify_new_keys` internally rather than accepting `new_keys_by_file` as a parameter, since there's no LLM in this path to hand data between calls anyway; re-classifying costs one extra cheap git fetch+diff, not another translation call. It resets the working tree to `HEAD` first (`git_rollback`) before writing, since `git checkout` carries forward uncommitted changes that don't conflict with the new branch's tracked content - without that reset, a previous never-committed 0E/0F run against the same `LOCAL_REPO_PATH` could leak stale writes into the next run. One call handles the entire batch (all files, all locales) deterministically - no LLM round-trip per file or per locale. It calls `translate_keys`/`generate_la_values` (Translator Agent's tools) and `write_json_keys` (also Translator Agent's tool, see below) directly as plain Python functions.

### Real ADK agent-to-agent delegation

This is the project's first real use of ADK's actual multi-agent delegation (`sub_agents` with `mode="single_turn"`) - everything else in this project is direct Python tool composition. The three agents delegate rather than reaching into each other's tools directly:

- **`branch_analyser_agent`** (conductor/entry point) calls `analyse_and_branch` directly (its own tool), then branches on `requires_translator`:
  - **true**: delegates to `translator_agent`, passing `local_repo_path` and the `new_keys_by_file` payload from `analyse_and_branch`'s result.
  - **false** (no scenario type triggers this yet): delegates straight to `git_agent` to deliver the branch.
- **`translator_agent`** calls `translate_keys`, `generate_la_values`, and `write_json_keys` directly (its own tools - `write_json_keys` moved here from Git Agent, since writing translated content is about producing output, not git mechanics). Once every file is translated and written, it delegates to `git_agent` to deliver.
- **`git_agent`** always performs the actual delivery (`git_status` -> `git_commit` -> `git_push` -> `git_create_pr`, with room to `git_rollback` or adapt) - it's never called directly by anyone else for these steps, always reached via delegation. That's the reason it was designed generic/domain-agnostic from the start: any agent can hand it a "deliver this branch" request without it needing translation-domain knowledge.

Because an ADK agent instance can only have one parent, `git_agent` (needed as a sub-agent by both `branch_analyser_agent` and `translator_agent`) and `translator_agent` (needed by `branch_analyser_agent`) are built via factory functions (`build_git_agent()`, `build_translator_agent()`) rather than shared as module-level singletons - each parent gets its own fresh instance with `mode="single_turn"` set, while `root_agent` in each module stays the default-mode singleton used for standalone `adk run <agent>` chat testing.

`analyse_and_branch`'s ADK-facing response (`branch_analyser_agent/adk_tools.py`) keeps `new_keys_by_file` (full English text for every new key) rather than trimming it to a summary, unlike before - Branch Analyser's own LLM needs to actually see that data to hand it to Translator Agent when delegating.

Run via `python src/adk_trigger.py` or `scripts/run_adk_delegation.ps1` - constructs an ADK `InMemoryRunner` around `branch_analyser_agent` and drives it with `run_debug(verbose=True)` so the full delegation chain (every tool call and hand-off) is visible. Patterns can't exercise this at all, since they never touch ADK's runtime.

**Currently blocked**: all three agents' own reasoning uses `ADK_MODEL` (`gemini-2.0-flash` by default), which needs `MODEL_API_KEY`/`GOOGLE_API_KEY` - and that Gemini project has zero usable quota (`limit: 0`, not a rate limit - a billing/plan issue), so no agent can currently complete even its first LLM turn. The delegation wiring itself is built and verified structurally (loads correctly via ADK's `AgentLoader`, correct separate sub-agent instances, no parent conflicts) but hasn't been exercised end-to-end live yet. Fix pending a working Gemini key; the tool-level calls (`translate_keys`, `classify_scenario_with_ai`) already avoid this entirely by using GitHub Models instead, but the agents' own model wasn't switched (would require ADK's LiteLLM integration, an extra `litellm` dependency not currently installed - deferred until a Gemini key is available).

### Real Branch Analyser flow (`analyse_and_branch` / `classify_new_keys`)

`classify_new_keys` (in `src/branch_analyser_agent/tools/analyse_and_branch.py`) is the read-only core shared by both `analyse_and_branch` (adds branch creation on top) and Pattern 0D (feeds the result into a translation preview instead):

1. Clones/opens the repo, compares `test` vs `dev` for translation file changes.
2. Runs a key-level diff (new/removed/modified keys) on every changed translation file.
3. Classification is AI-led: `classify_scenario_with_ai` (gate 1) proposes a scenario from the key-level diff, using GitHub Models (`GITHUB_MODELS_TOKEN`) - the same credential and endpoint as Translator Agent's `translate_keys`, not Gemini/`MODEL_API_KEY`, since that key has no usable quota on this project's account. A deterministic rule (gate 2, `detect_new_keys_in_existing_component`) must still confirm it before anything acts on it.
4. Only one scenario has a deterministic detector today: **new keys added to a component's `en.json` file only, nothing else changed.** Anything else (renames, deletions, value changes, new components/languages, or changes spanning multiple components in one `dev` push) is reported as "scenario not detected" rather than guessed at.
5. `analyse_and_branch` then creates a dedicated `ai-translations/...` branch from `dev` and **stops there** - no content is written, nothing is committed/pushed/PR'd (that's Pattern 0C/0F's job, or the real ADK delegation flow's). `classify_new_keys` alone (used by Pattern 0D) never touches git beyond fetching.

Run via `run_pattern_0c.ps1` (analysis + marker delivery) or `run_pattern_0d.ps1` (analysis + translation preview, no branch), or the full real ADK delegation flow via `python src/adk_trigger.py` (see "Real ADK agent-to-agent delegation" above) - or interactively via `adk run branch_analyser_agent` for manual chat testing.

### Translator Agent (`src/translator_agent/`)

Own package, separate credential from everything else (`GITHUB_MODELS_TOKEN`, via GitHub Models - not Gemini). Four tools:

- `translate_keys` - AI-generated translations for real locales (46, matching the actual locale files used in the real repo). Read-only: returns `{locale: {key: value}}`.
- `generate_la_values` - deterministic, no AI: `la` is a test locale where every value equals its own key. Never goes through `translate_keys`.
- `write_json_keys` - writes translated key/value pairs into a component's existing per-locale JSON file. Moved here from Git Agent - producing/placing translated content is Translator Agent's domain, not git mechanics. Auto-detects and preserves the source file's own indent width, trailing newline, and forward-slash escaping style (found live: a hardcoded `indent=2` was reformatting entire 4-space-indented files over a single key change, turning a one-line diff into a few-hundred-line one) - the only lines that should ever change are the ones actually touched.
- `generate_pr_body` - builds the PR body: a scenario/scope summary plus a complete Key/Locale/Value table for every locale actually translated, not a sample. Reads each value straight back off disk (locales discovered dynamically from whatever `*.json` files exist next to the source `en.json`, not a hardcoded list) rather than taking translated content as a parameter - avoids an LLM caller having to reconstruct a large nested structure by hand, and guarantees the PR body can never drift from what was actually written. Pattern 0F calls this exact same function directly (not just a shared formatter) - one place controls the PR body's content and look for both the deterministic pattern layer and the real ADK flow. Pattern 0C (no real translated content, just a marker) calls the lower-level `render_pr_body` instead, which this function itself uses internally to turn what it reads into markdown.

In the real ADK flow, calls `generate_pr_body` after writing succeeds, then delegates to `git_agent` (passing the generated body along to use for the PR) - see "Real ADK agent-to-agent delegation" above. Run standalone via `adk run translator_agent`.

**Known limitation, found live**: very low-resource locales (`mh` Marshallese, `ki` Kikuyu observed so far) sometimes come back with the English text unchanged instead of an actual translation, with no error or flag - the model just doesn't have enough training data for that language. Nothing currently detects or surfaces this.

## First-time setup

```bash
python --version
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

## Daily start (new terminal)

```bash
source .venv/Scripts/activate
```

## `.env` values

Copy `.env.example` to `.env` and fill in your own values - `.env.example` lists every key the code actually reads (verified against the source, not just this doc), with comments marking which three are personal credentials you generate yourself:

```bash
cp .env.example .env
```

`MODEL_API_KEY` (or `GOOGLE_API_KEY`) is required for every agent's own reasoning (`ADK_MODEL`) - both interactive `adk run` chat mode and the real ADK agent-to-agent delegation flow (`src/adk_trigger.py`) need it; it is not used by `analyse_and_branch`'s AI classification step. ADK's own model client reads `GOOGLE_API_KEY` specifically (a Google SDK convention it doesn't let this project rename) - `load_dotenv_if_present()` (`src/shared/config.py`) automatically bridges it from `MODEL_API_KEY` if `GOOGLE_API_KEY` isn't set, so you only need to set one of the two in `.env`.

`GITHUB_MODELS_TOKEN` is used by both Translator Agent (`translate_keys`) and Branch Analyser's AI scenario classification (`classify_scenario_with_ai`) - a GitHub token with `models: read` permission, kept deliberately apart from `MODEL_API_KEY`/`GITHUB_TOKEN` so this pipeline doesn't depend on Gemini quota at all.

Branch naming default format (used by 0C and by the real branch analyser flow):

- `ai-translations/<yyyyMMdd-HHmmss>-<scenario>-<scope>`
- Example shape: `ai-translations/20260716-141032-new-keys-blueprint`
- Always generated - there is no override for this.

For Pattern 0A fine-grained PAT, use minimum permissions:

- `Contents: Read-only`
- `Metadata: Read-only`

For Pattern 0C, use:

- `Contents: Read and write` (required for push)
- `Pull requests: Read and write` (required for PR creation)
- `Metadata: Read-only`

If `Contents` is `Read-only`, 0C push will fail with `403 Permission denied`.

### Creating your `GITHUB_TOKEN`

`GITHUB_TOKEN` is a **personal** GitHub access token tied to your own account - if you hand this project to someone else, they generate their own; it's never shared or committed (`.env` is gitignored).

1. GitHub -> Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens -> Generate new token.
2. **Repository access**: select only the specific repo `REPO_SOURCE` points to - avoid granting access to all repos.
3. **Permissions -> Repository permissions**, grant the set matching what you'll run (see above): `Contents: Read-only` + `Metadata: Read-only` for Pattern 0A only, or `Contents: Read and write` + `Pull requests: Read and write` + `Metadata: Read-only` for 0C/0E/0F (branch/commit/push/PR).
4. Set an expiration, generate, then paste it into `.env` as `GITHUB_TOKEN=...` - it's only shown once.

**Not the only personal credential**, though - `GITHUB_MODELS_TOKEN` (a separate GitHub token scoped to `models: read`, used for real translation/classification generation) and `MODEL_API_KEY`/`GOOGLE_API_KEY` (a personal Gemini credential, used for the agents' own reasoning) are also per-user and need to be generated individually by whoever runs this - `GITHUB_TOKEN` is just one of three.

Not personal, safe to share as project config: `REPO_SOURCE`, `LOCAL_REPO_PATH`, branch names, `SAMPLE_LIMIT`, `PR_REVIEWERS`, and the rest of `.env`'s non-credential values.

## Run commands

Direct job runner (no LLM call):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0a.ps1
```

Pattern 0B (includes 0A prep + classify):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0b.ps1
```

Pattern 0C (branch + PR path):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0c.ps1
```

Pattern 0C runs the real analyser itself (`ANALYZE_SOURCE_BRANCH`/`ANALYZE_TARGET_BRANCH`, `test`/`dev` by default) - if no scenario is confirmed, it stops with a message and creates nothing.
If a branch was created, it writes a marker file, commits, pushes, and creates a PR automatically, with title/commit message built from the real detected scenario/scope unless `PR_TITLE`/`COMMIT_MESSAGE` are set.
If `PR_BODY` is empty, 0C/0F auto-generate a description showing the scenario/scope and (0F only - 0C has no real content to show, just the marker) a complete key/locale/value table covering every locale that was actually translated, not a sample.
PR creation goes straight to the GitHub REST API using `GITHUB_TOKEN` - **no `gh` CLI required, nothing extra to install anywhere this runs.**
To auto-request reviewers, set `PR_REVIEWERS` as comma-separated usernames (for example `alice,bob`).
You can also set defaults in `src/github_agent/utils/reviewers.py`.

Pattern 0D (translation dry-run, no branch):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0d.ps1
```

Same detection/classification as 0C, but never creates a branch - if a scenario is confirmed, generates a real translation preview via Translator Agent (`GITHUB_MODELS_TOKEN`), grouped per detected file with the source `en` values, the 46 real translated locales, and the deterministic `la` locale, and reports it. Nothing is written, committed, or pushed.

Pattern 0E (real branch + real write, no commit/push/PR):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0e.ps1
```

Runs the same real analyser as 0C (real branch created from `dev`), then writes real translated content directly into each component's existing locale files on that branch. Nothing is committed, pushed, or opened as a PR - inspect the dirty working tree (`git -C <LOCAL_REPO_PATH> diff`) to review what would have been delivered, then discard it (`git -C <LOCAL_REPO_PATH> checkout -- .` or delete the branch) since nothing is cleaned up automatically.

Pattern 0F (real branch + real write + real commit/push/PR):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_pattern_0f.ps1
```

The full real delivery path: real branch, real translated content written into each component's existing locale files, then committed, pushed, and opened as a real PR against `ANALYZE_TARGET_BRANCH` - same auto-generated commit message/PR title/body/recovery-instructions behavior as 0C, just with real content instead of a marker file.

Real ADK agent-to-agent delegation (Branch Analyser -> Translator Agent/Git Agent, see above):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_adk_delegation.ps1
```

Needs a working `MODEL_API_KEY`/`GOOGLE_API_KEY` (Gemini) - currently blocked on this project's account having zero quota, see above.

ADK runtime (interactive chat mode) - run any agent standalone by folder name:

```bash
cd src
adk run github_agent
adk run translator_agent
adk run branch_analyser_agent
```

## Troubleshooting

## Delivery safety rules (0C, 0F, and the real ADK flow)

- Always run `git status` before commit.
- Never push directly to `dev`.
- Never force-push (`--force`) unless explicitly allowed by run policy.
- Never run deployment actions.
- One run should produce one branch and one PR.
- Include scenario + scope summary in commit/PR metadata.
- If push or PR creation fails, keep branch/commit and return recovery instructions.

SSL certificate error in Git Bash:

```bash
git config --global http.sslBackend schannel
git config --global --unset-all http.sslCAInfo
```

GitHub popup still appears:

```bash
git config --global credential.interactive never
```

If auto-PR fails with `403 Permission denied`, your token can read but cannot push.
Update PAT to include write permissions listed above, then:

1. confirm `GITHUB_TOKEN` in `.env`
2. restart terminal
3. rerun `run_pattern_0c.ps1`

If Pattern 0A fails with `Invalid username or token` / `Authentication failed`, your `GITHUB_TOKEN` is expired, revoked, or missing scope - regenerate it and update `.env`.

If push succeeds but PR creation fails with `PR creation failed (403/404)`, the push and the PR API call use the same token but different permission scopes on a fine-grained PAT - push only needs `Contents: Read and write`, but opening a PR also needs `Pull requests: Read and write`.

If `analyse_and_branch`'s AI classification step fails with a GitHub Models rate-limit error ("Too many requests"), that's `GITHUB_MODELS_TOKEN`'s account-level quota, shared with Translator Agent's `translate_keys` - not a code issue. It clears on its own after a short window; heavy testing of both the classifier and the translator in the same session can trip it.

If `src/adk_trigger.py` (or `adk run <agent>`) fails with `429 RESOURCE_EXHAUSTED` and `limit: 0` for `gemini-2.0-flash`, that's a different credential than the one above - it's `MODEL_API_KEY`/`GOOGLE_API_KEY`'s Gemini project having zero usable quota (a billing/plan issue, not a rate limit that clears on its own). This blocks every agent's own reasoning, not just one tool call, since `ADK_MODEL` is shared across all three agents. See "Real ADK agent-to-agent delegation" above for the current status and the ADK LiteLLM alternative (not yet applied, pending a working Gemini key).

Bad local clone state:

```bash
rm -rf ./sandbox/repo-local
```
