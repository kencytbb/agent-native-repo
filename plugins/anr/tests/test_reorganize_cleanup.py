"""Tests for reorganize_into_domains cleanup/dedup logic.

Verifies that when both flat (repo-root) and domain-nested copies of a
service exist, the bootstrap script correctly:
- Removes the flat duplicate when contents match
- Keeps the flat copy when contents differ
- Respects dry-run mode
"""

import sys
from pathlib import Path

import pytest

# Make the bootstrap script importable
SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts" / "agent"
sys.path.insert(0, str(SCRIPT_DIR))

bootstrap = __import__("bootstrap-agent-native")


def _make_service(base: Path, name: str, files: dict[str, str]) -> Path:
    """Create a service directory with the given files."""
    svc = base / name
    svc.mkdir(parents=True, exist_ok=True)
    for fname, content in files.items():
        (svc / fname).write_text(content)
    return svc


class TestDirsAreEquivalent:
    def test_identical_dirs(self, tmp_path):
        a = tmp_path / "a"
        b = tmp_path / "b"
        _make_service(tmp_path, "a", {"main.py": "print(1)", "README.md": "hi"})
        _make_service(tmp_path, "b", {"main.py": "print(1)", "README.md": "hi"})
        assert bootstrap._dirs_are_equivalent(a, b) is True

    def test_different_file_content(self, tmp_path):
        _make_service(tmp_path, "a", {"main.py": "print(1)"})
        _make_service(tmp_path, "b", {"main.py": "print(2)"})
        assert bootstrap._dirs_are_equivalent(tmp_path / "a", tmp_path / "b") is False

    def test_extra_file_in_source(self, tmp_path):
        _make_service(tmp_path, "a", {"main.py": "x", "extra.py": "y"})
        _make_service(tmp_path, "b", {"main.py": "x"})
        assert bootstrap._dirs_are_equivalent(tmp_path / "a", tmp_path / "b") is False

    def test_extra_file_in_dest(self, tmp_path):
        _make_service(tmp_path, "a", {"main.py": "x"})
        _make_service(tmp_path, "b", {"main.py": "x", "extra.py": "y"})
        assert bootstrap._dirs_are_equivalent(tmp_path / "a", tmp_path / "b") is False

    def test_nested_subdirs_identical(self, tmp_path):
        for name in ("a", "b"):
            base = tmp_path / name
            base.mkdir()
            sub = base / "pkg"
            sub.mkdir()
            (sub / "mod.py").write_text("code")
        assert bootstrap._dirs_are_equivalent(tmp_path / "a", tmp_path / "b") is True

    def test_nested_subdirs_differ(self, tmp_path):
        for name in ("a", "b"):
            base = tmp_path / name
            base.mkdir()
            sub = base / "pkg"
            sub.mkdir()
            (sub / "mod.py").write_text("code" if name == "a" else "different")
        assert bootstrap._dirs_are_equivalent(tmp_path / "a", tmp_path / "b") is False


class TestReorganizeCleanup:
    def _setup_repo(self, tmp_path, flat_files, domain_files):
        """Set up a repo with a flat service and a domain-nested copy."""
        repo = tmp_path / "repo"
        repo.mkdir()
        _make_service(repo, "my-service", flat_files)
        _make_service(repo / "backend", "my-service", domain_files)
        domains = {"backend": {"my-service": {}}}
        return repo, domains

    def test_cleanup_duplicate_source(self, tmp_path):
        files = {"app.py": "print('hello')", "config.yaml": "key: val"}
        repo, domains = self._setup_repo(tmp_path, files, files)

        log = bootstrap.reorganize_into_domains(domains, repo, dry_run=False)

        assert not (repo / "my-service").exists(), "flat duplicate should be removed"
        assert (repo / "backend" / "my-service").exists()
        assert any("CLEANED UP" in msg for msg in log)

    def test_cleanup_dry_run(self, tmp_path):
        files = {"app.py": "code"}
        repo, domains = self._setup_repo(tmp_path, files, files)

        log = bootstrap.reorganize_into_domains(domains, repo, dry_run=True)

        assert (repo / "my-service").exists(), "dry-run should not delete"
        assert any("WOULD CLEANUP" in msg for msg in log)

    def test_skip_when_contents_differ(self, tmp_path):
        repo, domains = self._setup_repo(
            tmp_path,
            {"app.py": "version_A"},
            {"app.py": "version_B"},
        )

        log = bootstrap.reorganize_into_domains(domains, repo, dry_run=False)

        assert (repo / "my-service").exists(), "differing source should be kept"
        assert any("source differs" in msg for msg in log)

    def test_normal_move_still_works(self, tmp_path):
        """When only the flat copy exists, it should move normally."""
        repo = tmp_path / "repo"
        repo.mkdir()
        _make_service(repo, "svc", {"main.py": "x"})
        domains = {"infra": {"svc": {}}}

        log = bootstrap.reorganize_into_domains(domains, repo, dry_run=False)

        assert not (repo / "svc").exists()
        assert (repo / "infra" / "svc" / "main.py").exists()
        assert any("MOVED" in msg for msg in log)


class TestLooksLikeRepoRoot:
    def test_dir_with_git(self, tmp_path):
        (tmp_path / ".git").mkdir()
        assert bootstrap._looks_like_repo_root(tmp_path) is True

    def test_dir_with_service_children(self, tmp_path):
        """A dir containing service-like subdirs is a valid target."""
        svc = tmp_path / "my-service"
        svc.mkdir()
        (svc / "requirements.txt").write_text("flask")
        assert bootstrap._looks_like_repo_root(tmp_path) is True

    def test_dir_with_nested_domain_services(self, tmp_path):
        """A dir containing domain/service structure is a valid target."""
        svc = tmp_path / "backend" / "my-svc"
        svc.mkdir(parents=True)
        (svc / "package.json").write_text("{}")
        assert bootstrap._looks_like_repo_root(tmp_path) is True

    def test_single_project_dir(self, tmp_path):
        """A dir that is itself a service is a valid target."""
        (tmp_path / "requirements.txt").write_text("flask")
        assert bootstrap._looks_like_repo_root(tmp_path) is True

    def test_empty_dir(self, tmp_path):
        assert bootstrap._looks_like_repo_root(tmp_path) is False


class TestResolveBootstrapRoot:
    def test_respects_explicit_path_with_services(self, tmp_path):
        """When user provides a path with services, stay there — don't walk up."""
        # Parent has .git (like AI-Practical workspace)
        parent = tmp_path / "workspace"
        parent.mkdir()
        (parent / ".git").mkdir()

        # Target dir has services but no .git (like investment/)
        target = parent / "investment"
        target.mkdir()
        svc = target / "account" / "my-svc"
        svc.mkdir(parents=True)
        (svc / "serverless.yml").write_text("service: my-svc")

        result = bootstrap._resolve_bootstrap_root(target)
        assert result == target.resolve()

    def test_walks_up_when_inside_service_dir(self, tmp_path):
        """When user is inside a service subdir, walk up to bootstrapped root."""
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "repo-manifest.yaml").write_text("domains: {}")
        svc = repo / "backend" / "my-svc"
        svc.mkdir(parents=True)

        result = bootstrap._resolve_bootstrap_root(svc)
        assert result == repo.resolve()

    def test_uses_path_with_own_git(self, tmp_path):
        """A dir with its own .git is always used directly."""
        parent = tmp_path / "workspace"
        parent.mkdir()
        (parent / ".git").mkdir()

        child = parent / "sub-repo"
        child.mkdir()
        (child / ".git").mkdir()

        result = bootstrap._resolve_bootstrap_root(child)
        assert result == child.resolve()

    def test_fallback_to_given_path(self, tmp_path):
        """Empty dir with no parent .git falls back to itself."""
        target = tmp_path / "empty-project"
        target.mkdir()

        result = bootstrap._resolve_bootstrap_root(target)
        assert result == target.resolve()

    def test_rerun_walks_up_to_manifest(self, tmp_path):
        """With rerun=True, walks up to find existing repo-manifest.yaml."""
        # Bootstrapped root with manifest
        root = tmp_path / "investment"
        root.mkdir()
        (root / "repo-manifest.yaml").write_text("domains: {}")

        # Subdirectory that also has services (like account/)
        subdir = root / "account"
        subdir.mkdir()
        svc = subdir / "my-svc"
        svc.mkdir()
        (svc / "serverless.yml").write_text("service: my-svc")

        # rerun=False stays at account/ (has services)
        result = bootstrap._resolve_bootstrap_root(subdir, rerun=False)
        assert result == subdir.resolve()

        # rerun=True walks up to investment/ (has manifest)
        result = bootstrap._resolve_bootstrap_root(subdir, rerun=True)
        assert result == root.resolve()

    def test_rerun_falls_back_to_repo_root_when_no_manifest(self, tmp_path):
        """With rerun=True but no manifest anywhere, still uses valid root."""
        parent = tmp_path / "workspace"
        parent.mkdir()
        (parent / ".git").mkdir()

        target = parent / "investment"
        target.mkdir()
        svc = target / "backend" / "my-svc"
        svc.mkdir(parents=True)
        (svc / "package.json").write_text("{}")

        # No manifest anywhere — rerun falls through to repo-root check
        result = bootstrap._resolve_bootstrap_root(target, rerun=True)
        assert result == target.resolve()
