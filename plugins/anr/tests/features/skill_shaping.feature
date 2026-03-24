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

  # --- Test Case Auto-Generation ---

  Scenario: Supports auto-generated test cases after slicing
    Then the "shaping" SKILL.md mentions "Test Cases"
    And the "shaping" SKILL.md mentions "auto-generat"

  Scenario: Detects scenario type from breadboard
    Then the "shaping" SKILL.md mentions "BE only"
    And the "shaping" SKILL.md mentions "BE + FE"
    And the "shaping" SKILL.md mentions "FE only"

  Scenario: Supports comprehensive test types
    Then the "shaping" SKILL.md mentions "API"
    And the "shaping" SKILL.md mentions "Unit"
    And the "shaping" SKILL.md mentions "Integration"
    And the "shaping" SKILL.md mentions "Contract"
    And the "shaping" SKILL.md mentions "Regression"
    And the "shaping" SKILL.md mentions "Backward"
    And the "shaping" SKILL.md mentions "E2E"
    And the "shaping" SKILL.md mentions "Edge"
    And the "shaping" SKILL.md mentions "Accessibility"
    And the "shaping" SKILL.md mentions "Performance"

  Scenario: Test cases are methodology-neutral specifications
    Then the "shaping" SKILL.md mentions "test specification"

  Scenario: FE test cases are platform-agnostic
    Then the "shaping" SKILL.md mentions "Web"
    And the "shaping" SKILL.md mentions "Mobile"
    And the "shaping" SKILL.md mentions "Desktop"

  Scenario: Test case generation is optional
    Then the "shaping" SKILL.md mentions "skip"

  Scenario: Test cases derive from shaping artifacts
    Then the "shaping" SKILL.md mentions "Derived From"

  Scenario: Test case generation happens after slicing
    Then the "shaping" SKILL.md has "Slicing" before "Test Cases"

  # --- Repo Mapping (monorepo) ---

  Scenario: Supports repo mapping after slicing
    Then the "shaping" SKILL.md mentions "Repo Mapping"
    And the "shaping" SKILL.md mentions "repo-manifest.yaml"

  Scenario: Repo mapping adds Repos column to slice summary
    Then the "shaping" SKILL.md mentions "Repos"

  Scenario: Repo mapping comes after slicing but before test case auto-generation
    Then the "shaping" SKILL.md has "Slicing" before "### Repo Mapping"
    And the "shaping" SKILL.md has "### Repo Mapping" before "Test Case Auto"

  # --- Mandatory Mermaid Diagrams ---

  Scenario: Mermaid diagrams are mandatory for breadboards
    Then the "shaping" SKILL.md mentions "mandatory"
    And the "shaping" SKILL.md mentions "Mermaid"

  Scenario: Slices doc includes per-slice Mermaid diagrams
    Then the "shaping" SKILL.md mentions "per-slice Mermaid diagrams"
