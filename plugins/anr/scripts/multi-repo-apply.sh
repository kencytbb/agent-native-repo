#!/usr/bin/env bash
# multi-repo-apply.sh — Create feature branches across multiple sub-repos
#
# Usage:
#   scripts/multi-repo-apply.sh --branch feat/DATA-1234-desc --repos "backend-services/tc-mx-growth-svc data-platform/tc-mx-growth-dbc-master"
#
# What it does:
#   For each repo listed in --repos:
#     1. cd into the sub-repo directory
#     2. Create and checkout the feature branch (from current HEAD)
#     3. Report status
#
# This script only creates branches. You still need to:
#   - Stage and commit files in each sub-repo separately
#   - Push each branch when ready

set -euo pipefail

WORKSPACE_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

usage() {
    cat <<EOF
Usage: $0 --branch <branch-name> --repos "<domain/repo1> <domain/repo2> ..."

Options:
  --branch    Branch name to create in each sub-repo (required)
  --repos     Space-separated list of sub-repo paths relative to workspace root (required)
  --dry-run   Show what would happen without making changes

Examples:
  $0 --branch feat/DATA-1234-structured-logging --repos "backend-services/tc-mx-growth-svc"
  $0 --branch fix/DATA-5678-missing-field --repos "backend-services/tc-mx-growth-svc data-platform/tc-mx-growth-dbc-master"
EOF
    exit 1
}

# Parse arguments
BRANCH=""
REPOS=""
DRY_RUN=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --branch)
            BRANCH="$2"
            shift 2
            ;;
        --repos)
            REPOS="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            echo "Unknown option: $1" >&2
            usage
            ;;
    esac
done

if [[ -z "$BRANCH" || -z "$REPOS" ]]; then
    echo "Error: --branch and --repos are required" >&2
    usage
fi

# ── Process each repo ──────────────────────────────────────

echo "================================================================"
echo "Multi-repo branch creation"
echo "================================================================"
echo "Branch: $BRANCH"
echo "Repos:  $REPOS"
echo "Dry run: $DRY_RUN"
echo "================================================================"
echo ""

success_count=0
fail_count=0

for repo in $REPOS; do
    repo_path="$WORKSPACE_ROOT/$repo"

    echo "── $repo ──"

    # Validate sub-repo exists and has .git
    if [[ ! -d "$repo_path/.git" ]]; then
        echo "  SKIP: no .git found at $repo_path"
        ((fail_count++))
        echo ""
        continue
    fi

    if [[ "$DRY_RUN" == true ]]; then
        echo "  DRY RUN: would create branch '$BRANCH' in $repo"
        echo ""
        continue
    fi

    # Create and checkout branch
    if (cd "$repo_path" && git checkout -b "$BRANCH" 2>/dev/null); then
        echo "  OK: created and checked out '$BRANCH'"
        ((success_count++))
    elif (cd "$repo_path" && git checkout "$BRANCH" 2>/dev/null); then
        echo "  OK: branch '$BRANCH' already exists, checked out"
        ((success_count++))
    else
        echo "  FAIL: could not create or checkout '$BRANCH'"
        ((fail_count++))
    fi

    # Show current status
    local_status="$(cd "$repo_path" && git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    echo "  Status: $local_status uncommitted file(s)"
    echo ""
done

echo "================================================================"
echo "Done: $success_count succeeded, $fail_count failed"
echo "================================================================"
echo ""
echo "Next steps:"
echo "  1. Stage and commit files in each sub-repo separately"
echo "  2. Push each branch: cd <repo> && git push origin $BRANCH"
