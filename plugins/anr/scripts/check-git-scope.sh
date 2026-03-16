#!/usr/bin/env bash
# check-git-scope.sh — Identify which git scope a file belongs to
#
# Usage:
#   scripts/check-git-scope.sh <file-path>         → prints scope for one file
#   scripts/check-git-scope.sh --list-dirty         → lists all scopes with uncommitted changes
#
# Output format:
#   workspace                          — file belongs to growth-stack root git
#   subrepo:<domain>/<repo-name>       — file belongs to a sub-repo with its own .git

set -euo pipefail

WORKSPACE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Find the git repo that owns a given file path
get_scope() {
    local file_path="$1"

    # Resolve to absolute path
    if [[ ! "$file_path" = /* ]]; then
        file_path="$WORKSPACE_ROOT/$file_path"
    fi

    # Walk up from file's directory to find the nearest .git
    local dir
    if [[ -f "$file_path" ]]; then
        dir="$(dirname "$file_path")"
    elif [[ -d "$file_path" ]]; then
        dir="$file_path"
    else
        echo "error: path not found: $file_path" >&2
        return 1
    fi

    while [[ "$dir" != "/" ]]; do
        if [[ -d "$dir/.git" ]]; then
            if [[ "$dir" == "$WORKSPACE_ROOT" ]]; then
                echo "workspace"
            else
                # Strip workspace root to get relative path like domain/repo-name
                local relative="${dir#$WORKSPACE_ROOT/}"
                echo "subrepo:$relative"
            fi
            return 0
        fi
        dir="$(dirname "$dir")"
    done

    echo "error: no git scope found for $file_path" >&2
    return 1
}

# List all sub-repos (and workspace) that have uncommitted changes
list_dirty() {
    local found_dirty=false

    # Check workspace root
    local ws_status
    ws_status="$(cd "$WORKSPACE_ROOT" && git status --porcelain 2>/dev/null || true)"
    if [[ -n "$ws_status" ]]; then
        echo "workspace"
        found_dirty=true
    fi

    # Check each sub-repo
    while IFS= read -r git_dir; do
        local repo_dir
        repo_dir="$(dirname "$git_dir")"

        # Skip the workspace root .git (already checked)
        if [[ "$repo_dir" == "$WORKSPACE_ROOT" ]]; then
            continue
        fi

        local status
        status="$(cd "$repo_dir" && git status --porcelain 2>/dev/null || true)"
        if [[ -n "$status" ]]; then
            local relative="${repo_dir#$WORKSPACE_ROOT/}"
            echo "subrepo:$relative"
            found_dirty=true
        fi
    done < <(find "$WORKSPACE_ROOT" -maxdepth 4 -name ".git" -type d 2>/dev/null | sort)

    if [[ "$found_dirty" == false ]]; then
        echo "clean: no uncommitted changes found"
    fi
}

# ── Main ──────────────────────────────────────────────────

if [[ $# -eq 0 ]]; then
    echo "Usage:"
    echo "  $0 <file-path>      — show scope for a file"
    echo "  $0 --list-dirty     — list all scopes with uncommitted changes"
    exit 1
fi

case "$1" in
    --list-dirty)
        list_dirty
        ;;
    *)
        get_scope "$1"
        ;;
esac
