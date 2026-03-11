---
name: agent-review
description: Review local commits against architecture, tests, docs, and code quality
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(git *)
  - Bash(make *)
---

# Agent Review Skill

Reviews local commits against architectural principles and quality standards. Works on local diffs — no PR or Bitbucket API required.

## Input

Gather the diff and context:

```bash
# Full diff from branch point
git diff $(git merge-base HEAD main)..HEAD

# Commit list
git log main..HEAD --oneline

# Changed files
git diff --name-only $(git merge-base HEAD main)..HEAD
```

Read each changed file from the working tree to understand the full context (not just the diff hunks).

Also read:
- `repo-manifest.yaml` — to identify affected repo types
- `ARCHITECTURE.md` — to understand domain boundaries
- `docs/guides/harness-engineering-principles.md` — for architectural principles (if it exists)

## Review Categories

### 1. Architectural Invariants (BLOCKING)

Check these rules. Any violation is BLOCKING:

- **Domain boundaries respected**: Files in `backend-services/` do not import from `regional-services/`, `analytics-pipeline/`, etc. Each domain directory is a boundary.
- **Layer direction correct**: Within a service, handler/resource layers do not import from each other. Follow the dependency-direction linter rules (check `.lint-config.yaml` in affected repos or use auto-detected pattern: flat, src, or module).
- **No cross-service imports**: One sub-repo does not import code from another sub-repo. Shared code goes in a shared library, not cross-repo imports.
- **Config via environment**: No hardcoded URLs, API keys, AWS account IDs, or environment-specific values in code. These belong in environment variables, SSM parameters, or config files loaded at runtime.
- **Service scope**: Each Lambda/handler does one thing. If a new handler does two unrelated things, it should be split.

### 2. Business Logic Integrity (BLOCKING)

Check these rules. Any violation is BLOCKING:

- **Data flow preservation**: If the change modifies a function that produces output consumed by another service, SQS queue, or external integration (MoEngage, Segment, AppsFlyer), verify the output shape/format is unchanged. Look for dict keys, JSON structure, and return types.
- **External API contracts**: If the change touches code that calls external APIs (MoEngage `trigger_business_event`, Segment `.track()`, AppsFlyer S2S), verify the request payload still conforms to the expected contract. Check parameter names, required fields, and data types.
- **DynamoDB schema compatibility**: If the change modifies DynamoDB operations (`put_item`, `update_item`, `query`), verify the key schema and attribute names haven't changed in a way that breaks existing data. New attributes are fine; renaming or removing existing attributes is BLOCKING unless a migration is included.
- **SQS/SNS message format**: If the change modifies messages published to SQS or SNS, verify all consumers of that queue/topic are also updated in the same changeset. An incompatible message format with un-updated consumers is BLOCKING.
- **Idempotency preserved**: If existing code is idempotent (safe to retry), verify the change doesn't break idempotency. Look for state mutations that could produce different results on retry (e.g., incrementing a counter instead of setting a value).

### 3. Test Quality (BLOCKING)

Check these rules. Any violation is BLOCKING:

- **Tests exist for new code**: Every new handler, resource, or service file has a corresponding test file.
- **Tests assert behavior**: Tests should assert on return values, side effects, or raised exceptions — not just "runs without error". Look for tests that only call a function without any `assert` statement.
- **Edge cases covered**: For input-handling code (handlers, parsers, validators), tests should cover at least: valid input, invalid input, and empty/null input.
- **Test structure mirrors code**: Tests follow the same directory structure as the code they test, using the language-appropriate pattern:

| Language | Source Pattern | Test Pattern |
|----------|---------------|--------------|
| Python | `src/handlers/foo.py` | `tests/handlers/test_foo.py` |
| TypeScript | `src/services/foo.ts` | `src/services/foo.test.ts` or `__tests__/foo.test.ts` |
| Go | `pkg/foo.go` | `pkg/foo_test.go` (same directory) |
| Java | `src/main/java/.../Foo.java` | `src/test/java/.../FooTest.java` |
| Kotlin | `src/main/kotlin/.../Foo.kt` | `src/test/kotlin/.../FooTest.kt` |
| Swift | `Sources/Foo.swift` | `Tests/FooTests.swift` |
| Objective-C | `*.m` | `*Tests.m` or test target in Xcode |
- **Characterization tests for modified existing code**: When existing code is modified (not net-new), characterization tests MUST be present that lock the previous behavior. Look for tests tagged with `@pytest.mark.characterization`. These should appear in a separate commit (`test: characterize existing behavior of ...`) BEFORE the implementation commit. If existing code was modified without characterization tests, this is BLOCKING.

### 4. Documentation (WARNING)

Note these but do not block:

- **README updated**: If the change alters behavior (new endpoint, changed config, new dependency), the sub-repo's README should mention it.
- **Design doc for architectural decisions**: If the change introduces a new pattern, dependency, or cross-service interaction, a design doc should exist in `docs/design-docs/`.
- **ARCHITECTURE.md updated**: If a new service is added or the system landscape changes, `ARCHITECTURE.md` should reflect it.

### 5. Code Quality (WARNING)

Note these but do not block:

- **Structured logging**: Log calls should use structured format with `service`, `event_type`, and `market` fields. Flag bare debug output calls per language:
  - Python: no `print()`
  - TypeScript: no `console.log()`
  - Go: no `fmt.Println()` in non-main packages
  - Java/Kotlin: no `System.out.println()`
  - Swift: no `print()` in production code
  - Objective-C: prefer `os_log` over `NSLog`
- **No duplicated logic**: If the same logic (>5 lines) appears in 2+ files across services, suggest extracting to a shared utility.
- **Error handling on external calls**: Calls to DynamoDB, S3, external APIs, and other I/O should have error handling (try/except or equivalent).
- **No dead code**: Classes, constants, and exceptions defined but never imported/used elsewhere should be removed. Run `make lint-dead-code` to detect. Flag defined-but-unused symbols as warnings.
- **Naming conventions**: Variables, functions, and files follow the repo's existing conventions. Modules should have descriptive names (not `utils2.py` or `helpers_new.py`).

#### Language-Specific Conventions

Detect languages from changed file extensions (`.py`, `.ts`/`.tsx`/`.js`/`.jsx`, `.go`, `.java`, `.kt`/`.kts`, `.swift`, `.m`/`.mm`/`.h`) and apply the matching conventions:

| Language | Naming | Error Handling | Logging |
|----------|--------|---------------|---------|
| Python | `snake_case` functions/vars, `PascalCase` classes | `try/except` | structured `logger.*()` |
| TypeScript | `camelCase` functions/vars, `PascalCase` classes/types | `try/catch`, proper Promise rejection | structured logger, no `console.log` in prod |
| Go | `camelCase` unexported, `PascalCase` exported | return `error`, no panic in library code | structured `slog` or `log` |
| Java | `camelCase` methods/vars, `PascalCase` classes | checked exceptions or proper try/catch | SLF4J structured logging |
| Kotlin | `camelCase` functions/vars, `PascalCase` classes | `try/catch` or `Result<T>` | structured logging |
| Swift | `camelCase` functions/vars, `PascalCase` types | `do/try/catch`, `Result<T, Error>` | `os_log` or structured logger |
| Objective-C | `camelCase` methods, `PascalCase` classes, `k` prefix constants | `NSError**` pattern | `NSLog` or `os_log` |

## Finding Format

Report each finding in this structured format:

```
REVIEW: <category>
  Severity: BLOCKING | WARNING
  File: <path>:<line>
  Finding: <what's wrong>
  Suggestion: <how to fix>
  Principle: <reference to harness-engineering-principles.md section or general principle>
```

Example:

```
REVIEW: Architectural Invariants
  Severity: BLOCKING
  File: backend-services/tc-mx-growth-sls/src/handler/campaign.py:15
  Finding: Direct import from regional-services/ detected. Cross-domain imports violate domain boundaries.
  Suggestion: If shared logic is needed, extract it to a shared library or duplicate the minimal code within this service.
  Principle: Domain boundaries — each domain directory is an isolation boundary.
```

## Output Format

Produce a structured verdict:

```
============================================================
AGENT REVIEW REPORT
============================================================

Commits reviewed: <count>
Files reviewed: <count>
Repos affected: <list>

--- FINDINGS ---

<all findings, grouped by category>

--- VERDICT ---
BLOCKING findings: <count>
WARNING findings: <count>

Result: APPROVED | CHANGES REQUESTED

<if CHANGES REQUESTED>
Blocking issues to fix:
  1. <summary of each blocking finding>
============================================================
```

## Verdict Logic

- If there are 0 BLOCKING findings → `APPROVED`
- If there are 1+ BLOCKING findings → `CHANGES REQUESTED`
- WARNING findings are noted but never cause CHANGES REQUESTED on their own

## Iteration Logic

If `CHANGES REQUESTED`:
1. Fix all BLOCKING findings
2. Stage and amend the commit: `git add <files> && git commit --amend --no-edit`
3. Re-run agent-review
4. Maximum 3 iterations. If still CHANGES REQUESTED after 3 attempts:
   ```
   ESCALATION: Agent review could not resolve all blocking findings after 3 iterations.
   Remaining blocking issues:
     <list>
   Human action required.
   ```

## Important Notes

- Read the **full file** for context, not just the diff hunk. A function might look fine in isolation but violate architectural rules when you see the full import chain.
- Do not nitpick formatting — that's the job of style linters (self-review handles it). Focus on architecture, tests, and correctness.
- When reviewing test quality, actually read the test assertions. A test file that exists but only has `pass` or `assert True` is not a real test.
- If the change is documentation-only (no code changes), skip Test Quality checks and focus on Documentation and Code Quality categories.
