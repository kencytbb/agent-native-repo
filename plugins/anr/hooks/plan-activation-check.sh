#!/usr/bin/env bash
# plan-activation-check.sh — Enforce plan activation copy to docs/exec-plans/active/
#
# Fires on: PostToolUse (after Skill runs ralph-wiggum-loop or execute-plan-phase)
#           PostToolUse (after Write/Edit to detect if the copy was made)
#
# The ralph-wiggum-loop Plan Activation step requires:
# 1. Input doc is copied to docs/exec-plans/active/<slug>.md
# 2. Original stays in place (design record)
# 3. Copy has a back-link to the original
#
# This hook checks that the copy actually happened.
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

EVENT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps(d.get('tool_input',{})))" 2>/dev/null || echo "{}")"

# --- Helper: find source docs that should have been activated ---
# Looks in docs/design-docs/ for shaping/breadboard docs not yet in exec-plans/active/
find_unactivated_sources() {
    if [[ ! -d "docs/design-docs" ]]; then
        return
    fi
    while IFS= read -r -d '' f; do
        local basename
        basename="$(basename "$f")"
        # Strip common suffixes to get slug
        local slug
        slug="$(echo "$basename" | sed -E 's/-(shaping|breadboard|design)\.md$/.md/')"
        # Check if a corresponding file exists in exec-plans/active/
        if [[ ! -f "docs/exec-plans/active/$slug" && ! -f "docs/exec-plans/active/$basename" ]]; then
            echo "$f"
        fi
    done < <(find docs/design-docs -name "*.md" -print0 2>/dev/null)
}

# --- Helper: check if exec-plans/active/ has any files modified recently ---
active_plan_recently_created() {
    local minutes="${1:-10}"
    if [[ -d "docs/exec-plans/active" ]]; then
        find docs/exec-plans/active -name "*.md" -mmin "-${minutes}" -print -quit 2>/dev/null | grep -q .
    else
        return 1
    fi
}

# --- PostToolUse: after ralph-wiggum-loop or execute-plan-phase ---
if [[ "$EVENT" == "PostToolUse" && "$TOOL_NAME" == "Skill" ]]; then
    SKILL_NAME="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('skill_name',''))" 2>/dev/null || echo "")"

    if [[ "$SKILL_NAME" == "ralph-wiggum-loop" || "$SKILL_NAME" == "execute-plan-phase" ]]; then

        # Check if a plan path argument was provided (indicates plan-driven mode)
        SKILL_ARGS="$(echo "$TOOL_INPUT" | python3 -c "
import sys,json
d=json.load(sys.stdin)
# skill arguments could be in 'arguments', 'args', or the skill_name itself may contain the path
args = d.get('arguments','') or d.get('args','') or ''
print(args)
" 2>/dev/null || echo "")"

        # If args reference a file outside docs/exec-plans/active/, check the copy happened
        if [[ -n "$SKILL_ARGS" ]] && ! echo "$SKILL_ARGS" | grep -q "docs/exec-plans/active/"; then
            # The skill was invoked with a path NOT in exec-plans/active/
            # Check if the copy was made
            if ! active_plan_recently_created 10; then
                SOURCE_FILE="$(echo "$SKILL_ARGS" | grep -oE '[^ ]+\.md' | head -1)"
                cat <<MSG
PLAN ACTIVATION CHECK FAILED: You ran /$SKILL_NAME with a source document
that is NOT in docs/exec-plans/active/, and no plan was copied there.

Source: ${SOURCE_FILE:-<detected from arguments>}

ACTION REQUIRED (Plan Activation — Step A):
1. Copy the source document to docs/exec-plans/active/<slug>.md
   - Strip -shaping, -breadboard suffixes from the filename for the slug
2. Keep the original in place — it is the design record
3. Add a back-link at the top of the copy:
   > **Source**: [<original-filename>](../../<relative-path>)
4. Commit the copy:
   docs(exec-plans): activate <slug> from <source-folder>

The exec-plans/active/ directory is where the loop tracks progress.
Without the copy, phase checkboxes and decision logs have nowhere to go.
MSG
            fi

        elif [[ -z "$SKILL_ARGS" ]]; then
            # No args = standalone mode — no plan activation needed, but check
            # if there ARE design docs that probably should be activated
            UNACTIVATED="$(find_unactivated_sources)"
            if [[ -n "$UNACTIVATED" ]]; then
                DOC_COUNT="$(echo "$UNACTIVATED" | wc -l | tr -d ' ')"
                cat <<MSG
PLAN ACTIVATION HINT: You ran /$SKILL_NAME in standalone mode (no plan),
but there are $DOC_COUNT design doc(s) in docs/design-docs/ without a
corresponding plan in docs/exec-plans/active/:

$(echo "$UNACTIVATED" | sed 's/^/  - /')

If this task relates to one of these designs, consider running with the
plan path so progress is tracked:
  /$SKILL_NAME <path-to-design-doc>
MSG
            fi
        fi
    fi
fi

# --- PostToolUse: after Write/Edit — verify exec-plans/active/ copy has back-link ---
if [[ "$EVENT" == "PostToolUse" ]] && [[ "$TOOL_NAME" == "Write" || "$TOOL_NAME" == "Edit" ]]; then
    FILE_PATH="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('file_path',''))" 2>/dev/null || echo "")"

    # Only check files being written to docs/exec-plans/active/
    if echo "$FILE_PATH" | grep -q "docs/exec-plans/active/"; then
        if [[ -f "$FILE_PATH" ]]; then
            # Check for back-link in first 10 lines
            if ! head -10 "$FILE_PATH" | grep -q "Source.*\](" 2>/dev/null; then
                cat <<MSG
PLAN BACK-LINK MISSING: You wrote to $FILE_PATH
but it has no back-link to the original design document.

Add a back-link in the first few lines:
  > **Source**: [<original-filename>](../../design-docs/<original>.md)

This links the execution plan back to the design record for traceability.
MSG
            fi
        fi
    fi
fi

exit 0
