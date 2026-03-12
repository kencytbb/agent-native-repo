---
name: self-review
description: Run after writing code to validate quality before agent-review
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(make *)
  - Bash(git *)
  - Bash(pre-commit *)
  - Bash(python3 *)
  - Bash(npx *)
  - Bash(go *)
  - Bash(swift *)
  - Bash(xcodebuild *)
  - Bash(gradle *)
  - Bash(./gradlew *)
  - Bash(kotlinc *)
  - Bash(javac *)
---

# Self-Review Skill

Run this skill after writing code to validate quality. Works on **both uncommitted working tree changes and committed changes** — checks files directly, not git diffs.

## Pre-flight

1. Run `git diff --stat` (for uncommitted) or `git diff --stat <base>..HEAD` (for committed) to confirm which files changed
2. Read `repo-manifest.yaml` to identify affected sub-repos and their types
3. Run `git diff --name-only` to get the full list of changed files
4. If changes are uncommitted, use `git diff --name-only` (unstaged) and `git diff --name-only --cached` (staged)

## Language Detection

Before running checks, detect which languages are present in the changeset by examining file extensions from `git diff --name-only`:

| Extension | Language |
|-----------|----------|
| `.py` | Python |
| `.ts`, `.tsx`, `.js`, `.jsx` | TypeScript/JavaScript |
| `.go` | Go |
| `.java` | Java |
| `.kt`, `.kts` | Kotlin |
| `.swift` | Swift |
| `.m`, `.mm`, `.h` | Objective-C |

Store the detected language set — subsequent checks use it to select the right tools and patterns.

## Blocking Checks (all must pass)

Run these 7 checks in order. If any fails, fix the issue and re-run from that check.

### Check 1: Architectural Linters

```bash
make lint-arch
```

Runs all 6 blocking linters: doc-structure, naming-conventions, json-config-validation, yaml-config-validation, dependency-direction, exec-plan-validator.

If a linter fails, read its remediation instructions carefully — they tell you exactly how to fix the violation.

### Check 2: Tests Pass for Changed Repos

```bash
make test-changed
```

Runs tests only in sub-repos with changes. If tests fail, read the failure output and fix.

### Check 3: New Code Has Tests

Use `git diff --name-only --diff-filter=A` to find newly added files. For each new source file in a testable directory, check that a matching test file exists (either already present or also newly added) using the language-appropriate pattern:

| Language | Source Pattern | Test Pattern |
|----------|---------------|--------------|
| Python | `src/handlers/foo.py` | `tests/handlers/test_foo.py` |
| TypeScript | `src/services/foo.ts` | `src/services/foo.test.ts` or `__tests__/foo.test.ts` |
| Go | `pkg/foo.go` | `pkg/foo_test.go` (same directory) |
| Java | `src/main/java/.../Foo.java` | `src/test/java/.../FooTest.java` |
| Kotlin | `src/main/kotlin/.../Foo.kt` | `src/test/kotlin/.../FooTest.kt` |
| Swift | `Sources/Foo.swift` | `Tests/FooTests.swift` |
| Objective-C | `*.m` | `*Tests.m` or test target in Xcode |

If missing, create the test file with at least:
- One test for the happy path
- One test for an error/edge case

### Check 4: Style Lint

Run the appropriate linter(s) for each detected language. Detect which linters are available by checking for config files (e.g., `.eslintrc*`, `swiftlint.yml`, `build.gradle`). Skip gracefully if no linter is found for a language.

| Language | Linter Command | Config to Check |
|----------|---------------|-----------------|
| Python | `make lint-changed` (black, isort) | `pyproject.toml`, `setup.cfg` |
| TypeScript | `npx eslint --fix <files>` and `npx prettier --check <files>` | `.eslintrc*`, `.prettierrc*` |
| Go | `gofmt -l <files>` and `go vet ./...` | `go.mod` |
| Java | `./gradlew spotlessCheck` or `checkstyle` | `build.gradle`, `checkstyle.xml` |
| Kotlin | `./gradlew ktlintCheck` or `ktlint <files>` | `build.gradle.kts`, `.editorconfig` |
| Swift | `swiftlint lint <files>` | `.swiftlint.yml` |
| Objective-C | `clang-format --dry-run <files>` | `.clang-format` |

If formatting issues are found, apply fixes and re-stage.

### Check 5: TDD Compliance

**If changes are already committed** — verify test-first commit sequence:

```bash
git log --oneline --format="%s" main..HEAD
```

**Rule**: Test commits (`test:` prefix) must appear BEFORE implementation commits (`feat:`, `fix:`, `refactor:` prefix) in the git history (earlier in history = lower in `git log`).

**If changes are uncommitted (pre-commit mode)** — verify that test files exist for new source files. TDD commit ordering will be enforced at commit time. Mark this check as **DEFER** in the report (not PASS or FAIL).

**PASS** if test-first pattern is followed. **FAIL** if implementation commits appear with no preceding test commits. **DEFER** if changes are uncommitted.

### Check 6: New Code Test Coverage

For changed Python repos that have a `coverage` make target, run:

```bash
make -C <repo> coverage
```

**Rule**: New code must have >= 80% test coverage. If the repo doesn't have a `coverage` target, check manually that new source files have corresponding test files with meaningful assertions (not just `assert True`).

**PASS** if coverage >= 80% for new code. **FAIL** if coverage < 80%.

### Check 7: Characterization Test Safety Net

For files that were **modified** (not newly created), verify that characterization tests exist and pass:

```bash
# Find modified (not new) files
git diff --name-only --diff-filter=M main..HEAD | grep '\.py$'
```

For each modified source file in `src/`, `handler/`, or `resource/` directories:

1. Check that a characterization test exists (tagged with `@pytest.mark.characterization`) that covers the modified function/class
2. Run the characterization tests in isolation to confirm they still pass:
   ```bash
   make -C <repo> test -- -m characterization
   ```

**PASS** if all modified source files have characterization test coverage and tests pass. **PASS** automatically for net-new files (no prior behavior to lock).
**FAIL** if existing code was modified without characterization tests.

## Non-Blocking Checks (note in report, do not fail)

### Warning 1: Structured Logging

```bash
make lint-arch-warn
```

Reports f-string/%-format usage in log calls. Note violations in the report but do not block.

### Warning 2: TODO/FIXME Audit

Search for TODO and FIXME comments in changed files:

```bash
git diff --name-only | xargs grep -n "TODO\|FIXME" 2>/dev/null
```

Each TODO/FIXME should reference a tech debt tracker ID (e.g., `TODO(TD-007): ...`). Flag any that don't link to a TD-NNN entry in `docs/exec-plans/tech-debt-tracker.md`.

### Warning 3: Secret Detection

```bash
pre-commit run detect-secrets --files $(git diff --name-only | tr '\n' ' ')
```

If detect-secrets flags potential secrets, note them in the report. Do not commit secrets.

### Warning 4: Dead Code Detection

Run dead code scanner on affected repos:

```bash
make lint-dead-code
```

Flags unused imports and orphaned source files (files with zero incoming imports). Note violations in report but do not block.

## Output Format

Produce a structured report:

```
============================================================
SELF-REVIEW REPORT
============================================================

Changed files: <count>
Affected repos: <list>

--- BLOCKING CHECKS ---
[PASS/FAIL] 1. Architectural linters (make lint-arch)
[PASS/FAIL] 2. Tests pass (make test-changed)
[PASS/FAIL] 3. New code has tests
[PASS/FAIL] 4. Style lint (make lint-changed)
[PASS/FAIL] 5. TDD compliance (test-first commit sequence)
[PASS/FAIL] 6. New code coverage >= 80%
[PASS/FAIL] 7. Characterization test safety net

--- NON-BLOCKING WARNINGS ---
[WARN/OK] 1. Structured logging: <count> violations
[WARN/OK] 2. TODO/FIXME audit: <count> unlinked items
[WARN/OK] 3. Secret detection: <count> findings
[WARN/OK] 4. Dead code detection: <count> violations

--- SUMMARY ---
Blocking: <pass_count>/7 passed
Warnings: <warn_count> items noted
Status: READY FOR REVIEW | NEEDS FIXES (iteration <N>/3)
============================================================
```

## Iteration Logic

- If any blocking check fails:
  1. Fix the issue (use linter remediation instructions)
  2. **If changes are uncommitted (pre-commit mode)**: Just fix the files in-place — no git operations needed
  3. **If changes are already committed (post-commit mode)**: Stage fixes and amend: `git add <files> && git commit --amend --no-edit`
  4. Re-run self-review from the failed check
- Maximum 3 iterations. If still failing after 3 attempts, produce the report with failures and escalate to the human:
  ```
  ESCALATION: Self-review failed after 3 iterations.
  Remaining failures: <list>
  Human action required.
  ```
- If all blocking checks pass (even with non-blocking warnings), status is READY FOR REVIEW.
