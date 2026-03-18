---
name: self-evolve
description: Verify skill specs match behavior, detect drift, collect feedback from Jira
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(python3.11 *)
  - Bash(python3 *)
  - Bash(git *)
---

# Self-Evolve Skill

Verifies that ANR skill behaviors match their `.feature` specs, detects drift, and (when Jira is available) collects user feedback. Run this in the ANR source repo.

## Prerequisites

This skill must run inside the ANR plugin source repository (`plugins/anr/`), not in a user project. It reads `.feature` files and `SKILL.md` files directly from the repo.

## Automation Scripts

All self-evolve logic is implemented as executable Python scripts:

| Script | What it does |
|--------|-------------|
| `scripts/self-evolve/drift-detect.py` | Runs specs, checks coverage, detects drift, generates report |
| `scripts/self-evolve/write-feedback.py` | Writes ANR feedback to `.anr/feedback/` with frontmatter |
| `scripts/self-evolve/dogfood-fix.py` | Runs drift detection and outputs actionable fix commands |

## Step 1: Run Drift Detection

Run the drift detection script:

```bash
cd plugins/anr
python3.11 scripts/self-evolve/drift-detect.py
```

This single command does everything:
- Runs all `skill_*.feature` specs via pytest
- Checks which skills have specs (SPECCED vs UNSPECCED)
- Checks which SKILL.md sections lack scenario coverage
- Generates a full drift report

For JSON output (machine-readable):
```bash
python3.11 scripts/self-evolve/drift-detect.py --json
```

## Step 2: Cross-Reference Jira Feedback (if available)

If Atlassian MCP tools are available:

1. Query Jira: `labels = "anr-feedback" AND status IN ("To Do", "Open") ORDER BY created ASC`
2. For each ticket, extract: skill name, type (bug/gap/unclear), description, plugin-version
3. Group by skill
4. Deduplicate (same skill + same description = same issue)
5. Filter by plugin-version (skip feedback already fixed in newer version)
6. For each feedback item, check if the described behavior exists in any `.feature` spec
7. Items not covered by specs → **NEW_SPEC_NEEDED**

If Atlassian MCP is not available, skip this step and note it in the report.

## Step 3: Dogfood Fix Loop (optional — run when drift > 0)

Run the dogfood fix script to get actionable commands:

```bash
cd plugins/anr
python3.11 scripts/self-evolve/dogfood-fix.py
```

This analyzes the drift report and outputs a step-by-step fix plan.

When the drift report shows violations or gaps, self-evolve can trigger ANR's own dev loop to fix itself:

1. **Generate fix plan**: Run `/anr:create-exec-plan` with the drift report as input. Each violation or gap becomes a phase.
2. **Execute fixes**: Run `/anr:ralph-wiggum-loop` against the generated plan. TDD uses the `.feature` specs as acceptance criteria — the fix must make the failing scenarios pass.
3. **Verify**: Re-run `python3.11 scripts/self-evolve/drift-detect.py`. Drift should be zero after fixes.
4. **Close feedback**: If Atlassian MCP is available and fixes resolve Jira feedback tickets, transition those tickets to "Done" via `jira_transition_issue`.
5. **Version bump**: After fixes are merged, bump the plugin version in `plugin.json`.

The dogfood loop is recursive: self-evolve detects drift → creates plan → ralph-wiggum-loop fixes → self-evolve verifies. This is how ANR evolves itself using its own tools.

## Writing Feedback (for user projects)

When Phase 7b detects ANR issues, the feedback writer creates local files:

```bash
python3.11 scripts/self-evolve/write-feedback.py \
  --type gap \
  --skill tdd \
  --what "TDD skill suggested sync test for async endpoint" \
  --evidence "User changed def test_refund() to async def test_refund()" \
  --expected "Detect async framework and suggest correct pattern"
```

This creates `.anr/feedback/<date>-<skill>-<slug>.md` and ensures `.anr/feedback/` is gitignored.
