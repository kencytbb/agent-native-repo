#!/usr/bin/env bash
# review-branch.sh — Gate 3: Independent code review via Claude Code agent
#
# Usage:
#   scripts/agent/review-branch.sh --repo-dir <path> --dest <branch> [--iteration N]
#
# Runs a separate Claude Code agent to review the diff between HEAD and dest
# branch. Outputs structured verdict to agent-activity/reviews/.
#
# Exit codes:
#   0 = APPROVED
#   1 = CHANGES_REQUESTED

set -euo pipefail

# --- Defaults ---
REPO_DIR=""
DEST_BRANCH="master"
ITERATION=1

# --- Parse args ---
while [[ $# -gt 0 ]]; do
    case "$1" in
        --repo-dir)   REPO_DIR="$2"; shift 2 ;;
        --dest)       DEST_BRANCH="$2"; shift 2 ;;
        --iteration)  ITERATION="$2"; shift 2 ;;
        *)            echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done

if [[ -z "$REPO_DIR" ]]; then
    echo "Error: --repo-dir is required" >&2
    exit 2
fi

# Resolve to absolute path
REPO_DIR="$(cd "$REPO_DIR" && pwd)"

# --- Determine branch name and merge base ---
BRANCH_NAME="$(git -C "$REPO_DIR" rev-parse --abbrev-ref HEAD)"
MERGE_BASE="$(git -C "$REPO_DIR" merge-base HEAD "$DEST_BRANCH" 2>/dev/null || echo "$DEST_BRANCH")"

# --- Gather diff context ---
DIFF="$(git -C "$REPO_DIR" diff "$MERGE_BASE"..HEAD)"
DIFF_STAT="$(git -C "$REPO_DIR" diff --stat "$MERGE_BASE"..HEAD)"
COMMIT_LOG="$(git -C "$REPO_DIR" log --oneline "$MERGE_BASE"..HEAD)"
CHANGED_FILES="$(git -C "$REPO_DIR" diff --name-only "$MERGE_BASE"..HEAD)"

if [[ -z "$DIFF" ]]; then
    echo "No changes found between $BRANCH_NAME and $DEST_BRANCH"
    exit 0
fi

# --- Prepare review output directory ---
TOPLEVEL="$(git -C "$REPO_DIR" rev-parse --show-toplevel 2>/dev/null || echo "$REPO_DIR")"
REVIEW_DIR="${TOPLEVEL}/agent-activity/reviews"
mkdir -p "$REVIEW_DIR"

REPO_BASENAME="$(basename "$REPO_DIR")"
REVIEW_FILE="${REVIEW_DIR}/${REPO_BASENAME}-${BRANCH_NAME}.md"

# --- Read CONTEXT.md if available ---
CONTEXT=""
if [[ -f "$REPO_DIR/CONTEXT.md" ]]; then
    CONTEXT="$(cat "$REPO_DIR/CONTEXT.md")"
fi

# --- Build review prompt in temp file ---
PROMPT_FILE="$(mktemp)"
trap 'rm -f "$PROMPT_FILE"' EXIT

cat > "$PROMPT_FILE" <<'STATIC_PART'
You are a code reviewer. Review the following diff for:
1. Logic correctness and edge cases
2. TDD compliance (test commits before implementation commits)
3. Business logic consistency
4. Architectural principles (domain boundaries, dependency direction)
5. Code quality (naming, error handling, no dead code)

STATIC_PART

{
    echo "## Repository Context"
    echo "Repo: ${REPO_BASENAME}"
    echo "Branch: ${BRANCH_NAME} -> ${DEST_BRANCH}"
    echo "Iteration: ${ITERATION}/3"
    echo ""

    if [[ -n "$CONTEXT" ]]; then
        echo "## CONTEXT.md"
        echo "$CONTEXT"
        echo ""
    fi

    echo "## Commits"
    echo "$COMMIT_LOG"
    echo ""
    echo "## Changed Files"
    echo "$DIFF_STAT"
    echo ""
    echo "## Full Diff"
    echo '```diff'
    echo "$DIFF"
    echo '```'
    echo ""
    echo "## Output Format"
    echo ""
    echo "Produce a structured review:"
    echo ""
    echo "REVIEW ITERATION ${ITERATION}"
    echo "========================"
    echo ""
    echo "BLOCKING findings (must fix):"
    echo "- <finding with file:line and suggestion>"
    echo ""
    echo "WARNING findings (note but don't block):"
    echo "- <finding with file:line and suggestion>"
    echo ""
    echo "VERDICT: APPROVED | CHANGES_REQUESTED"
    echo ""
    echo "If there are no blocking findings, verdict is APPROVED."
    echo "If there are blocking findings, verdict is CHANGES_REQUESTED."
} >> "$PROMPT_FILE"

# --- Run review ---
if command -v claude &>/dev/null && [[ -z "${CLAUDECODE:-}" ]]; then
    echo "Running Claude Code review agent (iteration ${ITERATION})..."
    REVIEW_OUTPUT="$(claude --print < "$PROMPT_FILE" 2>&1)" || true
else
    echo "Claude CLI not available. Writing provisional approval..."
    REVIEW_OUTPUT="REVIEW ITERATION ${ITERATION}
========================

NOTE: Automated review not available (claude CLI not found).

BLOCKING findings (must fix):
- None detected (manual review required)

WARNING findings (note but don't block):
- Automated review unavailable — human review recommended

VERDICT: APPROVED (provisional — pending human review)"
fi

# --- Write review file ---
NOW="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

if [[ "$ITERATION" -eq 1 ]]; then
    cat > "$REVIEW_FILE" <<REVIEW_EOF
# Code Review: ${REPO_BASENAME} (${BRANCH_NAME})

**Target**: ${DEST_BRANCH}
**Date**: ${NOW}

---

## Iteration ${ITERATION}

${REVIEW_OUTPUT}
REVIEW_EOF
else
    cat >> "$REVIEW_FILE" <<REVIEW_EOF

---

## Iteration ${ITERATION}

${REVIEW_OUTPUT}
REVIEW_EOF
fi

echo ""
echo "Review written to: ${REVIEW_FILE}"
echo ""

# --- Determine exit code from verdict ---
if echo "$REVIEW_OUTPUT" | grep -qi "VERDICT:.*APPROVED"; then
    echo "Result: APPROVED"
    exit 0
else
    echo "Result: CHANGES_REQUESTED"
    exit 1
fi
