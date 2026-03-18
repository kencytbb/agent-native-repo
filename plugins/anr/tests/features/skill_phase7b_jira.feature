Feature: Phase 7b Jira Ticket Creation
  When Atlassian MCP is available, Phase 7b creates a Jira ticket
  instead of writing feedback locally. Falls back to local when
  MCP is unavailable.

  Background:
    Given the ANR plugin directory

  # --- MCP Detection ---

  Scenario: Checks for Atlassian MCP availability
    Then the "ralph-wiggum-loop" SKILL.md mentions "Atlassian MCP available"
    And the "ralph-wiggum-loop" SKILL.md mentions "jira_create_issue"

  # --- Jira Path ---

  Scenario: Creates Jira ticket with anr-feedback label
    Then the "ralph-wiggum-loop" SKILL.md mentions "anr-feedback"
    And the "ralph-wiggum-loop" SKILL.md mentions "labels"

  Scenario: Jira ticket includes skill name and description
    Then the "ralph-wiggum-loop" SKILL.md mentions "summary"
    And the "ralph-wiggum-loop" SKILL.md mentions "description"

  Scenario: Confirms submission to user
    Then the "ralph-wiggum-loop" SKILL.md mentions "ANR feedback submitted"

  # --- Fallback Path ---

  Scenario: Falls back to local file when MCP unavailable
    Then the "ralph-wiggum-loop" SKILL.md mentions "No Atlassian MCP"
    And the "ralph-wiggum-loop" SKILL.md mentions ".anr/feedback/"

  Scenario: Prompts MCP installation on fallback
    Then the "ralph-wiggum-loop" SKILL.md mentions "claude mcp add"

  # --- Two Paths ---

  Scenario: Has two distinct submission paths
    Then the "ralph-wiggum-loop" SKILL.md mentions "Path A"
    And the "ralph-wiggum-loop" SKILL.md mentions "Path B"
