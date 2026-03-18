Feature: Self-Evolve Jira Collection
  The self-evolve skill queries Jira for open feedback tickets,
  groups by skill, deduplicates, and cross-references against specs.

  Background:
    Given the ANR plugin directory

  # --- Jira Query ---

  Scenario: Queries Jira with anr-feedback label
    Then the "self-evolve" SKILL.md mentions "anr-feedback"
    And the "self-evolve" SKILL.md mentions "To Do"

  Scenario: Extracts skill name and type from tickets
    Then the "self-evolve" SKILL.md mentions "skill name"
    And the "self-evolve" SKILL.md mentions "type"

  # --- Processing ---

  Scenario: Groups feedback by skill
    Then the "self-evolve" SKILL.md mentions "Group by skill"

  Scenario: Deduplicates same-skill same-description tickets
    Then the "self-evolve" SKILL.md mentions "Deduplicate"

  Scenario: Filters by plugin version
    Then the "self-evolve" SKILL.md mentions "plugin-version"

  # --- Cross-Reference ---

  Scenario: Identifies feedback gaps not covered by specs
    Then the "self-evolve" SKILL.md mentions "NEW_SPEC_NEEDED"

  # --- Graceful Degradation ---

  Scenario: Skips Jira step when MCP unavailable
    Then the "self-evolve" SKILL.md mentions "not available"
