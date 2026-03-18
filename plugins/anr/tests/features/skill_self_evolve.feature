Feature: Self-Evolve Skill Behavior
  The self-evolve skill must run drift detection via scripts,
  check coverage, cross-ref Jira feedback, and generate reports.

  Background:
    Given the ANR plugin directory

  # --- Prerequisites ---

  Scenario: Runs in ANR source repo only
    Then the "self-evolve" SKILL.md mentions "ANR plugin source repository"

  # --- Automation Scripts ---

  Scenario: Has drift detection script
    Then the "self-evolve" SKILL.md mentions "drift-detect.py"
    And the "self-evolve" skill has script "scripts/self-evolve/drift-detect.py"

  Scenario: Has feedback writer script
    Then the "self-evolve" SKILL.md mentions "write-feedback.py"
    And the "self-evolve" skill has script "scripts/self-evolve/write-feedback.py"

  Scenario: Has dogfood fix script
    Then the "self-evolve" SKILL.md mentions "dogfood-fix.py"
    And the "self-evolve" skill has script "scripts/self-evolve/dogfood-fix.py"

  # --- Drift Detection ---

  Scenario: Step 1 runs drift detection script
    Then the "self-evolve" SKILL.md mentions "drift-detect.py"
    And the "self-evolve" SKILL.md mentions "SPECCED"
    And the "self-evolve" SKILL.md mentions "UNSPECCED"

  Scenario: Drift detection supports JSON output
    Then the "self-evolve" SKILL.md mentions "--json"

  # --- Jira Cross-Reference ---

  Scenario: Step 2 cross-references Jira feedback when available
    Then the "self-evolve" SKILL.md mentions "Jira"
    And the "self-evolve" SKILL.md mentions "anr-feedback"
    And the "self-evolve" SKILL.md mentions "NEW_SPEC_NEEDED"

  Scenario: Gracefully skips Jira when MCP unavailable
    Then the "self-evolve" SKILL.md mentions "not available"

  # --- Dogfood Fix Loop ---

  Scenario: Step 3 runs dogfood fix loop
    Then the "self-evolve" SKILL.md mentions "dogfood-fix.py"
    And the "self-evolve" SKILL.md mentions "create-exec-plan"
    And the "self-evolve" SKILL.md mentions "ralph-wiggum-loop"

  Scenario: Fix loop is recursive
    Then the "self-evolve" SKILL.md mentions "recursive"
    And the "self-evolve" SKILL.md mentions "evolves itself"

  # --- Feedback Writer ---

  Scenario: Feedback writer creates local files
    Then the "self-evolve" SKILL.md mentions "write-feedback.py"
    And the "self-evolve" SKILL.md mentions ".anr/feedback/"
    And the "self-evolve" SKILL.md mentions "gitignored"
