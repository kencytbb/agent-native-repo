"""Tests for bootstrap-agent-native.py."""

import sys
from pathlib import Path

import pytest

# Add parent to path so we can import the script
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Import functions from the script module
import importlib.util
spec = importlib.util.spec_from_file_location(
    "bootstrap", Path(__file__).resolve().parent.parent / "bootstrap-agent-native.py"
)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


@pytest.fixture
def single_repo(tmp_path):
    """Create a simple single-service Python repo."""
    (tmp_path / "requirements.txt").write_text("fastapi\npydantic\n")
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text("def test_health(): pass\n")
    (tmp_path / "Makefile").write_text("lint:\n\tblack --check app\ntest:\n\tpytest tests\n")
    return tmp_path


@pytest.fixture
def monorepo(tmp_path):
    """Create a monorepo with two domains."""
    # Domain: backend
    be = tmp_path / "backend" / "api-svc"
    be.mkdir(parents=True)
    (be / "requirements.txt").write_text("flask\n")
    (be / "src").mkdir()
    (be / "src" / "app.py").write_text("from flask import Flask\n")
    (be / "tests").mkdir()
    (be / "tests" / "test_app.py").write_text("def test_app(): pass\n")

    # Domain: infra
    infra = tmp_path / "infra" / "vpc-module"
    infra.mkdir(parents=True)
    (infra / "main.tf").write_text('resource "aws_vpc" "main" {}\n')
    (infra / "variables.tf").write_text("")
    return tmp_path


@pytest.fixture
def empty_repo(tmp_path):
    """Create an empty directory."""
    return tmp_path


# --- Phase A: Scan ---

class TestDetectLanguage:
    def test_python_via_requirements(self, single_repo):
        assert bootstrap.detect_language(single_repo) == "python"

    def test_terraform_via_tf_files(self, monorepo):
        infra = monorepo / "infra" / "vpc-module"
        assert bootstrap.detect_language(infra) == "terraform"

    def test_unknown_for_empty(self, empty_repo):
        assert bootstrap.detect_language(empty_repo) == "unknown"

    def test_javascript_via_package_json(self, tmp_path):
        (tmp_path / "package.json").write_text("{}")
        assert bootstrap.detect_language(tmp_path) == "javascript"

    def test_go_via_go_mod(self, tmp_path):
        (tmp_path / "go.mod").write_text("module example.com/foo")
        assert bootstrap.detect_language(tmp_path) == "go"


class TestDetectFramework:
    def test_fastapi_detected(self, single_repo):
        assert bootstrap.detect_framework(single_repo, "python") == "fastapi"

    def test_flask_detected(self, monorepo):
        be = monorepo / "backend" / "api-svc"
        assert bootstrap.detect_framework(be, "python") == "flask"

    def test_no_framework(self, tmp_path):
        (tmp_path / "requirements.txt").write_text("boto3\n")
        assert bootstrap.detect_framework(tmp_path, "python") is None


class TestDetectBuildSystem:
    def test_make(self, single_repo):
        assert bootstrap.detect_build_system(single_repo) == "make"

    def test_pip(self, tmp_path):
        (tmp_path / "requirements.txt").write_text("flask\n")
        assert bootstrap.detect_build_system(tmp_path) == "pip"

    def test_none_for_empty(self, empty_repo):
        assert bootstrap.detect_build_system(empty_repo) is None


class TestDetectTestDir:
    def test_finds_tests(self, single_repo):
        assert bootstrap.detect_test_dir(single_repo) == "tests"

    def test_none_when_missing(self, empty_repo):
        assert bootstrap.detect_test_dir(empty_repo) is None


class TestScanService:
    def test_scan_python_service(self, single_repo):
        result = bootstrap.scan_service(single_repo)
        assert result["language"] == "python"
        assert result["framework"] == "fastapi"
        assert result["test_dir"] == "tests"
        assert result["build"] == "make"
        assert "lint" in result["makefile_targets"]
        assert "test" in result["makefile_targets"]

    def test_scan_terraform(self, monorepo):
        infra = monorepo / "infra" / "vpc-module"
        result = bootstrap.scan_service(infra)
        assert result["language"] == "terraform"
        assert result["type"] == "terraform"


# --- Phase B: Classify ---

class TestDiscoverServices:
    def test_monorepo_discovery(self, monorepo):
        domains = bootstrap.discover_services(monorepo)
        assert "backend" in domains
        assert "infra" in domains
        assert "api-svc" in domains["backend"]
        assert "vpc-module" in domains["infra"]

    def test_single_repo_discovery(self, single_repo):
        domains = bootstrap.discover_services(single_repo)
        # Should detect as a single service (root or services domain)
        total = sum(len(r) for r in domains.values())
        assert total >= 1


# --- Phase C: Generate ---

class TestGenerateRepoManifest:
    def test_generates_yaml(self, monorepo):
        domains = bootstrap.discover_services(monorepo)
        content = bootstrap.generate_repo_manifest(domains, monorepo)
        assert "_generated_by" in content
        assert "api-svc" in content


class TestGenerateAgentsMd:
    def test_generates_agents(self, monorepo):
        domains = bootstrap.discover_services(monorepo)
        content = bootstrap.generate_agents_md(domains, monorepo)
        assert "Agent Guide" in content
        assert "repo-manifest.yaml" in content
        assert "backend" in content


class TestGenerateContextMd:
    def test_generates_context(self):
        info = {
            "language": "python",
            "framework": "fastapi",
            "type": "fastapi-service",
            "src_dir": "app",
            "test_dir": "tests",
            "deploy": "serverless",
            "key_modules": ["main.py", "handlers/campaign.py"],
            "makefile_targets": ["lint", "test"],
        }
        content = bootstrap.generate_context_md("backend", "my-svc", info, Path("/tmp"))
        assert "# my-svc" in content
        assert "**Domain**: backend" in content
        assert "**Framework**: fastapi" in content
        assert "`main.py`" in content


# --- Integration: dry-run ---

class TestDryRun:
    def test_dry_run_writes_nothing(self, monorepo):
        rc = bootstrap.run(monorepo, dry_run=True)
        assert rc == 0
        # No files should be created
        assert not (monorepo / "AGENTS.md").exists()
        assert not (monorepo / "repo-manifest.yaml").exists()

    def test_full_run_writes_files(self, monorepo):
        rc = bootstrap.run(monorepo, dry_run=False)
        assert rc == 0
        assert (monorepo / "AGENTS.md").exists()
        assert (monorepo / "repo-manifest.yaml").exists()
        assert (monorepo / "ARCHITECTURE.md").exists()
        assert (monorepo / "docs" / "GOLDEN_PRINCIPLES.md").exists()
        assert (monorepo / "docs" / "QUALITY_SCORE.md").exists()
        assert (monorepo / "backend" / "api-svc" / "CONTEXT.md").exists()

    def test_invalid_path_returns_error(self, tmp_path):
        rc = bootstrap.run(tmp_path / "nonexistent", dry_run=True)
        assert rc == 1


# --- Serverless + Spring Boot classification ---

class TestIsServiceDir:
    def test_serverless_yml(self, tmp_path):
        (tmp_path / "serverless.yml").write_text("service: my-lambda\n")
        assert bootstrap.is_service_dir(tmp_path) is True

    def test_spring_boot_conventional_layout(self, tmp_path):
        """Spring Boot with src/main/java but no pom.xml in this dir."""
        (tmp_path / "src" / "main" / "java" / "com").mkdir(parents=True)
        assert bootstrap.is_service_dir(tmp_path) is True

    def test_gradle_settings(self, tmp_path):
        (tmp_path / "settings.gradle.kts").write_text('include(":api")\n')
        assert bootstrap.is_service_dir(tmp_path) is True


class TestMultiModuleDetection:
    def test_maven_parent_pom(self, tmp_path):
        (tmp_path / "pom.xml").write_text("""<project>
  <modules>
    <module>auth-service</module>
    <module>user-service</module>
  </modules>
</project>""")
        result = bootstrap._detect_multi_module_children(tmp_path)
        assert "auth-service" in result
        assert "user-service" in result

    def test_gradle_settings(self, tmp_path):
        (tmp_path / "settings.gradle.kts").write_text(
            'include(":api", ":core", ":web")\n'
        )
        result = bootstrap._detect_multi_module_children(tmp_path)
        assert "api" in result
        assert "core" in result
        assert "web" in result

    def test_no_multi_module(self, tmp_path):
        result = bootstrap._detect_multi_module_children(tmp_path)
        assert result == []


class TestNamingConventionGrouping:
    """Test naming-convention-based grouping for flat monorepos."""

    def test_common_prefix_detection(self):
        names = ["tc-mx-inv-account-sls", "tc-mx-inv-activation-svc"]
        assert bootstrap._find_common_prefix(names) == "tc-mx-inv-"

    def test_no_common_prefix(self):
        names = ["auth-service", "payment-api"]
        assert bootstrap._find_common_prefix(names) == ""

    def test_discover_type_suffixes(self):
        """With enough data, discovers compound + base suffixes."""
        stripped = [
            "account-sls", "account-sls-infra",
            "activation-infra", "activation-svc",
            "aggregation-sls", "aggregation-sls-infra",
            "alpaca-trading-sls", "alpaca-trading-sls-infra",
            "alpaca-ops-svc", "alpaca-ops-infra",
            "add-on-service-sls", "add-on-service-sls-infra",
        ]
        suffixes = bootstrap._discover_type_suffixes(stripped)
        assert "-sls-infra" in suffixes
        assert "-sls" in suffixes  # inferred from -sls-infra compound
        assert "-infra" in suffixes
        assert "-svc" in suffixes
        # longest first
        assert suffixes.index("-sls-infra") < suffixes.index("-sls")

    def test_discover_suffixes_different_convention(self):
        """Works with non-sls/svc conventions too (e.g. -api, -worker)."""
        stripped = [
            "payment-api", "payment-worker",
            "order-api", "order-worker",
            "user-api", "user-worker",
        ]
        suffixes = bootstrap._discover_type_suffixes(stripped)
        assert "-api" in suffixes
        assert "-worker" in suffixes

    def test_groups_by_naming_convention(self):
        """Realistic dataset — services grouped by domain core from names."""
        services = {
            "tc-mx-inv-account-sls": {"language": "python"},
            "tc-mx-inv-account-sls-infra": {"language": "terraform"},
            "tc-mx-inv-activation-svc": {"language": "python"},
            "tc-mx-inv-activation-infra": {"language": "terraform"},
            "tc-mx-inv-activity-svc": {"language": "python"},
            "tc-mx-inv-activity-infra": {"language": "terraform"},
            "tc-mx-inv-aggregation-sls": {"language": "python"},
            "tc-mx-inv-aggregation-sls-infra": {"language": "terraform"},
            "tc-mx-inv-alpaca-ops-svc": {"language": "python"},
            "tc-mx-inv-alpaca-ops-infra": {"language": "terraform"},
            "tc-mx-inv-alpaca-stream-svc": {"language": "python"},
            "tc-mx-inv-alpaca-stream-infra": {"language": "terraform"},
            "tc-mx-inv-alpaca-stream-proxy-svc": {"language": "python"},
            "tc-mx-inv-alpaca-trading-sls": {"language": "python"},
            "tc-mx-inv-alpaca-trading-sls-infra": {"language": "terraform"},
        }
        groups = bootstrap._group_flat_services(services)
        assert "account" in groups, f"Got groups: {list(groups.keys())}"
        assert "activation" in groups
        assert "activity" in groups
        assert "aggregation" in groups
        assert "alpaca-ops" in groups
        assert "alpaca-stream" in groups
        assert "alpaca-trading" in groups
        assert len(groups["account"]) == 2
        assert len(groups["activation"]) == 2
        # proxy merges under alpaca-stream
        assert len(groups["alpaca-stream"]) == 3

    def test_groups_with_different_prefix(self):
        """Generic — works with any prefix, not just tc-mx-inv."""
        services = {
            "acme-platform-billing-api": {"language": "java"},
            "acme-platform-billing-worker": {"language": "java"},
            "acme-platform-user-api": {"language": "python"},
            "acme-platform-user-worker": {"language": "python"},
            "acme-platform-notification-api": {"language": "typescript"},
        }
        groups = bootstrap._group_flat_services(services)
        assert "billing" in groups
        assert "user" in groups
        assert "notification" in groups
        assert len(groups["billing"]) == 2
        assert len(groups["user"]) == 2

    def test_no_prefix_falls_back_to_services(self):
        """Flat services without a common prefix → single 'services' bucket."""
        services = {
            "auth-svc": {"language": "python"},
            "payment-api": {"language": "java"},
        }
        groups = bootstrap._group_flat_services(services)
        assert "services" in groups
        assert len(groups["services"]) == 2


class TestDiscoverServicesFlat:
    """Test discover_services with various repo layouts."""

    def test_flat_with_no_prefix(self, tmp_path):
        """Flat services without common prefix → 'services' group."""
        svc1 = tmp_path / "notification-lambda"
        svc1.mkdir()
        (svc1 / "serverless.yml").write_text("service: notification\n")
        (svc1 / "requirements.txt").write_text("boto3\n")

        svc2 = tmp_path / "user-api"
        svc2.mkdir()
        (svc2 / "pom.xml").write_text("<project></project>")
        (svc2 / "src" / "main" / "java" / "com").mkdir(parents=True)
        (svc2 / "src" / "main" / "java" / "com" / "App.java").write_text(
            "import org.springframework.boot.SpringApplication;\n"
        )

        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        assert total == 2
        assert "services" in domains

    def test_maven_multi_module_springboot(self, tmp_path):
        """Maven parent pom with <modules> should discover children."""
        (tmp_path / "pom.xml").write_text("""<project>
  <modules>
    <module>auth-service</module>
    <module>gateway</module>
  </modules>
</project>""")
        auth = tmp_path / "auth-service"
        auth.mkdir()
        (auth / "pom.xml").write_text("<project></project>")
        (auth / "src" / "main" / "java").mkdir(parents=True)

        gw = tmp_path / "gateway"
        gw.mkdir()
        (gw / "pom.xml").write_text("<project></project>")
        (gw / "src" / "main" / "java").mkdir(parents=True)

        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        assert total == 2
        # Both should be discovered
        all_names = {n for repos in domains.values() for n in repos}
        assert "auth-service" in all_names
        assert "gateway" in all_names

    def test_monorepo_with_domain_dirs_multi_platform(self, tmp_path):
        """Real monorepo: domain dirs group services — Python, Java, Kotlin, Swift, Serverless."""
        # backend-services/ domain
        d = tmp_path / "backend-services" / "user-api"; d.mkdir(parents=True)
        (d / "requirements.txt").write_text("fastapi\n")
        (d / "app").mkdir(); (d / "app" / "main.py").write_text("from fastapi import FastAPI\n")

        d = tmp_path / "backend-services" / "order-service"; d.mkdir(parents=True)
        (d / "pom.xml").write_text("<project></project>")
        (d / "src" / "main" / "java" / "com").mkdir(parents=True)
        (d / "src" / "main" / "java" / "com" / "App.java").write_text(
            "import org.springframework.boot.SpringApplication;\n"
        )

        # mobile-sdks/ domain
        d = tmp_path / "mobile-sdks" / "android-sdk"; d.mkdir(parents=True)
        (d / "build.gradle.kts").write_text("plugins { id('com.android.library') }\n")
        (d / "src" / "main" / "kotlin").mkdir(parents=True)
        (d / "src" / "main" / "kotlin" / "Sdk.kt").write_text("class Sdk {}\n")

        d = tmp_path / "mobile-sdks" / "ios-sdk"; d.mkdir(parents=True)
        (d / "Package.swift").write_text("// swift-tools-version:5.5\n")
        (d / "Sources").mkdir(); (d / "Sources" / "Sdk.swift").write_text("class Sdk {}\n")

        # analytics/ domain with serverless
        d = tmp_path / "analytics" / "etl-lambda"; d.mkdir(parents=True)
        (d / "serverless.yml").write_text("service: etl\n")
        (d / "requirements.txt").write_text("boto3\n")

        d = tmp_path / "analytics" / "ingestion-lambda"; d.mkdir(parents=True)
        (d / "serverless.yml").write_text("service: ingestion\n")
        (d / "requirements.txt").write_text("boto3\n")

        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        assert total == 6, f"Expected 6 services, got {total}: {domains}"

        # Domains should match the repo's own directory names
        assert "backend-services" in domains
        assert "mobile-sdks" in domains
        assert "analytics" in domains

        # Verify all services discovered
        assert "user-api" in domains["backend-services"]
        assert "order-service" in domains["backend-services"]
        assert "android-sdk" in domains["mobile-sdks"]
        assert "ios-sdk" in domains["mobile-sdks"]
        assert "etl-lambda" in domains["analytics"]
        assert "ingestion-lambda" in domains["analytics"]

    def test_flat_monorepo_with_naming_convention(self, tmp_path):
        """Real-world: tc-mx-inv-* services grouped by domain from names."""
        service_names = [
            "tc-mx-inv-account-sls",
            "tc-mx-inv-account-sls-infra",
            "tc-mx-inv-activation-infra",
            "tc-mx-inv-activation-svc",
            "tc-mx-inv-activity-infra",
            "tc-mx-inv-activity-svc",
            "tc-mx-inv-aggregation-sls",
            "tc-mx-inv-aggregation-sls-infra",
            "tc-mx-inv-alpaca-ops-svc",
            "tc-mx-inv-alpaca-ops-infra",
            "tc-mx-inv-alpaca-stream-svc",
            "tc-mx-inv-alpaca-stream-infra",
            "tc-mx-inv-alpaca-stream-proxy-svc",
            "tc-mx-inv-alpaca-trading-sls",
            "tc-mx-inv-alpaca-trading-sls-infra",
        ]
        for name in service_names:
            d = tmp_path / name
            d.mkdir()
            if "-sls" in name:
                (d / "serverless.yml").write_text(f"service: {name}\n")
            (d / "requirements.txt").write_text("boto3\n")

        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        assert total == 15

        # Should group by domain core extracted from naming convention
        assert "account" in domains, f"Expected 'account' group, got {list(domains.keys())}"
        assert "activation" in domains
        assert "activity" in domains
        assert "aggregation" in domains
        assert "alpaca-ops" in domains
        assert "alpaca-stream" in domains
        assert "alpaca-trading" in domains

    def test_mixed_domain_and_flat_services(self, tmp_path):
        """Monorepo with domain dirs AND flat top-level services."""
        # Domain: backend/api-svc
        be = tmp_path / "backend" / "api-svc"
        be.mkdir(parents=True)
        (be / "requirements.txt").write_text("flask\n")

        # Flat: my-lambda (top-level)
        lam = tmp_path / "my-lambda"
        lam.mkdir()
        (lam / "serverless.yml").write_text("service: my-lambda\n")
        (lam / "requirements.txt").write_text("boto3\n")

        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        # Both should be discovered — flat service must NOT be lost
        assert total == 2, (
            f"Expected 2 services (1 nested + 1 flat), got {total}: {domains}"
        )
        all_names = {n for repos in domains.values() for n in repos}
        assert "api-svc" in all_names
        assert "my-lambda" in all_names


# --- Phase C: Generate — Makefile ---

class TestGenerateServiceMakefile:

    def test_python_service_has_pytest(self):
        info = {"language": "python", "framework": "fastapi", "type": "api"}
        content = bootstrap.generate_service_makefile("my-svc", info, Path("/tmp/repo"))
        assert "pytest" in content

    def test_contains_all_required_targets(self):
        info = {"language": "python", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        for target in ["test:", "lint:", "format:", "run:", "install:", "ci:"]:
            assert target in content, f"Missing target: {target}"

    def test_has_help_target(self):
        info = {"language": "python", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "help:" in content

    def test_typescript_service_uses_npm(self):
        info = {"language": "typescript", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "npm" in content

    def test_go_service_uses_go_test(self):
        info = {"language": "go", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "go test" in content

    def test_ruby_service_uses_rspec(self):
        info = {"language": "ruby", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "rspec" in content

    def test_unknown_language_falls_back_to_python(self):
        info = {"language": "unknown", "type": "library"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "test:" in content
        assert "pytest" in content

    def test_makefile_uses_tabs_not_spaces(self):
        info = {"language": "python", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        lines = content.split("\n")
        recipe_lines = [l for l in lines if l and l[0] == "\t"]
        assert len(recipe_lines) > 0, "Makefile must use tab indentation for recipes"

    def test_ci_target_depends_on_lint_and_test(self):
        info = {"language": "python", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        ci_line = [l for l in content.split("\n") if l.startswith("ci:")][0]
        assert "lint" in ci_line
        assert "test" in ci_line

    def test_header_includes_service_name_and_language(self):
        info = {"language": "kotlin", "type": "api"}
        content = bootstrap.generate_service_makefile("my-app", info, Path("/tmp/repo"))
        assert "my-app" in content
        assert "kotlin" in content

    def test_strips_comments_from_tooling_commands(self):
        """LANG_TOOLING commands may have '  # or: ...' comments — Makefile should strip them."""
        info = {"language": "java", "type": "api"}
        content = bootstrap.generate_service_makefile("svc", info, Path("/tmp/repo"))
        assert "# or:" not in content


class TestGenerateRootMakefile:

    def test_contains_all_services(self):
        domains = {
            "backend": {"svc-a": {"language": "python"}, "svc-b": {"language": "python"}},
            "frontend": {"web": {"language": "typescript"}},
        }
        content = bootstrap.generate_root_makefile(domains, Path("/tmp/repo"))
        assert "backend/svc-a" in content
        assert "backend/svc-b" in content
        assert "frontend/web" in content

    def test_has_dispatch_targets(self):
        domains = {"backend": {"svc": {"language": "python"}}}
        content = bootstrap.generate_root_makefile(domains, Path("/tmp/repo"))
        for target in ["test-all:", "lint-all:", "format-all:", "test-changed:", "lint-changed:", "ci:", "help:"]:
            assert target in content, f"Missing target: {target}"

    def test_excludes_root_domain_services(self):
        domains = {
            "root": {"my-api": {"language": "python"}},
            "backend": {"svc": {"language": "python"}},
        }
        content = bootstrap.generate_root_makefile(domains, Path("/tmp/repo"))
        assert "root/my-api" not in content
        assert "backend/svc" in content

    def test_uses_make_c_for_dispatch(self):
        domains = {"backend": {"svc": {"language": "python"}}}
        content = bootstrap.generate_root_makefile(domains, Path("/tmp/repo"))
        assert "$(MAKE) -C" in content

    def test_uses_tabs(self):
        domains = {"backend": {"svc": {"language": "python"}}}
        content = bootstrap.generate_root_makefile(domains, Path("/tmp/repo"))
        lines = content.split("\n")
        recipe_lines = [l for l in lines if l and l[0] == "\t"]
        assert len(recipe_lines) > 0


# --- Phase C: Generate — Doc Scaffolding ---

class TestGenerateDesignDocsIndex:

    def test_returns_markdown_with_heading(self):
        content = bootstrap.generate_design_docs_index(Path("/tmp/nonexistent"))
        assert "# Design Documents" in content

    def test_includes_instructions(self):
        content = bootstrap.generate_design_docs_index(Path("/tmp/nonexistent"))
        assert "How to add" in content

    def test_includes_example_format(self):
        content = bootstrap.generate_design_docs_index(Path("/tmp/nonexistent"))
        assert "naming convention" in content.lower() or "YYYY-MM" in content

    def test_shows_empty_state_when_no_docs(self):
        content = bootstrap.generate_design_docs_index(Path("/tmp/nonexistent"))
        assert "No design documents yet" in content

    def test_lists_existing_docs(self, tmp_path):
        dd_dir = tmp_path / "docs" / "design-docs"
        dd_dir.mkdir(parents=True)
        (dd_dir / "2024-01-auth-redesign.md").write_text("# Auth Redesign")
        content = bootstrap.generate_design_docs_index(tmp_path)
        assert "2024-01-auth-redesign.md" in content

    def test_excludes_index_from_listing(self, tmp_path):
        dd_dir = tmp_path / "docs" / "design-docs"
        dd_dir.mkdir(parents=True)
        (dd_dir / "index.md").write_text("# old index")
        (dd_dir / "decision-1.md").write_text("# D1")
        content = bootstrap.generate_design_docs_index(tmp_path)
        assert "decision-1.md" in content
        assert "[index.md]" not in content


class TestGenerateReferencesIndex:

    def test_returns_markdown_with_heading(self):
        content = bootstrap.generate_references_index(Path("/tmp/nonexistent"))
        assert "# References" in content

    def test_mentions_500_line_limit(self):
        content = bootstrap.generate_references_index(Path("/tmp/nonexistent"))
        assert "500" in content

    def test_shows_empty_state_when_no_refs(self):
        content = bootstrap.generate_references_index(Path("/tmp/nonexistent"))
        assert "No references yet" in content

    def test_lists_existing_references(self, tmp_path):
        ref_dir = tmp_path / "docs" / "references"
        ref_dir.mkdir(parents=True)
        (ref_dir / "aws-lambda.md").write_text("# AWS Lambda")
        content = bootstrap.generate_references_index(tmp_path)
        assert "aws-lambda.md" in content

    def test_excludes_index_from_listing(self, tmp_path):
        ref_dir = tmp_path / "docs" / "references"
        ref_dir.mkdir(parents=True)
        (ref_dir / "index.md").write_text("# old")
        (ref_dir / "docker-best-practices.md").write_text("# Docker")
        content = bootstrap.generate_references_index(tmp_path)
        assert "docker-best-practices.md" in content
        assert "[index.md]" not in content


# --- Integration: Full Bootstrap with New Generators ---

class TestBootstrapGeneratorsIntegration:

    @pytest.fixture
    def python_monorepo(self, tmp_path):
        svc = tmp_path / "backend" / "my-api"
        svc.mkdir(parents=True)
        (svc / "requirements.txt").write_text("fastapi\n")
        (svc / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
        (tmp_path / ".git").mkdir()
        return tmp_path

    def test_creates_service_makefile(self, python_monorepo):
        rc = bootstrap.run(python_monorepo, dry_run=False)
        assert rc == 0
        mf = python_monorepo / "backend" / "my-api" / "Makefile"
        assert mf.exists()
        assert "pytest" in mf.read_text()

    def test_creates_root_makefile(self, python_monorepo):
        rc = bootstrap.run(python_monorepo, dry_run=False)
        assert rc == 0
        mf = python_monorepo / "Makefile"
        assert mf.exists()
        assert "test-all" in mf.read_text()

    def test_creates_design_docs_index(self, python_monorepo):
        rc = bootstrap.run(python_monorepo, dry_run=False)
        assert rc == 0
        idx = python_monorepo / "docs" / "design-docs" / "index.md"
        assert idx.exists()
        assert "# Design Documents" in idx.read_text()

    def test_creates_references_index(self, python_monorepo):
        rc = bootstrap.run(python_monorepo, dry_run=False)
        assert rc == 0
        idx = python_monorepo / "docs" / "references" / "index.md"
        assert idx.exists()
        assert "# References" in idx.read_text()

    def test_creates_exec_plans_directories(self, python_monorepo):
        rc = bootstrap.run(python_monorepo, dry_run=False)
        assert rc == 0
        assert (python_monorepo / "docs" / "exec-plans" / "active" / ".gitkeep").exists()
        assert (python_monorepo / "docs" / "exec-plans" / "completed" / ".gitkeep").exists()

    def test_skips_existing_makefile(self, python_monorepo):
        svc_mf = python_monorepo / "backend" / "my-api" / "Makefile"
        svc_mf.write_text("# human-edited\n")
        bootstrap.run(python_monorepo, dry_run=False)
        assert svc_mf.read_text() == "# human-edited\n"

    def test_dry_run_does_not_create_makefile(self, python_monorepo):
        bootstrap.run(python_monorepo, dry_run=True)
        assert not (python_monorepo / "backend" / "my-api" / "Makefile").exists()

    def test_single_repo_gets_service_makefile_not_dispatcher(self, tmp_path):
        (tmp_path / "requirements.txt").write_text("fastapi\n")
        (tmp_path / "main.py").write_text("from fastapi import FastAPI\n")
        (tmp_path / ".git").mkdir()
        bootstrap.run(tmp_path, dry_run=False)
        mf = tmp_path / "Makefile"
        assert mf.exists()
        content = mf.read_text()
        assert "test-all" not in content
        assert "test:" in content
