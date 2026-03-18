"""Integration tests for scripts/sync-latest.sh.

Tests the script against real (temporary) git repos to verify:
- Repo type detection (flat, single, monorepo)
- Stash behavior for uncommitted changes
- Checkout master and pull
- Monorepo sub-repo discovery (via .git scan and repo-manifest.yaml)
- Dry-run mode
- --repo flag for single sub-repo sync
"""

import os
import stat
import subprocess
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "sync-latest.sh"


def run_sync(workspace: Path, *extra_args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    """Run sync-latest.sh against a workspace directory."""
    cmd = ["bash", str(SCRIPT_PATH), "--workspace", str(workspace), *extra_args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def init_git_repo(path: Path, branch: str = "master") -> None:
    """Initialize a git repo with an initial commit on the given branch."""
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", branch], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, capture_output=True, check=True)
    (path / "README.md").write_text("# Init\n")
    subprocess.run(["git", "add", "."], cwd=path, capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, capture_output=True, check=True)


def create_feature_branch(path: Path, branch: str = "feature/test") -> None:
    """Create and checkout a feature branch."""
    subprocess.run(["git", "checkout", "-b", branch], cwd=path, capture_output=True, check=True)


def add_uncommitted_file(path: Path, name: str = "dirty.txt") -> None:
    """Add an uncommitted file to make the working tree dirty."""
    (path / name).write_text("uncommitted change\n")


def get_current_branch(path: Path) -> str:
    """Get the current branch name."""
    result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=path, capture_output=True, text=True
    )
    return result.stdout.strip()


# ---------------------------------------------------------------------------
# Repo Type Detection
# ---------------------------------------------------------------------------

class TestRepoTypeDetection:
    """Verify the script correctly identifies repo structure."""

    def test_detects_flat_repo(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: flat" in result.stdout

    def test_detects_single_repo_with_src(self, tmp_path):
        init_git_repo(tmp_path)
        (tmp_path / "src").mkdir()
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: single" in result.stdout

    def test_detects_single_repo_with_lib(self, tmp_path):
        init_git_repo(tmp_path)
        (tmp_path / "lib").mkdir()
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: single" in result.stdout

    def test_detects_single_repo_with_app(self, tmp_path):
        init_git_repo(tmp_path)
        (tmp_path / "app").mkdir()
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: single" in result.stdout

    def test_detects_monorepo_with_manifest(self, tmp_path):
        init_git_repo(tmp_path)
        (tmp_path / "repo-manifest.yaml").write_text("domains: {}\n")
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: monorepo" in result.stdout

    def test_detects_monorepo_with_nested_git(self, tmp_path):
        init_git_repo(tmp_path)
        sub = tmp_path / "backend" / "my-svc"
        init_git_repo(sub)
        result = run_sync(tmp_path, "--dry-run")
        assert "Repo type: monorepo" in result.stdout


# ---------------------------------------------------------------------------
# Repo Count Display
# ---------------------------------------------------------------------------

class TestRepoCountDisplay:
    """Verify the script shows total repos to sync upfront."""

    def test_shows_count_for_single_repo(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path, "--dry-run")
        assert "Repos to sync: 1" in result.stdout

    def test_shows_count_for_monorepo(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "svc-a")
        init_git_repo(tmp_path / "svc-b")
        result = run_sync(tmp_path, "--dry-run")
        # 1 workspace + 2 sub-repos = 3
        assert "Repos to sync: 3" in result.stdout

    def test_shows_progress_indicator(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path, "--dry-run")
        assert "[1/1]" in result.stdout

    def test_shows_progress_for_monorepo(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "svc-a")
        result = run_sync(tmp_path, "--dry-run")
        assert "[1/2]" in result.stdout
        assert "[2/2]" in result.stdout


# ---------------------------------------------------------------------------
# Dry-Run Mode
# ---------------------------------------------------------------------------

class TestDryRun:
    """Verify dry-run mode does not modify the repo."""

    def test_dry_run_does_not_switch_branch(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        result = run_sync(tmp_path, "--dry-run")
        assert result.returncode == 0
        assert get_current_branch(tmp_path) == "feature/test"

    def test_dry_run_does_not_stash(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        add_uncommitted_file(tmp_path)
        result = run_sync(tmp_path, "--dry-run")
        assert result.returncode == 0
        assert (tmp_path / "dirty.txt").exists()
        assert "would stash" in result.stdout

    def test_dry_run_reports_would_checkout(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        result = run_sync(tmp_path, "--dry-run")
        assert "would checkout master" in result.stdout


# ---------------------------------------------------------------------------
# Stash Behavior
# ---------------------------------------------------------------------------

class TestStashBehavior:
    """Verify uncommitted changes are stashed before switching."""

    def test_stashes_uncommitted_changes(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        # Add a tracked modification (not just untracked) to trigger stash
        (tmp_path / "README.md").write_text("# Modified\n")

        result = run_sync(tmp_path)
        assert result.returncode == 0
        assert get_current_branch(tmp_path) == "master"
        # The modification should be stashed, README on master should be original
        assert (tmp_path / "README.md").read_text() == "# Init\n"

    def test_clean_tree_skips_stash(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path)
        assert result.returncode == 0
        assert "Working tree: clean" in result.stdout

    def test_stash_preserves_work(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        add_uncommitted_file(tmp_path)

        run_sync(tmp_path)

        # Switch back and pop stash to verify work is preserved
        subprocess.run(["git", "checkout", "feature/test"], cwd=tmp_path, capture_output=True, check=True)
        subprocess.run(["git", "stash", "pop"], cwd=tmp_path, capture_output=True, check=True)
        assert (tmp_path / "dirty.txt").exists()
        assert (tmp_path / "dirty.txt").read_text() == "uncommitted change\n"


# ---------------------------------------------------------------------------
# Branch Switching
# ---------------------------------------------------------------------------

class TestBranchSwitching:
    """Verify the script correctly switches to master."""

    def test_switches_to_master_from_feature_branch(self, tmp_path):
        init_git_repo(tmp_path)
        create_feature_branch(tmp_path, "feature/test")
        assert get_current_branch(tmp_path) == "feature/test"

        result = run_sync(tmp_path)
        assert result.returncode == 0
        assert get_current_branch(tmp_path) == "master"
        assert "Switched to: master" in result.stdout

    def test_stays_on_master_if_already_there(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path)
        assert result.returncode == 0
        assert "Already on: master" in result.stdout


# ---------------------------------------------------------------------------
# Monorepo Sub-Repo Sync
# ---------------------------------------------------------------------------

class TestMonorepoSync:
    """Verify all sub-repos in a monorepo are synced."""

    def test_syncs_workspace_and_all_subrepos(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "backend" / "svc-a")
        init_git_repo(tmp_path / "backend" / "svc-b")

        # Put sub-repos on feature branches
        create_feature_branch(tmp_path / "backend" / "svc-a", "feature/x")
        create_feature_branch(tmp_path / "backend" / "svc-b", "feature/y")

        result = run_sync(tmp_path)
        assert result.returncode == 0

        assert get_current_branch(tmp_path) == "master"
        assert get_current_branch(tmp_path / "backend" / "svc-a") == "master"
        assert get_current_branch(tmp_path / "backend" / "svc-b") == "master"

    def test_specific_repo_flag_syncs_only_one(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "backend" / "svc-a")
        init_git_repo(tmp_path / "backend" / "svc-b")

        create_feature_branch(tmp_path / "backend" / "svc-a", "feature/x")
        create_feature_branch(tmp_path / "backend" / "svc-b", "feature/y")

        result = run_sync(tmp_path, "--repo", "backend/svc-a")
        assert result.returncode == 0

        # svc-a should be on master, svc-b should still be on feature branch
        assert get_current_branch(tmp_path / "backend" / "svc-a") == "master"
        assert get_current_branch(tmp_path / "backend" / "svc-b") == "feature/y"


# ---------------------------------------------------------------------------
# Manifest-Based Discovery
# ---------------------------------------------------------------------------

class TestManifestDiscovery:
    """Verify repo-manifest.yaml is used when available."""

    def test_uses_manifest_for_repo_discovery(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "backend" / "svc-a")
        init_git_repo(tmp_path / "backend" / "svc-b")
        init_git_repo(tmp_path / "infra" / "terraform")

        # Write manifest that only lists svc-a and svc-b as own_git
        manifest = tmp_path / "repo-manifest.yaml"
        manifest.write_text(
            "_total_repos: 3\n"
            "domains:\n"
            "  backend:\n"
            "    svc-a:\n"
            "      own_git: true\n"
            "      language: python\n"
            "    svc-b:\n"
            "      own_git: true\n"
            "      language: go\n"
            "  infra:\n"
            "    terraform:\n"
            "      own_git: false\n"
            "      language: terraform\n"
        )

        result = run_sync(tmp_path, "--dry-run")
        assert result.returncode == 0
        assert "[manifest]" in result.stderr or "[manifest]" in result.stdout
        # Should list svc-a and svc-b but not terraform (own_git: false)
        assert "backend/svc-a" in result.stdout
        assert "backend/svc-b" in result.stdout

    def test_falls_back_to_git_scan_without_manifest(self, tmp_path):
        init_git_repo(tmp_path)
        init_git_repo(tmp_path / "svc-a")
        # No repo-manifest.yaml

        result = run_sync(tmp_path, "--dry-run")
        assert result.returncode == 0
        assert "svc-a" in result.stdout


# ---------------------------------------------------------------------------
# Summary Output
# ---------------------------------------------------------------------------

class TestSummaryOutput:
    """Verify the script produces clear summary output."""

    def test_reports_success_count(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path)
        assert "Synced: 1" in result.stdout
        assert "Failed: 0" in result.stdout

    def test_reports_ok_status(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path)
        assert "STATUS: OK" in result.stdout

    def test_exit_code_zero_on_success(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path)
        assert result.returncode == 0

    def test_shows_repo_list_before_sync(self, tmp_path):
        init_git_repo(tmp_path)
        result = run_sync(tmp_path, "--dry-run")
        assert "Repos to sync:" in result.stdout


# ---------------------------------------------------------------------------
# Script Properties
# ---------------------------------------------------------------------------

class TestScriptProperties:
    """Verify script file properties."""

    def test_script_exists(self):
        assert SCRIPT_PATH.exists(), f"sync-latest.sh not found at {SCRIPT_PATH}"

    def test_script_is_executable(self):
        assert SCRIPT_PATH.stat().st_mode & stat.S_IXUSR, "sync-latest.sh is not executable"

    def test_script_has_shebang(self):
        assert SCRIPT_PATH.read_text().startswith("#!/"), "sync-latest.sh missing shebang"

    def test_help_flag_works(self):
        result = subprocess.run(
            ["bash", str(SCRIPT_PATH), "--help"],
            capture_output=True, text=True, timeout=10
        )
        assert result.returncode == 0
        assert "Usage:" in result.stdout
