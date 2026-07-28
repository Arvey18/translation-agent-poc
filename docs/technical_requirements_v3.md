# Technical Requirements - Translation Agent (V3 Draft)

## 1. Objective

Define the technical implementation baseline for the V3 translation agent using a Google ADK orchestrator with tool-based execution (including MCP-compatible tools), aligned to:
- `functional_requirements_v3.md`
- `orchestrator-agent-v3.md`

Core objective per run: detect scoped changes from `test` -> `dev`, process translations as required, and produce branch + commit + push + diff + PR to `dev` (no deployment actions).

## 2. Technical Scope

### In Scope
- Google ADK orchestrator and worker-agent flow
- MCP/tool integrations for git, diff, file update, PR creation
- AI-led scenario classification supported by deterministic diff/rule checks
- Translation generation/update pipeline
- Validation, error handling, rollback/recovery, and run reporting
- Credential/token model for git and model provider access

### Out of Scope
- Test/Prod deployment implementation
- End-user UI design
- Infra sizing and performance tuning beyond baseline guardrails

## 3. Reference Alignment

- **TR-001**: Functional requirements remain source of truth for business behavior and acceptance.
- **TR-002**: Orchestrator doc remains source of truth for pattern execution flow.
- **TR-003**: Technical implementation must not change translation artifact/runtime contract (JSON structure, existing FE consumption pattern).

## 4. Runtime Architecture (Google ADK + Tools)

### 4.1 ADK Agent Roles

- **Branch Analyser Agent**: fetch + diff + AI-led scenario classification. First step invoked on trigger.
- **Translator Agent**: translation generation/update logic for in-scope payload.
- **Git Agent**: branch init, file write/stage, commit, push, diff summary, PR create.
- **Optional Per-Language Translator Agents**: one translator agent per target language for parallel translation execution when enabled.

### 4.2 Tooling Model

Agent actions should execute via tool adapters (MCP-compatible where available). Tools are scoped per agent, aligned to `orchestrator-agent-v3.md`:

| Agent | Tools |
|---|---|
| **Branch Analyser Agent** | Git fetch/diff tool, JSON key-level diff helper, model invocation (scenario classification) |
| **Translator Agent** | Model invocation (translation generation), glossary/protected-terms lookup, placeholder/variable validator |
| **Git Agent** | Git clone/checkout, git pull, git create branch, git status/pre-commit check, JSON file read/write, git commit/push, diff summary generator, PR creation tool (GitHub), git revert/rollback tool |
| **Shared / Validation Gate** | JSON schema/structure validator, key-parity checker, `manual_locked` policy enforcer — run before Git Agent's commit step per Section 9 quality gates |

Note: exact tool/library/provider choices per category are an implementation detail to be finalized during build; this table reflects current expected responsibilities per agent and should be kept in sync with the orchestrator doc's "Tools per Agent" table as implementation proceeds.

## 5. MCP Tool Usage Requirements

- **TR-010**: Tool interfaces shall be explicit and versioned (request/response schema documented).
- **TR-011**: Agents shall call tools through stable contracts, not ad-hoc shell parsing when an MCP/tool exists.
- **TR-012**: Tool errors shall be propagated with structured error codes and actionable messages.
- **TR-013**: All write operations (files/git/PR) shall execute only through Git Agent-owned tools.
- **TR-014**: Branch Analyser and Translator shall remain read-only except for producing in-memory change payloads.

## 6. Scenario Detection and Classification

- **TR-020**: Branch Analyser shall fetch `test` and `dev` refs (`git fetch origin test dev`) before comparison.
- **TR-021**: Detection baseline is `test` vs `dev` diff for translation artifacts.
- **TR-022**: Default classification mode is AI-led classification using structured diff payload from `test` vs `dev`.
- **TR-023**: Deterministic diff extraction and rule checks shall support and validate AI classification boundaries.
- **TR-024**: If AI output cannot be mapped confidently to supported scenarios or violates deterministic constraints, run stops as `unknown` by policy.
- **TR-025**: Classification output shall include scenario(s), impacted components, files, keys, and locales.

## 7. Translation Processing Pipeline

- **TR-030**: For translation-required scenarios, Git Agent must initialize run branch from `dev` before file-write stage.
- **TR-031**: Translator shall process only classified in-scope payload items.
- **TR-032**: `manual_locked` values shall not be overwritten by AI.
- **TR-033**: Placeholders/variables shall be preserved exactly.
- **TR-034**: `la.json` shall remain deterministic (`value = key`) and excluded from AI generation.
- **TR-035**: Non-translation scenarios (e.g., rename/delete/removal) shall use deterministic file-update logic.
- **TR-036**: System may optionally use one translator agent per language for parallel execution, provided output aggregation and validation remain deterministic.

## 8. Git and PR Delivery Contract

- **TR-040**: One run shall produce exactly one dedicated branch and one PR to `dev`.
- **TR-041**: Branch naming shall follow `ai-translations/<yyyyMMdd-HHmmss>-<scenario>-<scope>`.
- **TR-042**: Direct push to `dev` is prohibited.
- **TR-043**: Commit and PR metadata shall include run ID, scenario(s), and scope summary.
- **TR-044**: PR output shall include diff summary and validation summary.
- **TR-045**: If PR creation fails after successful push, branch/commit must be preserved and recovery instructions returned.

## 9. Validation and Quality Gates

- **TR-050**: Mandatory pre-commit validation: JSON parse/structure checks.
- **TR-051**: Mandatory pre-commit validation: key parity for touched scope.
- **TR-052**: Mandatory pre-commit validation: placeholder integrity.
- **TR-053**: Mandatory pre-commit validation: glossary/protected terms and `manual_locked` policy.
- **TR-054**: Any mandatory validation failure blocks commit/PR.

## 10. Token and Credential Model

### 10.1 Credential Types

- Git credential/token: fetch/push/PR permissions scoped to required repositories.
- Model/provider credential: required only when model inference is invoked.
- Optional platform/service tokens: only if specific MCP tools require them.

### 10.2 Requirements

- **TR-060**: Least-privilege credential scopes are mandatory.
- **TR-061**: Secrets/tokens must not be logged, committed, or written to PR descriptions.
- **TR-062**: Token source must be runtime secret store/env injection, never hardcoded.
- **TR-063**: Runs that do not require model inference (for example Pattern 0A access/read only) shall not require model token.

## 11. AI Usage Policy (Technical)

- **TR-070**: AI generation is required for translation generation/retranslation paths.
- **TR-071**: AI is required for scenario classification and translation generation paths.
- **TR-072**: Deterministic validators are authoritative for hard rules and write gating.
- **TR-073**: AI output must be treated as candidate content until validators pass.

## 12. Failure Handling, Rollback, and Retry

- **TR-080**: On detection/classification failure, stop before write stage and return structured diagnostics.
- **TR-081**: On validation failure pre-commit, no commit/PR is allowed.
- **TR-082**: On post-commit/pre-PR failure, preserve branch/commit and return recovery path.
- **TR-083**: Retry attempts shall be bounded by policy; repeated unstable runs require No-Go decision.
- **TR-084**: Rollback target for failed run changes shall be last known-good commit on run branch.

## 13. Observability and Auditability

- **TR-090**: Each run shall have a unique run ID.
- **TR-091**: Run logs shall include pattern, scenario(s), scope, changed files, validation outcomes, and PR URL.
- **TR-092**: Emit machine-readable run report (`success|failed|partial_failed`) with failure point when applicable.
- **TR-093**: Include AI usage metrics in run report when model inference is used (request count/token usage where available).

## 14. Pattern and Phase Enforcement

- **TR-100**: Execution must follow pattern progression defined in orchestrator V3 (0A-0D, 1, 2A-2I, 3).
- **TR-101**: Phase transitions require Go/No-Go gate pass criteria.
- **TR-102**: Pattern 0D dry-run mode shall support both mock (no model token) and real generation preview modes.

## 15. Technical Open Decisions (V3)

- Final trigger channel wiring (manual command, scheduler, or webhook entrypoint).
- Exact retry limits/timeouts per phase.
- Conflict strategy for concurrent runs touching same scope.

## 16. Technical Flow Diagram (V3)

```mermaid
flowchart TD
    A[Trigger run] --> B[Branch Analyser: fetch + test vs dev detection]
    B --> C{Scenario classified?}
    C -->|No changes| Z[Stop and report no_changes]
    C -->|Classified| D[Git Agent: create branch from dev]
    D --> E{Translation needed?}
    E -->|Yes| F[Translator: generate/update in-scope payload]
    E -->|No| G[Deterministic non-translation update payload]
    F --> H[Validation gates]
    G --> H
    H -->|Fail| X[Stop with diagnostics]
    H -->|Pass| I[Git Agent: write + commit + push]
    I --> J[Git Agent: diff summary + PR to dev]
    J --> K[Emit run report]

    classDef ai fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d;

    class A,B,C,D,E,F,G,H,I,J,K ai;
    class X,Z stop;
```

Boundary note: deployment to downstream environments remains outside this technical run flow.
