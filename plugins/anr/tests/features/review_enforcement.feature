Feature: Review Enforcement Hook
  The review-enforcement hook tracks code edits and enforces the
  quality gate order: implementation -> self-review -> agent-review.

  Background:
    Given a clean workspace

  # --- Code Edit Tracking ---

  Scenario: Editing a code file increments the edit counter
    Given the review state has 0 code edits
    When the agent edits "src/handler.py"
    Then the review state shows 1 code edit

  Scenario: Editing a non-code file does not increment the counter
    Given the review state has 0 code edits
    When the agent edits "docs/README.md"
    Then the review state shows 0 code edits

  Scenario: Code edits reset review flags
    Given the review state has self_review_passed as true
    And the review state has agent_review_passed as true
    When the agent edits "src/handler.py"
    Then the review state shows self_review_passed as false
    And the review state shows agent_review_passed as false

  # --- Review Reminder ---

  Scenario: Five code edits triggers a review reminder
    Given the review state has 4 code edits
    When the agent edits "src/handler.py"
    Then the hook output contains "REVIEW REMINDER"

  Scenario: Four code edits does not trigger a reminder
    Given the review state has 3 code edits
    When the agent edits "src/handler.py"
    Then the hook output does not contain "REVIEW REMINDER"

  # --- Self-Review Completion ---

  Scenario: Self-review marks passed and resets edit counter
    Given the review state has 5 code edits
    When the agent runs the "self-review" skill
    Then the review state shows self_review_passed as true
    And the review state shows 0 code edits

  Scenario: Self-review prompts agent-review
    Given the review state has agent_review_passed as false
    When the agent runs the "self-review" skill
    Then the hook output contains "agent-review"

  # --- Agent-Review Order ---

  Scenario: Agent-review before self-review warns about wrong order
    Given the review state has self_review_passed as false
    When the agent runs the "agent-review" skill
    Then the hook output contains "REVIEW ORDER WARNING"

  Scenario: Agent-review after self-review marks passed
    Given the review state has self_review_passed as true
    When the agent runs the "agent-review" skill
    Then the review state shows agent_review_passed as true

  # --- Ralph Wiggum Reset ---

  Scenario: Ralph wiggum loop resets all review state
    Given the review state has 10 code edits
    And the review state has self_review_passed as true
    And the review state has agent_review_passed as true
    When the agent runs the "ralph-wiggum-loop" skill
    Then the review state shows 0 code edits
    And the review state shows self_review_passed as false
    And the review state shows agent_review_passed as false

  # --- Stop Event ---

  Scenario: Stopping with unreviewed code edits warns
    Given the review state has 3 code edits
    And the review state has self_review_passed as false
    When the session stops
    Then the hook output contains "REVIEW GATE WARNING"

  Scenario: Stopping with all reviews done is silent
    Given the review state has 0 code edits
    And the review state has self_review_passed as true
    And the review state has agent_review_passed as true
    When the session stops
    Then the hook output does not contain "REVIEW GATE WARNING"
