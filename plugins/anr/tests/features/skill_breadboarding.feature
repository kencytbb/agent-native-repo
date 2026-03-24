Feature: Breadboarding Skill Behavior
  The breadboarding skill must produce affordance tables and Mermaid diagrams
  for mapping existing systems or designing from shaped parts.

  Background:
    Given the ANR plugin directory

  # --- Core Output ---

  Scenario: Produces UI and Code affordance tables
    Then the "breadboarding" SKILL.md mentions "UI Affordances"
    And the "breadboarding" SKILL.md mentions "Code Affordances"

  Scenario: Mermaid diagrams are mandatory
    Then the "breadboarding" SKILL.md mentions "Mandatory"
    And the "breadboarding" SKILL.md mentions "must"
    And the "breadboarding" SKILL.md mentions "Mermaid diagram"

  Scenario: Mermaid output is required for both use cases
    Then the "breadboarding" SKILL.md mentions "- Mermaid diagram"

  # --- Slicing ---

  Scenario: Supports slicing breadboards into vertical slices
    Then the "breadboarding" SKILL.md mentions "Slicing"
    And the "breadboarding" SKILL.md mentions "vertical"

  Scenario: Per-slice Mermaid diagrams are mandatory
    Then the "breadboarding" SKILL.md mentions "Visualizing Slices in Mermaid"
    And the "breadboarding" SKILL.md mentions "must"
