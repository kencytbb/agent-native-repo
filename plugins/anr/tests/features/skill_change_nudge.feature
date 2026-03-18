Feature: Skill Change Nudge Hook
  After editing a skill file, a non-blocking reminder appears
  suggesting to run /anr:self-evolve for spec alignment.

  Background:
    Given a clean workspace

  Scenario: Editing a SKILL.md triggers the nudge
    When a skill file "skills/tdd/SKILL.md" is written
    Then the hook output contains "ANR skill changed"
    And the hook output contains "self-evolve"

  Scenario: Editing a non-skill file does not trigger the nudge
    When a skill file "src/handler.py" is written
    Then the skill-change-nudge output is empty

  Scenario: Editing a test file inside skills does not trigger
    When a skill file "tests/features/skill_tdd.feature" is written
    Then the skill-change-nudge output is empty
