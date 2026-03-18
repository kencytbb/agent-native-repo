"""Tests for scripts/self-evolve/dogfood-fix.py."""

import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN_ROOT / "scripts" / "self-evolve" / "dogfood-fix.py"


class TestDogfoodFixScript:
    """Integration tests — run the actual script and verify output."""

    def test_script_runs_successfully(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert result.returncode == 0

    def test_outputs_running_message(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "Running drift detection" in result.stdout

    def test_outputs_spec_summary(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "Specs:" in result.stdout
        assert "passed" in result.stdout

    def test_outputs_coverage_summary(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "Coverage:" in result.stdout
        assert "skills specced" in result.stdout

    def test_outputs_fix_plan_when_unspecced_skills_exist(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        # We know there are unspecced skills, so fix plan should appear
        assert "DOGFOOD FIX PLAN" in result.stdout

    def test_fix_plan_lists_unspecced_skills(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "agent-review" in result.stdout  # known unspecced skill

    def test_fix_plan_includes_verify_step(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "Verify fixes" in result.stdout
        assert "drift-detect.py" in result.stdout

    def test_suggests_self_evolve_at_end(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "/anr:self-evolve" in result.stdout
