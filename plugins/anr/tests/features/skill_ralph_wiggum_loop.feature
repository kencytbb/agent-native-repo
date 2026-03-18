Feature: Ralph Wiggum Loop Skill Behavior
  The ralph-wiggum-loop skill must orchestrate 9 phases from context loading
  through retrospective, invoke self-review and agent-review, and support
  both plan-driven and standalone modes.

  Background:
    Given the ANR plugin directory

  # --- Phase Structure ---

  Scenario: Defines all 9 phases
    Then the "ralph-wiggum-loop" SKILL.md mentions "Phase 0"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 1"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 2"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 3"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 4"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 5"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 6"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 7"
    And the "ralph-wiggum-loop" SKILL.md mentions "Phase 8"

  # --- Key Phase Behaviors ---

  Scenario: Phase 0 loads context and sets up branch
    Then the "ralph-wiggum-loop" SKILL.md mentions "Context Loading"

  Scenario: Phase 1 characterizes existing behavior
    Then the "ralph-wiggum-loop" SKILL.md mentions "Characterize"

  Scenario: Phase 2 invokes TDD
    Then the "ralph-wiggum-loop" SKILL.md mentions "TDD"
    And the "ralph-wiggum-loop" SKILL.md mentions "/tdd"

  Scenario: Phase 3 runs pre-commit quality gate
    Then the "ralph-wiggum-loop" SKILL.md mentions "Pre-Commit Quality Gate"

  Scenario: Phase 5 runs both review skills
    Then the "ralph-wiggum-loop" SKILL.md mentions "self-review"
    And the "ralph-wiggum-loop" SKILL.md mentions "agent-review"

  Scenario: Phase 7 runs retrospective
    Then the "ralph-wiggum-loop" SKILL.md mentions "Retrospective"

  # --- Usage Modes ---

  Scenario: Supports standalone mode with no plan
    Then the "ralph-wiggum-loop" SKILL.md mentions "standalone"

  Scenario: Accepts input from upstream skills
    Then the "ralph-wiggum-loop" SKILL.md mentions "create-exec-plan"
    And the "ralph-wiggum-loop" SKILL.md mentions "shaping"
    And the "ralph-wiggum-loop" SKILL.md mentions "breadboarding"

  # --- Quality Gates Before Commits ---

  Scenario: Quality checks run before commits not after
    Then the "ralph-wiggum-loop" SKILL.md mentions "Quality Gates Before Commits"

  # --- Language Detection ---

  Scenario: Detects language from config files
    Then the "ralph-wiggum-loop" SKILL.md mentions "Language Detection"
    And the "ralph-wiggum-loop" SKILL.md mentions "pyproject.toml"
    And the "ralph-wiggum-loop" SKILL.md mentions "package.json"
