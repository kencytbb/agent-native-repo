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

    def test_shaping_has_test_case_auto_generation(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "auto-generat" in body.lower(), "Shaping should describe test case auto-generation"

    def test_shaping_detects_scenario_types(self, shaping_dir):
        body = parse_body(shaping_dir)
        for scenario in ["BE only", "BE + FE", "FE only"]:
            assert scenario in body, f"Missing scenario type: {scenario}"

    def test_shaping_has_13_test_types(self, shaping_dir):
        body = parse_body(shaping_dir)
        test_types = [
            "API", "Unit", "Integration", "Contract", "UI", "Navigation",
            "Accessibility", "Regression", "Backward", "E2E", "Edge",
            "Data integrity", "Performance",
        ]
        missing = [t for t in test_types if t.lower() not in body.lower()]
        assert not missing, f"Missing test types: {missing}"

    def test_shaping_test_cases_are_methodology_neutral(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "test specification" in body.lower(), "Test cases should be methodology-neutral specifications"

    def test_shaping_fe_is_platform_agnostic(self, shaping_dir):
        body = parse_body(shaping_dir)
        for platform in ["Web", "Mobile", "Desktop"]:
            assert platform in body, f"FE should mention platform: {platform}"

    def test_shaping_test_generation_is_optional(self, shaping_dir):
        body = parse_body(shaping_dir).lower()
        assert "skip" in body, "Test generation should be optional (skippable)"

    def test_shaping_test_cases_have_derived_from(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "Derived From" in body, "Test case table should have Derived From column"

    def test_shaping_test_cases_after_slicing(self, shaping_dir):
        body = parse_body(shaping_dir).lower()
        slice_pos = body.find("slicing")
        test_pos = body.find("test cases")
        assert slice_pos < test_pos, "Test case generation should come after slicing"

    # --- Repo Mapping (monorepo) ---

    def test_shaping_repo_mapping(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "Repo Mapping" in body, "Shaping should have Repo Mapping section"
        assert "repo-manifest.yaml" in body, "Repo Mapping should reference repo-manifest.yaml"

    def test_shaping_repo_mapping_repos_column(self, shaping_dir):
        body = parse_body(shaping_dir)
        assert "Repos" in body, "Slice summary table should have Repos column"

    def test_shaping_repo_mapping_after_slicing_before_test_auto_gen(self, shaping_dir):
        body = parse_body(shaping_dir).lower()
        slice_pos = body.find("slicing")
        repo_pos = body.find("### repo mapping")
        test_pos = body.find("test case auto")
        assert slice_pos < repo_pos < test_pos, "Repo Mapping must be after Slicing but before Test Case Auto-Generation"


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

    def test_ralph_wiggum_has_step_d_load_test_cases(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Step D" in body, "RWL should have Step D for loading shaping test cases"

    def test_ralph_wiggum_routes_regression_to_phase1(self, rwl_dir):
        body = parse_body(rwl_dir).lower()
        assert "scope guide" in body, "Regression tests should serve as scope guides in Phase 1"

    def test_ralph_wiggum_routes_new_behavior_to_phase2(self, rwl_dir):
        body = parse_body(rwl_dir).lower()
        assert "acceptance criteria" in body, "New behavior tests should be acceptance criteria in Phase 2"

    def test_ralph_wiggum_has_phase_2_5(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Phase 2.5" in body, "RWL should have Phase 2.5 coverage check"
        assert "Shaping Test Coverage Check" in body

    def test_ralph_wiggum_phase_2_5_mandatory_with_shaping(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Mandatory when shaping test cases exist" in body

    def test_ralph_wiggum_phase_2_5_skip_without_shaping(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Skip when no shaping test cases" in body

    def test_ralph_wiggum_phase_2_5_flags_gaps(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Flag gaps" in body, "Phase 2.5 should flag coverage gaps"
        assert "GAP" in body, "Phase 2.5 should show GAP status for uncovered test cases"

    def test_ralph_wiggum_fallback_without_shaping(self, rwl_dir):
        body = parse_body(rwl_dir).lower()
        assert "falls back" in body, "RWL should fall back to normal behavior without shaping test cases"

    def test_ralph_wiggum_phase_2_5_ordering(self, rwl_dir):
        body = parse_body(rwl_dir)
        phase2_pos = body.find("## Phase 2: TDD")
        phase25_pos = body.find("## Phase 2.5")
        phase3_pos = body.find("## Phase 3: Pre-Commit")
        assert phase2_pos < phase25_pos < phase3_pos, "Phase 2.5 must be between Phase 2 and Phase 3"

    # --- Multi-repo git scope in Phase 4 ---

    def test_ralph_wiggum_phase4_git_scope_check(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "check-git-scope.sh" in body, "Phase 4 should use check-git-scope.sh"
        assert "Identify git scopes" in body, "Phase 4 should identify git scopes before committing"

    def test_ralph_wiggum_phase4_per_subrepo_commits(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "For each affected sub-repo" in body, "Phase 4 should commit per sub-repo"

    def test_ralph_wiggum_phase4_no_root_git_add(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Never `git add -A` or `git add .` from the workspace root" in body

    def test_ralph_wiggum_phase4_scope_before_commit(self, rwl_dir):
        body = parse_body(rwl_dir)
        scope_pos = body.find("Identify git scopes")
        # Find the specific commit instruction in Phase 4, not earlier context
        commit_pos = body.find("**For each affected sub-repo**")
        assert scope_pos < commit_pos, "Git scope check must come before commit sequence"

    # --- Cross-repo review strategy in Phase 5 ---

    def test_ralph_wiggum_cross_repo_review(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "Cross-repo review strategy" in body, "Phase 5 should define cross-repo review strategy"

    def test_ralph_wiggum_independent_repo_reviews(self, rwl_dir):
        body = parse_body(rwl_dir)
        assert "each repo proceeds independently" in body
        assert "Do NOT hold back the passing repo" in body


# ---------------------------------------------------------------------------
# Execute Plan Phase Skill
# ---------------------------------------------------------------------------

class TestExecutePlanPhaseSkill:

    @pytest.fixture
    def epp_dir(self):
        d = SKILLS_DIR / "execute-plan-phase"
        if not d.exists():
            pytest.skip("execute-plan-phase skill not found")
        return d

    def test_execute_plan_phase_exists(self, epp_dir):
        assert (epp_dir / "SKILL.md").exists()

    def test_execute_plan_phase_name(self, epp_dir):
        fm = parse_frontmatter(epp_dir)
        assert fm["name"] == "execute-plan-phase"

    def test_execute_plan_phase_step_3b_branch_setup(self, epp_dir):
        body = parse_body(epp_dir)
        assert "Step 3b" in body, "Should have Step 3b for multi-repo branch setup"
        assert "multi-repo-apply.sh" in body, "Step 3b should use multi-repo-apply.sh"

    def test_execute_plan_phase_same_branch_name(self, epp_dir):
        body = parse_body(epp_dir)
        assert "same branch name" in body, "Should use same branch name across repos"

    def test_execute_plan_phase_skip_single_repo(self, epp_dir):
        body = parse_body(epp_dir)
        assert "Skip this step" in body, "Step 3b should be skippable for single-repo"

    def test_execute_plan_phase_git_scope_commits(self, epp_dir):
        body = parse_body(epp_dir)
        assert "check-git-scope.sh" in body, "Step 4 should use check-git-scope.sh"

    def test_execute_plan_phase_step_3b_before_step_4(self, epp_dir):
        body = parse_body(epp_dir)
        step3b_pos = body.find("Step 3b")
        step4_pos = body.find("Step 4: Implement")
        assert step3b_pos < step4_pos, "Step 3b must come before Step 4"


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
