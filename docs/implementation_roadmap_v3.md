# Implementation Roadmap - Translation Agent (V3)

## Executive Summary

We're replacing our current translation tool with an AI agent that detects translation changes in the code repository, translates them, and opens a Pull Request for human review — no auto-merge, no deployment by the agent.

Rather than building the whole thing at once, rollout is staged into **4 phases**, each one proving a bit more before the next begins:

1. **Phase 0 - Foundation**: prove the basic building blocks work (repo access, change detection, branch/PR creation, a translation preview) — nothing real is written yet.
2. **Phase 1 - First Real POC**: one small, real, low-risk scenario end-to-end, producing one real PR.
3. **Phase 2 - Scenario Coverage**: each of the 9 supported change types (new text, renamed text, deleted text, new language, etc.) proven individually.
4. **Phase 3 - Full Run**: everything combined into the standing, ongoing process.

Each phase has a clear "done" definition and a sign-off gate before moving to the next — so if something's going to fail, it fails small and early rather than in a large batch. See the Roadmap at a Glance and User Stories sections below for the planning view. Detailed implementation guidance is collected in the Technical Appendix.

## 1. Purpose

Turn the phased pattern progression already defined in `orchestrator-agent-v3.md` (Patterns 0A-0D, 1, 2A-2I, 3) into a practical rollout roadmap: what gets built in what order, what "done" looks like at each stage, and what has to be true before moving to the next one.

This roadmap does not introduce new scope — it sequences and packages what's already defined in `functional_requirements_v3.md`, `orchestrator-agent-v3.md`, and `technical_requirements_v3.md` into stages a team can plan and staff against.

---

## 2. Roadmap at a Glance

| Phase                           | Summary                                                                                                                                                                                          | Goal                                                                                                  | Agents Involved                                       | Exit Criteria                                             |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------------- |
| **Phase 0 - Foundation**        | Check that all the basic building blocks work before trying anything real — at this stage, the agent only needs to notice that something changed, not fully understand what kind of change it is | Prove the agent can access, read, detect, and round-trip through git safely — no real translation yet | Branch Analyser, Git Agent, Translator (dry-run only) | All four smoke checks (0A-0D) pass independently          |
| **Phase 1 - First Real POC**    | Try one small, real translation change all the way through, to prove the whole idea works — this is the first real test of correctly recognizing one type of change                              | Prove one full, real, tiny scenario end-to-end                                                        | Branch Analyser, Translator, Git Agent                | One real PR produced correctly for a 1-5 key scope        |
| **Phase 2 - Scenario Coverage** | Test each of the 9 types of change on its own, one at a time — this is also where the agent learns to recognize each type correctly                                                              | Prove each of the 9 scenario types in isolation                                                       | Branch Analyser, Translator, Git Agent                | Each scenario passes its own Go/No-Go gate                |
| **Phase 3 - Full Run**          | Run everything together, including cases where more than one type of change happens at once, as the normal, ongoing way of doing translations                                                    | Combine everything into the real, ongoing process                                                     | Branch Analyser, Translator, Git Agent                | Repeatable, stable, multi-scenario runs in production use |

Progression rule (unchanged from orchestrator doc): **do not move to the next phase until the current one is stable and repeatable.**

## 3. User Stories at a Glance

Full detail (user story statement, acceptance criteria, dependencies) is in Section 4.

| ID     | Title                                                                            | Phase   | Priority  |
| ------ | -------------------------------------------------------------------------------- | ------- | --------- |
| US-001 | Foundation Checks                                                                | Phase 0 | Must-have |
| US-002 | First Real Translation PR                                                        | Phase 1 | Must-have |
| US-003 | All Scenario Types Proven Individually _(may split into a follow-up — see note)_ | Phase 2 | Must-have |
| US-004 | Combined Production Run                                                          | Phase 3 | Must-have |

---

## 4. User Stories

> **PM note:** Everything above this point is intended for planning, prioritisation, and delivery tracking. The remainder of this document is a Technical Appendix for engineering implementation details.

One user story per phase, formatted to match our Azure DevOps user story template (As_a / I_want / so_that / Acceptance Criteria - Definition of Done). Each maps to everything already defined for that phase above — no new scope introduced.

---

**US-001: Foundation Checks (Phase 0): Lokalise to replace Lokalise by AI agents (Agent Friday use case)**

| Field       | Value                                                                                                     |
| ----------- | --------------------------------------------------------------------------------------------------------- |
| **As_a**    | Product Owner                                                                                             |
| **I_want**  | to confirm the agent can access the repo, detect changes, complete a branch/PR, and preview a translation |
| **so_that** | we trust the basics before building anything real on top of it                                            |

**Acceptance Criteria (Definition of Done - DoD)**

- Agent can access and read the repository
- Agent correctly detects that changes exist between `test` and `dev` (not yet classifying what type of change it is — that starts in Phase 1)
- Agent can create a branch, commit, push, and open a PR (using a minimal marker commit, not real content)
- Agent can preview a translation for a small sample without writing any files
- No real translation content is written to any branch yet

---

**US-002: First Real Translation PR (Phase 1): Lokalise to replace Lokalise by AI agents (Agent Friday use case)**

| Field       | Value                                                                                         |
| ----------- | --------------------------------------------------------------------------------------------- |
| **As_a**    | Product Owner                                                                                 |
| **I_want**  | to see one small, real translation change go through the full process and produce a proper PR |
| **so_that** | we have proof the concept works end-to-end before scaling up to more scenarios                |

**Acceptance Criteria (Definition of Done - DoD)**

- Scope limited to one component/tag, 1-5 keys — English keys with value only
- Translation generated and validated (glossary, placeholders, `manual_locked` rules respected)
- Branch created from `dev`, committed, pushed
- PR opened to `dev` with correct diff summary
- Reviewer confirms PR is understandable and mergeable
- Depends on: US-001 complete

---

**US-003: All Scenario Types Proven Individually (Phase 2): Lokalise to replace Lokalise by AI agents (Agent Friday use case)**

| Field       | Value                                                                          |
| ----------- | ------------------------------------------------------------------------------ |
| **As_a**    | Product Owner                                                                  |
| **I_want**  | the agent to correctly handle every type of translation change on its own      |
| **so_that** | each situation is proven safe before any are combined into real production use |

**Acceptance Criteria (Definition of Done - DoD)**

- Each of the 9 supported scenario types produces a correct, valid, reviewable PR when tested on its own: new component, new keys in existing component, English value changed, language-only value change, key rename/update, key deletion, component removal, new language onboarding, language removal
- `manual_locked` values are never overwritten by AI in any scenario
- Only the intended scope is changed in each case — no unintended file changes
- Depends on: US-002 complete

**Note**: this story covers all 9 scenario types, which is a large scope — likely too large for one sprint. We won't know the real size until work is underway. If it doesn't fit in one pass, split it into a follow-up story (e.g., cover the additive scenarios first — new component, new keys, English value changed, language-only change, new language — then a second story for the destructive/structural ones — key rename, key deletion, component removal, language removal). Revisit and re-scope after the first few scenarios are attempted.

---

**US-004: Combined Production Run (Phase 3): Lokalise to replace Lokalise by AI agents (Agent Friday use case)**

| Field       | Value                                                                                             |
| ----------- | ------------------------------------------------------------------------------------------------- |
| **As_a**    | Product Owner                                                                                     |
| **I_want**  | the agent to correctly handle multiple real changes together and run this as our standing process |
| **so_that** | translation management is no longer a proof of concept but our normal, ongoing way of working     |

**Acceptance Criteria (Definition of Done - DoD)**

- A single `dev` diff containing more than one scenario type at once (e.g., a renamed key and a new language landing together) is correctly identified and handled — not just one scenario at a time as tested in Phase 2
- Multiple real-world runs processed successfully and repeatably over time
- PR outputs consistently reviewable and scoped correctly
- No manual intervention required mid-run
- Depends on: US-003 complete

---

## 5. Phase Completion (Go/No-Go)

Every phase uses the same completion checklist before work can proceed to the next phase.

### Completion Checklist

- Owner assigned and accountable for sign-off
- 100% of required steps for the pattern completed
- Output quality confirmed (correct, scoped, reviewable, no unintended changes)
- Failure handling verified (exact failure point reported, recovery documented)
- Rollback trigger agreed
- Evidence captured (run report: scenario, branch, commit, diff, PR link, status)

If any item fails: **No-Go** — rerun the same phase after fixes before proceeding.

---

## 6. Notes

All 4 stories are currently marked Must-have, since each phase is a required step toward a usable, production-ready process — none are optional add-ons. Priority may be revisited once work is underway and actual effort/size becomes clearer (see note on US-003 below).

---

## 7. Technical Appendix

The sections below contain the detailed, phase-by-phase technical breakdown (patterns, agent paths, deliverables, cross-cutting workstreams). This is reference material for engineering/implementation planning — the summary, glance table, and user stories above are sufficient for most planning and status conversations.

---

## A1. Phase 0 - Foundation (Smoke Checks)

Goal: prove the basics work before trusting it with real translation output. No real content is generated or written to `dev`-facing branches in a way that matters yet.

### 0A - Repository Access

- **What's proven**: the agent can check out the repo and read translation files from `dev`.
- **Deliverable**: access/read success report.
- **Blocked by**: git credential setup (see the supporting technical documentation).

### 0B - Detection Only

- **What's proven**: Branch Analyser can correctly compare `test` → `dev` and detect that a change exists — read-only, no downstream action, no scenario classification yet.
- **Deliverable**: detection output only (changed vs. no changes).
- **Blocked by**: 0A passing.

### 0C - Branch + PR Path

- **What's proven**: Git Agent can create a branch, commit a minimal marker, push, and open a PR — the full delivery mechanism, without real translation content.
- **Deliverable**: one working end-to-end git path (branch → commit → push → PR).
- **Blocked by**: 0B confirming a real change exists to act on.

### 0D - Translation Dry-Run

- **What's proven**: Translator can generate a preview translation for a tiny sample, without writing any files.
- **Deliverable**: dry-run preview output + validation summary.
- **Blocked by**: 0A-0C passing; needs AI/model credential (only phase-0 step that does).

**Phase 0 exit gate**: all four checks pass independently and repeatably. No move to Phase 1 until this is true.

---

## A2. Phase 1 - First Real POC

### Pattern 1: New English Key + Value

- **What's proven**: the entire pipeline works for one real, tiny, low-risk scenario — English keys with value only, one component, 1-5 keys.
- **Full path exercised**: Branch Analyser → Git Agent (branch) → Translator (real generation) → Git Agent (write/commit/push/diff/PR).
- **Deliverable**: one real, reviewable PR to `dev`.
- **Why this scenario first**: lowest complexity/lowest risk of the 9 supported scenarios — no renames, no deletions, no locked-value conflicts to navigate.

**Phase 1 exit gate**: end-to-end result (detection + translation + git path) succeeds and is reviewable/mergeable by a human.

---

## A3. Phase 2 - Scenario Coverage (One at a Time)

Each of the 9 supported scenarios gets its own isolated pass before any are combined. Same agent path every time (**Branch Analyser → Translator → Git Agent**) — what changes is the scenario logic being tested.

**Branch Analyser note**: this is also where Branch Analyser's scenario-classification logic actually gets built out and proven — each pass (2A-2I) adds and validates one more scenario type it needs to recognize correctly. By the end of Phase 2, all 9 classification paths are individually proven, one at a time.

| Pattern | Scenario                       | Pass Criteria                                                      |
| ------- | ------------------------------ | ------------------------------------------------------------------ |
| 2A      | New component                  | Scenario handled correctly for one component; valid commit/diff/PR |
| 2B      | New keys in existing component | Only new keys processed; existing keys untouched                   |
| 2C      | English value changed          | Impacted target locales re-translated per rules                    |
| 2D      | Language-only value change     | Language updates applied without unintended English/key changes    |
| 2E      | Key rename/update              | Key mapping/rename consistency preserved across locale files       |
| 2F      | Key deletion                   | Deleted keys removed consistently across scope                     |
| 2G      | Component removal              | Component-level removal applied cleanly, no leftover artifacts     |
| 2H      | New language onboarding        | New language artifacts created correctly for in-scope keys         |
| 2I      | Language removal               | Removed language artifacts/entries handled consistently            |

**Recommended sequencing within Phase 2**: additive scenarios first (A, B, C, D, H — these only add/update content), then destructive/structural ones (E, F, G, I — these remove or restructure content and carry more risk if something goes wrong).

**Sizing note**: covering all 9 scenarios is a substantial scope. It may not fit into a single sprint — we'll get a better sense of actual size once the additive scenarios are underway. If needed, split into two passes along the sequencing above (additive first, then destructive/structural) rather than forcing all 9 into one go.

**Phase 2 exit gate**: every scenario individually passes its Go/No-Go checklist (owner sign-off, 100% pass threshold, correct/scoped output, failure handling verified, rollback trigger agreed, evidence captured).

---

## A4. Phase 3 - Full Translation Run

- **What's proven**: all scenarios can be detected and processed together in a single real run, not just in isolation.
- **Full path**: Branch Analyser (detect/classify all in-scope changes) → Translator (apply correct logic per scenario) → Git Agent (commit, push, diff, PR).
- **Deliverable**: this becomes the standing, ongoing process — not a one-off proof.

**Branch Analyser note**: Branch Analyser's classification logic itself is already proven per scenario type from Phase 2 — Phase 3 doesn't build new classification capability. What Phase 3 adds is proving that classification still works correctly when **more than one scenario type shows up in the same `dev` diff at once** (for example, a renamed key and a new language landing together). This is an integration/robustness check on already-proven logic, not new logic development.

**Phase 3 exit gate**: runs are repeatable and stable across multiple real-world triggers — including diffs containing more than one scenario type at once — with PR outputs consistently reviewable and scoped correctly (per the POC Acceptance criteria in the functional doc).

---

## A5. Cross-Cutting Workstreams (Run Alongside the Phases, Not After)

These aren't separate phases — they need to be in place _before or during_ the phase that first depends on them, not bolted on at the end.

| Workstream                                                                             | Needed by       | Why                                                                                                                      |
| -------------------------------------------------------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Git credential setup (least-privilege, scoped)                                         | Phase 0A        | Nothing works without repo access                                                                                        |
| Model/provider credential setup                                                        | Phase 0D        | First step that needs AI generation                                                                                      |
| Validation gates (JSON structure, key parity, placeholders, `manual_locked`, glossary) | Phase 1         | Must exist before any real content is committed                                                                          |
| Rollback mechanism (revert to last known-good commit)                                  | Phase 1         | First phase with real writes to protect                                                                                  |
| Run reporting/logging (run ID, scenario, outcome)                                      | Phase 0C onward | Needed to evaluate every Go/No-Go gate                                                                                   |
| Retry/timeout policy                                                                   | Phase 2 onward  | Prevents runaway retries once real scenarios are running regularly                                                       |
| Concurrent-run conflict strategy                                                       | Before Phase 3  | Low risk during isolated Phase 0/1/2 testing, becomes a real risk once multiple people trigger runs regularly in Phase 3 |

---

## A6. Open Items That Could Affect Roadmap Timing

Carried from the technical requirements doc — not blockers for starting Phase 0, but should be resolved before Phase 3 (full production use):

- Final trigger channel wiring (manual command, scheduler, or webhook entrypoint)
- Exact retry limits/timeouts per phase
- Conflict strategy for concurrent runs touching the same scope

---

## A7. Summary View

```
Phase 0 (Foundation)         →  Phase 1 (First Real POC)   →  Phase 2 (9 Scenarios, one-by-one)    →  Phase 3 (Full Run)
0A → 0B → 0C → 0D                new_key_with_value              A,B,C,D,H (additive) then                Combined,
(access, detect, git path,       1 component, 1-5 keys           E,F,G,I (destructive/structural)         repeatable,
dry-run - no real writes)        real end-to-end PR                                                        production-ready
```

Each arrow = a Go/No-Go gate. No phase starts until the previous one is signed off as stable and repeatable.

---
