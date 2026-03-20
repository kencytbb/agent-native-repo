---
shaping: true
---

# Golden Principles Enforcement — Slices

> **Source**: [shaping.md](shaping.md)

## Slice Summary

| # | Slice | Mechanism | Affordances | Demo |
|---|-------|-----------|-------------|------|
| V1 | Domain boundary linter | C1, C7 | N2, N5, N6, S1 | `lint-domain-boundary.py` catches cross-boundary import in test fixture |
| V2 | Cross-service import linter | C2 | N3 | `lint-cross-service-import.py` catches cross-repo import in test fixture |
| V3 | Agent-friendly error format | C3 | N6 (standardize) | All linters output VIOLATION/RULE/FIX format |
| V4 | Drift patrol script | C4, C6 | N20-N26, S3 | `drift-patrol.sh --dry-run` prints violation report |
| V5 | Pipeline scheduling + PR creation | C5 | N27, N28, N30, S2 | Pipeline scheduled trigger creates Bitbucket PR from drift-patrol output |

## V1: Domain Boundary Linter

**Parts**: C1 (domain-boundary linter), C7 (.lint-config.yaml boundaries)

**Affordances added**:

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N2 | P2 | linters/domain-boundary | `lint-domain-boundary.py` | call | -> N6 | -> N1 |
| N5 | P7 | config | `.lint-config.yaml` `boundaries:` section | read | -- | -> N2 |
| N6 | P2 | lint-arch | `format-agent-error()` | call | -- | -> N1 |

**Deliverables**:
1. `plugins/anr/scripts/linters/lint-domain-boundary.py` — Python script that:
   - Reads `.lint-config.yaml` for boundary definitions
   - Scans Python/JS/TS files for imports
   - Validates imports don't cross defined boundaries
   - Outputs agent-friendly error format on violation
   - Exits non-zero on any violation
2. `.lint-config.yaml` schema extension — `boundaries:` section defining domain groups
3. Tests for the linter (pytest)
4. Makefile target `lint-domain-boundary` wired into a new `lint-arch` target

**Demo**: Run `make lint-domain-boundary` against a test fixture with a cross-boundary import. Linter catches it and prints VIOLATION/RULE/FIX.

## V2: Cross-Service Import Linter

**Parts**: C2

**Affordances added**:

| # | Place | Component | Affordance | Control | Wires Out | Returns To |
|---|-------|-----------|------------|---------|-----------|------------|
| N3 | P2 | linters/cross-service | `lint-cross-service-import.py` | call | -> N6 | -> N1 |

**Deliverables**:
1. `plugins/anr/scripts/linters/lint-cross-service-import.py` — Python script that:
   - Detects sub-repo boundaries from `repo-manifest.yaml` or directory structure
   - Scans for imports that cross sub-repo boundaries
   - Outputs agent-friendly error format
2. Tests for the linter
3. Makefile target `lint-cross-service` wired into `lint-arch`

**Demo**: Run `make lint-cross-service` against a test fixture. Catches cross-repo import.

## V3: Agent-Friendly Error Format

**Parts**: C3

**Deliverables**:
1. `plugins/anr/scripts/linters/format_agent_error.py` — shared module for VIOLATION/RULE/FIX formatting
2. Retrofit existing linters (if any) to use the shared format
3. Tests for the formatter

**Demo**: All linter output follows the standardized format.

## V4: Drift Patrol Script

**Parts**: C4, C6

**Affordances added**: N20-N26, S3

**Deliverables**:
1. `plugins/anr/scripts/drift-patrol.sh` — orchestrator script
2. `--dry-run` mode (print report, no branches/PRs)
3. Severity filtering and grouping
4. Tests for the script

**Demo**: `bash scripts/drift-patrol.sh --dry-run` runs GC + self-evolve, prints grouped violation report.

## V5: Pipeline Scheduling + PR Creation

**Parts**: C5

**Affordances added**: N27, N28, N30, S2

**Deliverables**:
1. `create-drift-pr.sh` helper for branch + PR creation via Bitbucket API
2. `bitbucket-pipelines.yml` scheduled trigger configuration
3. Integration test (mock Bitbucket API)

**Demo**: Pipeline runs weekly, drift-patrol creates PR with violation report.
