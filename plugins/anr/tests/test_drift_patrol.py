"""Tests for drift-patrol.sh script.

Covers V4: drift patrol orchestrator that runs GC + self-evolve,
collects results, filters by severity, and optionally creates PRs.
"""
import os
import subprocess
import stat
import textwrap

import pytest

SCRIPT_PATH = os.path.join(
    os.path.dirname(__file__), "..", "scripts", "drift-patrol.sh"
)


@pytest.fixture
def workspace(tmp_path):
    return tmp_path


def write_script(workspace, name, content, exit_code=0):
    """Write a mock script that outputs content and exits with given code."""
    script_path = workspace / name
    script_path.write_text(textwrap.dedent(f"""\
        #!/usr/bin/env bash
        cat <<'MOCK_OUTPUT'
        {content}
        MOCK_OUTPUT
        exit {exit_code}
    """))
    script_path.chmod(script_path.stat().st_mode | stat.S_IEXEC)
    return script_path


def run_drift_patrol(workspace, extra_args=None, env_overrides=None):
    """Run drift-patrol.sh with mocked dependencies."""
    env = os.environ.copy()
    env["DRIFT_PATROL_ROOT"] = str(workspace)
    # Point to mock scripts
    env["DRIFT_PATROL_GC_CMD"] = str(workspace / "mock-gc.sh")
    env["DRIFT_PATROL_DRIFT_CMD"] = str(workspace / "mock-drift.sh")
    env["DRIFT_PATROL_DRY_RUN"] = "1"  # default to dry-run in tests
    if env_overrides:
        env.update(env_overrides)
    cmd = ["bash", SCRIPT_PATH]
    if extra_args:
        cmd.extend(extra_args)
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    return result.returncode, result.stdout, result.stderr


class TestDryRunMode:
    def test_dry_run_prints_report(self, workspace):
        write_script(workspace, "mock-gc.sh", "[GP-2] handler.py:12 — no input validation")
        write_script(workspace, "mock-drift.sh", "DRIFT: skill_foo.feature missing scenario for step 3")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert exit_code == 0
        assert "DRIFT PATROL REPORT" in stdout

    def test_dry_run_does_not_create_branch(self, workspace):
        write_script(workspace, "mock-gc.sh", "[GP-2] handler.py:12 — violation")
        write_script(workspace, "mock-drift.sh", "")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert "git push" not in stdout
        assert "pullrequests" not in stdout

    def test_dry_run_shows_violations(self, workspace):
        write_script(workspace, "mock-gc.sh", "[GP-2] handler.py:12 — no input validation\n[dead-code] service.py:3 — unused import json")
        write_script(workspace, "mock-drift.sh", "DRIFT: skill_foo missing coverage")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert "handler.py" in stdout or "GP-2" in stdout
        assert "service.py" in stdout or "dead-code" in stdout


class TestNoViolations:
    def test_clean_run_exits_0(self, workspace):
        write_script(workspace, "mock-gc.sh", "")
        write_script(workspace, "mock-drift.sh", "")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert exit_code == 0
        assert "no violations" in stdout.lower() or "clean" in stdout.lower()


class TestSeverityFiltering:
    def test_includes_high_severity(self, workspace):
        write_script(workspace, "mock-gc.sh", "[GP-2] handler.py:12 — no input validation")
        write_script(workspace, "mock-drift.sh", "")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert "GP-2" in stdout or "handler.py" in stdout

    def test_includes_medium_severity(self, workspace):
        write_script(workspace, "mock-gc.sh", "[dead-code] service.py:3 — unused import")
        write_script(workspace, "mock-drift.sh", "")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        assert "dead-code" in stdout or "service.py" in stdout


class TestScriptExecutable:
    def test_script_exists_and_runs(self, workspace):
        write_script(workspace, "mock-gc.sh", "")
        write_script(workspace, "mock-drift.sh", "")
        exit_code, stdout, stderr = run_drift_patrol(workspace, ["--dry-run"])
        # Should not crash with a bash error
        assert exit_code in (0, 1), f"Unexpected exit {exit_code}. stderr: {stderr}"
