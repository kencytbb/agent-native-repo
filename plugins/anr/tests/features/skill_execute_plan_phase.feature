Feature: Execute Plan Phase Skill Behavior
  The execute-plan-phase skill must support both exec plans and shaping docs,
  handle multi-repo branch setup, and commit per git scope.

  Background:
    Given the ANR plugin directory

  # --- Core Behavior ---

  Scenario: Supports both exec plan and shaping doc formats
    Then the "execute-plan-phase" SKILL.md mentions "Format A: Exec Plan"
    And the "execute-plan-phase" SKILL.md mentions "Format B: Shaping Doc"

  Scenario: Implements TDD red-green-refactor per deliverable
    Then the "execute-plan-phase" SKILL.md mentions "Write tests FIRST"

  Scenario: Produces summary report after phase completion
    Then the "execute-plan-phase" SKILL.md mentions "EXECUTE PLAN PHASE"
    And the "execute-plan-phase" SKILL.md mentions "Summary Report"

  # --- Multi-repo Branch Setup (Step 3b) ---

  Scenario: Step 3b creates feature branches across sub-repos
    Then the "execute-plan-phase" SKILL.md mentions "Step 3b"
    And the "execute-plan-phase" SKILL.md mentions "multi-repo-apply.sh"

  Scenario: Step 3b uses same branch name across repos
    Then the "execute-plan-phase" SKILL.md mentions "same branch name"

  Scenario: Step 3b is skipped for single-repo projects
    Then the "execute-plan-phase" SKILL.md mentions "Skip this step"

  # --- Per-scope Commits (Step 4) ---

  Scenario: Step 4 commits per git scope using check-git-scope
    Then the "execute-plan-phase" SKILL.md mentions "check-git-scope.sh"
    And the "execute-plan-phase" SKILL.md mentions "Commit per git scope"

  Scenario: Step 3b comes before Step 4 implementation
    Then the "execute-plan-phase" SKILL.md has "Step 3b" before "Step 4: Implement"
