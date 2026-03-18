"""Shared fixtures for ANR plugin tests."""

from __future__ import annotations

import json
import os
import subprocess
import stat
from pathlib import Path
from typing import Optional

import pytest

# Paths
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = PLUGIN_ROOT / "hooks"
SKILLS_DIR = PLUGIN_ROOT / "skills"
COMMANDS_DIR = PLUGIN_ROOT / "commands"
SCRIPTS_DIR = PLUGIN_ROOT / "scripts"


# ---------------------------------------------------------------------------
# Hook runner fixture
# ---------------------------------------------------------------------------

class HookRunner:
    """Runs a hook script with controlled stdin JSON and environment."""

    def __init__(self, hook_path: Path, work_dir: Path):
        self.hook_path = hook_path
        self.work_dir = work_dir

    def run(self, event: str, tool_name: str = "", tool_input: dict | None = None,
            extra_fields: dict | None = None, env_override: dict | None = None,
            timeout: int = 15) -> subprocess.CompletedProcess:
        payload = {
            "event": event,
            "tool_name": tool_name,
            "tool_input": tool_input or {},
        }
        if extra_fields:
            payload.update(extra_fields)

        env = os.environ.copy()
        env["CLAUDE_PLUGIN_ROOT"] = str(PLUGIN_ROOT)
        if env_override:
            env.update(env_override)

        return subprocess.run(
            ["bash", str(self.hook_path)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=str(self.work_dir),
            env=env,
            timeout=timeout,
        )


@pytest.fixture
def work_dir(tmp_path):
    """Create a minimal workspace with .claude/ directory."""
    (tmp_path / ".claude").mkdir()
    return tmp_path


@pytest.fixture
def review_hook(work_dir):
    return HookRunner(HOOKS_DIR / "review-enforcement.sh", work_dir)


@pytest.fixture
def shaping_hook(work_dir):
    return HookRunner(HOOKS_DIR / "shaping-persistence-check.sh", work_dir)


@pytest.fixture
def plan_hook(work_dir):
    return HookRunner(HOOKS_DIR / "plan-activation-check.sh", work_dir)


@pytest.fixture
def review_state_file(work_dir):
    """Return the path to the review state file inside the work dir."""
    return work_dir / ".claude" / "review-state.json"


def read_review_state(state_file: Path) -> dict:
    """Read and parse the review state JSON file."""
    if state_file.exists():
        return json.loads(state_file.read_text())
    return {"code_edits_since_review": 0, "self_review_passed": False, "agent_review_passed": False}


def write_review_state(state_file: Path, state: dict):
    """Write review state JSON."""
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state))


# ---------------------------------------------------------------------------
# Shaping doc helpers
# ---------------------------------------------------------------------------

def create_shaping_doc(work_dir: Path, name: str = "test-shaping.md",
                       subdir: str = "docs/design-docs", age_minutes: int = 0) -> Path:
    """Create a shaping doc with frontmatter. age_minutes=0 means 'just created'."""
    d = work_dir / subdir
    d.mkdir(parents=True, exist_ok=True)
    f = d / name
    f.write_text("---\nshaping: true\n---\n# Test Shaping\n")
    if age_minutes > 0:
        import time
        old_time = time.time() - (age_minutes * 60)
        os.utime(f, (old_time, old_time))
    return f


def create_exec_plan(work_dir: Path, name: str = "test-plan.md",
                     with_backlink: bool = True) -> Path:
    """Create a plan in docs/exec-plans/active/."""
    d = work_dir / "docs" / "exec-plans" / "active"
    d.mkdir(parents=True, exist_ok=True)
    f = d / name
    content = ""
    if with_backlink:
        content = "> **Source**: [test-shaping.md](../../design-docs/test-shaping.md)\n\n"
    content += "# Test Plan\n"
    f.write_text(content)
    return f
