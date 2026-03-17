Feature: Plan Activation Hook
  The plan-activation hook enforces that design documents are copied
  to docs/exec-plans/active/ before the ralph-wiggum-loop tracks
  progress against them.

  Background:
    Given a clean workspace

  # --- Plan Path Outside Active ---

  Scenario: Ralph wiggum with plan path outside active and no copy warns
    Given a shaping document "feature-x-shaping.md" exists
    And no plan exists in docs/exec-plans/active/
    When the agent runs "ralph-wiggum-loop" with argument "docs/design-docs/feature-x-shaping.md"
    Then the hook output contains "PLAN ACTIVATION CHECK FAILED"

  Scenario: Ralph wiggum with plan path outside active but copy exists is silent
    Given a shaping document "feature-x-shaping.md" exists
    And a plan "feature-x.md" exists in docs/exec-plans/active/ with backlink
    When the agent runs "ralph-wiggum-loop" with argument "docs/design-docs/feature-x-shaping.md"
    Then the hook output does not contain "PLAN ACTIVATION CHECK FAILED"

  Scenario: Ralph wiggum with plan path already in active is silent
    Given a plan "feature-x.md" exists in docs/exec-plans/active/ with backlink
    When the agent runs "ralph-wiggum-loop" with argument "docs/exec-plans/active/feature-x.md"
    Then the hook output does not contain "PLAN ACTIVATION CHECK FAILED"

  # --- Standalone Mode ---

  Scenario: Standalone mode with unactivated designs hints
    Given a shaping document "feature-y-shaping.md" exists
    And no plan exists in docs/exec-plans/active/
    When the agent runs "ralph-wiggum-loop" in standalone mode
    Then the hook output contains "PLAN ACTIVATION HINT"

  Scenario: Standalone mode with no designs is silent
    When the agent runs "ralph-wiggum-loop" in standalone mode
    Then the hook output does not contain "PLAN ACTIVATION HINT"

  # --- Backlink Verification ---

  Scenario: Writing to active plan without backlink warns
    Given a plan "feature-a.md" exists in docs/exec-plans/active/ without backlink
    When the agent writes to "docs/exec-plans/active/feature-a.md"
    Then the hook output contains "PLAN BACK-LINK MISSING"

  Scenario: Writing to active plan with backlink is silent
    Given a plan "feature-b.md" exists in docs/exec-plans/active/ with backlink
    When the agent writes to "docs/exec-plans/active/feature-b.md"
    Then the hook output does not contain "PLAN BACK-LINK MISSING"
