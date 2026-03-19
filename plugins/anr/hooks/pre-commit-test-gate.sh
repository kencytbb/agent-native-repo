#!/usr/bin/env bash
# pre-commit-test-gate.sh — Block git commit if plugin tests fail
#
# Fires on: PreToolUse (Bash) when command contains "git commit"
# Blocks: returns non-zero exit + error message if tests fail
# Skips: commands that aren't git commit (git status, git diff, etc.)
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

EVENT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.dumps(json.load(sys.stdin).get('tool_input',{})))" 2>/dev/null || echo "{}")"

if [[ "$EVENT" != "PreToolUse" ]]; then
    exit 0
fi

if [[ "$TOOL_NAME" != "Bash" ]]; then
    exit 0
fi

COMMAND="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('command',''))" 2>/dev/null || echo "")"

# Only trigger for git commit commands (not git status, git diff, etc.)
if ! echo "$COMMAND" | grep -qE "git commit"; then
    exit 0
fi

# Skip if --no-verify is explicitly passed (user override)
if echo "$COMMAND" | grep -q "\-\-no-verify"; then
    exit 0
fi

# Find the tests directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TESTS_DIR="$(dirname "$SCRIPT_DIR")/tests"

if [[ ! -d "$TESTS_DIR" ]]; then
    exit 0
fi

# Check if we're in the plugin repo (not a user project)
if [[ ! -f "$(dirname "$SCRIPT_DIR")/.claude-plugin/plugin.json" ]]; then
    # Not in the ANR plugin repo, check if any plugin files are staged
    STAGED=$(git diff --cached --name-only 2>/dev/null || echo "")
    if ! echo "$STAGED" | grep -q "plugins/anr/"; then
        exit 0
    fi
fi

# Skip test gate if ONLY version/changelog files are staged (no code changes)
STAGED=$(git diff --cached --name-only 2>/dev/null || echo "")
CODE_FILES=$(echo "$STAGED" | grep -vE "(CHANGELOG\.md|plugin\.json)$" || echo "")
if [[ -z "$CODE_FILES" ]]; then
    echo "PRE-COMMIT TEST GATE: Only version/changelog files — skipping tests."
    exit 0
fi

# Dry-run mode: verify detection logic without running tests (used by BDD specs)
if [[ -n "${ANR_TEST_GATE_DRY_RUN:-}" ]]; then
    echo "PRE-COMMIT TEST GATE: Running plugin tests before commit..."
    echo "PRE-COMMIT TEST GATE: 0 passed — commit allowed."
    exit 0
fi

# Run the full test suite
echo "PRE-COMMIT TEST GATE: Running plugin tests before commit..."

PYTHON="${PYTHON:-python3.11}"
if ! command -v "$PYTHON" &>/dev/null; then
    PYTHON="python3"
fi

# Run BDD tests + script tests
RESULT=$($PYTHON -m pytest "$TESTS_DIR/step_defs/" "$TESTS_DIR/test_skill_behavior.py" "$TESTS_DIR/test_drift_detect.py" "$TESTS_DIR/test_write_feedback.py" "$TESTS_DIR/test_dogfood_fix.py" -q --no-header --tb=line 2>&1 || true)

PASSED=$(echo "$RESULT" | grep -oE '[0-9]+ passed' | head -1 || echo "")
FAILED=$(echo "$RESULT" | grep -oE '[0-9]+ failed' | head -1 || echo "")

if [[ -n "$FAILED" ]]; then
    cat <<MSG

PRE-COMMIT TEST GATE: BLOCKED
$FAILED — fix before committing.

Failures:
$(echo "$RESULT" | grep "FAILED")

Run full test output:
  cd plugins/anr/tests && $PYTHON -m pytest step_defs/ test_skill_behavior.py test_drift_detect.py test_write_feedback.py test_dogfood_fix.py -v

MSG
    exit 1
fi

echo "PRE-COMMIT TEST GATE: $PASSED — commit allowed."
exit 0
