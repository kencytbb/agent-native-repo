# growth-stack root Makefile
# Orchestrates CI across all sub-repos. Runs checks only on changed repos by default.

SHELL := /bin/bash
REPO_ROOT := $(shell pwd)
SCRIPTS := $(REPO_ROOT)/scripts

DOMAINS := backend-services regional-services analytics-pipeline data-platform mobile-sdks infrastructure observability

# Default base branch for change detection
BASE_BRANCH ?= master

# ─── Main targets ──────────────────────────────────────────────────────────────

.PHONY: ci lint-all test-all doc-validate changed-repos lint-changed test-changed help

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

ci: lint-changed test-changed doc-validate ## Run full CI (scoped to changed repos)

ci-all: lint-all test-all doc-validate ## Run full CI on every sub-repo

# ─── Change detection ──────────────────────────────────────────────────────────

changed-repos: ## List sub-repos with changes vs BASE_BRANCH
	@$(SCRIPTS)/ci/detect-changed-repos.sh $(BASE_BRANCH)

# ─── Scoped checks (only changed repos) ───────────────────────────────────────

lint-changed: ## Lint only changed sub-repos
	@echo "=== Linting changed repos (vs $(BASE_BRANCH)) ==="
	@changed=$$($(SCRIPTS)/ci/detect-changed-repos.sh $(BASE_BRANCH)); \
	if [ -z "$$changed" ]; then \
		echo "No changed repos detected."; \
	else \
		fail=0; \
		for repo in $$changed; do \
			if [ -f "$$repo/Makefile" ] || [ -f "$$repo/makefile" ]; then \
				if grep -q "^lint:" "$$repo/Makefile" 2>/dev/null || grep -q "^lint:" "$$repo/makefile" 2>/dev/null; then \
					echo "--- lint: $$repo"; \
					$(MAKE) -C "$$repo" lint || fail=1; \
				elif grep -q "^validate:" "$$repo/Makefile" 2>/dev/null; then \
					echo "--- validate: $$repo"; \
					$(MAKE) -C "$$repo" validate || fail=1; \
				fi; \
			fi; \
		done; \
		exit $$fail; \
	fi

test-changed: ## Test only changed sub-repos
	@echo "=== Testing changed repos (vs $(BASE_BRANCH)) ==="
	@changed=$$($(SCRIPTS)/ci/detect-changed-repos.sh $(BASE_BRANCH)); \
	if [ -z "$$changed" ]; then \
		echo "No changed repos detected."; \
	else \
		fail=0; \
		for repo in $$changed; do \
			if [ -f "$$repo/Makefile" ] || [ -f "$$repo/makefile" ]; then \
				if grep -q "^test:" "$$repo/Makefile" 2>/dev/null || grep -q "^test:" "$$repo/makefile" 2>/dev/null; then \
					echo "--- test: $$repo"; \
					$(MAKE) -C "$$repo" test || fail=1; \
				fi; \
			fi; \
		done; \
		exit $$fail; \
	fi

# ─── Full checks (all repos) ──────────────────────────────────────────────────

lint-all: ## Lint every sub-repo
	@echo "=== Linting all repos ==="
	@fail=0; \
	for domain in $(DOMAINS); do \
		for repo in $$domain/*/; do \
			if [ -f "$$repo/Makefile" ] || [ -f "$$repo/makefile" ]; then \
				if grep -q "^lint:" "$$repo/Makefile" 2>/dev/null || grep -q "^lint:" "$$repo/makefile" 2>/dev/null; then \
					echo "--- lint: $$repo"; \
					$(MAKE) -C "$$repo" lint || fail=1; \
				elif grep -q "^validate:" "$$repo/Makefile" 2>/dev/null; then \
					echo "--- validate: $$repo"; \
					$(MAKE) -C "$$repo" validate || fail=1; \
				fi; \
			fi; \
		done; \
	done; \
	exit $$fail

test-all: ## Test every sub-repo
	@echo "=== Testing all repos ==="
	@fail=0; \
	for domain in $(DOMAINS); do \
		for repo in $$domain/*/; do \
			if [ -f "$$repo/Makefile" ] || [ -f "$$repo/makefile" ]; then \
				if grep -q "^test:" "$$repo/Makefile" 2>/dev/null || grep -q "^test:" "$$repo/makefile" 2>/dev/null; then \
					echo "--- test: $$repo"; \
					$(MAKE) -C "$$repo" test || fail=1; \
				fi; \
			fi; \
		done; \
	done; \
	exit $$fail

# ─── Documentation validation ─────────────────────────────────────────────────

doc-validate: ## Validate docs/ structure and cross-links
	@echo "=== Validating docs/ structure ==="
	@echo "(placeholder — doc-structure.py linter will be added in Phase 1B)"
