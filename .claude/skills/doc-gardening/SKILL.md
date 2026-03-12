---
name: doc-gardening
description: Detect stale docs, determine fixes, produce fix report
trigger: /doc-gardening
---

# Doc Gardening Skill

Scan documentation for staleness and produce a fix report.

## Steps

1. **Run stale docs scanner**: Execute `python3 scripts/gc/detect-stale-docs.py --dry-run`
2. **Categorize findings**:
   - **Broken links**: Internal markdown links pointing to nonexistent files
   - **Stale code refs**: Backtick paths referencing deleted/moved files
   - **Stale plan refs**: Exec plan references to files not yet created or already removed
3. **Determine fixes**: For each finding, determine the appropriate action:
   - **Update path**: File was moved — find new location and update reference
   - **Remove reference**: File was deleted and reference is no longer relevant
   - **Create file**: Referenced file should exist but doesn't yet
   - **Mark as planned**: File is planned for a future phase — add `(planned)` note
4. **Apply fixes**: Make the determined changes to the markdown files
5. **Verify**: Re-run the scanner to confirm fixes

## Report Format

```
## Doc Gardening Report — {date}

### Findings
- {N} broken links
- {N} stale code references
- {N} stale exec plan references

### Fixes Applied
1. docs/guide.md:12 — Updated link from `old-path.md` to `new-path.md`
2. docs/plan.md:45 — Removed reference to deleted `scripts/old.py`
...

### Remaining (manual review needed)
1. docs/plan.md:78 — `scripts/future/thing.py` (planned for Phase 4)
```

## Commands

```bash
python3 scripts/gc/detect-stale-docs.py --dry-run    # Scan only
python3 scripts/gc/detect-stale-docs.py               # Scan and exit 1 on findings
```

## When to Run

- After renaming or moving files
- After completing an exec plan phase
- During weekly GC cycle
- When updating documentation structure
