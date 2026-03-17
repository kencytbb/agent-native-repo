"""Unit tests for plan-activation-check.sh hook."""

from conftest import create_shaping_doc, create_exec_plan


class TestRalphWiggumWithPlanPath:
    """PostToolUse after ralph-wiggum-loop with a plan path argument."""

    def test_plan_path_outside_active_without_copy_warns(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="feature-x-shaping.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": "docs/design-docs/feature-x-shaping.md"},
        )
        assert "PLAN ACTIVATION CHECK FAILED" in result.stdout

    def test_plan_path_outside_active_with_recent_copy_is_silent(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="feature-x-shaping.md")
        create_exec_plan(work_dir, name="feature-x.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": "docs/design-docs/feature-x-shaping.md"},
        )
        assert "PLAN ACTIVATION CHECK FAILED" not in result.stdout

    def test_plan_path_already_in_active_is_silent(self, plan_hook, work_dir):
        create_exec_plan(work_dir, name="feature-x.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": "docs/exec-plans/active/feature-x.md"},
        )
        assert "PLAN ACTIVATION CHECK FAILED" not in result.stdout

    def test_warning_mentions_source_file(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="login-shaping.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": "docs/design-docs/login-shaping.md"},
        )
        assert "login-shaping.md" in result.stdout


class TestRalphWiggumStandaloneMode:
    """PostToolUse after ralph-wiggum-loop with no arguments (standalone mode)."""

    def test_standalone_with_unactivated_designs_hints(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="feature-y-shaping.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": ""},
        )
        assert "PLAN ACTIVATION HINT" in result.stdout
        assert "feature-y-shaping.md" in result.stdout

    def test_standalone_with_no_designs_is_silent(self, plan_hook, work_dir):
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": ""},
        )
        assert "PLAN ACTIVATION HINT" not in result.stdout

    def test_standalone_with_already_activated_designs_is_silent(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="feature-z-shaping.md")
        create_exec_plan(work_dir, name="feature-z-shaping.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "ralph-wiggum-loop", "arguments": ""},
        )
        assert "PLAN ACTIVATION HINT" not in result.stdout


class TestExecutePlanPhase:
    """Same activation checks apply to execute-plan-phase skill."""

    def test_execute_plan_phase_checks_activation(self, plan_hook, work_dir):
        create_shaping_doc(work_dir, name="feature-w-shaping.md")
        result = plan_hook.run(
            "PostToolUse", "Skill",
            {"skill_name": "execute-plan-phase", "arguments": "docs/design-docs/feature-w-shaping.md"},
        )
        assert "PLAN ACTIVATION CHECK FAILED" in result.stdout


class TestBacklinkVerification:
    """PostToolUse Write/Edit to docs/exec-plans/active/ checks for back-link."""

    def test_write_to_active_without_backlink_warns(self, plan_hook, work_dir):
        plan_file = create_exec_plan(work_dir, name="feature-a.md", with_backlink=False)
        result = plan_hook.run(
            "PostToolUse", "Write",
            {"file_path": str(plan_file)},
        )
        assert "PLAN BACK-LINK MISSING" in result.stdout

    def test_write_to_active_with_backlink_is_silent(self, plan_hook, work_dir):
        plan_file = create_exec_plan(work_dir, name="feature-b.md", with_backlink=True)
        result = plan_hook.run(
            "PostToolUse", "Write",
            {"file_path": str(plan_file)},
        )
        assert "PLAN BACK-LINK MISSING" not in result.stdout

    def test_write_to_non_active_dir_is_silent(self, plan_hook, work_dir):
        result = plan_hook.run(
            "PostToolUse", "Write",
            {"file_path": "src/handler.py"},
        )
        assert "PLAN BACK-LINK MISSING" not in result.stdout


class TestUnrelatedSkills:
    """Hook should not fire for non-plan skills."""

    def test_tdd_skill_is_silent(self, plan_hook, work_dir):
        result = plan_hook.run("PostToolUse", "Skill", {"skill_name": "tdd"})
        assert result.returncode == 0
        assert result.stdout.strip() == ""

    def test_shaping_skill_is_silent(self, plan_hook, work_dir):
        result = plan_hook.run("PostToolUse", "Skill", {"skill_name": "shaping"})
        assert result.returncode == 0
        assert result.stdout.strip() == ""
