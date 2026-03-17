Feature: Skill Registration
  Every user-invocable skill must be properly registered with a
  command file, valid frontmatter, and consistent naming.

  Scenario: User-invocable skills have command files
    Given the ANR plugin directory
    Then every skill with "user-invocable: true" has a matching command .md

  Scenario: Skills with allowed-tools reference only known tools
    Given the ANR plugin directory
    Then every allowed-tools entry references a known Claude Code tool

  Scenario: TDD skill has all reference documents
    Given the ANR plugin directory
    Then the "tdd" skill directory contains "tests.md"
    And the "tdd" skill directory contains "mocking.md"
    And the "tdd" skill directory contains "interface-design.md"
    And the "tdd" skill directory contains "deep-modules.md"
    And the "tdd" skill directory contains "refactoring.md"

  Scenario: Self-review skill defines 7 blocking checks
    Given the ANR plugin directory
    Then the "self-review" SKILL.md mentions "Check 1" through "Check 7"

  Scenario: Ralph wiggum loop references both review skills
    Given the ANR plugin directory
    Then the "ralph-wiggum-loop" SKILL.md mentions "self-review"
    And the "ralph-wiggum-loop" SKILL.md mentions "agent-review"
