"""Tests for scripts/self-evolve/write-feedback.py."""

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN_ROOT / "scripts" / "self-evolve" / "write-feedback.py"


class TestWriteFeedbackScript:
    """Integration tests — run the actual script and verify output."""

    def test_creates_feedback_file(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "bug",
             "--skill", "tdd",
             "--what", "Test issue description",
             "--evidence", "User did X, skill did Y",
             "--expected", "Skill should do Z",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        assert result.returncode == 0
        assert "ANR feedback saved locally" in result.stdout

        # Verify file exists
        feedback_dir = tmp_path / ".anr" / "feedback"
        assert feedback_dir.exists()
        files = list(feedback_dir.glob("*.md"))
        assert len(files) == 1

    def test_feedback_file_has_frontmatter(self, tmp_path):
        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "gap",
             "--skill", "self-review",
             "--what", "Missing ruff detection",
             "--evidence", "User ran ruff manually",
             "--expected", "Skill detects ruff config",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        files = list((tmp_path / ".anr" / "feedback").glob("*.md"))
        content = files[0].read_text()

        # Parse frontmatter
        parts = content.split("---", 2)
        assert len(parts) >= 3
        fm = yaml.safe_load(parts[1])
        assert fm["type"] == "gap"
        assert fm["skill"] == "self-review"
        assert "plugin-version" in fm
        assert "date" in fm

    def test_feedback_file_has_sections(self, tmp_path):
        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "unclear",
             "--skill", "bootstrap-agent-native",
             "--what", "Confusing output",
             "--evidence", "Agent misread instructions",
             "--expected", "Clear instructions",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        files = list((tmp_path / ".anr" / "feedback").glob("*.md"))
        content = files[0].read_text()
        assert "## What happened" in content
        assert "## Session evidence" in content
        assert "## Expected" in content

    def test_creates_gitignore_entry(self, tmp_path):
        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "bug",
             "--skill", "tdd",
             "--what", "Test",
             "--evidence", "Evidence",
             "--expected", "Expected",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        gitignore = tmp_path / ".gitignore"
        assert gitignore.exists()
        assert ".anr/feedback/" in gitignore.read_text()

    def test_appends_to_existing_gitignore(self, tmp_path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("node_modules/\n.env\n")

        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "bug",
             "--skill", "tdd",
             "--what", "Test",
             "--evidence", "Evidence",
             "--expected", "Expected",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        content = gitignore.read_text()
        assert "node_modules/" in content  # preserved
        assert ".anr/feedback/" in content  # added

    def test_does_not_duplicate_gitignore_entry(self, tmp_path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text(".anr/feedback/\n")

        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "bug",
             "--skill", "tdd",
             "--what", "Test",
             "--evidence", "Evidence",
             "--expected", "Expected",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        content = gitignore.read_text()
        assert content.count(".anr/feedback/") == 1

    def test_prompts_mcp_installation(self, tmp_path):
        result = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "bug",
             "--skill", "tdd",
             "--what", "Test",
             "--evidence", "Evidence",
             "--expected", "Expected",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        assert "claude mcp add" in result.stdout

    def test_filename_contains_date_and_skill(self, tmp_path):
        subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "gap",
             "--skill", "tdd",
             "--what", "Async test pattern missing",
             "--evidence", "Evidence",
             "--expected", "Expected",
             "--work-dir", str(tmp_path)],
            capture_output=True, text=True, timeout=10
        )
        files = list((tmp_path / ".anr" / "feedback").glob("*.md"))
        name = files[0].name
        assert "tdd" in name
        assert "async" in name.lower()

    def test_rejects_invalid_type(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--type", "invalid",
             "--skill", "tdd",
             "--what", "Test",
             "--evidence", "Evidence",
             "--expected", "Expected"],
            capture_output=True, text=True, timeout=10
        )
        assert result.returncode != 0
