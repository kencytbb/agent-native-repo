Feature: Test Coverage Check
  When a plugin source file is changed, the coverage check warns
  if no corresponding test exists.

  Background:
    Given a clean workspace

  Scenario: Warns when SKILL.md has no feature spec
    When a plugin file "plugins/anr/skills/new-skill/SKILL.md" is changed
    Then the coverage output contains "TEST COVERAGE WARNING"

  Scenario: No warning for SKILL.md with existing feature spec
    When a plugin file "plugins/anr/skills/tdd/SKILL.md" is changed
    Then the coverage output is empty

  Scenario: No warning for test files
    When a plugin file "plugins/anr/tests/features/skill_tdd.feature" is changed
    Then the coverage output is empty

  Scenario: No warning for non-plugin files
    When a plugin file "src/handler.py" is changed
    Then the coverage output is empty
