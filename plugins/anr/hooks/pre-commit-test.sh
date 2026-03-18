#!/usr/bin/env bash
# pre-commit-test.sh — Run ANR plugin tests before committing
#
# Install: From repo root, run:
#   ln -sf ../../plugins/anr/hooks/pre-commit-test.sh .git/hooks/pre-commit
#
# Or add to an existing pre-commit hook:
#   plugins/anr/hooks/pre-commit-test.sh

set -eo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
PLUGIN_DIR="$REPO_ROOT/plugins/anr"
TESTS_DIR="$PLUGIN_DIR/tests"

# Only run if plugin files were changed
CHANGED_FILES="$(git diff --cached --name-only)"
PLUGIN_CHANGED=$(echo "$CHANGED_FILES" | grep -c "^plugins/anr/" || true)

if [[ "$PLUGIN_CHANGED" -eq 0 ]]; then
    exit 0
fi

echo "=== ANR plugin files changed — running tests ==="

cd "$TESTS_DIR"

# Run quick tests (hooks + structure, skip BDD for speed)
if python3 -m pytest test_hooks_*.py test_plugin_structure.py test_skill_behavior.py -q --no-header --tb=line 2>&1; then
    echo "=== ANR plugin tests passed ==="
else
    echo ""
    echo "=== ANR plugin tests FAILED — commit blocked ==="
    echo "Run 'cd plugins/anr && make test' for full details"
    echo ""
    exit 1
fi
