Feature: Shaping Persistence Hook
  The shaping-persistence hook ensures that shaping and breadboarding
  sessions always produce saved documents, not just conversation output.

  Background:
    Given a clean workspace

  # --- Post Shaping Skill ---

  Scenario: Shaping without a saved document warns
    Given no shaping documents exist
    When the agent runs the "shaping" skill
    Then the hook output contains "SHAPING PERSISTENCE WARNING"

  Scenario: Shaping with a recently saved document is silent
    Given a shaping document exists and was modified 2 minutes ago
    When the agent runs the "shaping" skill
    Then the hook output does not contain "SHAPING PERSISTENCE WARNING"

  Scenario: Shaping with a stale document warns
    Given a shaping document exists and was modified 15 minutes ago
    When the agent runs the "shaping" skill
    Then the hook output contains "SHAPING PERSISTENCE WARNING"

  # --- Post Breadboarding Skill ---

  Scenario: Breadboarding with shaping doc not updated warns
    Given a shaping document exists and was modified 15 minutes ago
    When the agent runs the "breadboarding" skill
    Then the hook output contains "BREADBOARDING PERSISTENCE REQUIRED"

  Scenario: Breadboarding with recently updated shaping doc is silent
    Given a shaping document exists and was modified 2 minutes ago
    When the agent runs the "breadboarding" skill
    Then the hook output does not contain "BREADBOARDING PERSISTENCE REQUIRED"

  Scenario: Breadboarding without any shaping doc warns
    Given no shaping documents exist
    When the agent runs the "breadboarding" skill
    Then the hook output contains "BREADBOARDING WITHOUT SHAPING DOC"

  Scenario: Breadboard-reflection behaves like breadboarding
    Given a shaping document exists and was modified 15 minutes ago
    When the agent runs the "breadboard-reflection" skill
    Then the hook output contains "BREADBOARDING PERSISTENCE REQUIRED"

  # --- User Prompt Shaping Challenges ---

  Scenario: User challenges a requirement during shaping
    Given a shaping document exists and was modified 2 minutes ago
    When the user submits "I disagree with requirement R1, we should change it"
    Then the hook output contains "SHAPING UPDATE REMINDER"

  Scenario: User discusses shaping without challenging
    Given a shaping document exists and was modified 20 minutes ago
    When the user submits "Let's look at the breadboard for this shape"
    Then the hook output contains "SHAPING STALENESS CHECK"

  Scenario: Unrelated user message is silent
    When the user submits "Can you fix the login bug?"
    Then the hook output is empty
