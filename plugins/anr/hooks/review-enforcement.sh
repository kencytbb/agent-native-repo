#!/usr/bin/env bash
# review-enforcement.sh — Enforce self-review → agent-review after implementation
#
# Fires on:
#   PostToolUse (Skill) — after self-review, remind to run agent-review
#   PostToolUse (Write/Edit) — track code changes, remind to run self-review
#   Stop — block stop if reviews haven't been run
#
# Uses a state file (.claude/review-state.json) to track:
#   - code_edits_since_review: count of code file edits since last self-review
#   - self_review_passed: whether self-review has been run
#   - agent_review_passed: whether agent-review has been run
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

EVENT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps(d.get('tool_input',{})))" 2>/dev/null || echo "{}")"

STATE_FILE=".claude/review-state.json"

# --- State helpers ---
read_state() {
    if [[ -f "$STATE_FILE" ]]; then
        cat "$STATE_FILE"
    else
        echo '{"code_edits_since_review":0,"self_review_passed":false,"agent_review_passed":false}'
    fi
}

write_state() {
    mkdir -p "$(dirname "$STATE_FILE")"
    echo "$1" > "$STATE_FILE"
}

get_field() {
    echo "$1" | python3 -c "import sys,json; print(json.load(sys.stdin).get('$2','$3'))" 2>/dev/null || echo "$3"
}

update_state() {
    local state="$1"
    local field="$2"
    local value="$3"
    echo "$state" | python3 -c "
import sys,json
d=json.load(sys.stdin)
v='$value'
if v=='true': v=True
elif v=='false': v=False
elif v.isdigit(): v=int(v)
d['$field']=v
print(json.dumps(d))
" 2>/dev/null || echo "$state"
}

# --- Check if file is a code file (not docs/config) ---
is_code_file() {
    local f="$1"
    # Exclude docs, markdown, json config, yaml config
    if echo "$f" | grep -qiE '\.(md|txt|json|yaml|yml|toml|cfg|ini|lock)$'; then
        return 1
    fi
    # Exclude common non-code paths
    if echo "$f" | grep -qiE '(docs/|\.claude/|AGENTS\.md|CONTEXT\.md|ARCHITECTURE\.md|README)'; then
        return 1
    fi
    # Include common code extensions
    if echo "$f" | grep -qiE '\.(py|js|ts|tsx|jsx|java|kt|go|rb|rs|swift|sh|c|cpp|h|hpp|cs|scala|ex|exs|php|dart|vue|svelte)$'; then
        return 0
    fi
    # Include test files
    if echo "$f" | grep -qiE '(test_|_test\.|\.test\.|\.spec\.|_spec\.)'; then
        return 0
    fi
    return 1
}

STATE="$(read_state)"

# --- PostToolUse: Write or Edit (track code changes) ---
if [[ "$EVENT" == "PostToolUse" ]] && [[ "$TOOL_NAME" == "Write" || "$TOOL_NAME" == "Edit" ]]; then
    FILE_PATH="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")"

    if is_code_file "$FILE_PATH"; then
        EDIT_COUNT="$(get_field "$STATE" "code_edits_since_review" "0")"
        NEW_COUNT=$((EDIT_COUNT + 1))
        STATE="$(update_state "$STATE" "code_edits_since_review" "$NEW_COUNT")"
        # Reset review flags since code changed after review
        STATE="$(update_state "$STATE" "self_review_passed" "false")"
        STATE="$(update_state "$STATE" "agent_review_passed" "false")"
        write_state "$STATE"

        # Nudge after 5+ code edits without self-review
        if [[ $NEW_COUNT -ge 5 ]]; then
            cat <<MSG
REVIEW REMINDER: You have made $NEW_COUNT code file edits without running
self-review. Consider running /anr:self-review to check quality before
committing.

Quality gate order: implementation → /anr:self-review → /anr:agent-review
MSG
        fi
    fi
fi

# --- PostToolUse: Skill (track review completions) ---
if [[ "$EVENT" == "PostToolUse" && "$TOOL_NAME" == "Skill" ]]; then
    SKILL_NAME="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('skill_name',''))" 2>/dev/null || echo "")"

    # After self-review completes → mark passed, remind agent-review
    if [[ "$SKILL_NAME" == "self-review" ]]; then
        STATE="$(update_state "$STATE" "self_review_passed" "true")"
        STATE="$(update_state "$STATE" "code_edits_since_review" "0")"
        write_state "$STATE"

        AGENT_REVIEW_PASSED="$(get_field "$STATE" "agent_review_passed" "false")"
        if [[ "$AGENT_REVIEW_PASSED" != "True" && "$AGENT_REVIEW_PASSED" != "true" ]]; then
            cat <<'MSG'
SELF-REVIEW COMPLETE. Next step: run /anr:agent-review

The quality gate order is:
  1. /anr:self-review  ← DONE
  2. /anr:agent-review ← RUN THIS NOW

Agent review checks architectural invariants, domain boundaries, test
quality, and business logic consistency that self-review does not cover.
MSG
        fi
    fi

    # After agent-review completes → mark passed
    if [[ "$SKILL_NAME" == "agent-review" ]]; then
        SELF_REVIEW_PASSED="$(get_field "$STATE" "self_review_passed" "false")"

        if [[ "$SELF_REVIEW_PASSED" != "True" && "$SELF_REVIEW_PASSED" != "true" ]]; then
            cat <<'MSG'
REVIEW ORDER WARNING: /anr:agent-review was run BEFORE /anr:self-review.

The correct order is:
  1. /anr:self-review  ← Run this FIRST (lint, tests, coverage)
  2. /anr:agent-review ← Then this (architecture, domain boundaries)

Self-review catches basic issues (failing tests, lint errors, missing
coverage) that would waste agent-review's time. Run /anr:self-review first,
then re-run /anr:agent-review.
MSG
        else
            STATE="$(update_state "$STATE" "agent_review_passed" "true")"
            write_state "$STATE"
        fi
    fi

    # After ralph-wiggum-loop or TDD → reset state (loop manages its own gates)
    if [[ "$SKILL_NAME" == "ralph-wiggum-loop" ]]; then
        write_state '{"code_edits_since_review":0,"self_review_passed":false,"agent_review_passed":false}'
    fi
fi

# --- Stop: warn if reviews haven't been run ---
if [[ "$EVENT" == "Stop" ]]; then
    EDIT_COUNT="$(get_field "$STATE" "code_edits_since_review" "0")"
    SELF_PASSED="$(get_field "$STATE" "self_review_passed" "false")"
    AGENT_PASSED="$(get_field "$STATE" "agent_review_passed" "false")"

    WARNINGS=""

    if [[ $EDIT_COUNT -gt 0 && "$SELF_PASSED" != "True" && "$SELF_PASSED" != "true" ]]; then
        WARNINGS="${WARNINGS}
- /anr:self-review has NOT been run ($EDIT_COUNT code edits since last review)"
    fi

    if [[ "$SELF_PASSED" == "True" || "$SELF_PASSED" == "true" ]] && \
       [[ "$AGENT_PASSED" != "True" && "$AGENT_PASSED" != "true" ]]; then
        WARNINGS="${WARNINGS}
- /anr:agent-review has NOT been run (self-review passed but agent-review skipped)"
    fi

    if [[ -n "$WARNINGS" ]]; then
        cat <<MSG
REVIEW GATE WARNING: Session ending with incomplete review chain.
$WARNINGS

The quality gate order is: implementation → /anr:self-review → /anr:agent-review

Consider running the missing reviews before ending the session.
MSG
    fi
fi

exit 0
