"""Skill behavior simulation tests.

These tests validate that skill SKILL.md files describe coherent workflows
by checking structural properties of their instructions — phases, references,
tool allowlists, and expected inputs/outputs.
"""

import re
from pathlib import Path

import pytest
import yaml

from conftest import SKILLS_DIR


def parse_frontmatter(skill_dir: Path) -> dict:
    """Parse YAML frontmatter from a SKILL.md file."""
    text = (skill_dir / "SKILL.md").read_text()
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        return yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}


def parse_body(skill_dir: Path) -> str:
    """Parse the body (after frontmatter) from a SKILL.md file."""
    text = (skill_dir / "SKILL.md").read_text()
    if not text.startswith("---"):
        return text
    parts = text.split("---", 2)
    return parts[2] if len(parts) >= 3 else ""


def get_all_skills() -> list[Path]:
    return [d for d in SKILLS_DIR.iterdir() if d.is_dir() and (d / "SKILL.md").exists()]


# ---------------------------------------------------------------------------
# TDD Skill
# ---------------------------------------------------------------------------

class TestTddSkill:

    @pytest.fixture
    def tdd_dir(self):
        d = SKILLS_DIR / "tdd"
        if not d.exists():
            pytest.skip("tdd skill not found")
        return d

    def test_tdd_has_reference_docs(self, tdd_dir):
        expected = ["tests.md", "mocking.md", "interface-design.md", "deep-modules.md", "refactoring.md"]
        for name in expected:
            assert (tdd_dir / name).exists(), f"Missing TDD reference: {name}"

    def test_tdd_references_red_green_refactor(self, tdd_dir):
        body = parse_body(tdd_dir)
        assert "red" in body.lower() and "green" in body.lower(), "TDD skill should mention red-green-refactor"

    def test_tdd_skill_name(self, tdd_dir):
        fm = parse_frontmatter(tdd_dir)
        assert fm["name"] == "tdd"


# ---------------------------------------------------------------------------
# Self-Review Skill
# ---------------------------------------------------------------------------

class TestSelfReviewSkill:

    @pytest.fixture
    def sr_dir(self):
        d = SKILLS_DIR / "self-review"
        if not d.exists():
            pytest.skip("self-review skill not found")
        return d

    def test_self_review_has_blocking_checks(self, sr_dir):
        body = parse_body(sr_dir)
        # Should reference 7 blocking checks
        assert "Check 1" in body
        assert "Check 7" in body

    def test_self_review_has_non_blocking_warnings(self, sr_dir):
        body = parse_body(sr_dir)
        assert "Warning 1" in body

    def test_self_review_has_iteration_logic(self, sr_dir):
        body = parse_body(sr_dir)
        assert "3 iterations" in body or "Maximum 3" in body

    def test_self_review_mentions_escalation(self, sr_dir):
        body = parse_body(sr_dir)
        assert "ESCALATION" in body or "escalate" in body.lower()


# ---------------------------------------------------------------------------
# Agent-Review Skill
# ---------------------------------------------------------------------------

class TestAgentReviewSkill:

    @pytest.fixture
    def ar_dir(self):
        d = SKILLS_DIR / "agent-review"
        if not d.exists():
            pytest.skip("agent-review skill not found")
        return d

    def test_agent_review_exists(self, ar_dir):
        assert (ar_dir / "SKILL.md").exists()

    def test_agent_review_name(self, ar_dir):
        fm = parse_frontmatter(ar_dir)
        assert fm["name"] == "agent-review"


# ---------------------------------------------------------------------------
# Shaping Skill
# ---------------------------------------------------------------------------

class TestShapingSkill:

    @pytest.fixture
    def shaping_dir(self):
        d = SKILLS_DIR / "shaping"
        if not d.exists():
            pytest.skip("shaping skill not found")
        return d

    def test_shaping_exists(self, shaping_dir):
        assert (shaping_dir / "SKILL.md").exists()

    def test_shaping_mentions_requirements(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "requirement" in body.lower()

    def test_shaping_mentions_fit_check(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "fit" in body.lower()


# ---------------------------------------------------------------------------
# Breadboarding Skill
# ---------------------------------------------------------------------------

class TestBreadboardingSkill:

    @pytest.fixture
    def bb_dir(self):
        d = SKILLS_DIR / "breadboarding"
        if not d.exists():
            pytest.skip("breadboarding skill not found")
        return d

    def test_breadboarding_exists(self, bb_dir):
        assert (bb_dir / "SKILL.md").exists()

    def test_breadboarding_mentions_affordances(self, bb_dir):
        body = parse_body(bb_dir)
        assert "affordance" in body.lower()

    def test_breadboarding_mentions_wiring(self, bb_dir):
        body = parse_body(bb_dir)
        assert "wiring" in body.lower()


# ---------------------------------------------------------------------------
# Ralph Wiggum Loop Skill
# ---------------------------------------------------------------------------

class TestRalphWiggumLoopSkill:

    @pytest.fixture
    def rwl_dir(self):
        d = SKILLS_DIR / "ralph-wiggum-loop"
        if not d.exists():
            pytest.skip("ralph-wiggum-loop skill not found")
        return d

    def test_ralph_wiggum_exists(self, rwl_dir):
        assert (rwl_dir / "SKILL.md").exists()

    def test_ralph_wiggum_has_phases(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Phase 0" in body or "phase 0" in body.lower()

    def test_ralph_wiggum_references_self_review(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "self-review" in body.lower()

    def test_ralph_wiggum_references_agent_review(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "agent-review" in body.lower()


# ---------------------------------------------------------------------------
# Bootstrap Skill
# ---------------------------------------------------------------------------

class TestBootstrapSkill:

    @pytest.fixture
    def bootstrap_dir(self):
        d = SKILLS_DIR / "bootstrap-agent-native"
        if not d.exists():
            pytest.skip("bootstrap-agent-native skill not found")
        return d

    def test_bootstrap_exists(self, bootstrap_dir):
        assert (bootstrap_dir / "SKILL.md").exists()

    def test_bootstrap_name(self, bootstrap_dir):
        fm = parse_frontmatter(bootstrap_dir)
        assert fm["name"] == "bootstrap-agent-native"


# ---------------------------------------------------------------------------
# Create Exec Plan Skill
# ---------------------------------------------------------------------------

class TestCreateExecPlanSkill:

    @pytest.fixture
    def cep_dir(self):
        d = SKILLS_DIR / "create-exec-plan"
        if not d.exists():
            pytest.skip("create-exec-plan skill not found")
        return d

    def test_create_exec_plan_exists(self, cep_dir):
        assert (cep_dir / "SKILL.md").exists()

    def test_create_exec_plan_mentions_phases(self, cep_dir):
        body = parse_body(cep_dir)
        assert "phase" in body.lower()


# ---------------------------------------------------------------------------
# Cross-cutting: allowed-tools consistency
# ---------------------------------------------------------------------------

class TestAllowedToolsConsistency:
    """Skills with allowed-tools frontmatter should only list valid tool patterns."""

    KNOWN_TOOLS = {
        "Read", "Write", "Edit", "Grep", "Glob", "Bash", "Agent",
        "Skill", "AskUserQuestion", "WebFetch", "LSP", "NotebookEdit",
    }

    def test_allowed_tools_reference_known_tools(self):
        bad = []
        for skill_dir in get_all_skills():
            fm = parse_frontmatter(skill_dir)
            allowed = fm.get("allowed-tools", [])
            if not allowed:
                continue
            for tool_spec in allowed:
                # allowed-tools can be "Read" or "Bash(make *)" etc.
                base_tool = tool_spec.split("(")[0].strip()
                if base_tool not in self.KNOWN_TOOLS:
                    bad.append(f"{skill_dir.name}: {tool_spec}")
        assert not bad, f"Skills referencing unknown tools: {bad}"


# ---------------------------------------------------------------------------
# Cross-cutting: user-invocable skills must have commands
# ---------------------------------------------------------------------------

class TestUserInvocableSkillsHaveCommands:

    def test_user_invocable_skills_have_matching_commands(self):
        commands_dir = SKILLS_DIR.parent / "commands"
        missing = []
        for skill_dir in get_all_skills():
            fm = parse_frontmatter(skill_dir)
            if fm.get("user-invocable") is True:
                skill_name = fm["name"]
                # Check if a command file exists
                alt_names = {
                    "bootstrap-agent-native": "bootstrap",
                    "garbage-collection": "gc",
                }
                cmd_name = alt_names.get(skill_name, skill_name)
                if not (commands_dir / f"{cmd_name}.md").exists():
                    missing.append(skill_name)
        assert not missing, f"User-invocable skills without commands: {missing}"
