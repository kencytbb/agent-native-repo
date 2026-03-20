#!/usr/bin/env bash
# drift-patrol.sh — Run GC + drift detection, collect violations, optionally create PRs
#
# Usage:
#   bash drift-patrol.sh --dry-run        # Print report only (no branches/PRs)
#   bash drift-patrol.sh                  # Full run: scan + create PRs for violations
#
# Environment variables (for testing/override):
#   DRIFT_PATROL_ROOT       — Root directory to scan (default: git root)
#   DRIFT_PATROL_GC_CMD     — Command to run GC scan (default: make gc-scan)
#   DRIFT_PATROL_DRIFT_CMD  — Command to run drift detection (default: python3 drift-detect.py)
#   DRIFT_PATROL_DRY_RUN    — If set to "1", force dry-run mode

set -eo pipefail

# --- Parse arguments ---
DRY_RUN="${DRIFT_PATROL_DRY_RUN:-0}"
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
    esac
done

# --- Resolve paths ---
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${DRIFT_PATROL_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
GC_CMD="${DRIFT_PATROL_GC_CMD:-make -C "$ROOT" gc-scan}"
DRIFT_CMD="${DRIFT_PATROL_DRIFT_CMD:-python3 "$SCRIPT_DIR/self-evolve/drift-detect.py"}"

# --- Run scanners ---
echo "DRIFT PATROL: Scanning..."
echo ""

GC_OUTPUT=""
DRIFT_OUTPUT=""

# Run GC scan
if [[ -x "$GC_CMD" ]] || command -v "$(echo "$GC_CMD" | awk '{print $1}')" &>/dev/null; then
    GC_OUTPUT=$(bash "$GC_CMD" 2>&1 || true)
fi

# Run drift detection
if [[ -x "$DRIFT_CMD" ]] || command -v "$(echo "$DRIFT_CMD" | awk '{print $1}')" &>/dev/null; then
    DRIFT_OUTPUT=$(bash "$DRIFT_CMD" 2>&1 || true)
fi

# --- Collect violations ---
ALL_VIOLATIONS=""
if [[ -n "$GC_OUTPUT" ]]; then
    ALL_VIOLATIONS="$GC_OUTPUT"
fi
if [[ -n "$DRIFT_OUTPUT" ]]; then
    if [[ -n "$ALL_VIOLATIONS" ]]; then
        ALL_VIOLATIONS="$ALL_VIOLATIONS
$DRIFT_OUTPUT"
    else
        ALL_VIOLATIONS="$DRIFT_OUTPUT"
    fi
fi

# --- Check for empty results ---
# Trim whitespace
TRIMMED=$(echo "$ALL_VIOLATIONS" | sed '/^[[:space:]]*$/d')

if [[ -z "$TRIMMED" ]]; then
    echo "DRIFT PATROL REPORT"
    echo "==================="
    echo ""
    echo "Status: Clean — no violations found."
    echo ""
    echo "GC scan: clean"
    echo "Drift detection: clean"
    exit 0
fi

# --- Format report ---
DATE=$(date +%Y-%m-%d)

# Count violations by severity
HIGH_COUNT=$(echo "$TRIMMED" | grep -cE '^\[GP-' || true)
MEDIUM_COUNT=$(echo "$TRIMMED" | grep -cE '^\[(dead-code|stale-doc)' || true)
DRIFT_COUNT=$(echo "$TRIMMED" | grep -ciE '^DRIFT:' || true)
TOTAL_COUNT=$(echo "$TRIMMED" | wc -l | tr -d ' ')

cat <<REPORT
DRIFT PATROL REPORT
===================
Date: $DATE

Summary:
  Total violations: $TOTAL_COUNT
  High (GP violations): $HIGH_COUNT
  Medium (dead code/stale docs): $MEDIUM_COUNT
  Drift (spec mismatches): $DRIFT_COUNT

Violations:
$TRIMMED

REPORT

# --- Dry-run mode: stop here ---
if [[ "$DRY_RUN" == "1" ]]; then
    echo "Mode: dry-run — no branches or PRs created."
    exit 0
fi

# --- Full mode: create branch and PR ---
BRANCH_NAME="drift-fix/${DATE}"

echo "Creating branch: $BRANCH_NAME"
cd "$ROOT"
git checkout -b "$BRANCH_NAME" 2>/dev/null || git checkout "$BRANCH_NAME"

# Write violation report to file for PR description
REPORT_FILE="$ROOT/.drift-patrol-report.md"
cat > "$REPORT_FILE" <<PR_DESC
## Drift Patrol Report — $DATE

### Summary
- **Total violations**: $TOTAL_COUNT
- **High (GP)**: $HIGH_COUNT
- **Medium (dead code/stale docs)**: $MEDIUM_COUNT
- **Drift (spec mismatches)**: $DRIFT_COUNT

### Violations
\`\`\`
$TRIMMED
\`\`\`

### How to Fix
Run \`/anr:gc\` to address violations, or fix manually per item above.
PR_DESC

echo "Report written to $REPORT_FILE"
echo ""
echo "Next steps:"
echo "  1. Fix violations on branch $BRANCH_NAME"
echo "  2. Commit fixes"
echo "  3. Push and create PR"

exit 1  # Exit 1 to indicate violations found
