#!/usr/bin/env bash
# plugin-test-guard.sh — Run plugin tests after editing plugin files
#
# Fires on: PostToolUse (Write/Edit) when the file is inside plugins/anr/
# Skips: test files themselves, reports, __pycache__
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

EVENT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; print(json.dumps(d:=json.load(sys.stdin).get('tool_input',{})))" 2>/dev/null || echo "{}")"

if [[ "$EVENT" != "PostToolUse" ]]; then
    exit 0
fi

if [[ "$TOOL_NAME" != "Write" && "$TOOL_NAME" != "Edit" ]]; then
    exit 0
fi

FILE_PATH="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")"

# Only trigger for plugin source files (not tests, reports, caches)
if ! echo "$FILE_PATH" | grep -q "plugins/anr/"; then
    exit 0
fi

if echo "$FILE_PATH" | grep -qE "(tests/|reports/|__pycache__|\.pyc$)"; then
    exit 0
fi

# Find the tests directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TESTS_DIR="$(dirname "$SCRIPT_DIR")/tests"

if [[ ! -d "$TESTS_DIR" ]]; then
    exit 0
fi

# Run quick structural tests (fast, <2s)
RESULT=$(cd "$TESTS_DIR" && python3 -m pytest test_plugin_structure.py -q --no-header --tb=no 2>&1 || true)
FAILED=$(echo "$RESULT" | grep -oE '[0-9]+ failed' | head -1 || echo "")

if [[ -n "$FAILED" ]]; then
    cat <<MSG
PLUGIN TEST GUARD: Structural tests detected issues after editing $FILE_PATH

$FAILED

Run 'cd plugins/anr && make test' for full details.
MSG
fi

exit 0
