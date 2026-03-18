---
shaping: true
---

# ANR Self-Evolve — Shaping

## Requirements (R)

| ID | Requirement | Status |
|----|-------------|--------|
| R0 | ANR can verify its own skills match their intended behavior | Core goal |
| R1 | Users can report ANR-specific feedback from Phase 7 without extra effort | Must-have |
| R2 | Maintainer can collect feedback from a centralized place | Must-have |
| R3 | 90%+ of Phase 7 learnings stay in the user's project (not sent to ANR) | Must-have |
| R4 | Feedback submission is secure — agent never handles credentials directly | Must-have |
| R5 | ANR uses its own dev loop to fix itself | Must-have |
| R6 | .feature (Gherkin) format for specs so step definitions can be added later | Must-have |
| R7 | Skill changes trigger a drift check | Nice-to-have |
| R8 | Self-evolve runs in the ANR source repo, not in user projects | Must-have |

---

## CURRENT: Partial test infra, no self-evolution

| Part | Mechanism |
|------|-----------|
| **CUR1** | Phase 7 retrospective captures all learnings — routes through promotion ladder (docs/solutions -> CLAUDE.md -> hookify) |
| **CUR2** | All learnings stay in the user's project — no mechanism to distinguish ANR feedback from project feedback |
| **CUR3** | 6 `.feature` files with 38 scenarios covering hooks (review enforcement, shaping persistence, plan activation) and plugin structure (manifest, skill registration, dev workflow) |
| **CUR4** | Full pytest-bdd step definitions in `tests/step_defs/` — 175 tests, all passing |
| **CUR5** | Test infrastructure: HookRunner fixture, state helpers, conftest.py with workspace simulation |
| **CUR6** | No `.feature` specs for skill behaviors (what tdd, shaping, ralph-wiggum-loop, bootstrap etc. actually DO) |
| **CUR7** | No drift detection — skill changes are unchecked against specs |
| **CUR8** | No feedback mechanism from user projects back to ANR |
| **CUR9** | Atlassian official MCP available: `claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp` — provides Jira and Confluence tools. Credentials handled via OAuth in browser, not stored in files. |

---

## A: Jira feedback board + Atlassian MCP (selected)

| Part | Mechanism | Flag |
|------|-----------|:----:|
| **A1** | **Phase 7 ANR auto-detect** — at the end of Phase 7, the skill auto-scans the session for ANR skill issues: user corrections, skill errors, manual overrides of skill guidance, or missing capabilities. If issues detected, auto-generates feedback content. No question asked — most sessions produce no feedback. | |
| **A2** | **Jira ticket creation via Atlassian MCP** — if Atlassian MCP is available, auto-create a Jira ticket on the pre-configured ANR feedback board with label `anr-feedback`. Ticket includes: skill name, type (bug/gap/unclear), description, session evidence, plugin version. If MCP not available, write `.anr/feedback/<date>-<slug>.md` locally (gitignored) and prompt user to install Atlassian MCP: `claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp`. | |
| **A3** | **Jira query collection** — self-evolve queries Jira: `labels = "anr-feedback" AND status IN ("To Do", "Open") ORDER BY created ASC`. Groups by skill, deduplicates, filters by plugin version. | |
| **A4** | **Skill behavior .feature specs** — extend `tests/features/` with specs for skill behaviors (bootstrap, tdd, ralph-wiggum-loop, shaping, etc.). These use the existing pytest-bdd infrastructure. Structural/behavioral specs that can be AI-validated or have step defs added incrementally. | |
| **A5** | **Drift detection** — self-evolve reads each .feature spec and corresponding SKILL.md, checks alignment. Reports: drift (skill changed but spec didn't), violations (spec says X, skill does Y), unspecced gaps (feedback describes behavior not in specs). | |
| **A6** | **Dogfood fix loop** — drift report feeds into `/anr:create-exec-plan`, then `/anr:ralph-wiggum-loop` builds the fix using TDD against the .feature specs, then self-evolve re-runs to verify. After fix merged, mark Jira feedback tickets Done. | |
| **A7** | **Hook nudge on skill change** — after editing `skills/**/*.md`, hook outputs "ANR skill changed. Run /anr:self-evolve to check spec alignment." Non-blocking reminder. | |

---

## B: Committed feedback + Bitbucket code search

| Part | Mechanism | Flag |
|------|-----------|:----:|
| **B1** | **Phase 7 ANR auto-detect** — same as A1 | |
| **B2** | **Feedback committed to user repo** — write to `.anr/feedback/<date>-<slug>.md`, committed and pushed with user's branch. Reaches Bitbucket via PR. | |
| **B3** | **Bitbucket code search collection** — self-evolve uses Bitbucket API to find all repos with `.anr/feedback/*.md` files across the workspace. | ⚠️ |
| **B4** | **.feature specs** — same as A4 | |
| **B5** | **Drift detection** — same as A5 | |
| **B6** | **Dogfood fix loop** — same as A6 | |
| **B7** | **Hook nudge** — same as A7 | |

---

## C: Slack channel as feedback sink

| Part | Mechanism | Flag |
|------|-----------|:----:|
| **C1** | **Phase 7 ANR auto-detect** — same as A1 | |
| **C2** | **Post to Slack channel** — Phase 7 posts ANR feedback to `#anr-feedback` Slack channel. | |
| **C3** | **Self-evolve reads Slack** — uses Slack MCP to search `#anr-feedback`. | |
| **C4** | **.feature specs** — same as A4 | |
| **C5** | **Drift detection** — same as A5 | |
| **C6** | **Dogfood fix loop** — same as A6 | |
| **C7** | **Hook nudge** — same as A7 | |

---

## Fit Check

| Req | Requirement | Status | A | B | C |
|-----|-------------|--------|---|---|---|
| R0 | ANR can verify its own skills match their intended behavior | Core goal | ✅ | ✅ | ✅ |
| R1 | Users can report ANR-specific feedback from Phase 7 without extra effort | Must-have | ✅ | ✅ | ✅ |
| R2 | Maintainer can collect feedback from a centralized place | Must-have | ✅ | ❌ | ✅ |
| R3 | 90%+ of Phase 7 learnings stay in the user's project | Must-have | ✅ | ✅ | ✅ |
| R4 | Feedback submission is secure — agent never handles credentials | Must-have | ✅ | ❌ | ✅ |
| R5 | ANR uses its own dev loop to fix itself | Must-have | ✅ | ✅ | ✅ |
| R6 | .feature (Gherkin) format for specs | Must-have | ✅ | ✅ | ✅ |
| R7 | Skill changes trigger a drift check | Nice-to-have | ✅ | ✅ | ✅ |
| R8 | Self-evolve runs in ANR source repo | Must-have | ✅ | ✅ | ✅ |

**Notes:**
- B fails R2: feedback scattered across repos, not centralized.
- B fails R4: Bitbucket code search requires API token — agent needs credentials or MCP server with code search (doesn't exist in official Atlassian MCP).
- B3 flagged ⚠️: Bitbucket code search API availability unverified, requires custom MCP or credential exposure.
- C fails R4 implicitly: Slack messages are ephemeral, not version-controlled, can be deleted.
- A selected: Jira is centralized, Atlassian MCP handles auth via OAuth (no credentials in files or env vars), Jira board is trackable with status/assignee/priority.

---

## Detail A: Jira feedback board + Atlassian MCP

### A1: Phase 7 ANR Auto-Detect

Runs inside ralph-wiggum-loop Phase 7 after the existing promotion ladder. Fully automatic — no user interaction.

**Detection signals** (scanned from session history):

| Signal | Example | Feedback type |
|--------|---------|---------------|
| User manually corrected skill output | Skill suggested sync test, user changed to async | `gap` |
| Skill produced an error or exception | `/anr:bootstrap` crashed on SPM workspace | `bug` |
| User said "skip that" / overrode skill guidance | "Skip Phase 1, this is net-new code" but skill didn't auto-detect | `bug` |
| User had to manually do something skill should handle | User manually ran ruff instead of skill detecting it | `gap` |
| Skill instructions were misunderstood by agent | Agent ran agent-review before self-review despite SKILL.md | `unclear` |

**Feedback content** (generated only when signal detected):

```markdown
---
type: gap
skill: tdd
project: payments-svc
date: 2026-03-17
plugin-version: 1.4.0
---

## What happened
TDD skill guided test-first for FastAPI async endpoint.
Skill examples all use synchronous patterns.

## Session evidence
- User invoked /anr:tdd at 14:23
- Skill suggested `def test_refund():` (sync)
- User manually changed to `async def test_refund():`

## Expected
Detect async framework and suggest correct test pattern.
```

### A2: Jira Ticket Creation

**If Atlassian MCP available:**

Phase 7 creates a Jira ticket automatically:

```
jira_create_issue(
  project: "<configured ANR feedback project key>",
  summary: "tdd: async testing gap",
  description: <feedback content from A1>,
  labels: ["anr-feedback"],
  issue_type: "Task"
)

→ User sees: "ANR feedback submitted: ANR-101"
```

The Jira project key is configured in the ANR plugin (e.g., in SKILL.md or a config reference). The board is pre-created by the maintainer.

**If Atlassian MCP NOT available:**

```
Phase 7 writes .anr/feedback/2026-03-17-tdd-async.md locally (gitignored).

Output to user:
  "ANR feedback saved locally to .anr/feedback/2026-03-17-tdd-async.md

   To submit automatically in future sessions, install Atlassian MCP:
   claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp

   Or create a ticket manually on the ANR board: <board-url>"
```

### A3: Jira Query Collection

When maintainer runs `/anr:self-evolve` in the ANR source repo:

```
Step 1: Query Jira
  jira_search("labels = anr-feedback AND status IN ('To Do', 'Open') ORDER BY created ASC")

Step 2: For each ticket, extract:
  - skill name (from description frontmatter or label)
  - type (bug/gap/unclear)
  - description
  - plugin version
  - project name (which user repo)

Step 3: Group by skill

Step 4: Deduplicate (same skill + same description = same issue)

Step 5: Filter by plugin-version (skip feedback already fixed in newer version)
```

**Output:**

```
COLLECTION REPORT:
  Feedback tickets: 7
  After dedup + version filter: 5

  By skill:
    tdd: 2 items (async gap — ANR-101, ANR-105)
    self-review: 1 item (ruff detection — ANR-102)
    ralph-wiggum-loop: 1 item (Phase 1 skip logic — ANR-103)
    bootstrap: 1 item (SPM workspace detection — ANR-104)
```

### A4: Skill Behavior .feature Specs

Extend existing `tests/features/` directory. Example new file:

```gherkin
# tests/features/skill_tdd.feature
Feature: TDD Skill Behavior

  Scenario: Detect language and suggest correct test runner
    Given a SKILL.md for "tdd"
    Then it contains instructions to detect language from config files
    And it maps pyproject.toml to pytest
    And it maps package.json to jest or vitest
    And it maps pom.xml to mvn test

  Scenario: Makefile test target takes priority
    Given a SKILL.md for "tdd"
    Then it instructs to prefer Makefile test targets over language-specific commands

  Scenario: Red-green-refactor cycle is enforced
    Given a SKILL.md for "tdd"
    Then it contains a RED step (write failing test)
    And it contains a GREEN step (minimal code to pass)
    And it contains a REFACTOR step (clean up)
    And RED must come before GREEN
```

Step definitions use the existing `conftest.py` pattern — read SKILL.md content and validate structurally.

### A5: Drift Detection

Self-evolve compares `.feature` scenarios against `SKILL.md` content:

```
For each .feature file:
  Parse scenarios
  Find corresponding SKILL.md

  For each scenario:
    Check: does SKILL.md have instructions that implement this?
    → COVERED | DRIFT | VIOLATION

  For each major section in SKILL.md:
    Check: is there a scenario that describes this?
    → SPECCED | UNSPECCED

  Cross-reference with collected feedback (from Jira):
    Does feedback describe a gap not in any spec?
    → NEW_SPEC_NEEDED
```

**Output:**

```
DRIFT REPORT:
  tdd.feature (4 scenarios):
    ✅ Detect language — COVERED
    ❌ Async framework detection — VIOLATION (not in SKILL.md)
    ✅ Red-green-refactor — COVERED
    ✅ Makefile priority — COVERED

  UNSPECCED in SKILL.md:
    - "Phase detection" section has no matching scenario

  FROM JIRA FEEDBACK:
    - ANR-102: self-review ruff detection → needs new scenario in self_review.feature

  ACTIONS NEEDED:
    1. Fix violation: add async testing to tdd/SKILL.md
    2. Add scenario: ruff detection to self_review.feature
    3. Add scenario: phase detection to tdd.feature
```

### A6: Dogfood Fix Loop

```
/anr:self-evolve
  → collection (Jira) + drift report
  → /anr:create-exec-plan drift-report.md
  → /anr:ralph-wiggum-loop plan.md (TDD against .feature specs)
  → /anr:self-evolve (verify — drift should be zero)
  → Mark Jira feedback tickets Done
  → Version bump + release
```

### A7: Hook Nudge

Add to `hooks/hooks.json`:

```json
{
  "event": "PostToolUse",
  "matcher": { "tool_name": "Write", "input_contains": "skills/" },
  "command": "echo 'ANR skill changed. Run /anr:self-evolve to check spec alignment.'"
}
```

---

## Open Questions

- [x] Does ANR already have test infrastructure? → YES: 6 .feature files, pytest-bdd step defs, 175 passing tests
- [x] How to handle credentials securely? → Atlassian official MCP handles OAuth in browser. Agent never sees tokens.
- [x] How to collect feedback without knowing which repos use ANR? → Jira board. Centralized. Query by label.
- [ ] What is the Jira project key for the ANR feedback board?
- [ ] Should the feedback Jira project be the same as the ANR development project or separate?
