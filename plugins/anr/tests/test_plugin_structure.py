"""Structural validation tests for the ANR plugin.

These tests ensure the plugin is correctly wired — files exist, references
resolve, frontmatter is valid, and the plugin will load without errors.
"""

import json
import os
import stat
from pathlib import Path

import pytest
import yaml

from conftest import PLUGIN_ROOT, HOOKS_DIR, SKILLS_DIR, COMMANDS_DIR


# ---------------------------------------------------------------------------
# plugin.json
# ---------------------------------------------------------------------------

class TestPluginManifest:

    def test_plugin_json_exists(self):
        assert (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").exists()

    def test_plugin_json_is_valid_json(self):
        data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
        assert isinstance(data, dict)

    def test_plugin_json_has_required_fields(self):
        data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
        assert "name" in data
        assert "version" in data
        assert "description" in data

    def test_plugin_name_is_anr(self):
        data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
        assert data["name"] == "anr"

    def test_plugin_version_is_semver(self):
        data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
        parts = data["version"].split(".")
        assert len(parts) == 3
        assert all(p.isdigit() for p in parts)


# ---------------------------------------------------------------------------
# hooks.json
# ---------------------------------------------------------------------------

class TestHooksJson:

    @pytest.fixture
    def hooks_data(self):
        return json.loads((HOOKS_DIR / "hooks.json").read_text())

    def test_hooks_json_exists(self):
        assert (HOOKS_DIR / "hooks.json").exists()

    def test_hooks_json_is_valid_json(self):
        data = json.loads((HOOKS_DIR / "hooks.json").read_text())
        assert isinstance(data, dict)

    def test_hooks_json_has_hooks_key(self, hooks_data):
        assert "hooks" in hooks_data

    def test_all_hook_scripts_exist(self, hooks_data):
        """Every command path in hooks.json must point to an existing file."""
        missing = []
        for event_name, event_hooks in hooks_data["hooks"].items():
            for hook_group in event_hooks:
                hooks_list = hook_group.get("hooks", [])
                for hook in hooks_list:
                    cmd = hook.get("command", "")
                    # Replace ${CLAUDE_PLUGIN_ROOT} with actual path
                    resolved = cmd.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT))
                    if not Path(resolved).exists():
                        missing.append(f"{event_name}: {cmd}")
        assert not missing, f"Missing hook scripts: {missing}"

    def test_hooks_cover_expected_events(self, hooks_data):
        events = set(hooks_data["hooks"].keys())
        assert "PostToolUse" in events
        assert "Stop" in events

    def test_post_tool_use_has_skill_matcher(self, hooks_data):
        matchers = [h.get("matcher") for h in hooks_data["hooks"]["PostToolUse"]]
        assert "Skill" in matchers

    def test_post_tool_use_has_write_matcher(self, hooks_data):
        matchers = [h.get("matcher") for h in hooks_data["hooks"]["PostToolUse"]]
        assert "Write" in matchers

    def test_post_tool_use_has_edit_matcher(self, hooks_data):
        matchers = [h.get("matcher") for h in hooks_data["hooks"]["PostToolUse"]]
        assert "Edit" in matchers


# ---------------------------------------------------------------------------
# Hook scripts
# ---------------------------------------------------------------------------

class TestHookScripts:

    @pytest.fixture(params=["shaping-persistence-check.sh", "plan-activation-check.sh", "review-enforcement.sh"])
    def hook_script(self, request):
        return HOOKS_DIR / request.param

    def test_hook_script_exists(self, hook_script):
        assert hook_script.exists()

    def test_hook_script_is_executable(self, hook_script):
        mode = hook_script.stat().st_mode
        assert mode & stat.S_IXUSR, f"{hook_script.name} is not executable"

    def test_hook_script_has_shebang(self, hook_script):
        first_line = hook_script.read_text().split("\n")[0]
        assert first_line.startswith("#!/"), f"{hook_script.name} missing shebang"

    def test_hook_script_exits_zero_on_empty_input(self, hook_script, tmp_path):
        """Hooks must not crash on empty/malformed input."""
        import subprocess
        result = subprocess.run(
            ["bash", str(hook_script)],
            input="{}",
            capture_output=True, text=True,
            cwd=str(tmp_path),
            timeout=10,
        )
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# Skills
# ---------------------------------------------------------------------------

class TestSkillStructure:

    @pytest.fixture
    def skill_dirs(self):
        return [d for d in SKILLS_DIR.iterdir() if d.is_dir()]

    def test_skills_directory_exists(self):
        assert SKILLS_DIR.exists()

    def test_at_least_one_skill_exists(self, skill_dirs):
        assert len(skill_dirs) > 0

    def test_every_skill_has_skill_md(self, skill_dirs):
        missing = [d.name for d in skill_dirs if not (d / "SKILL.md").exists()]
        assert not missing, f"Skills missing SKILL.md: {missing}"

    def test_every_skill_md_has_yaml_frontmatter(self, skill_dirs):
        """SKILL.md must start with --- ... --- YAML frontmatter."""
        bad = []
        for d in skill_dirs:
            skill_file = d / "SKILL.md"
            if not skill_file.exists():
                continue
            text = skill_file.read_text()
            if not text.startswith("---"):
                bad.append(d.name)
        assert not bad, f"Skills with missing YAML frontmatter: {bad}"

    def test_every_skill_frontmatter_has_name(self, skill_dirs):
        bad = []
        for d in skill_dirs:
            skill_file = d / "SKILL.md"
            if not skill_file.exists():
                continue
            text = skill_file.read_text()
            if not text.startswith("---"):
                bad.append(d.name)
                continue
            parts = text.split("---", 2)
            if len(parts) < 3:
                bad.append(d.name)
                continue
            try:
                fm = yaml.safe_load(parts[1])
                if not fm or "name" not in fm:
                    bad.append(d.name)
            except yaml.YAMLError:
                bad.append(d.name)
        assert not bad, f"Skills with missing/invalid 'name' in frontmatter: {bad}"

    def test_every_skill_frontmatter_has_description(self, skill_dirs):
        bad = []
        for d in skill_dirs:
            skill_file = d / "SKILL.md"
            if not skill_file.exists():
                continue
            text = skill_file.read_text()
            if not text.startswith("---"):
                continue
            parts = text.split("---", 2)
            if len(parts) < 3:
                continue
            try:
                fm = yaml.safe_load(parts[1])
                if not fm or "description" not in fm:
                    bad.append(d.name)
            except yaml.YAMLError:
                bad.append(d.name)
        assert not bad, f"Skills with missing 'description' in frontmatter: {bad}"

    def test_skill_directory_name_matches_frontmatter_name(self, skill_dirs):
        mismatched = []
        for d in skill_dirs:
            skill_file = d / "SKILL.md"
            if not skill_file.exists():
                continue
            text = skill_file.read_text()
            if not text.startswith("---"):
                continue
            parts = text.split("---", 2)
            if len(parts) < 3:
                continue
            try:
                fm = yaml.safe_load(parts[1])
                if fm and fm.get("name") != d.name:
                    mismatched.append(f"{d.name} (frontmatter: {fm.get('name')})")
            except yaml.YAMLError:
                pass
        assert not mismatched, f"Skill dir/name mismatches: {mismatched}"

    def test_skill_references_resolve(self, skill_dirs):
        """References like ./references/foo.md in SKILL.md must exist."""
        broken = []
        for d in skill_dirs:
            skill_file = d / "SKILL.md"
            if not skill_file.exists():
                continue
            text = skill_file.read_text()
            # Find markdown links to local files
            import re
            for match in re.finditer(r'\[.*?\]\(\./(.+?)\)', text):
                ref_path = d / match.group(1)
                if not ref_path.exists():
                    broken.append(f"{d.name}: {match.group(1)}")
        assert not broken, f"Broken skill references: {broken}"


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

class TestCommandStructure:

    @pytest.fixture
    def command_files(self):
        return list(COMMANDS_DIR.glob("*.md"))

    def test_commands_directory_exists(self):
        assert COMMANDS_DIR.exists()

    def test_at_least_one_command_exists(self, command_files):
        assert len(command_files) > 0

    def test_every_command_is_valid_markdown(self, command_files):
        """Command files should not be empty."""
        empty = [f.name for f in command_files if f.stat().st_size == 0]
        assert not empty, f"Empty command files: {empty}"

    def test_every_command_has_matching_skill(self, command_files):
        """Each command .md should correspond to a skill directory."""
        orphaned = []
        for cmd in command_files:
            skill_name = cmd.stem  # e.g., "tdd.md" -> "tdd"
            skill_dir = SKILLS_DIR / skill_name
            if not skill_dir.exists():
                # Some commands map to differently-named skills
                # bootstrap.md -> bootstrap-agent-native
                alt_names = {
                    "bootstrap": "bootstrap-agent-native",
                    "gc": "garbage-collection",
                }
                alt = alt_names.get(skill_name)
                if alt and (SKILLS_DIR / alt).exists():
                    continue
                orphaned.append(cmd.name)
        assert not orphaned, f"Commands without matching skill: {orphaned}"


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------

class TestAgentStructure:

    def test_agents_directory_exists(self):
        agents_dir = PLUGIN_ROOT / "agents"
        assert agents_dir.exists()

    def test_agent_files_are_valid_markdown(self):
        agents_dir = PLUGIN_ROOT / "agents"
        if not agents_dir.exists():
            pytest.skip("No agents directory")
        for f in agents_dir.glob("*.md"):
            assert f.stat().st_size > 0, f"Empty agent file: {f.name}"
