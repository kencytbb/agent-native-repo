Feature: Plugin Structure Integrity
  The ANR plugin must be correctly wired — all files must exist,
  references must resolve, and metadata must be valid.

  Scenario: Plugin manifest is valid
    Given the ANR plugin directory
    Then plugin.json exists with name "anr"
    And plugin.json has a valid semver version
    And plugin.json has a description

  Scenario: All hook scripts referenced in hooks.json exist
    Given the ANR plugin directory
    Then every command path in hooks.json resolves to an existing file

  Scenario: All hook scripts are executable
    Given the ANR plugin directory
    Then every hook script has the executable permission bit set

  Scenario: All hook scripts have a bash shebang
    Given the ANR plugin directory
    Then every hook script starts with a shebang line

  Scenario: All skills have valid SKILL.md with frontmatter
    Given the ANR plugin directory
    Then every skill directory contains a SKILL.md file
    And every SKILL.md has YAML frontmatter with "name" and "description"

  Scenario: Skill directory names match frontmatter names
    Given the ANR plugin directory
    Then every skill directory name matches its SKILL.md frontmatter name

  Scenario: Every command has a matching skill
    Given the ANR plugin directory
    Then every command .md file maps to an existing skill directory

  Scenario: All skill references resolve to existing files
    Given the ANR plugin directory
    Then every relative link in SKILL.md files points to an existing file
