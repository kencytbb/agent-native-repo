Feature: Shaping Skill Behavior
  The shaping skill must support iterative problem definition with
  requirements (R) and shapes (S), produce fit checks, and maintain
  multi-level document consistency.

  Background:
    Given the ANR plugin directory

  # --- Core Concepts ---

  Scenario: Defines requirements as a numbered set
    Then the "shaping" SKILL.md mentions "R0"
    And the "shaping" SKILL.md mentions "Requirements"

  Scenario: Defines shapes as mutually exclusive options
    Then the "shaping" SKILL.md mentions "Shapes"
    And the "shaping" SKILL.md mentions "mutually exclusive"

  Scenario: Produces fit checks mapping requirements to shapes
    Then the "shaping" SKILL.md mentions "Fit Check"

  # --- Session Entry Points ---

  Scenario: Supports starting from requirements or shapes
    Then the "shaping" SKILL.md mentions "Start from R"
    And the "shaping" SKILL.md mentions "Start from S"

  # --- Document Hierarchy ---

  Scenario: Maintains multi-level document consistency
    Then the "shaping" SKILL.md mentions "Multi-Level Consistency"
    And the "shaping" SKILL.md mentions "Shaping doc"
    And the "shaping" SKILL.md mentions "Slices doc"

  Scenario: Changes ripple between document levels
    Then the "shaping" SKILL.md mentions "ripple"

  # --- Chunking Policy ---

  Scenario: Requirements are limited to 9 top-level items
    Then the "shaping" SKILL.md mentions "9"
    And the "shaping" SKILL.md mentions "chunking"

  # --- Requirement States ---

  Scenario: Requirements track status through defined states
    Then the "shaping" SKILL.md mentions "Must-have"
    And the "shaping" SKILL.md mentions "Nice-to-have"
    And the "shaping" SKILL.md mentions "Undecided"
