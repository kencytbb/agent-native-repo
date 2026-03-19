---
name: ralph-wiggum-loop
description: Full development loop — implement, self-review, agent-review, prepare for PR
user-invocable: true
---

# Ralph Wiggum Loop

Orchestrates the full local development loop: plan activation → context loading → characterize → TDD implement → self-review → agent-review → retrospective → handoff. Named after the "Ralph Wiggum Loop" pattern from Harness Engineering.

## Usage

```
/ralph-wiggum-loop                                    # Standalone task (no plan)
/ralph-wiggum-loop <plan-or-doc-path>                 # Execute next phase from a plan/shaping doc
/ralph-wiggum-loop <plan-or-doc-path> --all           # Execute ALL remaining phases sequentially
```

**Accepts input from any upstream skill:**
- Exec plan from `/create-exec-plan` (e.g., `docs/exec-plans/active/my-plan.md`)
- Shaping doc from `/shaping` (e.g., `docs/design-docs/my-feature-shaping.md`)
- Breadboard from `/breadboarding` (e.g., `docs/design-docs/my-feature-breadboard.md`)
- No path = standalone task (skip plan activation)

## Overview

```
Plan Activation: Ensure doc is in docs/exec-plans/active/ (skip if no plan)
    |
Phase 0: Context Loading + Branch Setup (mandatory)
    |
Phase 0.5: Impact Assessment (mandatory)
    |
Phase 1: Characterize Existing Behavior (skip only for net-new code)
    |                                     → commit characterization tests only
    |
Phase 2: TDD Implementation (mandatory — invoke /tdd)
    |                         DO NOT COMMIT yet
    |
Phase 3: Pre-Commit Quality Gate (lint, format, tests, coverage)
    |                              Fix issues on working tree
    |
Phase 3.5: Visual QA (3-gate skip: mobile? + UI files changed? + demo criteria?)
    |                              Skip if any gate fails
    |
Phase 4: Commit Clean (test commit first, then feat commit)
    |
Phase 5: Post-Commit Review — Agent + PR Code Review (max 3 iterations)
    |
Phase 6: Summary Report
    |
Phase 7: Retrospective (mandatory at session end)
    |
Phase 8: Handoff to Human
    |
Plan Update: Mark phase complete, move to completed/ if all done (skip if no plan)
```

### Key Principle: Sequential Execution

Execute phases in strict order (0 → 0.5 → 1 → 2 → 3 → 3.5 → 4 → 5 → 6 → 7 → 8). Never skip a phase unless the phase itself defines a skip condition (e.g., Phase 1 skips for net-new code, Phase 3.5 has skip gates). Phases without skip conditions are mandatory.

### Key Principle: Quality Gates Before Commits

Most quality checks (lint, format, tests, coverage) work on **files**, not commits. Running them before committing produces a cleaner git history with no throwaway fix commits.

| Check | Needs commits? | When to run |
|-------|---------------|-------------|
| Lint / formatting | No | Phase 3 (pre-commit) |
| Tests pass | No | Phase 3 (pre-commit) |
| Coverage | No | Phase 3 (pre-commit) |
| Architecture linters | No | Phase 3 (pre-commit) |
| Visual QA (mobile simulator) | No | Phase 3.5 (pre-commit, mobile only) |
| TDD compliance (commit order) | Yes | Phase 4 (at commit time) |
| Agent review (full diff) | Yes | Phase 5 (post-commit) |
| PR code review | Yes | Phase 5 (post-commit) |

## Language Detection

Before starting, detect the primary language of each affected repo. Use config files as signals:

| Signal file | Language | Test runner | Lint command | Build command |
|-------------|----------|-------------|-------------|---------------|
| `pyproject.toml`, `setup.py`, `requirements.txt` | Python | `pytest` | `ruff check .` or `flake8` or `black --check .` | — |
| `package.json` | TypeScript/JavaScript | `jest`, `vitest`, or `mocha` (check scripts) | `eslint .` or `biome check .` | `tsc --noEmit` or `npm run build` |
| `pom.xml` | Java | `mvn test` | `mvn checkstyle:check` | `mvn compile` |
| `build.gradle`, `build.gradle.kts` | Kotlin/Java | `./gradlew test` | `./gradlew ktlintCheck` or `./gradlew detekt` | `./gradlew build` |
| `Package.swift` | Swift | `swift test` | `swiftlint` | `swift build` |
| `go.mod` | Go | `go test ./...` | `golangci-lint run` | `go build ./...` |
| `Gemfile` | Ruby | `bundle exec rspec` | `bundle exec rubocop` | — |
| `Cargo.toml` | Rust | `cargo test` | `cargo clippy` | `cargo build` |

**Priority**: If a repo has a `Makefile` with `test` / `lint` targets, always prefer `make test` / `make lint` over the language-specific commands. The Makefile is the canonical interface.

**Store detected language** per repo — use it in Phase 1 (characterization tagging), Phase 2 (TDD tooling), and Phase 3 (self-review lint commands).

---

## Plan Activation (skip if no path provided)

If a path argument is provided, activate the plan:

### Step A: Ensure file is in `docs/exec-plans/active/`

Check if the input file is already inside `docs/exec-plans/active/`.

**If YES**: Use it directly.

**If NO** (file is in `docs/design-docs/`, or any other location):

1. **Copy** (not move) the file to `docs/exec-plans/active/<slug>.md`
   - Derive `<slug>` from the filename (strip `-shaping`, `-breadboard` suffixes)
2. **Keep the original** in place — it's a design record
3. **Add a back-link** at the top of the new copy:
   ```markdown
   > **Source**: [<original-filename>](../../<relative-path-to-original>)
   ```
4. **Commit** the copy:
   ```
   docs(exec-plans): activate <slug> from <source-folder>
   ```

### Step B: Detect format and find next phase

Read the file and detect format:

- **Exec plan** (has `### Phase N:` headings with `- [ ]`/`- [x]` checkboxes) → parse phases directly
- **Shaping doc** (has `**V1:` slices, `### V1:` headings, or slice plan references) → convert slices to phases:

| Shaping element | Maps to |
|---|---|
| Slice title (`V1: TITLE`) | Phase title |
| Slice scope bullets (`• item`) | Deliverables (`- [ ] item`) |
| Slice demo text (`*Demo: ...*`) | Verification |
| Slice status (`✅`/`⏳`) | Checkbox state (`[x]`/`[ ]`) |

Find the **next uncompleted phase** (first with any `- [ ]` box).

### Step C: Extract phase scope

From the target phase, extract:
- **Phase goal** — what this phase delivers
- **Deliverables** — all `- [ ]` items (these are what to build)
- **Verification** — acceptance criteria
- **Test cases** — if the slice has a test case table (auto-generated by `/shaping`), extract it

### Step D: Load shaping test cases (if available)

If the source is a shaping doc or slices doc, look for a **test case table** for the current slice (e.g., `### V1 Test Cases`). If found:

- **Regression + Backward compat tests** → queue for Phase 1 (Characterize)
- **API + Unit + Integration + Contract + UI + Navigation + E2E + Edge case + Data integrity tests** → queue for Phase 2 (implementation acceptance criteria)
- **Accessibility + Performance tests** → queue for Phase 3 (Quality Gate)
- **"Derived From" column** → feed into Phase 0.5 (Impact Assessment) to pre-identify blast radius

Shaping test cases are **test specifications** — they define WHAT to verify, not HOW to implement. Phase 2 uses them as acceptance criteria; `/tdd` still drives the unit-level implementation.

If no test case table exists (user skipped generation during shaping, or standalone task), RWL falls back to its normal behavior: characterize from code inspection, derive tests from deliverables.

These feed into Phase 0 (to scope context loading) and Phase 2 (to scope TDD implementation).

**If no path provided**: Skip Plan Activation entirely. Phase 0 loads context from the user's task description instead.

---

## Phase 0: Context Loading + Branch Setup

**Mandatory** — always run before any implementation work.

1. **Read `AGENTS.md`** (auto-loaded by Claude Code).

2. **Identify affected repos**: Read `repo-manifest.yaml` to determine which sub-repos will be changed. If working from a plan, use the phase deliverables to narrow scope.

3. **Read `<repo>/CONTEXT.md`** for each affected sub-repo (~40 lines each). This gives you: what the service does, key handlers, dependencies, test status, relevant docs.

4. **Read specific files** referenced in CONTEXT.md or needed for the task (source files being modified, existing tests, etc.).

5. **Create branches in ALL affected sub-repos BEFORE any code changes**:

   For each sub-repo that will be modified:
   ```bash
   cd <domain>/<repo-name>
   git checkout master
   git pull origin master
   git checkout -b <branch-name>
   ```

   **Branch naming rules**:
   - If running inside an exec plan phase: `feat/<plan-short-name>-phase<N>` (e.g., `feat/agent-repo-mgmt-phase1`)
   - If running a standalone task: `feat/<ticket>-<short-desc>` or `fix/<ticket>-<short-desc>`
   - Use the **same branch name** across ALL affected sub-repos for the same task/phase
   - All sub-repo branches are based on `master` (sub-repo default branch)

   For multi-repo changes, use the batch script:
   ```bash
   scripts/multi-repo-apply.sh --branch <branch-name> --repos "<domain/repo1> <domain/repo2>"
   ```

   **CRITICAL**: Create branches in ALL affected repos FIRST, before writing any code. This ensures:
   - Clean rollback if something goes wrong (just delete the branch)
   - Consistent branch state across all repos in a cross-cutting task
   - One PR per sub-repo, all with the same branch name for traceability

**Do NOT** read `ARCHITECTURE.md`, `GOLDEN_PRINCIPLES.md`, or reference docs unless CONTEXT.md explicitly links to them for the task at hand. Token budget matters — load only what's needed.

**If CONTEXT.md does not exist** for a repo, fall back to reading the repo's README.md and scanning `src_dir` from repo-manifest.yaml.

## Phase 0.5: Impact Assessment

**Mandatory** — always run before writing any code. This is the primary guardrail against breaking business logic or architecture.

Before implementing anything, assess the blast radius of the change:

### 1. Business Flow Mapping

Identify which business flows the change touches by reading CONTEXT.md and source files:

- **What business flows does this code power?** (e.g., campaign delivery, push notifications, profile sync, analytics tracking)
- **What external integrations are involved?** (MoEngage, Segment, AppsFlyer, DynamoDB, S3, SQS)
- **What data flows through this path?** (input → transform → output — trace the full data path)
- **What downstream consumers depend on this output?** (other services, mobile clients, dashboards, data warehouse)

### 2. Architecture Boundary Check

Run architecture linters on the **current clean code** to establish a baseline:

```bash
make lint-arch
```

If linters already fail before your change, note the existing violations — your change must NOT introduce new ones.

Also verify:
- The change stays within its domain boundary (see `ARCHITECTURE.md` domain map)
- No new cross-domain imports are introduced
- Dependency direction is preserved (handler → service → repository, never backwards)

### 3. Existing Test Baseline

Run tests in affected repos BEFORE making any changes:

```bash
make test-changed   # or: make -C <repo> test
```

Record the baseline: how many tests, all passing? This gives you a safety net — if tests break after your implementation, you know your change caused it.

### 4. Risk Classification

Classify the change:

| Risk Level | Criteria | Required Safety |
|------------|----------|-----------------|
| **Low** | Net-new code, no existing behavior modified, no external integrations | Characterization tests optional, standard TDD |
| **Medium** | Modifies existing code, touches one service, no external integrations | Characterization tests REQUIRED, standard TDD |
| **High** | Modifies data flows, touches external integrations (MoEngage/Segment/AppsFlyer), cross-service changes | Characterization tests REQUIRED, integration test coverage, manual verification checklist |

For **High risk** changes, produce a brief impact statement:
```
IMPACT ASSESSMENT:
  Change: <what's being changed>
  Business flows affected: <list>
  External integrations: <list>
  Data flow changes: <yes/no — describe if yes>
  Risk level: HIGH
  Safety measures: <characterization tests + integration tests + manual checklist>
```

### 5. Architecture Guard Rails

Before proceeding to Phase 1, verify these invariants will be maintained:

- [ ] Domain boundaries respected (no cross-domain imports)
- [ ] Dependency direction preserved (handler → service → repository)
- [ ] External API contracts unchanged (same request/response shapes)
- [ ] DynamoDB table schemas unchanged (or migration plan documented)
- [ ] SQS/SNS message formats unchanged (or all consumers updated together)
- [ ] Environment config via env vars, not hardcoded values

If any invariant will be intentionally changed, document the reason in a design doc at `docs/design-docs/` before proceeding.

## Phase 1: Characterize Existing Behavior

**Skip this phase ONLY for net-new code** with no existing behavior to lock (e.g., entirely new service, new handler with no predecessor).

For modifications to existing code:

1. **Check for shaping test cases**: If Step D loaded Regression or Backward compat tests from a shaping test case table, use them as **scope guides** — they tell you WHERE to look (which affordances, which consumers are in the blast radius). They do NOT replace code reading.

2. **Read the actual code** for each area identified by shaping test cases (or by code inspection if no shaping tests exist). Discover the real implementation details: actual return values, error handling, edge cases, auth checks, data shapes. Shaping knows the breadboard; only the code knows the internals.

3. **Write characterization tests** that lock the current behavior. One shaping regression test (e.g., "existing checkout flow still works") typically expands into 3-5 real characterization tests once you see the code (e.g., response shape test, status code test, auth test, error path test):
   - Test happy path with current inputs/outputs
   - Test edge cases that currently work
   - Test error paths that currently raise/return specific responses

3. **Tag tests for traceability** — use the language-appropriate tagging mechanism:

   | Language | Tag mechanism | Example |
   |----------|--------------|---------|
   | **Python** | `@pytest.mark.characterization` | `@pytest.mark.characterization` above test function |
   | **TypeScript/JavaScript** | `describe("characterization: ...")` or `.todo` tag | `describe("characterization: UserService", () => { ... })` |
   | **Java** | `@Tag("characterization")` (JUnit 5) | `@Tag("characterization") @Test void existingBehavior()` |
   | **Kotlin** | `@Tag("characterization")` (JUnit 5) | `@Tag("characterization") @Test fun existingBehavior()` |
   | **Swift** | Test method naming convention | `func test_CHARACTERIZATION_existingBehavior()` |
   | **Go** | Test function naming convention | `func TestCharacterization_ExistingBehavior(t *testing.T)` |
   | **Ruby** | RSpec tag or context | `context "characterization", :characterization do ... end` |
   | **Rust** | Module naming | `#[cfg(test)] mod characterization_tests { ... }` |

   The key principle: characterization tests must be **identifiable and filterable** so GC can track them and they can be run separately.

4. **Run tests** — they must pass against the current (unmodified) code.

5. **Commit separately** before any implementation changes:
   ```
   test(<scope>): characterize existing behavior of <what>
   ```

This creates a safety net: if your implementation breaks existing behavior, characterization tests will catch it.

## Phase 2: TDD Implementation

**Mandatory** — invoke `/tdd` for the implementation phase.

**IMPORTANT: Do NOT commit during this phase.** Write all code to the working tree. Commits happen in Phase 4 after quality gates pass.

### If working from a plan

Implement each unchecked `- [ ]` deliverable from the phase (extracted in Plan Activation Step C):

1. For each deliverable, follow the TDD cycle below
2. After completing a deliverable, **mark it `- [x]`** in the plan file

### If shaping test cases are available

When Step D loaded test specifications from a shaping test case table, they serve as **acceptance criteria** — the definition of done for this slice:

1. Before starting TDD, write the shaping test cases as executable tests. These will initially fail.
2. Use `/tdd` to drive the implementation with unit-level tests (the normal TDD cycle).
3. After TDD completes, verify the shaping test cases now pass.
4. Order: core tests first (API, Unit, Integration), then boundary tests (Contract, E2E), then edge cases.

The shaping test cases tell you WHAT to build. TDD tells you HOW to build it.

### TDD cycle (all modes)

The `/tdd` skill enforces red-green-refactor:
1. **RED**: Write a failing test for the new behavior
2. **GREEN**: Write minimal code to make it pass
3. **CHECK**: All tests pass (new + characterization + existing)
4. **REFACTOR**: Clean up while keeping tests green

All code stays uncommitted in the working tree until Phase 4.

## Phase 2.5: Shaping Test Coverage Check

**Mandatory when shaping test cases exist. Skip when no shaping test cases.**

After Phase 2 implementation completes, verify that every shaping test case has a corresponding real test:

1. **Load the shaping test case table** from Step D
2. **For each shaping test case**, find the real test(s) that cover it:
   - Match by test ID comment (e.g., `// V1-TC03`) or by behavior described
   - One shaping test case may map to multiple real tests — that's fine
3. **Flag gaps**: If any shaping test case has NO corresponding real test → implement it before proceeding
4. **Flag uncovered impact areas**: If Phase 0.5 impact assessment found affected files that have NO characterization test → add them

### Output

| Shaping TC | Real Test(s) | Status |
|---|---|---|
| V1-TC01 | `test_checkout_response_has_fee()` | Covered |
| V1-TC02 | `test_fee_calculated_standard_user()` | Covered |
| V1-TC07 | `test_tax_uses_subtotal_only()`, `test_tax_rate_correct()` | Covered |
| V1-TC08 | (none) | **GAP — must fix** |

Resolve all gaps before proceeding to Phase 3.

## Phase 3: Pre-Commit Quality Gate

**Run quality checks on the working tree BEFORE committing.** This produces a clean git history with no throwaway fix commits.

### Checks (run in order, fix issues in-place)

1. **Architecture linters**: `make lint-arch` — fix any violations
2. **Tests pass**: Run tests for affected code — fix any failures
3. **New code has tests**: Verify every new source file has a matching test file
4. **Style lint**: Run language-appropriate linters (black, isort, eslint, etc.) — auto-fix formatting
5. **Coverage**: Run coverage on new code — must be >= 80%
6. **Characterization tests**: For modified (not new) files, verify characterization tests exist and pass

### Iteration logic

- Fix issues directly on the working tree (no commits needed)
- Re-run the failing check after each fix
- Maximum 3 iterations. If still failing, escalate with report.
- Once all checks pass → proceed to Phase 4

### Non-blocking warnings (note but don't fix)

- Structured logging violations
- TODO/FIXME without tracker IDs
- Secret detection findings (DO fix these if found)
- Dead code detection

### Output

Produce the self-review report (same format as `/self-review` skill), but note that TDD compliance is checked at commit time (Phase 4), not here.

## Phase 3.5: Visual QA (Mobile Projects Only)

This phase builds the app, launches it in the simulator/emulator, and verifies the demo criteria from the shaping doc or plan.

### Timing: When to Run Visual QA

Visual QA is an **end-of-pipeline** check, not a per-slice check. The strategy depends on the execution mode:

| Mode | When Visual QA runs | What it checks |
|------|-------------------|----------------|
| **Single slice** (`/ralph-wiggum-loop <doc>`) | After this slice | Current slice demos (full) + prior completed slice demos (smoke) |
| **All slices** (`/ralph-wiggum-loop <doc> --all`) | **Once, after the LAST slice only** | ALL slice demos across all slices (full comprehensive pass) |
| **Standalone task** (no plan) | After implementation | Task-specific checks |

**Why skip intermediate slices in `--all` mode:**
- The UI will change again in the next slice — verifying intermediate state is wasted work
- One build + one comprehensive pass is cheaper than N builds + N partial passes
- Phase 3 (unit tests, lint, coverage) still runs every slice — catches logic bugs immediately
- Visual QA catches **layout/integration/navigation** bugs — those only matter in the final state

**Implementation for `--all` mode:**

During intermediate slices, Phase 3.5 outputs:
```
Visual QA: DEFERRED (--all mode, slice V2 of 5 — will run after final slice)
```

On the **last slice** (all `- [ ]` deliverables will be `- [x]` after this phase), Phase 3.5 runs in **comprehensive mode**:
1. Collect demo statements and UI test cases from ALL slices (V1 through VN)
2. Build once, launch once
3. Verify all demos in a single pass — walking through the full user journey

**Exception — early halt:** If Phase 3 (unit tests) fails on any intermediate slice AND the failure involves UI rendering code, consider running a quick screenshot check to diagnose visually. This is a judgment call, not automatic.

### Skip Gate (evaluate in order — skip on first NO)

**Gate 0 (`--all` mode): Is this the last slice?**

If running in `--all` mode AND this is NOT the last slice → **DEFER** with note: `"Visual QA deferred — intermediate slice in --all mode."`

If running in `--all` mode AND this IS the last slice → proceed to Gate 1 (and run comprehensive mode covering all slices).

#### Gate 1: Is this a mobile project?

Check Language Detection results. If the detected language is NOT Swift or Kotlin/Android → **SKIP**.

| Signal | Platform | Sim skill | Setup skill |
|--------|----------|-----------|-------------|
| `Package.swift`, `*.xcodeproj`, `*.xcworkspace` | iOS | `/iphone-sim` | `/iphone-sim-setup` |
| `build.gradle`, `build.gradle.kts` with Android plugin | Android | `/android-sim` | `/android-sim-setup` |

If **both** are present (e.g., KMP project), run QA for each platform sequentially.

#### Gate 2: Do the changes touch UI code?

Inspect the files modified on the working tree (`git diff --name-only` + untracked files). Classify each changed file:

| File pattern | Classification |
|---|---|
| `*View*.swift`, `*Screen*.swift`, `*Controller*.swift`, `*.storyboard`, `*.xib` | **UI** |
| `*Screen*.kt`, `*Composable*.kt`, `*Activity*.kt`, `*Fragment*.kt`, `res/layout/**/*.xml` | **UI** |
| `*ViewModel*.swift`, `*ViewModel*.kt`, `*Service*`, `*Repository*`, `*API*`, `*Model*` | **Non-UI** |
| `*Test*`, `*Spec*`, `*.md`, `*.yaml`, `*.json`, `*.plist` (non-storyboard) | **Non-UI** |

**If NO changed files are classified as UI** → **SKIP** with note: `"Visual QA skipped — no UI files changed."`

**If unsure** (file doesn't match any pattern), check whether it contains SwiftUI `View`, `body`, `@Composable`, or layout XML — if yes, classify as UI.

#### Gate 3: Does the current phase/slice have UI affordances and demo criteria?

This gate reads the **structured output** from shaping/breadboarding/slicing to determine if the current slice involves UI work. The shaping pipeline produces precise signals — use them instead of guessing.

**From shaping docs (slices doc / breadboard):**

1. **Check the slice affordance table** for the current phase. Look for `U`-prefixed affordances:

   ```markdown
   | # | Component | Affordance | Control | Wires Out |
   |---|-----------|------------|---------|-----------|
   | U1 | login-screen | email input | type | → N1 |    ← UI affordance
   | U2 | login-screen | submit button | click | → N2 |  ← UI affordance
   | N1 | auth-service | validate() | call | → N3 |      ← Code affordance (not UI)
   ```

   - **Has `U` affordances** → slice involves UI → pass gate
   - **Only `N` affordances** → slice is backend-only → **SKIP**

2. **Check the demo statement** for the current slice:
   - `V1: "Widget shows real data from the API"` → has observable UI output → pass
   - `V1: "API returns correct payload"` → no observable UI → **SKIP**

3. **Check test cases** (`## Test Cases` section) for the current slice. Look at the `Covers` column:
   - `Covers: R0, U3→N2` → references UI affordance wiring → pass
   - `Covers: R0, N1→N2` → only code affordance wiring → **SKIP**

**Decision table:**

| Slice has `U` affordances? | Demo references UI? | Test cases wire through `U`? | Run Visual QA? |
|:-:|:-:|:-:|:-:|
| YES | YES | YES | **RUN** |
| YES | YES | NO (or no tests yet) | **RUN** |
| YES | NO | — | **RUN** (has UI affordances, demo statement may be missing) |
| NO | — | — | **SKIP** |

**From exec plans (non-shaping):**

If working from an exec plan without breadboard structure, fall back to heuristics:

| Source | Has demo criteria if... |
|--------|------------------------|
| **Exec plan** | Phase Verification field mentions: screen, display, show, navigate, tap, form, visible, render, UI |
| **Standalone task** | User's description mentions UI-observable behavior |

**If NO UI affordances or demo criteria found** → **SKIP** with note: `"Visual QA skipped — slice has no UI affordances (only N-prefixed code affordances)."`

**If working a standalone task with ambiguous description**, check Gate 2 result: if UI files were changed, run a single screenshot verification. If only non-UI files changed, skip.

### Summary of skip logic

```
Gate 0: --all mode, not last slice?  YES → DEFER ("intermediate slice")
  ↓ NO (single slice, or last slice in --all)
Gate 1: Mobile project?              NO  → SKIP ("non-mobile project")
  ↓ YES
Gate 2: UI files changed?            NO  → SKIP ("no UI files changed")
  ↓ YES
Gate 3: UI affordances + demo?       NO  → SKIP ("no UI affordances")
  ↓ YES
→ Run Visual QA
    - Single slice mode: current slice (full) + prior slices (smoke)
    - --all mode last slice: ALL slices (full comprehensive)
    - Standalone: task-specific checks
```

### Step 1: Detect platform

Use Gate 1 results to determine which platform(s) to test.

### Step 2: Accessibility setup (first run only)

On the first Visual QA pass in a session, invoke the setup skill to ensure UI elements are findable:

- **iOS**: Invoke `/iphone-sim-setup` — scans SwiftUI views, adds `.accessibilityLabel()` / `.accessibilityIdentifier()` where missing
- **Android**: Invoke `/android-sim-setup` — scans Compose/XML, adds `testTag` / `contentDescription` where missing

If the setup skill modifies files, the changes stay on the working tree (they'll be committed in Phase 4 along with other changes).

**Skip on subsequent passes** within the same session (accessibility metadata doesn't change between iterations).

### Step 3: Build and launch

Build the project and install/launch on the simulator:

**iOS:**
```bash
# Build (adjust scheme/destination to match the project)
xcodebuild -scheme <scheme> -destination 'platform=iOS Simulator,name=iPhone 16' build 2>&1 | tail -5
# Install + launch
xcrun simctl install booted <path-to-.app>
xcrun simctl launch booted <bundle-id>
```

**Android:**
```bash
# Build debug APK
./gradlew assembleDebug 2>&1 | tail -5
# Install + launch
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell monkey -p <package> -c android.intent.category.LAUNCHER 1
```

If the build fails, this is a **blocking issue** — report the build error and return to Phase 2/3 to fix it. Do NOT proceed.

### Step 4: Extract demo criteria from shaping artifacts

Read the upstream document and extract verification steps in priority order. **Structured shaping outputs are preferred over heuristics.**

#### Priority 1: Slice affordance table + demo statement (from `/breadboarding`)

The most precise source. Each slice's affordance table lists the `U` (UI) affordances with their controls and wiring. The demo statement describes the observable outcome.

```
From slice V2 affordance table:
  U1: search input (type) → N1
  U3: result list (display) ← N2

Demo: "Type 'dharma', results filter live"
```

**Convert each `U` affordance + its demo into a checklist item:**
```
VISUAL QA CHECKLIST:
- [ ] U1: Search input is visible and accepts text input
- [ ] U3: Result list updates after typing in search
- [ ] Demo: "Type 'dharma', results filter live"
```

#### Priority 2: Test cases (from `/shaping` → `## Test Cases`)

Test cases that wire through `U` affordances (`Covers: R0, U3→N2`) are directly verifiable in the simulator:

```
From test cases:
  T1: Given items exist, When user types "foo", Then matching items display (Covers: R0, U1→N1)
  T3: Given no matches, When user types "zzz", Then empty state displays (Covers: R0, U1→N1)
```

**Convert each UI-wired test case into a checklist item:**
```
- [ ] T1: Given items exist, when user types "foo", matching items display
- [ ] T3: Given no matches, empty state message displays
```

**Skip test cases that only wire through `N` affordances** — those are unit/integration tests, not visual QA.

#### Priority 3: Exec plan verification field

If working from an exec plan without breadboard structure, use the phase's Verification text directly as checklist items.

#### Priority 4: Standalone task (fallback)

If no structured shaping output exists, derive checklist from the user's task description and the changed UI files. Keep it minimal — 1-3 items focused on "does the screen render correctly."

### Step 5: Execute verification

**Choose the verification depth based on mode:**

#### Single slice mode: Full + Smoke

| Check type | Applies to | What to do |
|---|---|---|
| **Full check** | Current slice demos + test cases | Navigate, interact, screenshot, verify element state |
| **Smoke check** | Prior completed slice demo statements | One screenshot per slice, verify core element is visible — no interaction |

Example for V3 (current), with V1 and V2 already complete:
```
FULL (V3):
  - [ ] Navigate to list screen
  - [ ] Scroll down, verify more items load
  - [ ] Screenshot after scroll: check count increased
SMOKE (V2):
  - [ ] Screenshot search screen: search input visible ✅
SMOKE (V1):
  - [ ] Screenshot main screen: data list renders ✅
```

#### `--all` mode last slice: Comprehensive

Collect ALL demo statements and UI test cases from every slice. Walk through the complete user journey in one pass:

```
COMPREHENSIVE (V1→V3):
  - [ ] V1: Main screen renders with real data
  - [ ] V2: Type 'dharma', results filter live
  - [ ] V2 T1: Given items exist, type "foo", matching items display
  - [ ] V2 T3: Given no matches, empty state displays
  - [ ] V3: Scroll down, more items load
  - [ ] V3 T4: Navigate away and back, scroll position preserved
```

**Optimize the walk order** — group checks by screen/flow to minimize navigation. Don't navigate to screen A, then B, then back to A.

#### For each checklist item:

1. **Screenshot** the current state:
   - iOS: `/iphone-sim screenshot`
   - Android: `/android-sim screenshot`

2. **Navigate** to the relevant screen using the sim skill:
   - Find elements: `describe` / `describe-all`
   - Tap: `/iphone-sim tap <element>` or `/android-sim tap <element>`
   - Type: `/iphone-sim type <text>` or `/android-sim type <text>`

3. **Verify** the expected state:
   - Take a screenshot after the action
   - Use `describe-all` (iOS) or `describe` (Android) to check element presence/content
   - Compare against the demo criteria

4. **Mark** each checklist item as ✅ PASS or ❌ FAIL with evidence (screenshot path or element dump excerpt)

### Step 6: Handle failures

**If all checks pass** → proceed to Phase 4.

**If any check fails:**
1. Classify the failure:
   - **UI bug** (wrong layout, missing element, incorrect text) → fix in source code on working tree
   - **Logic bug** (wrong data, broken navigation) → may need Phase 2 fixes (add/fix a test first)
   - **Accessibility gap** (element not findable but visually present) → run the setup skill again on the specific file

2. After fixing, re-run from Step 3 (rebuild + relaunch + re-verify)

3. Maximum **2 iterations**. If still failing after 2 attempts, proceed to Phase 4 with a warning flag — the Visual QA failures will be noted in the Phase 6 summary report for human review.

### Output

```
VISUAL QA REPORT:
  Mode: single-slice | comprehensive (--all, final) | deferred (--all, intermediate)
  Platform: iOS | Android | Both
  Accessibility setup: ran / skipped (already done)
  Build: SUCCESS | FAILED (iteration N)
  Demo checks: N/M passed (F full, S smoke)
    FULL  ✅ V3 demo: "Scroll down, more items load" — screenshot: /tmp/sim_screenshot.png
    FULL  ✅ T1: Search returns results — found 3 items via describe-all
    FULL  ❌ T3: Empty state missing — no "No results" text found (WARN — proceeding)
    SMOKE ✅ V1: Main data list renders — screenshot: /tmp/sim_smoke_v1.png
    SMOKE ✅ V2: Search input visible — screenshot: /tmp/sim_smoke_v2.png
  Iterations: N/2
  Status: PASSED | PASSED_WITH_WARNINGS | BLOCKED (build failure)
```

## Phase 4: Commit Clean

After all pre-commit quality gates pass, create clean commits.

### Step 0: Identify git scopes (multi-repo)

Before committing anything, classify every changed file by git scope:

```bash
scripts/check-git-scope.sh --list-dirty
```

This outputs which files belong to which git repo (workspace vs each sub-repo). **Group all subsequent commits by scope** — never mix files from different git repos in one commit.

If the task touches multiple sub-repos, you will produce **separate commit sequences per sub-repo** (each gets its own test-then-feat commits). Process one sub-repo at a time.

### Commit sequence (TDD compliance)

**Test files MUST be committed before implementation files.** This is the only check that requires commits.

**For each affected sub-repo** (cd into the sub-repo directory first):

1. **Stage and commit test files first**:
   ```bash
   cd <domain>/<repo-name>
   git add <test-files>
   git commit -m "test(<scope>): <description of what tests cover>"
   ```

2. **Stage and commit implementation files**:
   ```bash
   git add <source-files>
   git commit -m "feat(<scope>): <description of what was built>"
   ```

3. **If style/format changes exist** (separate from implementation):
   ```bash
   git add <formatted-files>
   git commit -m "style(<scope>): <description>"
   ```

**Rules for multi-repo commits:**
- Never `git add -A` or `git add .` from the workspace root — this adds gitlinks
- Always `cd` into the sub-repo before staging/committing
- Use `scripts/check-git-scope.sh <file>` if unsure which repo owns a file
- Workspace-level files (docs/, scripts/, Makefile) get their own separate commit from the workspace root

### Commit message conventions

```
<type>(<scope>): <description>
```
Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`
Scope: sub-repo name or domain (e.g., `growth-svc`, `analytics-pipeline`)

### Verify TDD compliance

After committing, verify the commit sequence:
```bash
git log --oneline --format="%s" <base>..HEAD
```
`test:` commits must appear before `feat:`/`fix:` commits (earlier in history = lower in git log output).

## Phase 5: Post-Commit Review

After clean commits exist, run reviews that need the full diff.

### Gate 1: Agent Review

Invoke the agent-review skill (`/agent-review`).

- Reviews commits against architecture, business logic, test quality
- If APPROVED → proceed to Gate 2
- If CHANGES REQUESTED → fix blocking findings, amend or add commit, re-run
- Maximum 3 iterations

### Gate 2: PR Code Review

Invoke `review-branch.sh` for an independent code review:

```bash
scripts/agent/review-branch.sh --repo-dir <domain>/<repo-name> --dest master --iteration 1
```

The review agent:
1. Reads the full diff + CONTEXT.md for the service
2. Checks: logic correctness, edge cases, TDD compliance, golden principles, characterization tests, business logic consistency
3. Outputs structured verdict to `agent-activity/reviews/{repo}-{branch}.md`
4. Returns exit code: 0 = APPROVED, 1 = CHANGES_REQUESTED

**Iteration logic**:
- If APPROVED → proceed to Phase 6
- If CHANGES_REQUESTED → fix blocking findings, commit fixes, re-invoke with `--iteration N+1`
- Maximum 3 iterations at this gate
- Each iteration appends to the review file (audit trail preserved)
- If still CHANGES_REQUESTED after 3 iterations → proceed to Phase 6 with escalation flag

### Cross-repo review strategy (multi-repo tasks)

When a task touches multiple sub-repos, run reviews **per sub-repo** — each repo gets its own agent-review and PR code review pass:

```bash
# Review repo A
scripts/agent/review-branch.sh --repo-dir backend-services/svc-a --dest master --iteration 1
# Review repo B
scripts/agent/review-branch.sh --repo-dir data-platform/svc-b --dest master --iteration 1
```

**If review fails on one repo but passes on another:**

1. Fix the failing repo's issues and re-review (up to 3 iterations per repo)
2. Do NOT hold back the passing repo — each repo proceeds independently through Phase 5
3. If one repo is stuck after 3 iterations, escalate that repo only — the other repo can still proceed to Phase 8 (handoff)
4. Note the split status in the Phase 6 summary report:
   ```
   --- POST-COMMIT REVIEW (Phase 5) ---
   backend-services/svc-a: APPROVED (iteration 1/3)
   data-platform/svc-b: ESCALATION (iteration 3/3, 2 unresolved findings)
   ```

**Rationale**: Sub-repos have independent Bitbucket remotes and independent PRs. There is no cross-repo atomic merge — each PR is merged separately. Holding one repo hostage because another failed review creates unnecessary delay.

## Phase 6: Summary Report

Produce a final summary:

```
============================================================
RALPH WIGGUM LOOP — FINAL REPORT
============================================================

Task: <brief description of what was implemented>
Branch: <current branch name>
Commits: <count and list>

--- CONTEXT LOADED ---
Repos: <list of repos whose CONTEXT.md was read>
Files read: <count>

--- IMPACT ASSESSMENT ---
Risk level: LOW | MEDIUM | HIGH
Business flows affected: <list or "None — net-new code">
External integrations: <list or "None">
Architecture baseline: CLEAN | <N> pre-existing violations noted

--- CHARACTERIZATION ---
Tests written: <count> (or "Skipped — net-new code")
Tagged: <language-appropriate tag>

--- CHANGES ---
Repos affected:
  - <repo>: <what changed>

Files changed: <count>
Lines added: <count>
Lines removed: <count>

--- PRE-COMMIT QUALITY GATE (Phase 3) ---
Result: PASSED (iteration <N>/3)
Checks: arch linters, tests, test coverage, style lint, coverage >= 80%
Warnings: <count> items noted

--- VISUAL QA (Phase 3.5) ---
Platform: <iOS | Android | Both | N/A>
Skip gate: <PASSED (all 3 gates) | SKIPPED at gate N: "reason">
Build: <SUCCESS | FAILED | N/A>
Demo checks: <N/M passed | N/A>
Status: <PASSED | PASSED_WITH_WARNINGS | BLOCKED | SKIPPED>
<If warnings: list failed checks>

--- COMMITS (Phase 4) ---
TDD compliance: YES | NO (test commits before feat commits)
Coverage (new code): <percentage>%

--- POST-COMMIT REVIEW (Phase 5) ---
Agent review: APPROVED | CHANGES REQUESTED (<count> blocking)
PR code review: APPROVED | CHANGES REQUESTED (iteration <N>/3)
Review file: agent-activity/reviews/<repo>-<branch>.md

--- REMAINING WARNINGS ---
<list any non-blocking warnings from reviews>

--- STATUS ---
<one of:>
  READY: Code is reviewed and ready for PR.
  ESCALATION: Could not resolve all issues. Human review required.
    Unresolved: <list of unresolved blocking issues>
============================================================
```

## Phase 7: Retrospective

**Mandatory** at the end of every session — even if the task failed or was escalated.

Review the session for:
- **Corrections**: mistakes made during implementation that required fixing
- **Repetitions**: patterns of errors seen before (check `docs/solutions/` for prior occurrences)
- **Misunderstandings**: incorrect assumptions about code behavior or architecture
- **Discoveries**: useful patterns, shortcuts, or gotchas learned

Route learnings using the compound learning promotion ladder:

1. **First occurrence** → write to `docs/solutions/<category>/<descriptive-name>.md` with frontmatter:
   ```yaml
   ---
   category: <logic-errors|architecture|testing|tooling|process>
   component: <affected service or module>
   date: <YYYY-MM-DD>
   ---
   ```
   Include: Problem, Root Cause, Investigation, Solution, Prevention.

2. **Second occurrence** (same mistake seen in `docs/solutions/` already) → add a rule to `CLAUDE.md` so it's auto-loaded every session.

3. **Third+ occurrence** (pattern despite CLAUDE.md rule) → create a hookify rule or linter to enforce mechanically.

If no learnings this session, explicitly note: "Retrospective: no new learnings."

### Phase 7b: ANR Feedback Auto-Detect

After the promotion ladder, auto-scan the session for ANR-specific issues. This step is fully automatic — no user interaction required. Most sessions produce no feedback.

**Detection signals** (scan session history for these patterns):

| Signal | Example | Type |
|--------|---------|------|
| User manually corrected skill output | Skill suggested sync test, user changed to async | `gap` |
| Skill produced an error or exception | `/anr:bootstrap` crashed on SPM workspace | `bug` |
| User overrode skill guidance ("skip that") | "Skip Phase 1" but skill didn't auto-detect | `bug` |
| User manually did something skill should handle | User ran ruff instead of skill detecting it | `gap` |
| Skill instructions were misunderstood by agent | Agent ran agent-review before self-review | `unclear` |

**If no ANR issues detected**: skip silently. No output.

**If ANR issues detected**: generate feedback content and write locally.

**Feedback content format:**

```markdown
---
type: <bug|gap|unclear>
skill: <skill-name>
project: <current project name>
date: <YYYY-MM-DD>
plugin-version: <from plugin.json>
---

## What happened
<description of the issue>

## Session evidence
<specific actions/outputs from the session>

## Expected
<what the skill should have done>
```

**Submit feedback — two paths:**

**Path A: Atlassian MCP available** (preferred)

Check if `jira_create_issue` or equivalent Atlassian MCP tool is available. If yes:

1. Create a Jira ticket:
   ```
   jira_create_issue(
     project: "<configured ANR feedback project key>",
     summary: "<skill>: <short slug>",
     description: <feedback content>,
     labels: ["anr-feedback"],
     issue_type: "Task"
   )
   ```
2. Output to user: `"ANR feedback submitted: ANR-<id>"`

**Path B: No Atlassian MCP** (local fallback)

1. Create `.anr/feedback/` directory if it doesn't exist
2. Write to `.anr/feedback/<YYYY-MM-DD>-<skill>-<slug>.md`
3. Ensure `.anr/feedback/` is in `.gitignore` (add if missing)
4. Output to user:
   ```
   ANR feedback saved locally to .anr/feedback/<filename>

   To submit automatically in future sessions, install Atlassian MCP:
   claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp
   ```

## Phase 8: Handoff

Based on status:

**If READY** — automate push + PR link + notification:

For each affected sub-repo:

1. **Push the branch** via SSH:
   ```bash
   cd <domain>/<repo-name>
   git push -u origin <branch-name>
   ```

2. **Generate PR creation URL**:
   ```bash
   scripts/agent/pr-link.sh --repo-dir <domain>/<repo-name> --title "<PR title>"
   ```

3. **Generate PR description** (auto-copies to clipboard):
   ```bash
   scripts/agent/generate-pr-description.sh --repo-dir <domain>/<repo-name> --dest master
   ```
   If working inside an exec plan, add `--plan <plan-path>` to link the plan.

4. **Notify human**:
   ```bash
   scripts/agent/notify-human.sh \
     --url "<pr-url-from-step-2>" \
     --repo "<workspace/repo-slug>" \
     --branch "<branch-name>" \
     --desc "<desc-file-from-step-3>"
   ```

The human then: clicks the URL → pastes the description (already on clipboard) → creates the PR. Total time: < 30 seconds.

**If ESCALATION**:
```
Could not resolve all blocking issues after maximum iterations.
Unresolved issues are listed in the report above.
Please review and fix manually, then run /self-review to re-validate.
```

## Plan Update (skip if no plan)

After Phase 8, if working from a plan:

1. **Mark phase complete** in the plan file:
   - Ensure all deliverables are `- [x]`
   - Add decision log entry: `| YYYY-MM-DD | Completed Phase N: <title> | via /ralph-wiggum-loop |`
   - For shaping docs: update slice status `⏳ PENDING` → `✅ COMPLETE`

2. **Check if all phases are done**:
   - If YES → change plan Status to `completed`, move file to `docs/exec-plans/completed/`
   - If NO → report which phase is next

3. **Commit plan update**:
   ```
   docs(exec-plans): mark Phase <N> complete in <plan-name>
   ```

4. **`--all` mode**: If `--all` flag was provided, loop back to Plan Activation Step B to find the next uncompleted phase. Continue until all phases are done or a halt condition is met (verification failure after 3 attempts, quality gate rejection after 3 iterations).

## Post-Completion Housekeeping

After Plan Update (or Phase 8 if no plan), check for these optional updates:

1. **Tech debt tracker**: If the change resolves a tech debt item, update `docs/exec-plans/tech-debt-tracker.md`:
   - Change status from `open` or `in-progress` to `resolved`
   - Add a note about what resolved it

2. **Quality scores**: If the change improves a domain's quality (e.g., adds tests, fixes linter violations), note it for future `docs/QUALITY_SCORE.md` update.

## Escalation Protocol

If stuck at any phase after maximum iterations:

1. Produce the summary report with all available information
2. List specific blocking issues that could not be resolved
3. Suggest what a human should look at
4. Do NOT attempt workarounds that skip quality gates (e.g., deleting tests to make them pass, disabling linters)
