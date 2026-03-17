"""Unit tests for review-enforcement.sh hook."""

import json
from conftest import read_review_state, write_review_state


class TestCodeEditTracking:
    """PostToolUse Write/Edit events for code files."""

    def test_editing_python_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/handler.py"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_typescript_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "src/index.ts"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_java_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/Main.java"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_go_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "pkg/server.go"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_kotlin_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/App.kt"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_swift_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "Sources/View.swift"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_shell_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "scripts/deploy.sh"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_test_file_increments_counter(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "tests/test_main.py"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 1

    def test_editing_markdown_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "docs/README.md"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_editing_json_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "config/settings.json"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_editing_yaml_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "deploy.yaml"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_editing_agents_md_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": "AGENTS.md"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_editing_context_md_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "svc/CONTEXT.md"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_editing_claude_dir_does_not_increment(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Write", {"file_path": ".claude/settings.json"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_cumulative_edits(self, review_hook, review_state_file):
        for i in range(3):
            review_hook.run("PostToolUse", "Edit", {"file_path": f"src/file{i}.py"})
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 3

    def test_code_edit_resets_review_flags(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 0,
            "self_review_passed": True,
            "agent_review_passed": True,
        })
        review_hook.run("PostToolUse", "Edit", {"file_path": "src/handler.py"})
        state = read_review_state(review_state_file)
        assert state["self_review_passed"] is False
        assert state["agent_review_passed"] is False


class TestReviewReminder:
    """Reminder triggered after 5+ code edits."""

    def test_five_edits_triggers_reminder(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 4,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/handler.py"})
        assert "REVIEW REMINDER" in result.stdout

    def test_four_edits_stays_silent(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 3,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/handler.py"})
        assert "REVIEW REMINDER" not in result.stdout

    def test_reminder_includes_edit_count(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 9,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Edit", {"file_path": "src/handler.py"})
        assert "10" in result.stdout


class TestSelfReviewCompletion:
    """PostToolUse Skill self-review events."""

    def test_self_review_marks_passed(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 5,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "self-review"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["self_review_passed"] is True

    def test_self_review_resets_edit_counter(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 7,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        review_hook.run("PostToolUse", "Skill", {"skill_name": "self-review"})
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_self_review_prompts_agent_review(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 5,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "self-review"})
        assert "agent-review" in result.stdout.lower()

    def test_self_review_no_prompt_if_agent_already_passed(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 5,
            "self_review_passed": False,
            "agent_review_passed": True,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "self-review"})
        assert "RUN THIS NOW" not in result.stdout


class TestAgentReviewCompletion:
    """PostToolUse Skill agent-review events."""

    def test_agent_review_after_self_review_marks_passed(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 0,
            "self_review_passed": True,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "agent-review"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["agent_review_passed"] is True

    def test_agent_review_before_self_review_warns(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 3,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "agent-review"})
        assert "REVIEW ORDER WARNING" in result.stdout

    def test_agent_review_before_self_review_does_not_mark_passed(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 3,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        review_hook.run("PostToolUse", "Skill", {"skill_name": "agent-review"})
        state = read_review_state(review_state_file)
        assert state["agent_review_passed"] is False


class TestRalphWiggumReset:
    """ralph-wiggum-loop resets all review state."""

    def test_ralph_wiggum_resets_all_state(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 10,
            "self_review_passed": True,
            "agent_review_passed": True,
        })
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "ralph-wiggum-loop"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0
        assert state["self_review_passed"] is False
        assert state["agent_review_passed"] is False


class TestStopEvent:
    """Stop event with pending reviews."""

    def test_stop_with_unreviewed_edits_warns(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 3,
            "self_review_passed": False,
            "agent_review_passed": False,
        })
        result = review_hook.run("Stop")
        assert "REVIEW GATE WARNING" in result.stdout
        assert "self-review" in result.stdout.lower()

    def test_stop_with_self_review_done_but_no_agent_review_warns(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 0,
            "self_review_passed": True,
            "agent_review_passed": False,
        })
        result = review_hook.run("Stop")
        assert "REVIEW GATE WARNING" in result.stdout
        assert "agent-review" in result.stdout.lower()

    def test_stop_with_all_reviews_done_is_silent(self, review_hook, review_state_file):
        write_review_state(review_state_file, {
            "code_edits_since_review": 0,
            "self_review_passed": True,
            "agent_review_passed": True,
        })
        result = review_hook.run("Stop")
        assert "REVIEW GATE WARNING" not in result.stdout

    def test_stop_with_no_edits_is_silent(self, review_hook, review_state_file):
        result = review_hook.run("Stop")
        assert "REVIEW GATE WARNING" not in result.stdout


class TestUnrelatedEvents:
    """Events the hook should ignore."""

    def test_ignores_read_tool(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Read", {"file_path": "src/handler.py"})
        assert result.returncode == 0
        state = read_review_state(review_state_file)
        assert state["code_edits_since_review"] == 0

    def test_ignores_bash_tool(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Bash", {"command": "make test"})
        assert result.returncode == 0

    def test_ignores_unrelated_skill(self, review_hook, review_state_file):
        result = review_hook.run("PostToolUse", "Skill", {"skill_name": "tdd"})
        assert result.returncode == 0
        assert result.stdout.strip() == ""
