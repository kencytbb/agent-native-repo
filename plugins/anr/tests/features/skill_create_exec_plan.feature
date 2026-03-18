Feature: Create Exec Plan Skill Behavior
  The create-exec-plan skill must generate phased execution plans from
  feature descriptions, support breadboard input, and produce independently
  shippable phases.

  Background:
    Given the ANR plugin directory

  # --- Context Gathering ---

  Scenario: Gathers context from project files
    Then the "create-exec-plan" SKILL.md mentions "ARCHITECTURE.md"
    And the "create-exec-plan" SKILL.md mentions "repo-manifest.yaml"
    And the "create-exec-plan" SKILL.md mentions "GOLDEN_PRINCIPLES.md"

  # --- Input Modes ---

  Scenario: Accepts feature description or spec path
    Then the "create-exec-plan" SKILL.md mentions "feature description"
    And the "create-exec-plan" SKILL.md mentions "product spec"

  Scenario: Accepts breadboard input and generates phases from slices
    Then the "create-exec-plan" SKILL.md mentions "breadboard"
    And the "create-exec-plan" SKILL.md mentions "slices"
    And the "create-exec-plan" SKILL.md mentions "Step 3b"

  # --- Phase Design Principles ---

  Scenario: Phases are independently shippable
    Then the "create-exec-plan" SKILL.md mentions "independently shippable"

  Scenario: Phase 1 is always foundation
    Then the "create-exec-plan" SKILL.md mentions "foundation"

  Scenario: Each phase has bounded deliverables
    Then the "create-exec-plan" SKILL.md mentions "3-7 deliverables"

  Scenario: Verification must be concrete
    Then the "create-exec-plan" SKILL.md mentions "concrete"

  # --- Scope Analysis ---

  Scenario: Analyzes affected domains and repos
    Then the "create-exec-plan" SKILL.md mentions "Affected domains"
    And the "create-exec-plan" SKILL.md mentions "Affected repos"

  Scenario: Identifies risk areas
    Then the "create-exec-plan" SKILL.md mentions "Risk areas"
