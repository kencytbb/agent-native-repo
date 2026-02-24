#!/usr/bin/env bash
set -euo pipefail

# Detects which sub-repos have changed relative to a base branch.
# Outputs one sub-repo path per line (e.g., "backend-services/tc-mx-growth-crs").
#
# Usage:
#   ./detect-changed-repos.sh [base-branch]
#   base-branch defaults to "master"

BASE_BRANCH="${1:-master}"

DOMAINS="backend-services regional-services analytics-pipeline data-platform mobile-sdks infrastructure observability"

changed_files=$(git diff --name-only "${BASE_BRANCH}"...HEAD 2>/dev/null || git diff --name-only "${BASE_BRANCH}" HEAD)

for file in $changed_files; do
  for domain in $DOMAINS; do
    if echo "$file" | grep -q "^${domain}/"; then
      echo "$file" | cut -d'/' -f1-2
      break
    fi
  done
done | sort -u
