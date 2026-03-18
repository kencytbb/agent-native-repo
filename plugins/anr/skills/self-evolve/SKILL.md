---
name: self-evolve
description: Verify skill specs match behavior, detect drift, collect feedback from Jira
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(python3.11 -m pytest *)
  - Bash(python3 -m pytest *)
  - Bash(git *)
---

# Self-Evolve Skill

Verifies that ANR skill behaviors match their `.feature` specs, detects drift, and (when Jira is available) collects user feedback. Run this in the ANR source repo.

## Prerequisites

This skill must run inside the ANR plugin source repository (`plugins/anr/`), not in a user project. It reads `.feature` files and `SKILL.md` files directly from the repo.

## Step 1: Run Skill Behavior Specs

Run all skill behavior tests:

```bash
cd plugins/anr/tests
python3.11 -m pytest step_defs/test_bdd_skill_*.py -v --no-header
```

If any tests fail, that's a **VIOLATION** — the SKILL.md has drifted from its spec.

Record results:
- Total scenarios run
- Passed / Failed count
- For each failure: skill name, scenario name, assertion message

## Step 2: Check Spec Coverage

For each skill directory under `plugins/anr/skills/`:

1. Check if a corresponding `tests/features/skill_<name>.feature` exists
2. If no `.feature` file exists, mark as **UNSPECCED**
3. If a `.feature` file exists, count its scenarios

Record:
- SPECCED skills (have `.feature` file) with scenario count
- UNSPECCED skills (no `.feature` file)

## Step 3: Check SKILL.md Section Coverage

For each SPECCED skill:

1. Read the `.feature` file and extract all scenario names
2. Read the `SKILL.md` and extract all `##` and `###` section headings
3. For each major section in SKILL.md, check if any scenario references or tests that concept
4. Report sections with no matching scenario as **UNSPECCED SECTIONS**

## Step 4: Cross-Reference Jira Feedback (if available)

If Atlassian MCP tools are available:

1. Query Jira: `labels = "anr-feedback" AND status IN ("To Do", "Open") ORDER BY created ASC`
2. For each ticket, extract: skill name, type (bug/gap/unclear), description, plugin-version
3. Group by skill
4. Deduplicate (same skill + same description = same issue)
5. Filter by plugin-version (skip feedback already fixed in newer version)
6. For each feedback item, check if the described behavior exists in any `.feature` spec
7. Items not covered by specs → **NEW_SPEC_NEEDED**

If Atlassian MCP is not available, skip this step and note it in the report.

## Step 5: Generate Drift Report

Output a structured report:

```
SELF-EVOLVE REPORT
==================

SPEC RESULTS:
  Total scenarios: X
  Passed: X
  Failed: X (VIOLATIONS)

COVERAGE:
  SPECCED skills (X):
    - tdd: 7 scenarios
    - self-review: 13 scenarios
    ...
  UNSPECCED skills (X):
    - agent-review
    - doc-gardening
    ...

VIOLATIONS (specs that fail):
  - skill_tdd.feature: "Detect async framework" — SKILL.md missing async instructions

UNSPECCED SECTIONS:
  - tdd/SKILL.md: "Phase detection" has no matching scenario
  ...

JIRA FEEDBACK (if available):
  Tickets: X (after dedup + version filter: Y)
  By skill:
    tdd: 2 items (ANR-101, ANR-105)
    ...
  NEW_SPEC_NEEDED:
    - ANR-102: self-review ruff detection

ACTIONS NEEDED:
  1. Fix violations: [list]
  2. Add specs for unspecced skills: [list]
  3. Add scenarios for unspecced sections: [list]
  4. Add scenarios for Jira feedback gaps: [list]
```

## Step 6: Suggest Next Steps

Based on the report:

- If VIOLATIONS exist: "Run `/anr:create-exec-plan` with the drift report to generate a fix plan, then `/anr:ralph-wiggum-loop` to fix."
- If UNSPECCED skills exist: "Write `.feature` files for unspecced skills to increase coverage."
- If NEW_SPEC_NEEDED: "Add scenarios to `.feature` files for Jira feedback gaps."
- If everything is clean: "All specs pass. No drift detected."

## Step 7: Dogfood Fix Loop (optional — run when drift > 0)

When the drift report shows violations or gaps, self-evolve can trigger ANR's own dev loop to fix itself:

1. **Generate fix plan**: Run `/anr:create-exec-plan` with the drift report as input. Each violation or gap becomes a phase.
2. **Execute fixes**: Run `/anr:ralph-wiggum-loop` against the generated plan. TDD uses the `.feature` specs as acceptance criteria — the fix must make the failing scenarios pass.
3. **Verify**: Re-run self-evolve (Steps 1-5). Drift should be zero after fixes.
4. **Close feedback**: If Atlassian MCP is available and fixes resolve Jira feedback tickets, transition those tickets to "Done" via `jira_transition_issue`.
5. **Version bump**: After fixes are merged, bump the plugin version in `plugin.json`.

The dogfood loop is recursive: self-evolve detects drift → creates plan → ralph-wiggum-loop fixes → self-evolve verifies. This is how ANR evolves itself using its own tools.
