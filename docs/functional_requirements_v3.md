# Functional Requirements - Translation Management (Draft v3)

## 1. Purpose

Define functional requirements for replacing Lokalise with an AI-assisted translation process focused on translation operations only, while preserving the existing runtime artifact contract.

## 2. Key Functional Decisions (Read First)

1. Lokalise is removed from the future process.
2. The agent works on a dedicated translation branch created from `dev` at run start.
3. The agent does not deploy to Dev/Test/Prod.
4. During one run of the agent, no human interaction is required.
5. Final output of one run is a committed and pushed branch + diff summary + pull request targeting `dev`.
6. Existing JSON structure/Storage URL/frontend consumption contract remains unchanged.
7. Agent processing scope is derived from detected translation changes between `test` and `dev` (diff-based scope detection, not English-only).
8. Agent run starts after user/developer changes are made in `dev` (trigger source).

## 3. Scope

### In Scope

- Translation key/value lifecycle management.
- Language lifecycle management.
- AI-assisted translation generation/update.
- Branch creation, commit + push, diff generation, and PR creation to `dev`.
- Failure handling and branch rollback rules.

### Out of Scope

- Agent-driven deployment behavior for Dev/Test/Prod.
- Final technical architecture design.
- Infrastructure sizing/performance tuning.
- UI design details.

## 4. Actors

- **Business/User**: updates relevant content in `dev` and provides/validates required run inputs (including destructive-action confirmations when applicable).
- **Reviewer**: reviews branch diff and pull request output.
- **Developer**: reviews/merges PR and runs downstream deployment workflows (outside agent scope).
- **AI/Automation Engine**: processes scenarios, updates artifacts, commits to translation branch, and opens PR to `dev`.

## 5. Functional Flow Diagram (Simplified - Primary View)

**Trigger:** User/developer changes translation-related content in `dev`; agent run is then initiated to compare `test` → `dev`, detect scenario, and process impacted scope.

```mermaid
flowchart TD
    A[User/developer changes committed to dev]
    A --> B{Agent triggered: scenario detected from test to dev diff}
    B --> D[Scope and policy checks]
    D --> E[Prepare change set]
    E --> F[Create translation branch from dev]
    F --> G[Apply translation updates]
    G --> H[Commit changes to translation branch]
    H --> H1[Push translation branch to remote]
    H1 --> I[Generate diff summary vs dev]
    I --> J[Create PR to dev]
    J --> K[Human review and merge decision - outside agent run]

    classDef ai fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef human fill:#fef3c7,stroke:#d97706,color:#92400e;
    classDef scenario fill:#dcfce7,stroke:#16a34a,color:#166534;

    class D,E,F,G,H,H1,I,J ai;
    class A,K human;
    class B scenario;
```

**Legend:** Blue = AI/automation, Yellow = human/manual, Green = scenario selection.
**Note:** Human steps in this diagram are outside the agent run boundary (request creation/input preparation before run, review after PR).

## 6. Scenario Handling Map (Detailed Rules)

| Scenario | Functional handling |
| --- | --- |
| New component | Use detected new-component scope from `test` → `dev` translation diff, then AI generates translations for supported languages. |
| New keys in existing component | Process only new/missing keys detected from `test` → `dev` translation diff, keep existing approved keys unchanged. |
| English value changed | Re-translate affected non-locked values in scope; `manual_locked` values are skipped by AI prompt policy. |
| Existing key language-only value change | Skip AI translation generation; apply provided language value updates only. |
| Existing key rename/update | Create new key, migrate values in English + all language JSON files, then delete old key. |
| Existing key deletion | Remove key from English + all language JSON files using validated deletion confirmation from input. |
| Existing component removal | Remove component folder + related language JSON files using validated removal confirmation from input. |
| New language onboarding | Create per-component language files, pre-fill from English, apply AI translation, and include in PR output. |
| Existing language removal | Remove language references and JSON files using validated removal confirmation from input. |

## 7. Detailed Scenario Flow Diagram (Secondary View)

**Precondition:** User/developer changes exist in `dev`; agent determines processing scope from detected `test` → `dev` translation diff, with optional user-provided constraints when needed.

```mermaid
flowchart TD
    A[User/developer changes committed to dev]
    A --> B{Agent triggered: scenario detected from test to dev diff}
    B -->|New component| C[Use prepared new-component input scope]
    B -->|New keys in existing component| D[Detect new/missing keys only]
    B -->|English value changed| E[Detect component/tag/key scope]
    B -->|Existing key: language-only value change| Z[Detect language/component/tag/key scope]
    B -->|Existing key rename/update| KR[Detect scope + choose target key]
    B -->|Existing key deletion| KD[Detect scope + validate deletion confirmation in input]
    B -->|Existing component removal| CR[Validate component removal confirmation in input]
    B -->|New language onboarding| NL[Register locale + fallback]
    B -->|Existing language removal| DL[Validate language removal confirmation in input]

    C --> F[Policy checks]
    D --> D1[Filter newly added/missing keys from prepared input scope]
    D1 --> F
    E --> E1[Mark affected keys as needs_retranslation]
    E1 --> G[Apply manual_locked prompt policy]
    G --> I[AI re-translate non-locked values]
    I --> K[Build translation diff]

    F --> L[AI translation generation]
    L --> K
    Z --> Z1[Manual language value update only; skip AI translation]
    Z1 --> K
    KR --> KR1[Transfer values to new key in English + all language JSON files, then delete old key]
    KR1 --> K
    KD --> KD1[Delete key in English + all language JSON files]
    KD1 --> K
    CR --> CR1[Delete component folder + related language JSON files]
    CR1 --> K
    NL --> NL1[Initialize new language JSON per component]
    NL1 --> NL2[Pre-fill keys from English source]
    NL2 --> NL3[AI translate and assign values]
    NL3 --> NL4[Coverage/validation check]
    NL4 --> K
    DL --> DL1[Update artifacts + delete language JSON files]
    DL1 --> N

    K --> N[Version + export JSON artifacts]
    N --> N1[Initialize translation branch from dev]
    N1 --> O[Commit generated changes]
    O --> O1[Push translation branch to remote]
    O1 --> Q[Generate branch diff summary vs dev]
    Q --> R[Open PR to dev]
    R --> S[Human review and merge decision - outside agent run]

    classDef ai fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef human fill:#fef3c7,stroke:#d97706,color:#92400e;
    classDef scenario fill:#dcfce7,stroke:#16a34a,color:#166534;

    class C,D,E,E1,G,I,F,L,D1,Z,Z1,KR,KR1,KD,KD1,CR,CR1,DL,DL1,NL,NL1,NL2,NL3,NL4,K,N,N1,O,O1,Q,R ai;
    class A,S human;
    class B scenario;
```

## 8. Functional Requirements (ID-Based)

### 8.1 Scenario Intake

- **FR-001**: The system shall support scenario-based processing for:
  1. New component
  2. New keys in existing component
  3. English value changed
  4. Existing key language-only value change
  5. Existing key rename/update
  6. Existing key deletion
  7. Existing component removal
  8. New language onboarding
  9. Existing language removal

### 8.2 Key and Value Management

- **FR-010**: For new component flow, support creating English keys, component tags, and English values.
- **FR-011**: For new keys in existing components, process only newly added/missing keys and do not modify unchanged existing keys.
- **FR-012**: For English value changes, detect scope by component/tag/key and retranslate only affected non-locked values.
- **FR-013**: For language-only value updates (English unchanged), skip AI translation generation and update only selected language values.
- **FR-014**: For key rename/update, create new key and migrate values in English + all language JSON files, then delete old key immediately.
- **FR-015**: For key deletion, remove the key from English + all language JSON files using validated deletion confirmation in input.
- **FR-016**: For component removal, remove the component folder and all related language JSON files using validated removal confirmation in input.

### 8.3 Latin Test Language (`la.json`)

- **FR-020**: Maintain `la.json` as deterministic key-to-key mapping (`value = key`).
- **FR-021**: Exclude `la.json` from AI translation generation.
- **FR-022**: Add/rename/delete key operations shall update `la.json` consistently.

### 8.4 Manual Lock Policy

- **FR-030**: Support `manual_locked` at translation value level.
- **FR-031**: AI shall not overwrite `manual_locked` values.
- **FR-032**: `manual_locked` behavior shall be enforced through AI agent prompt/policy configuration.
- **FR-033**: `manual_locked` values shall be automatically skipped by AI translation/update actions.

### 8.5 Language Lifecycle

- **FR-040**: For new language onboarding:
  1. Register locale and fallback behavior
  2. Create per-component JSON files
  3. Pre-fill from English keys
  4. Apply AI translation
  5. Run validation checks
- **FR-041**: For language removal:
  1. Require validated removal confirmation in input
  2. Stop updates for the language
  3. Remove language references from artifacts/runtime config
  4. Delete language JSON files

### 8.6 Validation and Governance

- **FR-050**: Enforce naming format, required keys, placeholders, and JSON structure checks.
- **FR-051**: Enforce glossary rules for protected terms (for example DHL/internal terminology).
- **FR-052**: Support controlled supported-language registry as translation scope source of truth.
- **FR-053**: Reuse existing translation artifact structure and JSON contract so Storage URL paths and FE consumption logic do not require restructuring.
- **FR-054**: Agent shall derive processing scope primarily from `test` → `dev` translation diff detection (not English-only), and process only detected impacted items.

### 8.7 Review, Approval, and PR Output

- **FR-060**: Generate a change set/diff between `dev` and the translation branch.
- **FR-061**: During one agent run, no human interaction shall be required.
- **FR-062**: The agent shall commit and push translation changes to the dedicated translation branch.
- **FR-063**: The final output of one run shall include diff summary + pull request targeting `dev`.
- **FR-064**: Deployment workflows remain outside agent scope.
- **FR-065**: Merge/deployment decisions are handled by humans after PR creation.

### 8.8 Branching Model

- **FR-070**: Support `dev`, `test`, and `master` branch-based release flow.
- **FR-071**: Use a dedicated translation branch created from `dev` for each run.

## 9. POC Initial Scope (Start Very Small - Skeleton First)

POC intent is to prove controlled rollout feasibility with low risk before full-scale scenario combination.

### Phased Proving Approach

The implementation starts with a very small skeleton phase and validates each step independently before moving forward.  
Flow is progressive: prove repository access and detection first, then prove git/PR path, then prove one small real scenario, then prove each scenario in isolation, and only after that combine everything into one full process.

### POC Boundary

- Start with one small, controlled scenario scope and phased expansion.
- Keep deployment outside agent scope.
- Keep existing JSON/runtime contract unchanged.

### POC Acceptance (Functional)

- Orchestration flow is repeatable and produces expected run outputs.
- Scenario handling quality is acceptable for each approved phase.
- PR outputs are reviewable, scoped correctly, and usable for human merge decision.

### Execution Reference

Detailed execution sequences (Patterns 0A-0D, 1, 2A-2I, 3) are defined in `orchestrator-agent-v3.md`.

## 10. Failure Handling (Functional)

- If scope/policy validation fails, stop run and return actionable error details.
- If AI translation generation fails, do not modify target artifacts and mark run as failed.
- If branch creation/commit fails, stop run and preserve repository state.
- If diff generation or PR creation fails, keep committed branch and return recovery instructions.
- If partial updates are detected, fail run and require clean rerun from input stage.

## 11. Branch Rollback Rule (Functional)

- Keep previous successful branch state/commit as rollback target.
- Rollback restores last known-good translation state in working branch (no partial key patching).
- Rollback triggers:
  - failed validation after commit,
  - incorrect generated translations found in diff review,
  - PR preparation failure after commit.
- Rollback execution shall revert from latest failed/suspect commit to previous stable commit.
- After rollback, failed change set must be corrected before rerun.

## 12. Downsides / Risks

- Prompt-policy dependency for `manual_locked` enforcement.
- AI translation quality variance across language/context.
- Large diffs can increase review effort before merge to `dev`.
- Branch/process governance overhead (branch lifecycle, PR hygiene, conflict handling).
- No in-run human checkpoint means issues are caught after run in PR review.

## 13. Functional Outputs

- Updated translation JSON artifacts by scenario.
- Committed and pushed translation branch created from `dev`.
- Diff summary between translation branch and `dev`.
- Pull request targeting `dev`.

## 14. Orchestrator Reference

Execution patterns and agent-level run mechanics are defined in `orchestrator-agent-v3.md`.

Functional v3 remains the source for business/functional requirements and acceptance criteria; orchestrator v3 defines operational implementation flow that must align to this document.

## 15. Open Decisions

- Final channel/interface for user interaction (tool/UI approach).
