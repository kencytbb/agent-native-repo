---
name: execute-plan-phase
description: Execute the next uncompleted phase of an exec plan autonomously
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash(make *)
  - Bash(git *)
  - Bash(python3 *)
  - Bash(pre-commit *)
---

# Execute Plan Phase

Takes a plan (exec plan OR shaping doc), finds the next uncompleted phase/slice, implements it, and validates quality.

## Usage

```
/execute-plan-phase <path>              # Execute next uncompleted phase/slice
/execute-plan-phase <path> --all        # Execute ALL remaining phases/slices sequentially
```

If no path is provided, list active plans in `docs/exec-plans/active/` and ask which one to work on.

## Argument Parsing

Parse the ARGUMENTS string to extract:
- **path**: path to the exec plan OR shaping doc markdown file
- **--all flag**: if present, execute ALL remaining uncompleted phases in a loop instead of just the next one

Example argument strings:
- `docs/exec-plans/active/my-plan.md` → single phase mode (exec plan)
- `docs/feature-shaping.md` → single slice mode (shaping doc)
- `docs/exec-plans/active/my-plan.md --all` → all-phases mode
- `--all docs/feature-slices.md` → all-slices mode

---

## Step 0: Ensure File is in `docs/exec-plans/active/`

Before doing anything else, check if the input file is already inside `docs/exec-plans/active/`.

**If YES** (file path starts with `docs/exec-plans/active/`): Continue to Step 0b.

**If NO** (file is elsewhere — e.g., `docs/design-docs/`, a shaping doc, breadboard output, or any other location):

1. **Copy** (not move) the file to `docs/exec-plans/active/<slug>.md`
   - Derive `<slug>` from the filename (e.g., `moengage-business-events-shaping.md` → `moengage-business-events.md`)
   - If the source is a shaping doc, strip `-shaping` suffix from the slug
   - If the source is a breadboard, strip `-breadboard` suffix from the slug
2. **Keep the original file in place** — it's a design record in `docs/design-docs/`
3. **Add a link** at the top of the new file pointing back to the source:
   ```markdown
   > **Source**: [<original-filename>](../../<relative-path-to-original>)
   ```
4. **Use the new copy** in `docs/exec-plans/active/` as the working file for all subsequent steps
5. **Commit** the copy:
   ```
   docs(exec-plans): activate <slug> from <source-folder>
   ```

This makes `/execute-plan-phase` the **single gateway** — it accepts output from `/shaping`, `/breadboarding`, or `/create-exec-plan` and ensures the working file always lives in `docs/exec-plans/active/`.

---

## Step 0b: Detect Input Format

Read the file and determine which format it is:

### Format A: Exec Plan

Detected by: `### Phase N:` headings with `- [ ]`/`- [x]` checkboxes underneath.

```markdown
### Phase 1: Title
**Goal**: ...
**Deliverables**:
- [ ] item
- [x] item
**Verification**:
- [ ] criterion
```

Parse directly — phases, deliverables, verification, status metadata.

### Format B: Shaping Doc (Slices)

Detected by: presence of slice patterns. Look for ANY of these indicators:
- Slices grid table cells containing `**V1:` or `**[V1:`
- Headings like `### V1:` or `## V1:` or `## Slices`
- Slice plan references like `v1-plan.md`, `v2-plan.md`

**Conversion (slice → phase):**

| Shaping element | Maps to |
|---|---|
| Slice title (`V1: WIDGET WITH REAL DATA`) | Phase title (`### Phase 1: Widget with Real Data`) |
| Slice scope bullets (`• Create widget`, `• Register in CMS`) | Deliverables (`- [ ] Create widget`, `- [ ] Register in CMS`) |
| Slice demo text (`*Demo: Widget shows real letters*`) | Verification (`- [ ] Widget shows real letters`) |
| Slice status (`✅ COMPLETE` vs `⏳ PENDING`) | Checkbox state (`[x]` vs `[ ]`) |
| V1 → V2 → V3 ordering | Phase 1 → Phase 2 → Phase 3 ordering |

**Where to find slices in a shaping doc:**

1. **Slices grid** (most common) — markdown table with cells like:
   ```
   | **[V1: TITLE](v1-plan.md)**<br>⏳ PENDING<br><br>• scope item 1<br>• scope item 2<br><br>*Demo: description* |
   ```
   Parse: title from `**V1: TITLE**` or `**[V1: TITLE](...)**`, scope items from `• ` bullets, demo from `*Demo: ...*`, status from `✅`/`⏳`.

2. **Slice headings** — structured sections:
   ```markdown
   ### V1: Title
   - scope item 1
   - scope item 2
   Demo: description
   ```

3. **Slice plan files** — if the shaping doc references separate files (`v1-plan.md`, `v2-plan.md`), read those files for detailed scope.

**After parsing slices, normalize into the same internal structure as exec plan phases.** From this point forward, all steps work identically regardless of input format.

### Format Detection Fallback

If the file doesn't clearly match either format, ask the user:
```
This file doesn't look like an exec plan (no ### Phase N: headings)
or a shaping doc (no V1/V2 slices found).

Is this a shaping doc, an exec plan, or something else?
```

---

## Step 1: Load and Parse the Plan

1. Read the file at the given path (or `docs/exec-plans/active/*.md` if browsing).
2. Skip `TEMPLATE.md` and `tech-debt-tracker.md`.
3. Run **Step 0b** to detect format and parse into normalized phases.
4. For exec plans: check **Status** — must be `active` (refuse if `draft`, `completed`, or `abandoned`).
5. For shaping docs: status is always considered `active` if any slices are `⏳ PENDING`.

## Step 2: Find Next Phase

Scan phases in order (Phase 1, Phase 2, ...). The **next phase** is the first one with at least one unchecked `- [ ]` box.

If all checkboxes in all phases are checked:
```
All phases complete. Consider changing Status to `completed`
and moving the plan to docs/exec-plans/completed/.
```

## Step 3: Read Phase Context

For the target phase, extract:
- **Phase Goal**: the `**Goal**:` line under the phase heading (or slice demo for shaping docs)
- **Deliverables**: all `- [ ]` items (these are what you need to build)
- **Verification**: `**Verification**:` items (these are your acceptance criteria)

### Adaptive Context Loading

Read context files **only if they exist** — do not fail if they're missing:

| File | If exists | If missing |
|------|-----------|------------|
| `ARCHITECTURE.md` | Read for system landscape | Skip — use directory structure |
| `repo-manifest.yaml` | Read for sub-repo types and structure | Skip — scan directories directly |
| `docs/GOLDEN_PRINCIPLES.md` | Read for quality rules | Skip — use general best practices |
| `CONTEXT.md` (per sub-repo) | Read for service context | Skip — read README.md or scan `src/` |
| `AGENTS.md` | Read for repo conventions | Skip — use standard conventions |

**This means the skill works in ANY repo** — agent-native repos get richer context, regular repos still execute fine.

## Step 3b: Branch Setup (multi-repo)

If `repo-manifest.yaml` exists and the phase deliverables touch multiple sub-repos:

1. **Identify affected repos** from the deliverables and the phase's Repos row (if present from shaping)
2. **Create feature branches** in all affected sub-repos before writing any code:
   ```bash
   scripts/multi-repo-apply.sh --branch feat/<plan-slug>-phase<N> --repos "<domain/repo1> <domain/repo2>"
   ```
3. Use the **same branch name** across all affected repos

**Skip this step** for single-repo projects or if no `repo-manifest.yaml` exists.

## Step 4: Implement Each Deliverable

For each unchecked `- [ ]` deliverable in the phase:

1. **Understand** what needs to be built from the deliverable description
2. **Locate** the target files — use `repo-manifest.yaml` if available, otherwise scan directory structure
3. **Write tests FIRST** (TDD red-green-refactor) — write a failing test that specifies the expected behavior
4. **Implement** minimal code to make the test pass (green), then refactor
5. **Check the deliverable box** `- [x]` in the plan/shaping file
6. **Commit per git scope** — classify changed files and commit to the correct repo:
   ```bash
   # Identify which repo owns each file
   scripts/check-git-scope.sh --list-dirty

   # Commit to each sub-repo separately
   cd <domain>/<repo-name>
   git add <test-files>
   git commit -m "test(<scope>): <deliverable description>"
   git add <source-files>
   git commit -m "feat(<scope>): <deliverable description>"
   ```
   Never mix files from different git repos in one commit. If `check-git-scope.sh` is not available (non-monorepo), commit normally from the project root.

Work through deliverables sequentially. After each one, update the source file to mark it done.

**For shaping docs**: mark slice status as `✅ COMPLETE` when all scope items in that slice are done.

## Step 5: Run Verification

Execute the verification steps listed under `**Verification**:` for the phase. These are your acceptance criteria.

If verification fails:
1. Fix the issue
2. Re-run verification
3. Maximum 3 attempts before escalating

## Step 6: Quality Gate

After all deliverables are complete and verification passes, run quality gates **based on what's available**:

### Agent-native repo (skills exist)

If `/self-review` and `/agent-review` skills are available:

1. Run `/self-review` to validate code quality
2. If self-review passes, run `/agent-review`
3. Fix any blocking findings
4. Maximum 3 iterations per review phase

### Regular repo (no review skills)

If review skills are not available:

1. Run the project's test suite if it exists (`make test`, `npm test`, `pytest`, etc.)
2. Verify no linter errors if a linter is configured
3. Review the diff yourself for obvious issues

The quality bar adapts to what the repo provides. Agent-native repos get the full gate stack. Regular repos still get tested.

## Step 7: Update Plan Metadata

After the phase is complete:

### For exec plans:

1. **Mark all deliverables checked**: `- [x]` for each item in the phase
2. **Add decision log entry**:
   ```
   | YYYY-MM-DD | Completed Phase N: <title> | Agent-executed via /execute-plan-phase |
   ```
3. **Update Status** if needed:
   - If this was the last phase with unchecked boxes and all are now `[x]`: change Status to `completed`
   - If Status was `draft` and work just started: change Status to `active`
4. **Commit plan update**:
   ```
   docs(exec-plans): mark Phase N complete in <plan-name>
   ```

### For shaping docs:

1. **Update slice status** in the slices grid: change `⏳ PENDING` to `✅ COMPLETE`
2. **Commit update**:
   ```
   docs(shaping): mark V<N> complete in <feature-name>
   ```

## Step 8: Summary Report

Produce a per-phase summary report:

```
============================================================
EXECUTE PLAN PHASE — REPORT
============================================================

Plan: <plan file path>
Format: exec-plan | shaping-doc
Phase: Phase <N>: <Title>

--- DELIVERABLES ---
[x] <deliverable 1> — implemented in <files>
[x] <deliverable 2> — implemented in <files>
...

--- VERIFICATION ---
[PASS/FAIL] <verification item 1>
[PASS/FAIL] <verification item 2>

--- QUALITY ---
Self-review: PASSED | SKIPPED (not available)
Agent-review: APPROVED | SKIPPED (not available)
Tests: PASSED | SKIPPED (no test framework)

--- PLAN STATUS ---
Phase <N>: COMPLETE
Overall: <M>/<total> phases complete
Plan status: active | completed

--- NEXT ---
<Next uncompleted phase, or "All phases complete">
============================================================
```

## Step 9: Loop (--all mode only)

**This step only applies when the `--all` flag was provided.**

After completing a phase and producing its summary report:

1. **Re-read the plan file** from disk (it was updated in Step 7)
2. **Find the next uncompleted phase** (repeat Step 2)
3. If another uncompleted phase exists:
   - Print a separator: `\n>>> Continuing to Phase <N>: <Title> ...\n`
   - Go back to Step 3 and execute the next phase
4. If no uncompleted phases remain:
   - Change plan Status to `completed` (exec plan) or mark all slices `✅` (shaping doc)
   - Produce the final roll-up report (see below)
   - Stop

### Final Roll-Up Report (--all mode)

After all phases are complete, produce a single consolidated report:

```
============================================================
EXECUTE PLAN — ALL PHASES COMPLETE
============================================================

Plan: <plan file path>
Format: exec-plan | shaping-doc
Mode: --all (sequential execution)

--- PHASES EXECUTED THIS RUN ---
Phase <N>: <Title> — COMPLETE (<deliverable count> deliverables)
Phase <M>: <Title> — COMPLETE (<deliverable count> deliverables)
...

--- PHASES ALREADY COMPLETE (prior runs) ---
Phase <K>: <Title> — was already complete

--- PLAN STATUS ---
All <total> phases complete.
Status changed to: completed

--- HUMAN ACTIONS REQUIRED ---
<List any deliverables or verification items that could not be
automated and need manual intervention. If none, print "None".>
============================================================
```

### Halt Conditions (--all mode)

Stop the loop early (do NOT continue to the next phase) if:

- **Verification fails after 3 attempts** on any phase — halt and report which phase failed
- **Quality gate rejects after 3 iterations** — halt and report unresolved issues
- **A phase has ONLY manual deliverables** (e.g., Dashboard configuration, external system setup) — complete what can be automated, mark manual items with `[MANUAL]`, then continue to the next phase

When halting early, the roll-up report should show:
- Which phases completed successfully
- Which phase caused the halt and why
- Remaining phases that were not attempted

## Error Handling

- **Plan not found**: List available plans and ask which one to execute
- **Plan status is not `active`** (exec plans only): Refuse. Tell the user to change status to `active` first
- **No unchecked phases**: Report that all work is done
- **Verification fails after 3 attempts**: Escalate to human with details
- **Review fails after 3 iterations**: Produce report with unresolved issues
- **Unrecognized format**: Ask user to clarify if the file is an exec plan or shaping doc
