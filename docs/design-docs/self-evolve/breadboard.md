---
shaping: true
---

# ANR Self-Evolve — Breadboard

> Source shape: [shaping.md](./shaping.md) — Shape A (Jira feedback board + Atlassian MCP)

---

## Parts from Shape

| Part | Mechanism |
|------|-----------|
| A1 | Phase 7 ANR auto-detect |
| A2 | Jira ticket creation via Atlassian MCP |
| A3 | Jira query collection |
| A4 | Skill behavior .feature specs |
| A5 | Drift detection |
| A6 | Dogfood fix loop |
| A7 | Hook nudge on skill change |

---

## Places

| # | Place | Description | System |
|---|-------|-------------|--------|
| P1 | Phase 7 Retrospective | Inside ralph-wiggum-loop Phase 7, after promotion ladder | User project |
| P2 | Self-Evolve Session | Maintainer runs `/anr:self-evolve` in ANR source repo | ANR repo |
| P3 | Jira Feedback Board | External — ANR feedback project with `anr-feedback` label | Jira (via Atlassian MCP) |
| P4 | ANR Test Suite | `.feature` specs + pytest-bdd step defs in ANR repo | ANR repo |
| P5 | Fix Loop | `/anr:ralph-wiggum-loop` running inside ANR repo to fix itself | ANR repo |

---

## Code Affordances

### A1: Phase 7 ANR Auto-Detect (P1)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N1 | P1 | phase-7-anr-detect | `scanSessionForANRIssues()` | call | → N2 | — |
| N2 | P1 | phase-7-anr-detect | `classifyFeedback(signal)` | call | → N3 | → N1 |
| N3 | P1 | phase-7-anr-detect | `generateFeedbackContent()` | call | — | → N4, N6 |

**N1 detail:** Scans session history for these signals:
- User manually corrected skill output
- Skill produced an error/exception
- User overrode skill guidance ("skip that")
- User manually did something skill should handle
- Skill instructions misunderstood by agent

**N2 detail:** Classifies each signal as `bug`, `gap`, or `unclear`.

**N3 detail:** Generates markdown with frontmatter (type, skill, project, date, plugin-version, what happened, session evidence, expected).

### A2: Jira Ticket Creation (P1 → P3)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N4 | P1 | feedback-submit | `checkAtlassianMCP()` | call | → N5 or → N6 | — |
| N5 | P1 | feedback-submit | `jira_create_issue()` | call | → S1 | → U1 |
| N6 | P1 | feedback-submit | `writeLocalFeedback()` | call | → S2 | → U2 |

| # | Place | Store | Description |
|---|-------|-------|-------------|
| S1 | P3 | Jira ticket | Ticket on ANR feedback board with `anr-feedback` label |
| S2 | P1 | `.anr/feedback/<date>-<slug>.md` | Local fallback file (gitignored) |

**User-visible outputs:**

| # | Place | Affordance | Control | Source |
|---|-------|------------|---------|--------|
| U1 | P1 | "ANR feedback submitted: ANR-101" | render | ← N5 |
| U2 | P1 | "ANR feedback saved locally..." + MCP install prompt | render | ← N6 |

**N4 detail:** Checks if Atlassian MCP tools are available in the current session. If yes → N5. If no → N6.

**N5 detail:** Calls `jira_create_issue(project: <configured>, summary: "<skill>: <slug>", description: <N3 output>, labels: ["anr-feedback"], issue_type: "Task")`.

**N6 detail:** Writes feedback markdown to `.anr/feedback/<date>-<slug>.md`. Outputs install instruction: `claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp`.

### A3: Jira Query Collection (P2 → P3)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N7 | P2 | collection | `queryJiraFeedback()` | call | → S1 | → N8 |
| N8 | P2 | collection | `groupBySkill(tickets)` | call | → N9 | → N10 |
| N9 | P2 | collection | `deduplicateAndFilter(grouped)` | call | — | → N10 |
| N10 | P2 | collection | `generateCollectionReport()` | call | — | → U3, → N13 |

| # | Place | Affordance | Control | Source |
|---|-------|------------|---------|--------|
| U3 | P2 | Collection report (ticket count, by-skill breakdown) | render | ← N10 |

**N7 detail:** JQL: `labels = "anr-feedback" AND status IN ("To Do", "Open") ORDER BY created ASC`. Extracts: skill name, type, description, plugin-version, project name.

**N9 detail:** Deduplicates (same skill + same description = same issue). Filters by plugin-version (skip feedback already fixed in newer version).

### A4: Skill Behavior .feature Specs (P4)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N11 | P4 | specs | `parseFeatureFiles()` | call | — | → N13, N14 |
| N12 | P4 | specs | `loadSkillMDs()` | call | — | → N13, N14 |

**N11 detail:** Reads all `tests/features/skill_*.feature` files, parses scenarios.

**N12 detail:** Reads all `skills/*/SKILL.md` files.

These are data-loading affordances — they feed drift detection.

### A5: Drift Detection (P2)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N13 | P2 | drift | `checkScenarioCoverage(scenarios, skillMDs)` | call | — | → N16 |
| N14 | P2 | drift | `checkUnspeccedSections(skillMDs, scenarios)` | call | — | → N16 |
| N15 | P2 | drift | `crossRefFeedback(jiraItems, scenarios)` | call | — | → N16 |
| N16 | P2 | drift | `generateDriftReport()` | call | — | → U4, → N17 |

| # | Place | Affordance | Control | Source |
|---|-------|------------|---------|--------|
| U4 | P2 | Drift report (COVERED/DRIFT/VIOLATION/UNSPECCED/NEW_SPEC_NEEDED) | render | ← N16 |

**N13 detail:** For each scenario, checks if SKILL.md has instructions that implement it. Result: COVERED, DRIFT, or VIOLATION.

**N14 detail:** For each major SKILL.md section, checks if there's a scenario covering it. Result: SPECCED or UNSPECCED.

**N15 detail:** For each Jira feedback item, checks if the described behavior exists in any spec. Result: existing match or NEW_SPEC_NEEDED.

### A6: Dogfood Fix Loop (P2 → P5)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N17 | P5 | fix-loop | `/anr:create-exec-plan` (drift-report) | call | → N18 | — |
| N18 | P5 | fix-loop | `/anr:ralph-wiggum-loop` (plan, TDD against .feature) | call | → N19 | — |
| N19 | P2 | fix-loop | re-run self-evolve (verify drift = 0) | call | → N20 | — |
| N20 | P2 | fix-loop | `markJiraTicketsDone(resolvedTickets)` | call | → S1 | — |

**N17 detail:** Takes drift report, generates exec plan with phases for each fix.

**N18 detail:** Runs ralph-wiggum-loop against the exec plan. TDD uses the .feature specs as acceptance criteria.

**N19 detail:** Re-runs collection + drift detection. If drift = 0, all fixes verified.

**N20 detail:** Transitions resolved Jira tickets to "Done" via Atlassian MCP.

### A7: Hook Nudge (P1)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N21 | P1 | hook | PostToolUse matcher on `Write` + `skills/` | observe | → U5 | — |

| # | Place | Affordance | Control | Source |
|---|-------|------------|---------|--------|
| U5 | P1 | "ANR skill changed. Run /anr:self-evolve to check spec alignment." | render | ← N21 |

---

## Wiring Summary (Mermaid)

```mermaid
flowchart TB
    subgraph P1["P1: Phase 7 Retrospective (User Project)"]
        N1["N1: scanSessionForANRIssues()"]
        N2["N2: classifyFeedback()"]
        N3["N3: generateFeedbackContent()"]
        N4["N4: checkAtlassianMCP()"]
        N5["N5: jira_create_issue()"]
        N6["N6: writeLocalFeedback()"]
        U1["U1: 'Feedback submitted: ANR-101'"]
        U2["U2: 'Saved locally + install MCP'"]
        N21["N21: hook — skills/ file changed"]
        U5["U5: 'Run /anr:self-evolve'"]
    end

    subgraph P3["P3: Jira Feedback Board"]
        S1["S1: Jira tickets (anr-feedback)"]
    end

    subgraph P2["P2: Self-Evolve Session (ANR Repo)"]
        N7["N7: queryJiraFeedback()"]
        N8["N8: groupBySkill()"]
        N9["N9: deduplicateAndFilter()"]
        N10["N10: collectionReport()"]
        U3["U3: Collection report"]
        N13["N13: checkScenarioCoverage()"]
        N14["N14: checkUnspeccedSections()"]
        N15["N15: crossRefFeedback()"]
        N16["N16: generateDriftReport()"]
        U4["U4: Drift report"]
        N19["N19: re-run self-evolve"]
        N20["N20: markJiraTicketsDone()"]
    end

    subgraph P4["P4: ANR Test Suite"]
        N11["N11: parseFeatureFiles()"]
        N12["N12: loadSkillMDs()"]
    end

    subgraph P5["P5: Fix Loop (ANR Repo)"]
        N17["N17: /anr:create-exec-plan"]
        N18["N18: /anr:ralph-wiggum-loop"]
    end

    %% A1: Auto-detect
    N1 --> N2
    N2 --> N3

    %% A2: Jira ticket creation
    N3 --> N4
    N4 -->|MCP available| N5
    N4 -->|MCP unavailable| N6
    N5 --> S1
    N5 -.-> U1
    N6 -.-> U2

    %% A3: Collection
    S1 --> N7
    N7 --> N8
    N8 --> N9
    N9 --> N10
    N10 -.-> U3

    %% A4: Specs
    N11 -.-> N13
    N11 -.-> N14
    N12 -.-> N13
    N12 -.-> N14

    %% A5: Drift
    N10 --> N15
    N13 --> N16
    N14 --> N16
    N15 --> N16
    N16 -.-> U4

    %% A6: Fix loop
    N16 --> N17
    N17 --> N18
    N18 --> N19
    N19 --> N20
    N20 --> S1

    %% A7: Hook nudge
    N21 -.-> U5
```

---

## Vertical Slices

Each slice is demo-able independently. Later slices build on earlier ones.

### Slice 1: Skill .feature Specs + Drift Detection (Foundation)

**Parts:** A4 + A5 (partial — no Jira cross-ref yet)

**What it delivers:** Maintainer can run a command in the ANR repo that reads all `skill_*.feature` specs, compares against `SKILL.md` files, and outputs a drift report showing COVERED / DRIFT / VIOLATION / UNSPECCED.

**Affordances:** N11, N12, N13, N14, N16 (without N15), U4

**Work:**
1. Write `skill_*.feature` files for each major skill (tdd, bootstrap, ralph-wiggum-loop, shaping, self-review, create-exec-plan)
2. Write pytest-bdd step definitions that structurally validate SKILL.md content against scenarios
3. Create `/anr:self-evolve` skill that runs drift detection and outputs report
4. All tests run via existing `pytest` infrastructure

**Demo:** Run `/anr:self-evolve` in ANR repo → see drift report with coverage status for each skill.

---

### Slice 2: Hook Nudge on Skill Change

**Parts:** A7

**What it delivers:** After any skill file is edited, a non-blocking reminder appears: "Run /anr:self-evolve to check spec alignment."

**Affordances:** N21, U5

**Work:**
1. Add hook entry to `hooks/hooks.json` — PostToolUse matcher on Write + `skills/`
2. Write `.feature` scenario for the hook behavior
3. Write step definition + test

**Demo:** Edit any `skills/**/SKILL.md` → see nudge message.

---

### Slice 3: Phase 7 ANR Auto-Detect + Local Fallback

**Parts:** A1 + A2 (local fallback only — no Jira yet)

**What it delivers:** At the end of Phase 7 in any user project, the system auto-scans for ANR-specific issues. If found, writes feedback to `.anr/feedback/<date>-<slug>.md` locally (gitignored). Prompts user to install Atlassian MCP for auto-submission.

**Affordances:** N1, N2, N3, N6, S2, U2

**Work:**
1. Add ANR auto-detect logic to ralph-wiggum-loop Phase 7 (after promotion ladder)
2. Define detection signals and classification rules
3. Write feedback markdown generator with frontmatter
4. Write local file fallback with MCP install prompt
5. Add `.anr/feedback/` to `.gitignore` template
6. Write `.feature` scenarios for auto-detect behavior
7. Write step definitions + tests

**Demo:** Complete a ralph-wiggum-loop where the agent makes a mistake → Phase 7 auto-detects and writes `.anr/feedback/2026-03-17-tdd-async.md`.

---

### Slice 4: Jira Ticket Creation via Atlassian MCP

**Parts:** A2 (Jira path)

**What it delivers:** When Atlassian MCP is available, Phase 7 auto-creates a Jira ticket instead of writing locally. User sees "ANR feedback submitted: ANR-101".

**Affordances:** N4, N5, S1, U1

**Work:**
1. Add MCP availability check (detect if `jira_create_issue` tool exists)
2. Wire N4 to branch: MCP available → N5, not available → N6 (from Slice 3)
3. Configure Jira project key reference (placeholder until user provides)
4. Write `.feature` scenarios for both paths
5. Write step definitions + tests

**Demo:** With Atlassian MCP configured, complete a ralph-wiggum-loop with an issue → see "ANR feedback submitted: ANR-101".

---

### Slice 5: Jira Query Collection + Full Drift Detection

**Parts:** A3 + A5 (full — with Jira cross-ref)

**What it delivers:** Self-evolve now queries Jira for open feedback tickets, groups/deduplicates them, and cross-references against .feature specs. Drift report includes NEW_SPEC_NEEDED from Jira feedback.

**Affordances:** N7, N8, N9, N10, N15, U3

**Work:**
1. Add Jira query to self-evolve skill (JQL search)
2. Add grouping + dedup + version filter logic
3. Wire collection report into drift detection (N15 cross-ref)
4. Update drift report to include Jira-sourced gaps
5. Write `.feature` scenarios for collection behavior
6. Write step definitions + tests

**Demo:** With 3 Jira tickets open → run `/anr:self-evolve` → see collection report + drift report with NEW_SPEC_NEEDED items.

---

### Slice 6: Dogfood Fix Loop

**Parts:** A6

**What it delivers:** After drift report, self-evolve can auto-generate an exec plan from the report and run ralph-wiggum-loop to fix itself. After fixes verified, marks Jira tickets Done.

**Affordances:** N17, N18, N19, N20

**Work:**
1. Wire drift report output to `/anr:create-exec-plan`
2. Wire exec plan to `/anr:ralph-wiggum-loop` (TDD mode against .feature specs)
3. Add re-verification step (re-run self-evolve, assert drift = 0)
4. Add Jira ticket transition (mark Done via Atlassian MCP)
5. Write `.feature` scenarios for the fix loop
6. Write step definitions + tests

**Demo:** Run `/anr:self-evolve` with drift → auto-generates plan → fixes skills → re-verifies → marks tickets Done.

---

## Slice Dependency Graph

```
Slice 1 (Specs + Drift)
    ├── Slice 2 (Hook Nudge) — independent, can parallel with Slice 1
    ├── Slice 3 (Auto-Detect + Local Fallback) — needs Slice 1 for .feature pattern
    │       └── Slice 4 (Jira Ticket Creation) — extends Slice 3
    │               └── Slice 5 (Jira Collection + Full Drift) — needs Slice 1 + Slice 4
    │                       └── Slice 6 (Dogfood Fix Loop) — needs all above
    └── Slice 2 can ship anytime after Slice 1
```

**Critical path:** Slice 1 → Slice 3 → Slice 4 → Slice 5 → Slice 6

**Parallel opportunity:** Slice 2 can be built alongside any other slice.
