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

  # --- Shaping Test Case Integration ---

  Scenario: Step D loads shaping test cases
    Then the "ralph-wiggum-loop" SKILL.md mentions "Step D"
    And the "ralph-wiggum-loop" SKILL.md mentions "shaping test case"

  Scenario: Routes regression tests to Phase 1 as scope guides
    Then the "ralph-wiggum-loop" SKILL.md mentions "scope guide"
    And the "ralph-wiggum-loop" SKILL.md mentions "Regression"

  Scenario: Routes new behavior tests to Phase 2 as acceptance criteria
    Then the "ralph-wiggum-loop" SKILL.md mentions "acceptance criteria"

  Scenario: Phase 2.5 coverage check is mandatory with shaping test cases
    Then the "ralph-wiggum-loop" SKILL.md mentions "Phase 2.5"
    And the "ralph-wiggum-loop" SKILL.md mentions "Shaping Test Coverage Check"
    And the "ralph-wiggum-loop" SKILL.md mentions "Mandatory when shaping test cases exist"

  Scenario: Phase 2.5 is skipped without shaping test cases
    Then the "ralph-wiggum-loop" SKILL.md mentions "Skip when no shaping test cases"

  Scenario: Phase 2.5 produces coverage table with gap detection
    Then the "ralph-wiggum-loop" SKILL.md mentions "Flag gaps"
    And the "ralph-wiggum-loop" SKILL.md mentions "GAP"

  Scenario: Falls back to normal behavior without shaping test cases
    Then the "ralph-wiggum-loop" SKILL.md mentions "falls back"

  Scenario: Phase 2.5 runs between Phase 2 and Phase 3
    Then the "ralph-wiggum-loop" SKILL.md contains a section matching "Phase 2: TDD"
    And the "ralph-wiggum-loop" SKILL.md contains a section matching "Phase 2.5"
    And the "ralph-wiggum-loop" SKILL.md contains a section matching "Phase 3: Pre-Commit"
    And the "ralph-wiggum-loop" SKILL.md has "## Phase 2.5" before "## Phase 3: Pre-Commit"

  # --- Multi-repo Git Scope in Phase 4 ---

  Scenario: Phase 4 identifies git scopes before committing
    Then the "ralph-wiggum-loop" SKILL.md mentions "check-git-scope.sh"
    And the "ralph-wiggum-loop" SKILL.md mentions "git scope"
    And the "ralph-wiggum-loop" SKILL.md mentions "Identify git scopes"

  Scenario: Phase 4 commits per sub-repo not from workspace root
    Then the "ralph-wiggum-loop" SKILL.md mentions "For each affected sub-repo"
    And the "ralph-wiggum-loop" SKILL.md mentions "Never `git add -A` or `git add .` from the workspace root"

  Scenario: Phase 4 git scope check comes before commit sequence
    Then the "ralph-wiggum-loop" SKILL.md has "Identify git scopes" before "**For each affected sub-repo**"

  # --- Cross-repo Review Strategy in Phase 5 ---

  Scenario: Phase 5 defines cross-repo review strategy
    Then the "ralph-wiggum-loop" SKILL.md mentions "Cross-repo review strategy"
    And the "ralph-wiggum-loop" SKILL.md mentions "per sub-repo"

  Scenario: Passing repos proceed independently in review
    Then the "ralph-wiggum-loop" SKILL.md mentions "Do NOT hold back the passing repo"
    And the "ralph-wiggum-loop" SKILL.md mentions "each repo proceeds independently"
