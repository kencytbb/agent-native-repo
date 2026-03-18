#!/usr/bin/env bash
# skill-change-nudge.sh — Remind to run self-evolve after skill changes
#
# Fires on: PostToolUse (Write/Edit) when the file is inside skills/
# Non-blocking: just outputs a reminder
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

# Only trigger for skill files (SKILL.md or files inside skills/ directories)
# Match both absolute (/path/to/skills/) and relative (skills/) paths
if ! echo "$FILE_PATH" | grep -qE "(^|/)skills/"; then
    exit 0
fi

# Skip test files
if echo "$FILE_PATH" | grep -qE "(tests/|__pycache__)"; then
    exit 0
fi

echo "ANR skill changed. Run /anr:self-evolve to check spec alignment."

exit 0
