Feature: Pre-Commit Test Gate
  Before git commit, the test gate runs the full plugin test suite
  and blocks the commit if any tests fail.

  Background:
    Given a clean workspace

  Scenario: Detects git commit command and runs tests
    When the pre-commit gate checks "git commit -m 'test'" with timeout 120
    Then the pre-commit output contains "PRE-COMMIT TEST GATE"

  Scenario: Allows commit when all tests pass
    When the pre-commit gate checks "git commit -m 'test'" with timeout 120
    Then the pre-commit output contains "commit allowed"

  Scenario: Ignores non-commit git commands
    When the pre-commit gate checks "git status"
    Then the pre-commit output is empty

  Scenario: Ignores non-git bash commands
    When the pre-commit gate checks "echo hello"
    Then the pre-commit output is empty
