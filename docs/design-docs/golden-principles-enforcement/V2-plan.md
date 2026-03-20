---
shaping: true
---

# V2: Cross-Service Import Linter — Implementation Plan

> **Source**: [slices.md](slices.md) | [shaping.md](shaping.md)

## Goal

Create a cross-service import linter (`lint-cross-service-import.py`) that detects imports crossing sub-repo boundaries. Wire it into `make lint-arch`. This satisfies R1 (cross-service import checks as code-level linters) and R6 (reuse lint-arch).

## Deliverables

- [ ] `plugins/anr/scripts/linters/lint-cross-service-import.py` — Python linter script
- [ ] `.lint-config.yaml` schema extension — `services:` section for sub-repo boundary definitions
- [ ] Makefile target `lint-cross-service` wired into `lint-arch`
- [ ] Tests — pytest tests covering detection, pass-through, and config scenarios

## Linter Behavior

### Input
- Reads `.lint-config.yaml` for service boundary definitions
- OR auto-detects sub-repo boundaries from `repo-manifest.yaml` if present
- Scans Python/JS/TS files for imports that resolve to a different sub-repo

### `.lint-config.yaml` services section

```yaml
services:
  - name: svc-orders
    path: backend-services/svc-orders/
  - name: svc-notifications
    path: backend-services/svc-notifications/
  - name: svc-au
    path: regional-services/svc-au/
  - name: common-utils
    path: shared-libs/common/
    shared: true  # shared services can be imported by anyone
```

### Rules
1. Code in a service path cannot import from another service path
2. Services marked `shared: true` can be imported by anyone
3. Imports within the same service are always allowed

### Exit codes
- 0: no violations
- 1: violations found
- 2: config error

## Test Cases

| # | Type | Covers | Test Description | Derived From |
|---|------|--------|-----------------|--------------|
| T1 | Unit | R1 | Catches Python import from svc-orders to svc-notifications | R1 + N3 |
| T2 | Unit | R1 | Catches JS import from svc-orders to svc-au | R1 + N3 |
| T3 | Unit | R1 | Passes when import is within same service | R1 (no false positives) |
| T4 | Unit | R1 | Passes when importing from shared service | R1 + shared flag |
| T5 | Unit | R3 | Error output matches VIOLATION/RULE/FIX format | R3 + N6 |
| T6 | Unit | R6 | `make lint-cross-service` target works | R6 + N1 |
| T7 | Edge | R1 | Missing config exits 2 | Config error handling |
| T8 | Edge | R1 | Empty services section passes | No rules to check |
