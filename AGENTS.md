# Translation Automation Phase 0 - Working Guide

This branch is the workshop-friendly Phase 0 baseline. Keep it focused on
reusable tools and deterministic pattern composition. Production orchestration
is outside this branch's scope.

## Structure

- `src/tools/git/`: generic Git and GitHub tools.
- `src/tools/branch_analysis/`: translation change detection, key-level diff,
  scenario classification, branch naming, and analysis.
- `src/tools/translation/`: translation generation, deterministic locale
  handling, JSON writes, locale configuration, and PR-body generation.
- Each tool domain may contain `utils/` for support code that is not itself a
  callable workflow tool.
- `src/patterns/`: direct tool-composition smoke tests.
- `src/shared/`: genuinely shared configuration and file-discovery helpers.
- `src/runner.py`: pattern CLI entry point.

Do not add an orchestration runtime on this branch. Future architecture remains
outside this Phase 0 implementation.

## Current behavior

Scenario handling has two gates: AI proposes a scenario, then a deterministic
rule must confirm it before any branch is created.

The only supported scenario is `new_keys_in_existing_component`: new keys in one
or more existing component `en.json` files, with no other semantic changes.
Formatting-only JSON differences are ignored.

Keep `new_keys_by_file` grouped by source file:

```text
{
  "component/en.json": {
    "key.name": "English value"
  }
}
```

Never flatten multiple components into one key map because identical key names
can occur in different components.

## Tool boundaries

- Git tools must remain generic and contain no translation-specific decisions.
- Branch-analysis tools interpret translation changes and enforce scenario gates.
- Translation tools generate and place translated content.
- Patterns may call tools directly and contain workflow-specific composition.
- Shared code must be useful to more than one tool domain.

`write_json_keys` updates existing locale files only. It must preserve unrelated
values, indentation, trailing-newline style, and slash escaping.

`la.json` is deterministic: every new value equals its key. Never send `la`
through AI translation.

## Pattern scope

- 0A: repository access and translation-file discovery.
- 0B: translation-change detection.
- 0C: marker-based Git delivery.
- 0D: translation preview without writes.
- 0E: translation writes without delivery.
- 0F: translation writes plus commit, push, and PR.

Pattern-specific helpers belong under `src/patterns/`, not in reusable tool
packages.

## Safety

- Never push directly to `dev`, `test`, or `master`.
- Never force-push unless the user explicitly authorizes it.
- Check status before committing.
- One delivery run should create one dedicated branch and one PR.
- Preserve recoverable work when delivery fails.
- Never expose or commit `.env` or credential values.
- Preserve unrelated user changes in a dirty working tree.

## Verification

1. Compile affected Python files with `python -m py_compile`.
2. Import `runner` and all pattern modules after import-path changes.
3. Use disposable repositories for Git workflow tests.
4. For JSON writes, verify semantic differences and text diffs so unrelated
   values and formatting remain unchanged.

## Documentation

Source comments and docstrings should explain behavior and constraints. Do not
include private requirement identifiers, internal document references, or
future-phase implementation details.
