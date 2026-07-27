# translation-agent-poc

Local POC for a GitHub-focused ADK agent.

## What this project does now

- Runs Pattern 0A (`git_access_read`):
  - clone/open repo
  - fetch target branch
  - checkout detached `origin/<branch>`
  - list translation JSON files
  - return structured JSON
- Runs Pattern 0B (`detect_and_classify`):
  - validate translation JSON files
  - classify structure (flat/nested/mixed)
  - return quality/status summary
- Runs Pattern 0C (`prepare_branch_pr_path`):
  - create/switch feature branch from base branch
  - inspect working tree change state
  - generate PR draft payload + next-step commands
- Runs branch analysis (`analyze_branch_diff`):
  - checks git diff from `test` to `dev` before deeper analysis
  - summarizes changed files and translation-file impact
  - managed by separate package `src/branch_analyser_agent/`
  - git diff tool implementation is `src/branch_analyser_agent/tools/git_diff.py`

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

```env
GITHUB_TOKEN=...
REPO_SOURCE=https://github.com/owner/repo.git
LOCAL_REPO_PATH=./sandbox/repo-local
TARGET_BRANCH=dev
PR_BASE_BRANCH=dev
SAMPLE_LIMIT=5
GIT_HTTP_HOST=github.com
FEATURE_SCENARIO=new keys
FEATURE_SCOPE=container
FEATURE_BRANCH=
COMMIT_MESSAGE=
PR_TITLE=
PR_BODY=
PR_REVIEWERS=
ANALYZE_SOURCE_BRANCH=test
ANALYZE_TARGET_BRANCH=dev

# ADK runtime (optional for now)
MODEL_API_KEY=
ADK_MODEL=gemini-2.0-flash
```

0C branch naming default format:

- `ai-translations/<yyyyMMdd-HHmm>-<scenario>-<scope>`
- Example shape: `ai-translations/20260716-1410-new-keys-container`
- If `FEATURE_BRANCH` is set, it overrides generated naming.

For Pattern 0A fine-grained PAT, use minimum permissions:
- `Contents: Read-only`
- `Metadata: Read-only`

For Pattern 0C, use:
- `Contents: Read and write` (required for push)
- `Pull requests: Read and write` (required for PR creation)
- `Metadata: Read-only`

If `Contents` is `Read-only`, 0C push will fail with `403 Permission denied`.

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
Pattern 0C commits/pushes/creates PR automatically when changes exist.
PR base defaults to `dev` (`PR_BASE_BRANCH`).
If `PR_BODY` is empty, 0C auto-generates a description from changed files.
0C also auto-bootstraps `gh` auth from `GITHUB_TOKEN` for the current host (`dhl.ghe.com` or `github.com`) when needed.
Note: 0C no longer runs 0A internally, so it won't force a detached checkout to `origin/dev` before branch/PR steps.
If the generated branch already exists locally, 0C reuses it (no hard reset to base).
0C creates PR with explicit `--repo <host/org/repo>` to avoid unknown-host errors in mixed shell environments.
To auto-request reviewers, set `PR_REVIEWERS` as comma-separated usernames (for example `alice,bob`).
You can also set defaults in `src/github_agent/utils/reviewers.py`.

ADK runtime (interactive chat mode):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_adk_cli.ps1
```

If you want to run the dedicated branch analyser agent in ADK:

```bash
cd src
adk run branch_analyser_agent
```

Initial branch analysis (test -> dev):

```bash
powershell -ExecutionPolicy Bypass -File ./scripts/run_branch_analysis.ps1
```

## Troubleshooting

## 0C safety rules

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

If 0C fails with `FileNotFoundError` around `gh`, ensure GitHub CLI is available:

```bash
gh --version
```

0C auto-detects `gh` from PATH and Copilot Desktop gh install location. If still failing, run in a terminal where `gh --version` works.

If auto-PR fails with `403 Permission denied`, your token can read but cannot push.
Update PAT to include write permissions listed above, then:
1. confirm `GITHUB_TOKEN` in `.env`
2. restart terminal
3. rerun `run_pattern_0c.ps1`

Bad local clone state:

```bash
rm -rf ./sandbox/repo-local
```
