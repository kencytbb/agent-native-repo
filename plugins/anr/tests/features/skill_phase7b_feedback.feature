Feature: Phase 7b ANR Feedback Auto-Detect
  After the Phase 7 promotion ladder, the ralph-wiggum-loop auto-scans
  for ANR-specific issues and writes feedback locally.

  Background:
    Given the ANR plugin directory

  # --- Detection Signals ---

  Scenario: Phase 7b defines detection signals
    Then the "ralph-wiggum-loop" SKILL.md mentions "ANR Feedback Auto-Detect"
    And the "ralph-wiggum-loop" SKILL.md mentions "Detection signals"

  Scenario: Classifies feedback as bug, gap, or unclear
    Then the "ralph-wiggum-loop" SKILL.md mentions "bug"
    And the "ralph-wiggum-loop" SKILL.md mentions "gap"
    And the "ralph-wiggum-loop" SKILL.md mentions "unclear"

  Scenario: User correction is classified as gap
    Then the "ralph-wiggum-loop" SKILL.md mentions "manually corrected"

  Scenario: Skill error is classified as bug
    Then the "ralph-wiggum-loop" SKILL.md mentions "error or exception"

  Scenario: Skill override is classified as bug
    Then the "ralph-wiggum-loop" SKILL.md mentions "overrode skill guidance"

  Scenario: Missing capability is classified as gap
    Then the "ralph-wiggum-loop" SKILL.md mentions "manually did something skill should handle"

  Scenario: Misunderstood instructions classified as unclear
    Then the "ralph-wiggum-loop" SKILL.md mentions "misunderstood by agent"

  # --- Feedback Content ---

  Scenario: Feedback content includes frontmatter
    Then the "ralph-wiggum-loop" SKILL.md mentions "type:"
    And the "ralph-wiggum-loop" SKILL.md mentions "skill:"
    And the "ralph-wiggum-loop" SKILL.md mentions "plugin-version:"

  Scenario: Feedback content includes session evidence
    Then the "ralph-wiggum-loop" SKILL.md mentions "Session evidence"
    And the "ralph-wiggum-loop" SKILL.md mentions "What happened"
    And the "ralph-wiggum-loop" SKILL.md mentions "Expected"

  # --- Local Fallback ---

  Scenario: Feedback is written to .anr/feedback directory
    Then the "ralph-wiggum-loop" SKILL.md mentions ".anr/feedback/"

  Scenario: Feedback directory is gitignored
    Then the "ralph-wiggum-loop" SKILL.md mentions ".gitignore"

  Scenario: Silent skip when no issues detected
    Then the "ralph-wiggum-loop" SKILL.md mentions "skip silently"

  # --- MCP Install Prompt ---

  Scenario: Prompts user to install Atlassian MCP for auto-submission
    Then the "ralph-wiggum-loop" SKILL.md mentions "Atlassian MCP"
    And the "ralph-wiggum-loop" SKILL.md mentions "claude mcp add"

  # --- Phase Ordering ---

  Scenario: Phase 7b comes after promotion ladder and before Phase 8
    Then the "ralph-wiggum-loop" SKILL.md has "promotion ladder" before "Phase 7b"
    And the "ralph-wiggum-loop" SKILL.md has "### Phase 7b" before "## Phase 8"
