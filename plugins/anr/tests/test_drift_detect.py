"""Tests for scripts/self-evolve/drift-detect.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN_ROOT / "scripts" / "self-evolve" / "drift-detect.py"


class TestDriftDetectScript:
    """Integration tests — run the actual script and verify output."""

    def test_script_runs_successfully(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert result.returncode == 0, f"Script failed:\n{result.stderr}"
        assert "SELF-EVOLVE REPORT" in result.stdout

    def test_report_contains_spec_results(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "SPEC RESULTS:" in result.stdout
        assert "Passed:" in result.stdout
        assert "Failed:" in result.stdout

    def test_report_contains_coverage(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "SPECCED skills" in result.stdout
        assert "UNSPECCED skills" in result.stdout

    def test_report_contains_actions(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert "ACTIONS NEEDED:" in result.stdout

    def test_json_output_is_valid(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert "spec_results" in data
        assert "specced_skills" in data
        assert "unspecced_skills" in data

    def test_json_spec_results_have_counts(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        data = json.loads(result.stdout)
        sr = data["spec_results"]
        assert sr["total"] > 0
        assert sr["passed"] > 0
        assert sr["failed"] == 0  # all specs should pass in clean state

    def test_json_specced_skills_include_known_skills(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        data = json.loads(result.stdout)
        specced = data["specced_skills"]
        assert "tdd" in specced
        assert "self-review" in specced
        assert "self-evolve" in specced

    def test_json_unspecced_skills_exist(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            capture_output=True, text=True,
            cwd=str(PLUGIN_ROOT), timeout=120
        )
        data = json.loads(result.stdout)
        assert len(data["unspecced_skills"]) > 0


class TestDriftDetectFunctions:
    """Unit tests for individual functions."""

    def setup_method(self):
        # Import the module
        sys.path.insert(0, str(SCRIPT.parent))
        import importlib
        spec = importlib.util.spec_from_file_location("drift_detect", SCRIPT)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_find_all_skills_returns_list(self):
        skills = self.mod.find_all_skills()
        assert isinstance(skills, list)
        assert len(skills) > 0
        assert "tdd" in skills
        assert "self-evolve" in skills

    def test_find_specced_skills_returns_dict(self):
        specced = self.mod.find_specced_skills()
        assert isinstance(specced, dict)
        assert "tdd" in specced

    def test_count_scenarios_positive(self):
        feature_file = PLUGIN_ROOT / "tests" / "features" / "skill_tdd.feature"
        count = self.mod.count_scenarios(feature_file)
        assert count > 0

    def test_extract_skill_sections_returns_headings(self):
        sections = self.mod.extract_skill_sections("tdd")
        assert len(sections) > 0

    def test_extract_scenario_names(self):
        feature_file = PLUGIN_ROOT / "tests" / "features" / "skill_tdd.feature"
        names = self.mod.extract_scenario_names([feature_file])
        assert len(names) > 0
        assert any("public interface" in n.lower() for n in names)
