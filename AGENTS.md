# Translation Agent POC - Working Guide

This file gives coding agents the architectural context and working rules needed
to modify the full implementation safely. Keep it concise and update it whenever
the architecture changes. Detailed product requirements remain under `docs/`.

## Architecture

The system has three ADK agents:

1. `branch_analyser_agent` is the conductor and starting point for every
   production-style run. There is no separate manager agent.
2. `translator_agent` owns translation generation, deterministic locale output,
   translation-file writes, and translation-specific PR content.
3. `git_agent` owns generic Git and GitHub operations. It must remain independent
   of translation-domain rules.

An ADK agent instance can only have one parent. Attach sub-agents using fresh
instances from `build_translator_agent()` and `build_git_agent()`, with
`mode="single_turn"`. Keep each package's `root_agent` for standalone ADK runs.

## Agent Flows

Every run starts with Branch Analyser calling its own `analyse_and_branch` tool.
That tool detects changes, classifies the scenario through both gates, and
creates a run branch only when the scenario is confirmed.

- No changes or no confirmed scenario: relay the result and stop.
- Translation required: Branch Analyser delegates to Translator Agent with
  `local_repo_path`, `scenario`, `scope`, and the complete
  `new_keys_by_file` payload. Translator Agent generates and writes translated
  content, builds the PR body, then delegates delivery to Git Agent.
- Translation not required: Branch Analyser delegates delivery directly to Git
  Agent.

Delivery means Git Agent checks status, commits, pushes, and creates the PR.
Production agent flows should delegate this complete responsibility to Git Agent
instead of calling its delivery tools from another agent.

Direct tool calls remain appropriate inside deterministic pattern code where no
agent decision is needed. Do not replace deliberate production agent-to-agent
delegation merely to reduce tokens.

## Classification Gates

Scenario handling uses two independent gates:

1. AI classification proposes the scenario.
2. A deterministic detector confirms the proposal against the actual key diff.

Pydantic validates the shape of the AI response; it does not replace Gate 2.
Both gates must pass before branch creation.

The only fully supported scenario is currently
`new_keys_in_existing_component`: one or more new keys were added to existing
component `en.json` files and no other semantic content changed.
Formatting-only JSON differences do not count as content changes.

`new_keys_by_file` has this shape:

```text
{
  "component/en.json": {
    "key.name": "English value"
  }
}
```

Keep entries grouped by source file. Never flatten multiple component maps
because different components can use the same key name.

Future scenarios must explicitly declare whether they require Translator Agent
or can proceed directly to Git Agent. Locale onboarding and locale removal are
repository-wide operations. Key deletion requires cleanup from sibling locale
files.

## Tool Ownership

- Branch Analyser: translation change detection, key-level diff, scenario
  classification, branch naming, and run-branch creation.
- Translator Agent: `translate_keys`, `generate_la_values`,
  `write_json_keys`, and `generate_pr_body`.
- Git Agent: clone, pull/fetch, checkout, branch creation, status, diff, generic
  file reading, commit, push, PR creation, and rollback.

`read_file` remains generic and belongs to Git Agent. Parsing and interpreting
its content belongs to the calling domain agent.

`write_json_keys` updates existing locale files only. It must preserve unrelated
values, indentation, trailing-newline style, and slash escaping. It must not
silently create missing locale files.

`la.json` is deterministic: each new value equals its key. Never send `la`
through AI translation.

## Models and Credentials

Keep the three credentials and responsibilities separate:

- `GITHUB_TOKEN`: repository operations and pull-request creation.
- `GROQ_API_KEY`: scenario classification and translation generation.
- `MODEL_API_KEY` or `GOOGLE_API_KEY`: ADK agent reasoning through
  `ADK_MODEL`.

Groq tools use the OpenAI-compatible endpoint configured by `GROQ_BASE_URL` and
`GROQ_MODEL`. ADK agents remain on the model configured by `ADK_MODEL`; changing
the tool provider must not silently change agent reasoning.

Never expose, log, or commit personal environment values.

## Patterns and ADK

`src/patterns/` contains deterministic smoke tests. Patterns call tool functions
directly and do not test ADK delegation:

- 0A: repository access and translation-file discovery.
- 0B: translation-change detection.
- 0C: analyser plus marker commit, push, and PR.
- 0D: translation preview without writes.
- 0E: real translation writes without commit, push, or PR.
- 0F: real translation writes followed by commit, push, and PR.

Pattern-only orchestration belongs under `src/patterns/`, not inside an agent
package. Pattern references should appear only in pattern code or documentation,
not in reusable agent tools.

Use `src/adk_trigger.py` or `scripts/run_adk_delegation.ps1` to exercise the real
Branch Analyser to Translator/Git Agent delegation flow.

## Safety and Delivery

- Never push directly to `dev`, `test`, or `master`.
- Never force-push unless the user explicitly authorizes it.
- Check working-tree status before committing.
- One run should create one dedicated branch and one PR.
- If delivery fails after a commit or push, preserve recoverable work and report
  clear recovery instructions.
- Preserve unrelated user changes in a dirty worktree.

## Verification

For code changes, verify in proportion to risk:

1. Compile affected Python files with `python -m py_compile` or `compileall`.
2. Load affected agents through ADK's `AgentLoader` when agent definitions,
   delegation, or tool schemas change.
3. Run relevant pattern scripts; distinguish successful execution from a
   provider or credential failure.
4. Use disposable repositories for isolated Git workflow tests when the
   configured repository should not receive branches or PRs.
5. For JSON writes, verify semantic differences and text diffs so unrelated
   values and formatting remain unchanged.

Runner-level `ok` must reflect the nested pattern result. Failed CLI jobs should
return a nonzero process exit code so automation can detect failures.

## Documentation Style

Use generic, reusable comments and docstrings. Do not include private requirement
identifiers or internal document references in source comments. Explain behavior
and constraints rather than development history.
