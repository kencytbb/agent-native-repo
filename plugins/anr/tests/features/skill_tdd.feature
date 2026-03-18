Feature: TDD Skill Behavior
  The TDD skill must enforce test-driven development with red-green-refactor
  vertical slices, integration-style testing through public interfaces, and
  language-aware test runner detection.

  Background:
    Given the ANR plugin directory

  # --- Core Philosophy ---

  Scenario: Tests verify behavior through public interfaces
    Then the "tdd" SKILL.md mentions "public interface"
    And the "tdd" SKILL.md mentions "behavior"

  Scenario: Anti-pattern horizontal slices are explicitly warned against
    Then the "tdd" SKILL.md mentions "horizontal"
    And the "tdd" SKILL.md mentions "vertical"

  # --- Workflow Phases ---

  Scenario: Red-green-refactor cycle is enforced
    Then the "tdd" SKILL.md mentions "red-green-refactor"
    And the "tdd" SKILL.md contains a section matching "Refactor"

  Scenario: Planning phase comes before tracer bullet
    Then the "tdd" SKILL.md has "### 1. Planning" before "### 2. Tracer Bullet"

  Scenario: Tracer bullet is the first implementation step
    Then the "tdd" SKILL.md mentions "tracer bullet"

  # --- Reference Documents ---

  Scenario: TDD skill has all reference documents
    Then the "tdd" skill directory contains "tests.md"
    And the "tdd" skill directory contains "mocking.md"
    And the "tdd" skill directory contains "interface-design.md"
    And the "tdd" skill directory contains "deep-modules.md"
    And the "tdd" skill directory contains "refactoring.md"

  # --- Per-Cycle Checklist ---

  Scenario: Each cycle has a quality checklist
    Then the "tdd" SKILL.md mentions "Checklist Per Cycle"
    And the "tdd" SKILL.md mentions "public interface only"
    And the "tdd" SKILL.md mentions "survive internal refactor"
