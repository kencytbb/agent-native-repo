---
shaping: true
---

# V1: Domain Boundary Linter — Implementation Plan

> **Source**: [slices.md](slices.md) | [shaping.md](shaping.md)

## Goal

Create a domain boundary linter (`lint-domain-boundary.py`) that mechanically validates imports don't cross defined domain boundaries. Wire it into `make lint-arch`. This satisfies R0 (domain boundary violations fail the build) and R6 (reuse lint-arch infrastructure).

## Deliverables

1. **`plugins/anr/scripts/linters/lint-domain-boundary.py`** — Python linter script
2. **`plugins/anr/scripts/linters/format_agent_error.py`** — shared error formatting module
3. **`.lint-config.yaml` schema** — boundary definitions (documented, with example)
4. **Makefile targets** — `lint-domain-boundary` and `lint-arch` in `plugins/anr/Makefile`
5. **Tests** — pytest tests covering pass/fail/config scenarios

## Linter Behavior

### Input
- Reads `.lint-config.yaml` from repo root (or path specified via `--config`)
- Scans files matching configured patterns (default: `**/*.py`, `**/*.ts`, `**/*.js`)

### `.lint-config.yaml` boundaries section

```yaml
boundaries:
  domains:
    - name: backend-services
      paths: ["backend-services/"]
      allowed_imports: ["shared-libs/"]
    - name: regional-services
      paths: ["regional-services/"]
      allowed_imports: ["shared-libs/"]
    - name: shared-libs
      paths: ["shared-libs/"]
      allowed_imports: []  # shared-libs can't import from services
```

### Rules
1. Code in a domain path can only import from: its own domain OR domains listed in `allowed_imports`
2. Any import from a path belonging to another domain that is NOT in `allowed_imports` is a violation

### Output (agent-friendly format)

```
VIOLATION: backend-services/svc-orders/handler.py:14
  imports from regional-services/svc-au/utils.py

RULE: Domain boundary violation (domain-boundary).
  backend-services/ cannot import from regional-services/.
  Allowed imports for backend-services: shared-libs/

FIX:
  1. Move shared logic to shared-libs/
  2. Import from shared-libs/ in both services
  3. Re-run: make lint-domain-boundary
```

### Exit codes
- 0: no violations
- 1: violations found
- 2: config error (missing .lint-config.yaml, malformed boundaries)

## Test Cases

| # | Type | Covers | Test Description | Derived From |
|---|------|--------|-----------------|--------------|
| T1 | Unit | R0 | Linter catches import from backend-services/ to regional-services/ | R0 + N2 affordance |
| T2 | Unit | R0 | Linter passes when import is within same domain | R0 (no false positives) |
| T3 | Unit | R0 | Linter passes when import is to allowed_imports domain | R0 + S1 config |
| T4 | Unit | R6 | `make lint-domain-boundary` target works | R6 + N1 affordance |
| T5 | Unit | R7 | Linter reads config from --config flag (portable) | R7 |
| T6 | Unit | R3 | Error output matches VIOLATION/RULE/FIX format | R3 + N6 affordance |
| T7 | Edge | R0 | Linter handles missing .lint-config.yaml gracefully (exit 2) | N5 config read |
| T8 | Edge | R0 | Linter handles empty boundaries section (passes, no rules to check) | N5 config read |

## Implementation Notes

- Python 3.11+ (consistent with existing test infrastructure)
- Parse imports via regex (simple, no AST needed for cross-file boundary checking)
- Support Python (`import X`, `from X import Y`) and JS/TS (`import ... from 'X'`, `require('X')`)
- The linter checks file-level imports, not runtime dynamic imports
