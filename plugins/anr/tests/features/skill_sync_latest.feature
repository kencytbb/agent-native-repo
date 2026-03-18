Feature: Sync Latest Code (--latest-code)
  The bootstrap skill's --latest-code flag must detect repo structure,
  save uncommitted changes, switch to master, and pull latest code.

  Background:
    Given the ANR plugin directory

  # --- SKILL.md Documentation ---

  Scenario: Bootstrap skill documents --latest-code flag
    Then the "bootstrap-agent-native" SKILL.md mentions "--latest-code"
    And the "bootstrap-agent-native" SKILL.md mentions "sync-latest"

  Scenario: Bootstrap skill documents repo type detection
    Then the "bootstrap-agent-native" SKILL.md mentions "monorepo"
    And the "bootstrap-agent-native" SKILL.md mentions "single repo"
    And the "bootstrap-agent-native" SKILL.md mentions "flat repo"

  Scenario: Bootstrap skill documents stash behavior
    Then the "bootstrap-agent-native" SKILL.md mentions "stash"
    And the "bootstrap-agent-native" SKILL.md mentions "uncommitted"

  Scenario: Bootstrap skill documents dry-run for sync
    Then the "bootstrap-agent-native" SKILL.md mentions "dry-run"

  Scenario: Bootstrap skill allowed-tools includes sync-latest script
    Then the "bootstrap-agent-native" SKILL.md mentions "sync-latest.sh"

  # --- Script Existence ---

  Scenario: sync-latest.sh script exists and is executable
    Then the "bootstrap-agent-native" skill has script "scripts/sync-latest.sh"
