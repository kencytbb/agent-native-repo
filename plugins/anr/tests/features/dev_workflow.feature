Feature: Development Workflow Integration
  End-to-end scenarios verifying that the hooks work together
  to enforce the full development workflow.

  Background:
    Given a clean workspace

  Scenario: Full happy path — implement, self-review, agent-review, stop
    When the agent edits "src/handler.py"
    And the agent edits "src/service.py"
    And the agent edits "tests/test_handler.py"
    And the agent edits "tests/test_service.py"
    And the agent edits "src/routes.py"
    Then the hook output contains "REVIEW REMINDER"
    When the agent runs the "self-review" skill
    Then the hook output contains "agent-review"
    When the agent runs the "agent-review" skill
    Then the review state shows agent_review_passed as true
    When the session stops
    Then the hook output does not contain "REVIEW GATE WARNING"

  Scenario: Code edit after self-review resets the gate
    Given the review state has self_review_passed as true
    When the agent edits "src/handler.py"
    Then the review state shows self_review_passed as false

  Scenario: Shaping then breadboarding updates same document
    Given a shaping document exists and was modified 2 minutes ago
    When the agent runs the "breadboarding" skill
    Then the hook output does not contain "BREADBOARDING PERSISTENCE REQUIRED"

  Scenario: Plan-driven ralph wiggum requires activation
    Given a shaping document "feature-z-shaping.md" exists
    And no plan exists in docs/exec-plans/active/
    When the agent runs "ralph-wiggum-loop" with argument "docs/design-docs/feature-z-shaping.md"
    Then the hook output contains "PLAN ACTIVATION CHECK FAILED"
    When a plan "feature-z.md" is created in docs/exec-plans/active/ with backlink
    And the agent runs "ralph-wiggum-loop" with argument "docs/design-docs/feature-z-shaping.md"
    Then the hook output does not contain "PLAN ACTIVATION CHECK FAILED"
