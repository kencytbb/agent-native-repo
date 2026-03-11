#!/usr/bin/env bash
# shaping-persistence-check.sh — Hook to enforce shaping + breadboarding persistence
#
# Fires on: PostToolUse (after Skill tool invokes shaping or breadboarding)
#           UserPromptSubmit (when user challenges/iterates on shaping)
#
# Ensures:
# 1. Shaping sessions always produce/update a saved document
# 2. Breadboarding output is written INTO the associated shaping document
# 3. Challenges and iterations are persisted, not just discussed
#
# Input: JSON on stdin from Claude Code hook system

set -eo pipefail

INPUT="$(cat)"

# Extract the event type and context
EVENT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('event',''))" 2>/dev/null || echo "")"
TOOL_NAME="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")"
TOOL_INPUT="$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps(d.get('tool_input',{})))" 2>/dev/null || echo "{}")"

# --- Helper: find shaping docs ---
find_shaping_docs() {
    # Look for files with shaping: true frontmatter in docs/design-docs/ and docs/exec-plans/
    for dir in docs/design-docs docs/exec-plans/active; do
        if [[ -d "$dir" ]]; then
            while IFS= read -r -d '' f; do
                if head -20 "$f" | grep -q "shaping:.*true" 2>/dev/null; then
                    echo "$f"
                fi
            done < <(find "$dir" -name "*.md" -print0 2>/dev/null)
        fi
    done
}

# --- Helper: check if any shaping doc was modified in last N minutes ---
shaping_doc_recently_modified() {
    local minutes="${1:-5}"
    local found=false
    while IFS= read -r doc; do
        if [[ -n "$doc" ]] && find "$doc" -mmin "-${minutes}" -print -quit 2>/dev/null | grep -q .; then
            found=true
            break
        fi
    done < <(find_shaping_docs)
    $found
}

# --- PostToolUse: after Skill tool runs shaping ---
if [[ "$EVENT" == "PostToolUse" && "$TOOL_NAME" == "Skill" ]]; then
    SKILL_NAME="$(echo "$TOOL_INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('skill_name',''))" 2>/dev/null || echo "")"

    if [[ "$SKILL_NAME" == "shaping" ]]; then
        # Check if a shaping doc exists and was recently modified
        if ! shaping_doc_recently_modified 10; then
            cat <<'MSG'
SHAPING PERSISTENCE WARNING: You just ran /shaping but no shaping document
with `shaping: true` frontmatter was written or updated in the last 10 minutes.

ACTION REQUIRED:
1. Save the shaping output to docs/design-docs/<feature>-shaping.md
2. Include `shaping: true` in the YAML frontmatter
3. Ensure R (requirements), S (shapes), and fit checks are all captured

A shaping session without a saved document is lost work.
MSG
        fi
    fi

    # --- PostToolUse: after breadboarding skill ---
    if [[ "$SKILL_NAME" == "breadboarding" || "$SKILL_NAME" == "breadboard-reflection" ]]; then
        EXISTING_DOCS="$(find_shaping_docs)"

        if [[ -n "$EXISTING_DOCS" ]]; then
            # Shaping doc exists — breadboard output MUST go into it
            if ! shaping_doc_recently_modified 10; then
                cat <<MSG
BREADBOARDING PERSISTENCE REQUIRED: You just ran /$SKILL_NAME but the
shaping document was NOT updated.

Breadboarding output MUST be written into the associated shaping document,
not left as standalone conversation output.

Shaping doc(s) found:
$(echo "$EXISTING_DOCS" | sed 's/^/  - /')

ACTION REQUIRED:
1. Add/update the breadboard section in the shaping document above
2. Include: UI Affordances table, Code Affordances table, Wiring
3. If this changes the shape's parts or fit check, update those too
4. Multi-level consistency: shaping doc -> slices doc -> slice plans

The breadboard is part of the shape — it belongs in the shaping document.
MSG
            fi
        else
            # No shaping doc exists — breadboarding without context
            cat <<'MSG'
BREADBOARDING WITHOUT SHAPING DOC: You ran /breadboarding but no shaping
document with `shaping: true` frontmatter exists.

Breadboarding output needs a home. Either:

A) If this is part of a shaping session:
   1. Create docs/design-docs/<feature>-shaping.md with `shaping: true` frontmatter
   2. Include R (requirements), selected shape, AND the breadboard in that file

B) If mapping an existing system (no shaping involved):
   1. Save to docs/design-docs/<system>-breadboard.md
   2. This is acceptable as a standalone document

Breadboard tables left only in conversation are lost work.
MSG
        fi
    fi
fi

# --- UserPromptSubmit: detect shaping iteration / challenges ---
if [[ "$EVENT" == "UserPromptSubmit" ]]; then
    USER_MSG="$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('message','').lower())" 2>/dev/null || echo "")"

    # Detect shaping-related keywords that indicate iteration or challenge
    SHAPING_KEYWORDS="requirement|shape |shapes|fit check|breadboard|R[0-9]|slice|shaping"
    CHALLENGE_KEYWORDS="disagree|wrong|change|update|actually|instead|what about|but |no,|remove|drop|add.*requirement|new requirement|challenge|push.?back|reconsider"

    IS_SHAPING=false
    IS_CHALLENGE=false

    if echo "$USER_MSG" | grep -qiE "$SHAPING_KEYWORDS"; then
        IS_SHAPING=true
    fi

    if echo "$USER_MSG" | grep -qiE "$CHALLENGE_KEYWORDS"; then
        IS_CHALLENGE=true
    fi

    # If user is challenging during what looks like a shaping session
    if $IS_SHAPING && $IS_CHALLENGE; then
        # Check if there's an existing shaping doc
        EXISTING_DOCS="$(find_shaping_docs)"
        if [[ -n "$EXISTING_DOCS" ]]; then
            cat <<'MSG'
SHAPING UPDATE REMINDER: The user is challenging or iterating on shaping.
After resolving the discussion:

1. UPDATE the shaping document with the agreed changes
2. If requirements changed: update R table, re-run fit check, update all affected levels
3. If shapes changed: update S table, re-run fit check
4. Multi-level consistency: changes ripple up AND down the document hierarchy

Do NOT just discuss the changes — persist them to the file.
MSG
        elif $IS_SHAPING; then
            cat <<'MSG'
SHAPING SESSION DETECTED: This looks like a shaping discussion but no shaping
document exists yet (no files with `shaping: true` frontmatter found).

After the first meaningful exchange of requirements or shapes:
1. Create docs/design-docs/<feature>-shaping.md with `shaping: true` frontmatter
2. Capture all R's, S's, and fit checks discussed so far
3. Continue updating the file as the conversation evolves
MSG
        fi
    fi

    # Even without challenge keywords, if shaping keywords appear and
    # there's an existing doc that hasn't been updated recently, nudge
    if $IS_SHAPING && ! $IS_CHALLENGE; then
        EXISTING_DOCS="$(find_shaping_docs)"
        if [[ -n "$EXISTING_DOCS" ]] && ! shaping_doc_recently_modified 15; then
            cat <<'MSG'
SHAPING STALENESS CHECK: Shaping documents exist but haven't been updated in
the last 15 minutes. If the current conversation is modifying requirements,
shapes, or fit checks, remember to persist changes to the shaping document.
MSG
        fi
    fi
fi

exit 0
