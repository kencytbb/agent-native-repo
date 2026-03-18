Feature: Self-Evolve Skill Behavior
  The self-evolve skill must run skill behavior specs, check coverage,
  detect drift between specs and SKILL.md files, and generate a report.

  Background:
    Given the ANR plugin directory

  # --- Prerequisites ---

  Scenario: Runs in ANR source repo only
    Then the "self-evolve" SKILL.md mentions "ANR plugin source repository"

  # --- Steps ---

  Scenario: Step 1 runs skill behavior specs via pytest
    Then the "self-evolve" SKILL.md mentions "pytest"
    And the "self-evolve" SKILL.md mentions "test_bdd_skill_"

  Scenario: Step 2 checks spec coverage for all skills
    Then the "self-evolve" SKILL.md mentions "UNSPECCED"
    And the "self-evolve" SKILL.md mentions "SPECCED"

  Scenario: Step 3 checks SKILL.md section coverage
    Then the "self-evolve" SKILL.md mentions "Section Coverage"

  Scenario: Step 4 cross-references Jira feedback when available
    Then the "self-evolve" SKILL.md mentions "Jira"
    And the "self-evolve" SKILL.md mentions "anr-feedback"
    And the "self-evolve" SKILL.md mentions "NEW_SPEC_NEEDED"

  Scenario: Step 5 generates a drift report
    Then the "self-evolve" SKILL.md mentions "SELF-EVOLVE REPORT"
    And the "self-evolve" SKILL.md mentions "VIOLATIONS"

  Scenario: Step 6 suggests next steps based on report
    Then the "self-evolve" SKILL.md mentions "create-exec-plan"
    And the "self-evolve" SKILL.md mentions "ralph-wiggum-loop"

  Scenario: Gracefully skips Jira when MCP unavailable
    Then the "self-evolve" SKILL.md mentions "not available"
