Feature: Self-Evolve Dogfood Fix Loop
  When drift is detected, self-evolve can trigger ANR's own dev loop
  to fix itself using create-exec-plan and ralph-wiggum-loop.

  Background:
    Given the ANR plugin directory

  # --- Fix Loop Steps ---

  Scenario: Generates fix plan from drift report
    Then the "self-evolve" SKILL.md mentions "create-exec-plan"
    And the "self-evolve" SKILL.md mentions "drift report"

  Scenario: Executes fixes via ralph-wiggum-loop
    Then the "self-evolve" SKILL.md mentions "ralph-wiggum-loop"
    And the "self-evolve" SKILL.md mentions "acceptance criteria"

  Scenario: Verifies fixes by re-running self-evolve
    Then the "self-evolve" SKILL.md mentions "Re-run self-evolve"
    And the "self-evolve" SKILL.md mentions "zero"

  Scenario: Closes Jira tickets after successful fix
    Then the "self-evolve" SKILL.md mentions "jira_transition_issue"
    And the "self-evolve" SKILL.md mentions "Done"

  Scenario: Bumps plugin version after fixes merged
    Then the "self-evolve" SKILL.md mentions "plugin.json"
    And the "self-evolve" SKILL.md mentions "version bump"

  # --- Recursive Nature ---

  Scenario: Fix loop is recursive using ANR's own tools
    Then the "self-evolve" SKILL.md mentions "recursive"
    And the "self-evolve" SKILL.md mentions "evolves itself"
