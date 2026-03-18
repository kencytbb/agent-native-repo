Feature: Self-Review Skill Behavior
  The self-review skill must define 7 blocking checks run in order,
  detect languages from file extensions, and work on both uncommitted
  and committed changes.

  Background:
    Given the ANR plugin directory

  # --- Core Structure ---

  Scenario: Self-review defines 7 blocking checks
    Then the "self-review" SKILL.md mentions "Check 1" through "Check 7"

  Scenario: Checks must be run in order
    Then the "self-review" SKILL.md mentions "in order"

  # --- Language Detection ---

  Scenario: Language detection uses file extensions
    Then the "self-review" SKILL.md mentions "Language Detection"
    And the "self-review" SKILL.md mentions ".py"
    And the "self-review" SKILL.md mentions ".ts"
    And the "self-review" SKILL.md mentions ".go"
    And the "self-review" SKILL.md mentions ".swift"

  # --- Individual Checks ---

  Scenario: Check 1 runs architectural linters
    Then the "self-review" SKILL.md mentions "Architectural Linters"
    And the "self-review" SKILL.md mentions "lint-arch"

  Scenario: Check 2 runs tests for changed repos
    Then the "self-review" SKILL.md mentions "Tests Pass"
    And the "self-review" SKILL.md mentions "test-changed"

  Scenario: Check 3 verifies new code has tests
    Then the "self-review" SKILL.md mentions "New Code Has Tests"

  Scenario: Check 4 runs style linters per language
    Then the "self-review" SKILL.md mentions "Style Lint"

  Scenario: Check 5 verifies TDD compliance
    Then the "self-review" SKILL.md mentions "TDD Compliance"

  Scenario: Check 6 verifies test coverage
    Then the "self-review" SKILL.md mentions "Test Coverage"
    And the "self-review" SKILL.md mentions "80%"

  Scenario: Check 7 verifies characterization test safety net
    Then the "self-review" SKILL.md mentions "Characterization Test"

  # --- Working Mode ---

  Scenario: Works on both uncommitted and committed changes
    Then the "self-review" SKILL.md mentions "uncommitted"
    And the "self-review" SKILL.md mentions "committed"

  Scenario: Pre-flight reads repo manifest
    Then the "self-review" SKILL.md mentions "repo-manifest.yaml"
