---
name: garbage-collection
description: Run GC scanners, group violations by domain/priority, produce cleanup report
trigger: /gc
---

# Garbage Collection Skill

Run all garbage collection scanners and produce a prioritized cleanup report.

## Steps

1. **Run scanners**: Execute `make gc-scan` to run all 4 GC scanners in report mode
2. **Parse output**: Collect violations from each scanner
3. **Group by domain**: Organize violations by domain directory (backend-services, regional-services, etc.)
4. **Prioritize**: Sort within each domain by severity (GP violations > dead code > stale docs)
5. **Produce report**: Output structured cleanup report

## Report Format

```
## GC Report — {date}

### Summary
- Golden Principles: {N} violations
- Dead Code: {N} unused imports, {N} orphaned files
- Stale Docs: {N} broken links, {N} stale references
- Quality Scores: updated

### By Domain

#### backend-services ({N} issues)
1. [GP-2] handler.py:12 — Handler lacks input validation
2. [dead-code] service.py:3 — Unused import `json`
...

#### regional-services ({N} issues)
...

### Recommended Actions
1. Fix GP-2 violations first (boundary validation is safety-critical)
2. Remove unused imports (low risk, high signal)
3. Update stale doc links (prevents agent confusion)
```

## Commands

```bash
make gc-scan       # Run all scanners (report mode)
make gc-quality    # Update quality scores
make gc-report     # Full GC report
make gc            # Alias for gc-report
make gc-tests      # Run GC test suite
```

## When to Run

- Weekly (automated via Bitbucket Pipelines scheduled build)
- After major refactoring
- Before quality audits
- When onboarding a new domain
