# Risks and Dependencies - Translation Agent (V3)

This is a plain-language version of the full risk register, written for project planning and stakeholder conversations. Technical terms are explained inline where they matter for a decision.

---

## 1. What This Project Is, In One Line

We're replacing our current translation tool (Lokalise) with an AI agent that detects changes to translation text in the git repository's JSON files, translates them automatically, and opens a Pull Request (a proposed code change waiting for a person to review and approve it) — a human still has the final say before anything goes live.

---

## 2. Risk Summary (At a Glance)

| # | Risk | Attention Level | Covered By |
|---|---|---|---|
| 1 | AI mistranslates or overwrites "do-not-touch" text | 🔴 High | Hard rule check after generation — blocks commit if violated |
| 2 | AI misclassifies the type of change | 🔴 High | Rule-based validation of every AI classification; unclear cases stop the run |
| 3 | No live human checkpoint mid-run | 🔴 High | Validation gates before commit + phased, supervised rollout |
| 4 | Two runs collide on the same content | 🟡 Medium | **Open decision** — not yet defined |
| 5 | Large batches make PRs hard to review | 🟡 Medium | Deliberately small scope per run, expanded gradually |
| 6 | Run fails partway through | 🟡 Medium | Automatic rollback to last known-good state |
| 7 | Access/credential misconfiguration | 🟢 Low | Fails safely rather than doing the wrong thing |
| 8 | Retry loops waste time/cost | 🟢 Low | Capped retries, then manual decision required |

Details on each, plus what we still depend on and open decisions, follow below.

---

## 3. Top Risks (What Could Go Wrong)

Ordered roughly by how much they could affect timeline, quality, or trust in the output.

### 🔴 High Attention

**1. The AI could mistranslate something, or overwrite text we manually fixed**
- **In plain terms**: We can flag certain translations as "do not touch" (`manual_locked`). There's a risk the AI ignores that flag if it's not enforced strictly.
- **Why it matters**: Could reintroduce bugs or brand/legal issues that were already manually corrected.
- **How we're covering it**: This isn't left to "the AI promising to behave" — there's a separate, non-AI check after generation that blocks the change if a locked value was touched. Nothing gets committed if it fails this check.

**2. The AI could misclassify what kind of change it's looking at**
- **In plain terms**: The system automatically decides "is this a new feature, a rename, a deletion, a new language?" etc. Ten different scenario types exist.
- **Why it matters**: Wrong classification = wrong handling = wrong PR.
- **How we're covering it**: Every AI classification is checked against hard, rule-based logic. If confidence is low or it doesn't fit a known pattern, the run stops itself rather than guessing — no bad PR gets created.

**3. No one is watching the run in real time**
- **In plain terms**: Once a run starts, it's designed to finish without needing a person to click "yes, continue" partway through.
- **Why it matters**: If something's going to go wrong, we won't know until the PR is opened for review — not sooner.
- **How we're covering it**: This is why validation checks happen *before* anything is committed, and why we're rolling this out in small, supervised phases first (see Section 4) rather than switching on the full process on day one.

### 🟡 Medium Attention

**4. Two runs happening at the same time could collide**
- **In plain terms**: If two changes trigger the agent at the same time for overlapping content, we could get conflicting branches.
- **Status**: **Open decision** — we haven't yet defined how this will be handled. Worth flagging to engineering as a pre-launch blocker.

**5. Big batches of changes = harder reviews**
- **In plain terms**: If a run tries to handle too much at once, the resulting PR is large and harder for a human reviewer to properly check.
- **How we're covering it**: We're intentionally starting small — one component, a handful of keys — and only combining scenarios once each one is proven reliable individually.

**6. A run could partially fail mid-way**
- **In plain terms**: E.g., some files get updated, but the process fails before finishing.
- **How we're covering it**: There's a rollback rule — if this happens, the system reverts to the last known-good state rather than leaving things half-done. No partial patches ship.

### 🟢 Lower Attention (Still Tracked)

**7. Access/credential issues** — the AI and Git tooling need scoped permissions (translation repo access, AI provider access). If misconfigured, runs simply fail safely rather than doing the wrong thing. Low risk, but a setup dependency (see below).

**8. Retry loops burning time/cost** — if a run keeps failing and retrying, that's wasted effort and (for AI steps) wasted cost. There's a cap on retries — after repeated failures, the process stops and requires a manual decision to proceed.

---

## 4. What This Depends On (Things Outside the Agent's Control)

Think of these as "if this isn't in place, the project can't move forward":

| Dependency | In plain terms |
|---|---|
| **Stable branch structure** (`dev`, `test`, `master`) | The team's existing code branches need to keep working the way they do today — this agent reads from and compares them. |
| **Clean input changes in `dev`** | The agent figures out what to translate by comparing `test` and `dev`. If people don't commit translation-related changes properly, detection quality suffers. |
| **Access & permissions** | The agent needs its own scoped access to the code repository and to the AI service — separate from any individual's personal login. |
| **Tools for the agent** | The AI agent needs tools (think plug-ins) to talk to Git, check file formats, and open PRs. This is being handled on the engineering side as build progresses. |
| **No change to the app-facing output format** | The actual translation files' structure won't change — so this shouldn't require any frontend/app changes. This is a deliberate design constraint, not a risk. |
| **A human reviewer available for every PR** | The agent never merges its own work. Someone on the team still needs to review and approve each PR it opens. |
| **An assigned owner per rollout phase** | Each step of the phased rollout (see below) needs someone accountable to sign off "yes, this worked, move to the next step." |

---

## 5. Why We're Rolling This Out in Small Steps (and Why That Reduces Risk)

Rather than turning on the full process at once, the plan is staged:

1. **Can it even access and read the repository?** (small technical check)
2. **Can it correctly detect what changed?** (no changes made yet — just detection)
3. **Can it create a branch and open a PR?** (proving the delivery mechanism, minimal content)
4. **Can it translate a tiny, real sample safely?** (no files written yet — preview only)
5. **One real, small scenario end-to-end** (e.g., one new feature, a few text keys)
6. **Each of the 9 scenario types individually** (new text, renamed text, deleted text, new language, etc.)
7. **Everything combined, running as the full process**

Each step needs a sign-off before moving to the next — this is intentional, so if something's going to fail, it fails small and early rather than in a large, hard-to-review batch.

---

## 6. Open Decisions to Flag to Stakeholders

These aren't risks yet, but they're unresolved and worth surfacing in planning conversations:

- How will the team trigger a run — manually, on a schedule, or automatically when code is pushed?
- What happens if two runs overlap on the same content?
- How long do we let a failing run retry before stopping it?

---

## 7. Bottom Line

The design has real safeguards: nothing gets merged without human review, "do-not-touch" content is protected by rules (not just AI promises), and the rollout is deliberately staged from tiny/safe steps to full production use. The main things to keep an eye on as PM are the **open decisions above** (they can slow down a full launch date) and making sure **reviewer bandwidth** is planned for, since every run still ends with a human decision point.
