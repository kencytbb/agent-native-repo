#!/usr/bin/env bash
set -euo pipefail

# Runs lint + test checks for a single sub-repo.
# Detects repo type and runs the appropriate checks.
# If the sub-repo has a Makefile with lint/test targets, delegates to it.
#
# Usage:
#   ./run-service-checks.sh <sub-repo-path> [--warn-only]
#
# Exit codes:
#   0 = all checks passed (or warn-only mode)
#   1 = blocking check failed

SUB_REPO="${1:?Usage: run-service-checks.sh <sub-repo-path> [--warn-only]}"
WARN_ONLY="${2:-}"
REPO_ROOT="$(git rev-parse --show-toplevel)"
REPO_PATH="${REPO_ROOT}/${SUB_REPO}"

if [ ! -d "$REPO_PATH" ]; then
  echo "ERROR: Sub-repo not found: $REPO_PATH"
  exit 1
fi

exit_code=0

run_check() {
  local description="$1"
  local blocking="$2"
  shift 2

  echo "--- Running: ${description}"
  if "$@"; then
    echo "    PASS: ${description}"
  else
    if [ "$blocking" = "blocking" ] && [ "$WARN_ONLY" != "--warn-only" ]; then
      echo "    FAIL (blocking): ${description}"
      exit_code=1
    else
      echo "    WARN: ${description}"
    fi
  fi
}

# Detect repo type
detect_type() {
  local path="$1"

  # Check for Python indicators
  if [ -f "${path}/requirements.txt" ] || [ -f "${path}/Pipfile" ] || [ -f "${path}/pyproject.toml" ]; then
    # Has tests? -> python-service, else python-lib or python-minimal
    if [ -d "${path}/tests" ] || [ -d "${path}/src/tests" ]; then
      echo "python-service"
    else
      echo "python-minimal"
    fi
    return
  fi

  # Check for Node.js
  if [ -f "${path}/package.json" ] && [ ! -f "${path}/requirements.txt" ]; then
    echo "nodejs"
    return
  fi

  # Check for Kotlin/Swift (mobile)
  if [ -f "${path}/build.gradle.kts" ] || [ -f "${path}/build.gradle" ]; then
    echo "kotlin"
    return
  fi
  if [ -f "${path}/Package.swift" ] || ls "${path}"/*.podspec >/dev/null 2>&1; then
    echo "swift"
    return
  fi

  # Check for config repos
  if ls "${path}"/package-configuration-*.json >/dev/null 2>&1; then
    echo "json-config"
    return
  fi
  if [ -f "${path}/package.yaml" ] || [ -f "${path}/product-config.yaml" ] || [ -f "${path}/toolkit-config.yaml" ]; then
    echo "yaml-config"
    return
  fi

  # Fallback: check if it's just a compass.yml stub
  if [ -f "${path}/compass.yml" ] && [ "$(find "$path" -maxdepth 1 -type f | wc -l)" -le 3 ]; then
    echo "stub"
    return
  fi

  echo "unknown"
}

REPO_TYPE=$(detect_type "$REPO_PATH")
echo "=== Checking: ${SUB_REPO} (type: ${REPO_TYPE}) ==="

# If Makefile exists, delegate to it
MAKEFILE=""
if [ -f "${REPO_PATH}/Makefile" ]; then
  MAKEFILE="${REPO_PATH}/Makefile"
elif [ -f "${REPO_PATH}/makefile" ]; then
  MAKEFILE="${REPO_PATH}/makefile"
fi

case "$REPO_TYPE" in
  python-service|python-minimal)
    if [ -n "$MAKEFILE" ]; then
      # Delegate to existing Makefile
      if grep -q "^lint:" "$MAKEFILE"; then
        run_check "lint (via Makefile)" "non-blocking" make -C "$REPO_PATH" lint
      fi
      if grep -q "^test:" "$MAKEFILE"; then
        run_check "test (via Makefile)" "blocking" make -C "$REPO_PATH" test
      fi
    else
      # Run checks directly
      # Find the Python source directory
      if [ -d "${REPO_PATH}/src" ]; then
        SRC_DIR="src"
      elif [ -d "${REPO_PATH}/resource" ]; then
        SRC_DIR="resource"
      elif [ -d "${REPO_PATH}/app" ]; then
        SRC_DIR="app"
      else
        SRC_DIR="."
      fi

      # Style checks (non-blocking)
      run_check "black --check" "non-blocking" python3 -m black --check "${REPO_PATH}/${SRC_DIR}" 2>/dev/null
      run_check "isort --check" "non-blocking" python3 -m isort --check-only "${REPO_PATH}/${SRC_DIR}" 2>/dev/null

      # Tests (blocking)
      if [ -d "${REPO_PATH}/tests" ]; then
        run_check "pytest" "blocking" python3 -m pytest "${REPO_PATH}/tests" -q 2>/dev/null
      elif [ -d "${REPO_PATH}/src/tests" ]; then
        run_check "pytest" "blocking" python3 -m pytest "${REPO_PATH}/src/tests" -q 2>/dev/null
      fi
    fi
    ;;

  json-config)
    # Validate JSON files
    for f in "${REPO_PATH}"/package-configuration-*.json; do
      if [ -f "$f" ]; then
        run_check "json-validate $(basename "$f")" "blocking" python3 -c "import json; json.load(open('$f'))"
      fi
    done
    ;;

  yaml-config)
    # Validate YAML files
    for f in "${REPO_PATH}"/*.yaml "${REPO_PATH}"/*.yml; do
      if [ -f "$f" ]; then
        run_check "yaml-validate $(basename "$f")" "blocking" python3 -c "import yaml; yaml.safe_load(open('$f'))"
      fi
    done
    ;;

  kotlin|swift)
    echo "    SKIP: mobile SDK linting deferred (see plan decision log)"
    ;;

  nodejs)
    if [ -n "$MAKEFILE" ]; then
      if grep -q "^test:" "$MAKEFILE"; then
        run_check "test (via Makefile)" "blocking" make -C "$REPO_PATH" test
      fi
    else
      echo "    SKIP: no Makefile and no default checks for nodejs"
    fi
    ;;

  stub)
    echo "    SKIP: stub repo (no checks to run)"
    ;;

  *)
    echo "    SKIP: unknown repo type"
    ;;
esac

echo "=== Result: ${SUB_REPO} — exit ${exit_code} ==="
exit $exit_code
