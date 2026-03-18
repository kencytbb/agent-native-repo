.DEFAULT_GOAL := help
TESTS_DIR := $(shell dirname $(realpath $(lastword $(MAKEFILE_LIST))))/tests

.PHONY: help
help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

.PHONY: test
test: ## Run all tests (unit + BDD + structural)
	cd $(TESTS_DIR) && python3 -m pytest . -v

.PHONY: test-unit
test-unit: ## Run only unit tests (hooks + structure + skill behavior)
	cd $(TESTS_DIR) && python3 -m pytest test_hooks_*.py test_plugin_structure.py test_skill_behavior.py -v

.PHONY: test-bdd
test-bdd: ## Run only BDD feature tests
	cd $(TESTS_DIR) && python3 -m pytest step_defs/ -v

.PHONY: test-hooks
test-hooks: ## Run only hook tests (fastest feedback loop)
	cd $(TESTS_DIR) && python3 -m pytest test_hooks_*.py -v

.PHONY: test-structure
test-structure: ## Run only structural validation tests
	cd $(TESTS_DIR) && python3 -m pytest test_plugin_structure.py -v

.PHONY: test-quick
test-quick: ## Run hook + structure tests without BDD (fast)
	cd $(TESTS_DIR) && python3 -m pytest test_hooks_*.py test_plugin_structure.py -v --no-header -q

.PHONY: test-report
test-report: ## Run all tests and open HTML report
	cd $(TESTS_DIR) && python3 -m pytest . -v && open $(TESTS_DIR)/reports/report.html

.PHONY: install-test-deps
install-test-deps: ## Install test dependencies
	pip3 install -r $(TESTS_DIR)/requirements.txt
