---
shaping: true
---

# Golden Principles Enforcement — Shaping

## Source

From the OpenAI Codex case study on maintaining architectural coherence in agent-generated codebases:

> "The key insight was to enforce boundaries while allowing significant freedom within them. The linters checked that code flowed in the right direction through the layer hierarchy. They did not dictate how specific features were implemented within those boundaries."

> "The linters were custom-written specifically to generate helpful error messages for agents. When a linter caught a violation, the error message included remediation instructions formatted for injection into agent context."

> "They also encoded what they called 'golden principles' directly into the repository: opinionated, mechanical rules that kept the codebase legible and consistent for future agent runs."

Gap analysis against our current ANR system identified three areas where we fall short:

1. **agent-review's domain boundary checks are prose, not code** — the agent interprets rules rather than a linter failing the build
2. **GC and self-evolve are on-demand, not scheduled** — no recurring background drift scanning
3. **No auto-PR creation** — drift is detected but not automatically turned into targeted refactoring PRs

## Problem

Agent-generated code drifts architecturally over time. Our current system enforces some rules mechanically (`make lint-arch` with 6 linters, `pre-commit-test-gate.sh`) but domain boundary checks still rely on agent interpretation via agent-review prose. Drift detection (GC, self-evolve) exists but requires manual invocation. Detected violations produce reports but no automated remediation workflow.

## Outcome

All architectural rules that can be mechanically checked are enforced by code that fails the build. Drift is detected on a recurring schedule without human invocation. Violations above a severity threshold automatically produce Bitbucket PRs with agent-friendly descriptions.

---

## Requirements (R)

| ID | Requirement | Status |
|----|-------------|--------|
| R0 | Domain boundary violations must fail the build mechanically — no agent interpretation | Core goal |
| R1 | Cross-service import checks must be code-level linters, not prose rules in agent-review | Core goal |
| R2 | GC and self-evolve must run on a recurring schedule without manual invocation | Must-have |
| R3 | Drift detection results must produce actionable output (violation + rule + fix steps) in agent-friendly format | Must-have |
| R4 | Detected violations above a severity threshold must automatically create Bitbucket PRs | Must-have |
| R6 | Existing `make lint-arch` infrastructure must be reused — no parallel enforcement system | Must-have |
| R7 | The system must work for repos that install the ANR plugin, not just this source repo | Must-have |

---

## Shapes

### A: Extend lint-arch (all-in-linters)

Everything becomes a linter inside `make lint-arch`. Scheduling is CI-only.

| Part | Mechanism |
|------|-----------|
| **A1** | Add `domain-boundary` linter to lint-arch — parses imports, validates against boundary rules in `.lint-config.yaml` |
| **A2** | Add `cross-service-import` linter to lint-arch — detects imports crossing sub-repo boundaries |
| **A3** | Linter error output follows agent-friendly format: `VIOLATION -> RULE -> FIX STEPS` |
| **A4** | Bitbucket Pipeline scheduled build runs `make gc-report` weekly, pipes output to `scripts/create-drift-pr.sh` |
| **A5** | `create-drift-pr.sh` — reads GC report, creates branch + PR via Bitbucket API with violation details in PR description |
| **A6** | `.lint-config.yaml` extended with `boundaries:` section — repo-specific domain boundary definitions |

### B: Hook-layer enforcement (push checks down to hooks)

New checks live as hooks (like `pre-commit-test-gate.sh`), not linters. Scheduling via cron on dev machine.

| Part | Mechanism |
|------|-----------|
| **B1** | `boundary-check.sh` hook — fires on PreToolUse(Write/Edit), rejects writes that create cross-boundary imports |
| **B2** | `cross-service-check.sh` hook — fires on PreToolUse(Write/Edit), rejects cross-repo imports |
| **B3** | Hook error messages use agent-friendly format with remediation steps |
| **B4** | CronCreate schedules `/anr:gc` + `/anr:self-evolve` to run daily |
| **B5** | GC skill extended with `--create-pr` flag — when violations found, creates Bitbucket PR |
| **B6** | Each target repo defines boundaries in `.claude/boundary-rules.yaml` |

### C: Hybrid (linters block, pipeline automates) — SELECTED

Mechanical checks go into lint-arch (R0, R1). Scheduling and PR creation go into a pipeline script (R2, R4). Clear separation of concerns.

| Part | Mechanism |
|------|-----------|
| **C1** | Add `domain-boundary` linter to lint-arch — parses imports, validates against boundary rules in `.lint-config.yaml` |
| **C2** | Add `cross-service-import` linter to lint-arch — detects imports crossing sub-repo boundaries |
| **C3** | All lint-arch linters emit agent-friendly error format (standardize existing + new) |
| **C4** | `scripts/drift-patrol.sh` — standalone script that runs GC + self-evolve, collects results, creates PRs |
| **C5** | Bitbucket Pipeline scheduled trigger runs `drift-patrol.sh` weekly |
| **C6** | `drift-patrol.sh` is also invocable manually: `bash scripts/drift-patrol.sh --dry-run` |
| **C7** | Target repos configure boundaries in `.lint-config.yaml` (same file linters already read) |

---

## Fit Check

| Req | Requirement | Status | A | B | C |
|-----|-------------|--------|---|---|---|
| R0 | Domain boundary violations must fail the build mechanically | Core goal | ✅ | ❌ | ✅ |
| R1 | Cross-service import checks must be code-level linters | Core goal | ✅ | ❌ | ✅ |
| R2 | GC and self-evolve must run on a recurring schedule | Must-have | ✅ | ✅ | ✅ |
| R3 | Drift detection produces agent-friendly actionable output | Must-have | ✅ | ✅ | ✅ |
| R4 | Violations above threshold auto-create Bitbucket PRs | Must-have | ✅ | ✅ | ✅ |
| R6 | Reuse existing `make lint-arch` infrastructure | Must-have | ✅ | ❌ | ✅ |
| R7 | Works for repos that install ANR plugin, not just source repo | Must-have | ✅ | ❌ | ✅ |

**Notes:**
- B fails R0, R1: Hooks intercept at write-time, not build-time. Agent can bypass by writing without the hook. Not a mechanical build failure.
- B fails R6: Creates a parallel enforcement path (hooks) instead of extending lint-arch.
- B fails R7: Hooks are local to the dev machine — they don't run in CI for other repos.

---

## Detail C: Breadboard

### Places

| # | Place | Description |
|---|-------|-------------|
| P1 | Agent Workspace | Where agent writes code and commits (local dev) |
| P2 | Lint-Arch Runner | `make lint-arch` execution — runs all linters |
| P3 | Pre-Commit Gate | `pre-commit-test-gate.sh` — blocks commit on failure |
| P4 | Drift Patrol | `scripts/drift-patrol.sh` — scans and creates PRs |
| P5 | Bitbucket Pipeline | CI scheduled trigger that invokes drift-patrol |
| P6 | Bitbucket PR | Created PR with violation details |
| P7 | Target Repo Config | `.lint-config.yaml` in any repo using ANR |

### Code Affordances — Linter Layer (C1, C2, C3)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N1 | P2 | lint-arch | `make lint-arch` | invoke | -> N2, N3, N4, N5 | -> P3 |
| N2 | P2 | linters/domain-boundary | `lint-domain-boundary.py` | call | -> N6 | -> N1 |
| N3 | P2 | linters/cross-service | `lint-cross-service-import.py` | call | -> N6 | -> N1 |
| N4 | P2 | linters/existing | existing 6 linters (dep-direction, doc-structure, etc.) | call | -> N6 | -> N1 |
| N5 | P7 | config | `.lint-config.yaml` `boundaries:` section | read | — | -> N2, N3 |
| N6 | P2 | lint-arch | `format-agent-error()` | call | — | -> N1 |

### Code Affordances — Gate Layer (existing)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N10 | P3 | hooks | `pre-commit-test-gate.sh` | trigger | -> N1, N11 | — |
| N11 | P3 | hooks | test suite runner | call | — | -> N10 |
| N12 | P1 | agent | `git commit` | invoke | -> N10 | — |

### Code Affordances — Drift Patrol Layer (C4, C5, C6)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N20 | P4 | drift-patrol | `drift-patrol.sh` | invoke | -> N21, N22, N23, N24 | — |
| N21 | P4 | drift-patrol | run `make gc-scan` | call | — | -> N23 |
| N22 | P4 | drift-patrol | run `drift-detect.py` | call | — | -> N23 |
| N23 | P4 | drift-patrol | collect + filter violations by severity | call | -> N24, N25 | — |
| N24 | P4 | drift-patrol | format PR description (agent-friendly) | call | — | -> N26 |
| N25 | P4 | drift-patrol | `--dry-run` check — if dry-run, print and exit | conditional | — | -> stdout |
| N26 | P4 | drift-patrol | `create-branch-and-pr()` | call | -> N27, N28 | — |
| N27 | P6 | bitbucket-api | `git push origin drift-fix/<domain>-<date>` | call | — | -> N28 |
| N28 | P6 | bitbucket-api | POST `/2.0/repositories/.../pullrequests` | call | — | -> S2 |

### Code Affordances — Pipeline Trigger (C5)

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N30 | P5 | bitbucket-pipelines.yml | `schedule: weekly` | cron | -> N20 | — |

### Data Stores

| # | Place | Store | Description |
|---|-------|-------|-------------|
| S1 | P7 | `.lint-config.yaml` | Boundary definitions, linter config per repo |
| S2 | P6 | Bitbucket PR | Created PR with violation report |
| S3 | P4 | violation-report.json | Intermediate file — collected violations with severity |

### Agent-Friendly Error Format (C3)

All linters (new and existing) emit errors in this standardized format:

```
VIOLATION: <file>:<line> — <what happened>
RULE: <which rule was violated and why it exists>
FIX:
  1. <concrete step>
  2. <concrete step>
  3. Re-run: make lint-arch
```

Example:

```
VIOLATION: backend-services/svc-orders/handler.py:14
  imports from regional-services/svc-au/utils.py

RULE: Cross-service imports are prohibited (cross-service-import).
  Each sub-repo is a boundary. Shared code goes in shared-libs/.

FIX:
  1. Move the shared logic to shared-libs/common/utils.py
  2. Import from shared-libs in both services
  3. Re-run: make lint-arch
```

### Wiring Diagram

```mermaid
flowchart TB
    subgraph P1["P1: Agent Workspace"]
        N12["N12: git commit"]
    end

    subgraph P3["P3: Pre-Commit Gate"]
        N10["N10: pre-commit-test-gate.sh"]
        N11["N11: test suite"]
    end

    subgraph P2["P2: Lint-Arch Runner"]
        N1["N1: make lint-arch"]
        N2["N2: lint-domain-boundary.py"]
        N3["N3: lint-cross-service-import.py"]
        N4["N4: existing 6 linters"]
        N6["N6: format-agent-error()"]
    end

    subgraph P7["P7: Target Repo Config"]
        S1["S1: .lint-config.yaml"]
    end

    subgraph P5["P5: Bitbucket Pipeline"]
        N30["N30: schedule: weekly"]
    end

    subgraph P4["P4: Drift Patrol"]
        N20["N20: drift-patrol.sh"]
        N21["N21: make gc-scan"]
        N22["N22: drift-detect.py"]
        N23["N23: filter by severity"]
        N24["N24: format PR description"]
        N25["N25: --dry-run?"]
        N26["N26: create-branch-and-pr"]
        S3["S3: violation-report.json"]
    end

    subgraph P6["P6: Bitbucket PR"]
        N27["N27: git push branch"]
        N28["N28: POST /pullrequests"]
        S2["S2: Created PR"]
    end

    %% Loop 1 — The Wall (commit flow)
    N12 --> N10
    N10 --> N1
    N10 --> N11
    N1 --> N2
    N1 --> N3
    N1 --> N4
    S1 -.-> N2
    S1 -.-> N3
    N2 --> N6
    N3 --> N6
    N4 --> N6
    N6 -.-> N1
    N1 -.->|pass/fail| N10

    %% Loop 2 — The Sweeper (drift patrol flow)
    N30 --> N20
    N20 --> N21
    N20 --> N22
    N21 -.-> N23
    N22 -.-> N23
    N23 --> S3
    N23 --> N25
    N25 -->|not dry-run| N24
    S3 -.-> N24
    N24 --> N26
    N26 --> N27
    N27 --> N28
    N28 --> S2

    classDef nonui fill:#d3d3d3,stroke:#808080,color:#000
    classDef store fill:#e6e6fa,stroke:#9370db,color:#000
    classDef gate fill:#ffb6c1,stroke:#d87093,color:#000
    classDef trigger fill:#98fb98,stroke:#228b22,color:#000

    class N1,N2,N3,N4,N6,N20,N21,N22,N23,N24,N25,N26,N27,N28 nonui
    class N12 nonui
    class N10,N11 gate
    class N30 trigger
    class S1,S2,S3 store
```

### Two Closed Loops

**Loop 1 — The Wall (real-time, blocking)**

```
Agent writes code -> git commit -> pre-commit gate -> make lint-arch
    -> domain-boundary linter reads .lint-config.yaml
    -> cross-service linter reads .lint-config.yaml
    -> format-agent-error() produces: VIOLATION -> RULE -> FIX
    -> fail -> agent reads error -> applies fix -> git commit (retry)
    -> pass -> commit succeeds
```

**Loop 2 — The Sweeper (weekly, non-blocking)**

```
Pipeline cron -> drift-patrol.sh
    -> make gc-scan (GP violations, dead code, stale docs)
    -> drift-detect.py (spec-behavior mismatches)
    -> filter by severity -> format PR description
    -> create branch -> create Bitbucket PR
    -> human/agent picks up PR -> fixes -> merges
```
