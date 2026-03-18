#!/usr/bin/env bash
# sync-latest.sh — Switch to master and pull latest code across all repos
#
# Usage:
#   scripts/sync-latest.sh                    # Auto-detect repo type, sync all
#   scripts/sync-latest.sh --dry-run          # Show what would happen
#   scripts/sync-latest.sh --repo <path>      # Sync a specific sub-repo only
#
# What it does:
#   1. Detect repo structure (monorepo with sub-repos, single repo, flat repo)
#   2. For each repo: stash or commit uncommitted changes (so nothing is lost)
#   3. Checkout master branch
#   4. Pull latest code from origin
#   5. Report status
#
# Exit codes:
#   0 — all repos synced successfully
#   1 — one or more repos failed to sync

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# ── Defaults ──────────────────────────────────────────────
DRY_RUN=false
SPECIFIC_REPO=""
MAIN_BRANCH="master"

# ── Parse arguments ───────────────────────────────────────
usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

Options:
  --dry-run          Show what would happen without making changes
  --repo <path>      Sync only a specific sub-repo (relative to workspace root)
  --branch <name>    Main branch name (default: master)
  -h, --help         Show this help

Examples:
  $0                                          # Sync everything
  $0 --dry-run                                # Preview what would happen
  $0 --repo backend-services/my-svc           # Sync one sub-repo
  $0 --branch main                            # Use 'main' instead of 'master'
EOF
    exit 0
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --repo)
            SPECIFIC_REPO="$2"
            shift 2
            ;;
        --branch)
            MAIN_BRANCH="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage
            ;;
    esac
done

# ── Helpers ───────────────────────────────────────────────

# Save uncommitted changes: stash if dirty, report what was done
# Returns: "stashed", "clean", or "error"
save_uncommitted() {
    local repo_path="$1"
    local status
    status="$(cd "$repo_path" && git status --porcelain 2>/dev/null || true)"

    if [[ -z "$status" ]]; then
        echo "clean"
        return 0
    fi

    if [[ "$DRY_RUN" == true ]]; then
        echo "would-stash"
        return 0
    fi

    # Stash everything including untracked files
    if (cd "$repo_path" && git stash push -u -m "sync-latest: auto-stash before switching to $MAIN_BRANCH" 2>/dev/null); then
        echo "stashed"
    else
        echo "error"
    fi
}

# Checkout master and pull latest
# Returns: "synced", "already-on-master", or "error"
sync_repo() {
    local repo_path="$1"
    local repo_label="$2"
    local current_branch
    current_branch="$(cd "$repo_path" && git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")"

    echo "  Current branch: $current_branch"

    # Step 1: Save uncommitted changes
    local save_result
    save_result="$(save_uncommitted "$repo_path")"

    case "$save_result" in
        clean)
            echo "  Working tree: clean"
            ;;
        stashed)
            echo "  Working tree: stashed uncommitted changes"
            ;;
        would-stash)
            echo "  Working tree: has uncommitted changes (would stash)"
            ;;
        error)
            echo "  ERROR: failed to stash uncommitted changes"
            return 1
            ;;
    esac

    if [[ "$DRY_RUN" == true ]]; then
        if [[ "$current_branch" == "$MAIN_BRANCH" ]]; then
            echo "  DRY RUN: would pull latest on $MAIN_BRANCH"
        else
            echo "  DRY RUN: would checkout $MAIN_BRANCH and pull latest"
        fi
        return 0
    fi

    # Step 2: Checkout master
    if [[ "$current_branch" != "$MAIN_BRANCH" ]]; then
        if ! (cd "$repo_path" && git checkout "$MAIN_BRANCH" 2>/dev/null); then
            echo "  ERROR: failed to checkout $MAIN_BRANCH"
            return 1
        fi
        echo "  Switched to: $MAIN_BRANCH"
    else
        echo "  Already on: $MAIN_BRANCH"
    fi

    # Step 3: Pull latest
    if (cd "$repo_path" && git pull origin "$MAIN_BRANCH" 2>/dev/null); then
        echo "  Pull: success"
    else
        # Try fetch + reset if pull fails (e.g., diverged history)
        echo "  Pull failed, trying fetch + reset..."
        if (cd "$repo_path" && git fetch origin "$MAIN_BRANCH" 2>/dev/null && git reset --hard "origin/$MAIN_BRANCH" 2>/dev/null); then
            echo "  Fetch + reset: success"
        else
            echo "  ERROR: failed to pull latest from origin/$MAIN_BRANCH"
            return 1
        fi
    fi

    return 0
}

# Detect repo structure
# Returns: "monorepo", "single", or "flat"
detect_repo_type() {
    local root="$1"

    # Check for repo-manifest.yaml (monorepo signal)
    if [[ -f "$root/repo-manifest.yaml" ]]; then
        echo "monorepo"
        return 0
    fi

    # Check for nested .git directories (monorepo without manifest)
    local sub_git_count
    sub_git_count="$(find "$root" -maxdepth 4 -name ".git" -type d 2>/dev/null | grep -v "^$root/.git$" | wc -l | tr -d ' ')"

    if [[ "$sub_git_count" -gt 0 ]]; then
        echo "monorepo"
        return 0
    fi

    # Check if root itself is a git repo
    if [[ -d "$root/.git" ]]; then
        # Check for src/ or lib/ (structured single repo) vs flat
        if [[ -d "$root/src" || -d "$root/lib" || -d "$root/app" ]]; then
            echo "single"
        else
            echo "flat"
        fi
        return 0
    fi

    echo "unknown"
}

# Find all sub-repos in a monorepo
find_sub_repos() {
    local root="$1"

    find "$root" -maxdepth 4 -name ".git" -type d 2>/dev/null | while read -r git_dir; do
        local repo_dir
        repo_dir="$(dirname "$git_dir")"

        # Skip the workspace root itself
        if [[ "$repo_dir" == "$root" ]]; then
            continue
        fi

        echo "$repo_dir"
    done | sort
}

# ── Main ──────────────────────────────────────────────────

echo "================================================================"
echo "SYNC LATEST CODE"
echo "================================================================"
echo "Workspace: $WORKSPACE_ROOT"
echo "Main branch: $MAIN_BRANCH"
echo "Dry run: $DRY_RUN"

# Detect repo type
REPO_TYPE="$(detect_repo_type "$WORKSPACE_ROOT")"
echo "Repo type: $REPO_TYPE"
echo "================================================================"
echo ""

success_count=0
fail_count=0
stash_count=0

# If specific repo requested, only sync that one
if [[ -n "$SPECIFIC_REPO" ]]; then
    repo_path="$WORKSPACE_ROOT/$SPECIFIC_REPO"
    if [[ ! -d "$repo_path/.git" ]]; then
        echo "ERROR: no git repo found at $repo_path" >&2
        exit 1
    fi
    echo "── $SPECIFIC_REPO ──"
    if sync_repo "$repo_path" "$SPECIFIC_REPO"; then
        ((success_count++))
    else
        ((fail_count++))
    fi
    echo ""
else
    case "$REPO_TYPE" in
        monorepo)
            # Sync workspace root first
            echo "── workspace (root) ──"
            if sync_repo "$WORKSPACE_ROOT" "workspace"; then
                ((success_count++))
            else
                ((fail_count++))
            fi
            echo ""

            # Sync all sub-repos
            while IFS= read -r repo_path; do
                local_label="${repo_path#$WORKSPACE_ROOT/}"
                echo "── $local_label ──"
                if sync_repo "$repo_path" "$local_label"; then
                    ((success_count++))
                else
                    ((fail_count++))
                fi
                echo ""
            done < <(find_sub_repos "$WORKSPACE_ROOT")
            ;;

        single|flat)
            # Just sync the single repo
            echo "── $(basename "$WORKSPACE_ROOT") ──"
            if sync_repo "$WORKSPACE_ROOT" "$(basename "$WORKSPACE_ROOT")"; then
                ((success_count++))
            else
                ((fail_count++))
            fi
            echo ""
            ;;

        *)
            echo "ERROR: could not detect repo type at $WORKSPACE_ROOT" >&2
            exit 1
            ;;
    esac
fi

# ── Summary ───────────────────────────────────────────────

echo "================================================================"
echo "SYNC COMPLETE"
echo "================================================================"
echo "Synced: $success_count"
echo "Failed: $fail_count"

if [[ "$fail_count" -gt 0 ]]; then
    echo "STATUS: PARTIAL — some repos failed to sync"
    exit 1
else
    echo "STATUS: OK — all repos on latest $MAIN_BRANCH"
    exit 0
fi
