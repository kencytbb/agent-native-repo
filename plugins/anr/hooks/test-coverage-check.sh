#!/usr/bin/env bash
# test-coverage-check.sh — Warn when changed files lack tests
#
# Fires on: PostToolUse (Write/Edit) for plugin files
# Checks: does the changed file have a corresponding test?
# Non-blocking: warns but doesn't fail
#
# Coverage rules:
#   skills/<name>/SKILL.md    → tests/features/skill_<name>.feature
#   hooks/<name>.sh           → tests/features/ scenario that mentions the hook
#   scripts/self-evolve/*.py  → tests/test_<name>.py
#   commands/<name>.md        → (covered by skill_registration.feature)
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

EVENT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.dumps(json.load(sys.stdin).get('tool_input',{})))" 2>/dev/null || echo "{}")"

if [[ "$EVENT" != "PostToolUse" ]]; then
    exit 0
fi

if [[ "$TOOL_NAME" != "Write" && "$TOOL_NAME" != "Edit" ]]; then
    exit 0
fi

FILE_PATH="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")"

# Only trigger for plugin files
if ! echo "$FILE_PATH" | grep -qE "(^|/)plugins/anr/"; then
    exit 0
fi

# Skip test files, reports, caches
if echo "$FILE_PATH" | grep -qE "(tests/|reports/|__pycache__|\.pyc$)"; then
    exit 0
fi

# Find the plugin root
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_ROOT="$(dirname "$SCRIPT_DIR")"
TESTS_DIR="$PLUGIN_ROOT/tests"

# Determine what kind of file was changed and what test it needs
MISSING=""

# Case 1: SKILL.md changed → needs skill_<name>.feature
if echo "$FILE_PATH" | grep -qE "skills/[^/]+/SKILL.md$"; then
    SKILL_NAME=$(echo "$FILE_PATH" | grep -oE "skills/[^/]+" | sed 's|skills/||')
    FEATURE_NAME=$(echo "$SKILL_NAME" | sed 's/-/_/g')
    FEATURE_FILE="$TESTS_DIR/features/skill_${FEATURE_NAME}.feature"
    if [[ ! -f "$FEATURE_FILE" ]]; then
        MISSING="skills/$SKILL_NAME/SKILL.md → tests/features/skill_${FEATURE_NAME}.feature"
    fi
fi

# Case 2: Hook script changed → needs a .feature scenario
if echo "$FILE_PATH" | grep -qE "hooks/[^/]+\.sh$"; then
    HOOK_NAME=$(basename "$FILE_PATH" .sh)
    FEATURE_NAME=$(echo "$HOOK_NAME" | sed 's/-/_/g')
    FEATURE_FILE="$TESTS_DIR/features/${FEATURE_NAME}.feature"
    SKILL_FEATURE="$TESTS_DIR/features/skill_${FEATURE_NAME}.feature"
    if [[ ! -f "$FEATURE_FILE" && ! -f "$SKILL_FEATURE" ]]; then
        # Also check if any .feature file mentions this hook
        if ! grep -rl "$HOOK_NAME" "$TESTS_DIR/features/" >/dev/null 2>&1; then
            MISSING="hooks/$HOOK_NAME.sh → needs a .feature file or scenario"
        fi
    fi
fi

# Case 3: Script changed → needs test_<name>.py
if echo "$FILE_PATH" | grep -qE "scripts/[^/]+/[^/]+\.py$"; then
    SCRIPT_NAME=$(basename "$FILE_PATH" .py)
    SCRIPT_NAME_UNDER=$(echo "$SCRIPT_NAME" | sed 's/-/_/g')
    TEST_FILE="$TESTS_DIR/test_${SCRIPT_NAME_UNDER}.py"
    if [[ ! -f "$TEST_FILE" ]]; then
        MISSING="$(basename "$FILE_PATH") → tests/test_${SCRIPT_NAME_UNDER}.py"
    fi
fi

# Case 4: Command file changed → covered by skill_registration.feature (always exists)

if [[ -n "$MISSING" ]]; then
    cat <<MSG
TEST COVERAGE WARNING: No test found for changed file.

  Changed: $(basename "$FILE_PATH")
  Missing: $MISSING

Add a test before committing. The pre-commit gate will run all tests.
MSG
fi

exit 0
