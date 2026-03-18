Feature: Bootstrap Agent-Native Skill Behavior
  The bootstrap skill must scan repositories, classify structure, and
  generate all agent-native infrastructure files including AGENTS.md,
  repo-manifest.yaml, and skills.

  Background:
    Given the ANR plugin directory

  # --- Core Outputs ---

  Scenario: Generates documentation files
    Then the "bootstrap-agent-native" SKILL.md mentions "AGENTS.md"
    And the "bootstrap-agent-native" SKILL.md mentions "repo-manifest.yaml"
    And the "bootstrap-agent-native" SKILL.md mentions "ARCHITECTURE.md"
    And the "bootstrap-agent-native" SKILL.md mentions "CONTEXT.md"

  Scenario: Generates quality documentation
    Then the "bootstrap-agent-native" SKILL.md mentions "GOLDEN_PRINCIPLES.md"
    And the "bootstrap-agent-native" SKILL.md mentions "QUALITY_SCORE.md"

  # --- Usage Modes ---

  Scenario: Supports dry-run mode
    Then the "bootstrap-agent-native" SKILL.md mentions "dry-run"

  Scenario: Supports update mode to preserve human edits
    Then the "bootstrap-agent-native" SKILL.md mentions "update"
    And the "bootstrap-agent-native" SKILL.md mentions "preserve"

  Scenario: Supports incremental scan for new repos
    Then the "bootstrap-agent-native" SKILL.md mentions "scan-new"

  Scenario: Supports export bundle for portability
    Then the "bootstrap-agent-native" SKILL.md mentions "export-bundle"

  # --- Skill Sourcing ---

  Scenario: Skills are sourced in priority order
    Then the "bootstrap-agent-native" SKILL.md mentions "skills-from"
    And the "bootstrap-agent-native" SKILL.md mentions "bundle"

  # --- Settings Generation ---

  Scenario: Generates Claude settings for hook wiring
    Then the "bootstrap-agent-native" SKILL.md mentions "settings.local.json"
