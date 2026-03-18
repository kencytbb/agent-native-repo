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


# --- Domain Hints ---

class TestDomainHints:
    """Test domain hints loading, application, and generation."""

    def test_load_hints_returns_none_when_missing(self, tmp_path):
        assert bootstrap._load_domain_hints(tmp_path) is None

    def test_load_hints_reads_yaml(self, tmp_path):
        hints_content = """
domains:
  account:
    prefixes: [account, activation, activity]
    description: Account lifecycle
  funding:
    prefixes: [funding, bank-payment]
    description: Payment processing
"""
        (tmp_path / ".domain-hints.yaml").write_text(hints_content)
        hints = bootstrap._load_domain_hints(tmp_path)
        assert hints is not None
        assert "account" in hints
        assert "funding" in hints
        assert hints["account"]["prefixes"] == ["account", "activation", "activity"]
        assert hints["funding"]["prefixes"] == ["funding", "bank-payment"]

    def test_load_hints_invalid_yaml_returns_none(self, tmp_path):
        (tmp_path / ".domain-hints.yaml").write_text("not: valid: yaml: [}")
        assert bootstrap._load_domain_hints(tmp_path) is None

    def test_load_hints_empty_domains_returns_none(self, tmp_path):
        (tmp_path / ".domain-hints.yaml").write_text("domains:\n")
        assert bootstrap._load_domain_hints(tmp_path) is None

    def test_apply_hints_basic(self):
        """Services classified by hint prefixes."""
        services = {
            "tc-mx-inv-account-sls": {"language": "python"},
            "tc-mx-inv-activation-svc": {"language": "java"},
            "tc-mx-inv-activity-svc": {"language": "java"},
            "tc-mx-inv-funding-bff-sls": {"language": "python"},
            "tc-mx-inv-bank-payment-sls": {"language": "python"},
        }
        hints = {
            "account": {"prefixes": ["inv-account", "inv-activation", "inv-activity"]},
            "funding": {"prefixes": ["inv-funding", "inv-bank-payment"]},
        }
        groups = bootstrap._apply_domain_hints(services, hints, "tc-mx-")
        assert "account" in groups
        assert "funding" in groups
        assert len(groups["account"]) == 3
        assert len(groups["funding"]) == 2

    def test_apply_hints_longest_prefix_wins(self):
        """More specific prefix takes precedence."""
        services = {
            "acme-alpaca-stream-svc": {"language": "java"},
            "acme-alpaca-stream-proxy-svc": {"language": "docker"},
            "acme-alpaca-trading-sls": {"language": "python"},
        }
        hints = {
            "alpaca-stream": {"prefixes": ["alpaca-stream"]},
            "alpaca-trading": {"prefixes": ["alpaca-trading"]},
        }
        groups = bootstrap._apply_domain_hints(services, hints, "acme-")
        assert "alpaca-stream" in groups
        assert "alpaca-trading" in groups
        assert len(groups["alpaca-stream"]) == 2  # stream + stream-proxy
        assert len(groups["alpaca-trading"]) == 1

    def test_apply_hints_unclassified_bucket(self):
        """Services not matching any hint go to 'unclassified'."""
        services = {
            "tc-mx-inv-account-sls": {"language": "python"},
            "tc-mx-inv-mystery-svc": {"language": "java"},
        }
        hints = {
            "account": {"prefixes": ["inv-account"]},
        }
        groups = bootstrap._apply_domain_hints(services, hints, "tc-mx-")
        assert "account" in groups
        assert "unclassified" in groups
        assert "tc-mx-inv-mystery-svc" in groups["unclassified"]

    def test_apply_hints_cross_prefix_domains(self):
        """Foreign Exchange domain spans multiple unrelated prefixes."""
        services = {
            "tc-mx-foreign-exchange-sls": {"language": "python"},
            "tc-mx-foreign-exchange-atp-sls": {"language": "python"},
            "tc-mx-fx-report-gl-workflow-sls": {"language": "python"},
            "tc-mx-fx-report-recon-workflow-sls": {"language": "python"},
            "tc-mx-mambu-fx-egress-api": {"language": "python"},
        }
        hints = {
            "foreign-exchange": {
                "prefixes": ["foreign-exchange", "fx-report", "mambu-fx"],
            },
        }
        groups = bootstrap._apply_domain_hints(services, hints, "tc-mx-")
        assert "foreign-exchange" in groups
        assert len(groups["foreign-exchange"]) == 5

    def test_apply_hints_infra_domain(self):
        """Shared/infra domain collects disparate infra services."""
        services = {
            "tc-mx-inv-common-sls": {"language": "python"},
            "tc-mx-inv-appsync-sls": {"language": "python"},
            "tc-mx-inv-cluster": {"language": "terraform"},
            "tc-mx-inv-datadog-resources": {"language": "terraform"},
        }
        hints = {
            "shared-infra": {
                "prefixes": ["inv-common", "inv-appsync", "inv-cluster", "inv-datadog"],
            },
        }
        groups = bootstrap._apply_domain_hints(services, hints, "tc-mx-")
        assert "shared-infra" in groups
        assert len(groups["shared-infra"]) == 4

    def test_apply_hints_no_prefix(self):
        """When no common prefix, stripped names equal full names."""
        services = {
            "auth-svc": {"language": "python"},
            "payment-api": {"language": "java"},
        }
        hints = {
            "auth": {"prefixes": ["auth"]},
            "payment": {"prefixes": ["payment"]},
        }
        groups = bootstrap._apply_domain_hints(services, hints, "")
        assert "auth" in groups
        assert "payment" in groups


class TestDomainHintsIntegration:
    """Integration tests: discover_services with .domain-hints.yaml."""

    def test_hints_override_naming_convention(self, tmp_path):
        """With hints, naming convention is bypassed; hints drive classification."""
        # Create services that would normally be separate groups
        for name in [
            "tc-mx-inv-account-sls",
            "tc-mx-inv-activation-svc",
            "tc-mx-inv-activity-svc",
            "tc-mx-inv-funding-bff-sls",
            "tc-mx-inv-bank-payment-sls",
        ]:
            d = tmp_path / name
            d.mkdir()
            (d / "requirements.txt").write_text("boto3\n")

        # Write hints that merge account+activation+activity, funding+bank-payment
        hints = """
domains:
  account:
    prefixes: [inv-account, inv-activation, inv-activity]
    description: Account lifecycle
  funding:
    prefixes: [inv-funding, inv-bank-payment]
    description: Payment processing
"""
        (tmp_path / ".domain-hints.yaml").write_text(hints)

        domains = bootstrap.discover_services(tmp_path)
        assert "account" in domains, f"Got domains: {list(domains.keys())}"
        assert "funding" in domains
        assert len(domains["account"]) == 3
        assert len(domains["funding"]) == 2

    def test_full_investment_domain_map(self, tmp_path):
        """Simulates the full investment repo domain map from the image."""
        services = [
            # Account domain
            "tc-mx-inv-account-sls", "tc-mx-inv-account-sls-infra",
            "tc-mx-inv-activation-svc", "tc-mx-inv-activation-infra",
            "tc-mx-inv-activity-svc", "tc-mx-inv-activity-infra",
            "tc-mx-inv-account-alpaca-workflow-sls",
            "tc-mx-inv-account-dragonfi-workflow-sls",
            "tc-mx-inv-aggregation-sls",
            # Alpaca domain
            "tc-mx-inv-alpaca-integrator-sls", "tc-mx-inv-alpaca-trading-sls",
            "tc-mx-inv-alpaca-ops-svc", "tc-mx-inv-alpaca-stream-svc",
            "tc-mx-inv-alpaca-stream-proxy-svc",
            "tc-mx-inv-alpaca-integrator-sls-infra", "tc-mx-inv-alpaca-trading-sls-infra",
            "tc-mx-inv-alpaca-ops-infra", "tc-mx-inv-alpaca-stream-infra",
            "tc-mx-inv-alpaca-stream-proxy-cluster",
            # DragonFi domain
            "tc-mx-inv-dragonfi-integrator-sls", "tc-mx-inv-dragonfi-trading-sls",
            "tc-mx-inv-dragonfi-egress-api", "tc-mx-inv-dragonfi-ingress-api",
            "tc-mx-inv-dragonfi-funding-bff-sls",
            "tc-mx-inv-dragonfi-funding-workflow-sls",
            "tc-mx-inv-dragonfi-reporting-workflow-sls",
            "tc-mx-inv-dragonfi-status-processor-sls",
            "tc-mx-inv-dragonfi-integrator-sls-infra",
            "tc-mx-inv-dragonfi-trading-sls-infra",
            "tc-mx-inv-dragonfi-egress-whitelisted-api",
            "tc-mx-inv-dragonfi-funding-bff-sls-infra",
            "tc-mx-inv-dragonfi-funding-workflow-infra",
            "tc-mx-inv-dragonfi-reporting-workflow-infra",
            "tc-mx-inv-dragonfi-status-processor-sls-infra",
            "tc-mx-inv-dragonfi-ingress-api-infra",
            "tc-mx-inv-dragonfi-egress-api-infra",
            "tc-mx-inv-dragonfi-egress-whitelisted-api-infra",
            # Funding domain
            "tc-mx-inv-funding-bff-sls", "tc-mx-inv-funding-workflow-sls",
            "tc-mx-inv-funding-add-on-service-sls",
            "tc-mx-inv-bank-payment-sls", "tc-mx-inv-bank-payment-integrator-sls",
            "tc-mx-inv-funding-bff-sls-infra", "tc-mx-inv-funding-workflow-infra",
            "tc-mx-inv-bank-payment-sls-infra",
            # Market Data domain
            "tc-mx-inv-market-svc", "tc-mx-inv-market-stream-svc",
            "tc-mx-inv-market-infra", "tc-mx-inv-market-stream-infra",
            # Foreign Exchange domain
            "tc-mx-foreign-exchange-sls", "tc-mx-foreign-exchange-atp-sls",
            "tc-mx-foreign-exchange-report-sls",
            "tc-mx-fx-report-gl-workflow-sls", "tc-mx-fx-report-ida-workflow-sls",
            "tc-mx-fx-report-mambu-workflow-sls", "tc-mx-fx-report-master-workflow-sls",
            "tc-mx-fx-report-master-v2-workflow-sls", "tc-mx-fx-report-recon-workflow-sls",
            "tc-mx-mambu-fx-egress-api", "tc-mx-mambu-fx-report-egress-api",
            "tc-mx-foreign-exchange-sls-infra", "tc-mx-foreign-exchange-atp-sls-infra",
            "tc-mx-foreign-exchange-report-sls-infra",
            "tc-mx-foreign-exchange-rgp",
            "tc-mx-fx-report-datadog-resources",
            "tc-mx-mambu-fx-egress-api-infra",
            # Shared/Infra domain
            "tc-mx-inv-common-sls", "tc-mx-inv-common-infra",
            "tc-mx-inv-appsync-sls", "tc-mx-inv-athena-appsync-sls",
            "tc-mx-inv-cluster",
            "tc-mx-inv-datadog-resources",
            "tc-mx-inv-databricks-infra-ingestion",
            "tc-mx-inv-databricks-jobs-ingestion",
            "tc-mx-customer-data-sync-svc",
            "tc-mx-inv-stream-proxy-cluster",
        ]

        for name in services:
            d = tmp_path / name
            d.mkdir()
            if "sls" in name:
                (d / "serverless.yml").write_text(f"service: {name}\n")
            (d / "requirements.txt").write_text("boto3\n")

        # Write domain hints matching the image's Domain Map
        hints = """
domains:
  account:
    prefixes: [inv-account, inv-activation, inv-activity, inv-aggregation]
    description: Account lifecycle, activation, activity tracking
  alpaca:
    prefixes: [inv-alpaca]
    description: Alpaca broker integration (trading, stream, ops)
  dragonfi:
    prefixes: [inv-dragonfi]
    description: DragonFi broker integration (trading, funding, reporting, APIs)
  funding:
    prefixes: [inv-funding, inv-bank-payment]
    description: Payment processing, funding BFF, workflows
  market-data:
    prefixes: [inv-market]
    description: Market data streaming and proxying
  foreign-exchange:
    prefixes: [foreign-exchange, fx-report, mambu-fx]
    description: FX core, ATP, reporting workflows, Mambu integration
  shared-infra:
    prefixes: [inv-common, inv-appsync, inv-athena, inv-cluster, inv-datadog, inv-databricks, inv-stream-proxy, customer-data-sync]
    description: Common libs, AppSync, monitoring, data platform
"""
        (tmp_path / ".domain-hints.yaml").write_text(hints)

        domains = bootstrap.discover_services(tmp_path)

        # Verify 7 domains exactly
        assert len(domains) == 7, f"Expected 7 domains, got {len(domains)}: {list(domains.keys())}"
        assert "account" in domains
        assert "alpaca" in domains
        assert "dragonfi" in domains
        assert "funding" in domains
        assert "market-data" in domains
        assert "foreign-exchange" in domains
        assert "shared-infra" in domains

        # Verify cross-prefix domains work
        fx_names = set(domains["foreign-exchange"].keys())
        assert any("foreign-exchange" in n for n in fx_names)
        assert any("fx-report" in n for n in fx_names)
        assert any("mambu-fx" in n for n in fx_names)

        # Verify multi-prefix funding domain
        funding_names = set(domains["funding"].keys())
        assert any("funding" in n for n in funding_names)
        assert any("bank-payment" in n for n in funding_names)

        # Verify no services lost
        total = sum(len(r) for r in domains.values())
        assert total == len(services), f"Lost services: expected {len(services)}, got {total}"

    def test_without_hints_still_works(self, tmp_path):
        """Without hints file, naming convention grouping still functions."""
        for name in [
            "tc-mx-inv-account-sls",
            "tc-mx-inv-account-sls-infra",
            "tc-mx-inv-activation-svc",
            "tc-mx-inv-activation-infra",
            "tc-mx-inv-alpaca-stream-svc",
            "tc-mx-inv-alpaca-stream-proxy-svc",
            "tc-mx-inv-alpaca-trading-sls",
            "tc-mx-inv-alpaca-trading-sls-infra",
        ]:
            d = tmp_path / name
            d.mkdir()
            (d / "requirements.txt").write_text("boto3\n")

        # No .domain-hints.yaml — should fall back to naming convention
        domains = bootstrap.discover_services(tmp_path)
        total = sum(len(r) for r in domains.values())
        assert total == 8
        # Should have multiple groups (not one flat bucket)
        assert len(domains) > 1


class TestAutoGenerateDomainHints:
    """Test automatic domain hints draft generation."""

    def test_generates_hints_from_groups(self, tmp_path):
        groups = {
            "account": {"svc-a": {"language": "python"}},
            "funding": {"svc-b": {"language": "python"}},
            "common": {"svc-c": {"language": "python"}},
        }
        data = bootstrap._auto_generate_domain_hints(groups, "tc-mx-", tmp_path)
        assert "domains" in data
        domains = data["domains"]
        # 'common' should be merged into shared-infra
        assert "shared-infra" in domains
        assert "common" in domains["shared-infra"]["prefixes"]
        # 'account' and 'funding' stay as-is
        assert "account" in domains
        assert "funding" in domains

    def test_infra_keywords_detected(self, tmp_path):
        groups = {
            "cluster": {"svc-a": {}},
            "datadog": {"svc-b": {}},
            "monitoring": {"svc-c": {}},
            "api": {"svc-d": {}},
        }
        data = bootstrap._auto_generate_domain_hints(groups, "", tmp_path)
        domains = data["domains"]
        assert "shared-infra" in domains
        infra_prefixes = domains["shared-infra"]["prefixes"]
        assert "cluster" in infra_prefixes
        assert "datadog" in infra_prefixes
        assert "monitoring" in infra_prefixes
        # 'api' is NOT infra
        assert "api" in domains

    def test_compass_metadata_enrichment(self, tmp_path):
        svc_dir = tmp_path / "tc-mx-inv-account-sls"
        svc_dir.mkdir()
        (svc_dir / "compass.yml").write_text(
            "domain: investment-account\ndescription: Account management service\n"
        )
        groups = {"account": {"tc-mx-inv-account-sls": {"language": "python"}}}
        data = bootstrap._auto_generate_domain_hints(groups, "tc-mx-inv-", tmp_path)
        domains = data["domains"]
        assert domains["account"]["description"] == "Account management service"
        assert domains["account"]["_metadata_domain"] == "investment-account"

    def test_generate_domain_hints_file_content(self, tmp_path):
        groups = {
            "account": {"svc-a": {"language": "python"}},
            "funding": {"svc-b": {"language": "python"}},
        }
        content = bootstrap.generate_domain_hints_file(groups, "tc-mx-", tmp_path)
        assert ".domain-hints.yaml" in content
        assert "account:" in content
        assert "funding:" in content
        assert "tc-mx-" in content  # prefix documented


class TestClassifyFlatServices:
    """Test _classify_flat_services dispatch."""

    def test_uses_hints_when_available(self):
        services = {
            "tc-mx-inv-account-sls": {"language": "python"},
            "tc-mx-inv-activation-svc": {"language": "java"},
        }
        hints = {
            "account": {"prefixes": ["inv-account", "inv-activation"]},
        }
        result = bootstrap._classify_flat_services(services, hints)
        assert "account" in result
        assert len(result["account"]) == 2

    def test_falls_back_to_naming_convention(self):
        """Without hints, naming convention groups services (needs enough variety)."""
        services = {
            "tc-mx-inv-account-sls": {"language": "python"},
            "tc-mx-inv-account-sls-infra": {"language": "terraform"},
            "tc-mx-inv-alpaca-stream-svc": {"language": "java"},
            "tc-mx-inv-alpaca-stream-proxy-svc": {"language": "docker"},
        }
        result = bootstrap._classify_flat_services(services, None)
        assert "account" in result or "account-sls" in result
        assert "alpaca-stream" in result


# --- Incremental scan (--scan-new) ---

class TestLoadExistingManifest:
    """Test _load_existing_manifest."""

    def test_returns_empty_when_no_manifest(self, tmp_path):
        result = bootstrap._load_existing_manifest(tmp_path)
        assert result == {}

    def test_loads_yaml_manifest(self, tmp_path):
        manifest = {
            "domains": {
                "backend": {"api-svc": {"language": "python"}, "auth-svc": {"language": "java"}},
                "infra": {"vpc-module": {"language": "terraform"}},
            }
        }
        if bootstrap.yaml:
            content = bootstrap.yaml.dump(manifest)
        else:
            content = bootstrap.json.dumps(manifest)
        (tmp_path / "repo-manifest.yaml").write_text(content)

        result = bootstrap._load_existing_manifest(tmp_path)
        assert result == {
            "backend": {"api-svc", "auth-svc"},
            "infra": {"vpc-module"},
        }

    def test_handles_corrupt_manifest(self, tmp_path):
        (tmp_path / "repo-manifest.yaml").write_text("not: valid: yaml: [[[")
        result = bootstrap._load_existing_manifest(tmp_path)
        assert result == {}


class TestDiffServices:
    """Test _diff_services."""

    def test_detects_new_service(self):
        fresh = {
            "backend": {
                "api-svc": {"language": "python"},
                "new-svc": {"language": "go"},
            },
            "infra": {"vpc-module": {"language": "terraform"}},
        }
        existing = {"backend": {"api-svc"}, "infra": {"vpc-module"}}

        result = bootstrap._diff_services(fresh, existing)
        assert "backend" in result
        assert "new-svc" in result["backend"]
        assert "api-svc" not in result.get("backend", {})
        assert "infra" not in result

    def test_detects_new_domain(self):
        fresh = {
            "backend": {"api-svc": {"language": "python"}},
            "ml": {"recommender": {"language": "python"}},
        }
        existing = {"backend": {"api-svc"}}

        result = bootstrap._diff_services(fresh, existing)
        assert "ml" in result
        assert "recommender" in result["ml"]
        assert "backend" not in result

    def test_empty_when_all_known(self):
        fresh = {"backend": {"api-svc": {"language": "python"}}}
        existing = {"backend": {"api-svc"}}
        result = bootstrap._diff_services(fresh, existing)
        assert result == {}

    def test_service_moved_between_domains_not_flagged_as_new(self):
        """If a service existed in domain A but now classified in domain B, it's not new."""
        fresh = {"payments": {"auth-svc": {"language": "java"}}}
        existing = {"backend": {"auth-svc"}}
        result = bootstrap._diff_services(fresh, existing)
        assert result == {}


class TestResolveBootstrapRoot:
    """Test _resolve_bootstrap_root."""

    def test_finds_manifest_in_current_dir(self, tmp_path):
        (tmp_path / "repo-manifest.yaml").write_text("domains: {}")
        result = bootstrap._resolve_bootstrap_root(tmp_path)
        assert result == tmp_path.resolve()

    def test_walks_up_to_find_manifest(self, tmp_path):
        (tmp_path / "repo-manifest.yaml").write_text("domains: {}")
        subdir = tmp_path / "backend" / "api-svc"
        subdir.mkdir(parents=True)
        result = bootstrap._resolve_bootstrap_root(subdir)
        assert result == tmp_path.resolve()

    def test_falls_back_to_git_root(self, tmp_path):
        (tmp_path / ".git").mkdir()
        subdir = tmp_path / "some" / "deep" / "path"
        subdir.mkdir(parents=True)
        result = bootstrap._resolve_bootstrap_root(subdir)
        assert result == tmp_path.resolve()

    def test_falls_back_to_given_path(self, tmp_path):
        subdir = tmp_path / "no-markers"
        subdir.mkdir()
        result = bootstrap._resolve_bootstrap_root(subdir)
        assert result == subdir.resolve()


class TestScanNewIntegration:
    """Integration tests for --scan-new flag."""

    def test_scan_new_detects_added_service(self, monorepo):
        # First: full bootstrap
        bootstrap.run(monorepo, dry_run=False, update=False)
        assert (monorepo / "repo-manifest.yaml").is_file()
        assert (monorepo / "backend" / "api-svc" / "CONTEXT.md").is_file()

        # Add a new service
        new_svc = monorepo / "backend" / "payment-svc"
        new_svc.mkdir(parents=True)
        (new_svc / "requirements.txt").write_text("stripe\n")
        (new_svc / "app.py").write_text("import stripe\n")

        # Run with --scan-new
        rc = bootstrap.run(monorepo, dry_run=False, scan_new=True)
        assert rc == 0

        # New service should have CONTEXT.md
        assert (new_svc / "CONTEXT.md").is_file()

        # Manifest should include new service
        manifest = (monorepo / "repo-manifest.yaml").read_text()
        assert "payment-svc" in manifest

    def test_scan_new_no_changes(self, monorepo):
        # Full bootstrap, then scan-new with no changes
        bootstrap.run(monorepo, dry_run=False, update=False)
        rc = bootstrap.run(monorepo, dry_run=False, scan_new=True)
        assert rc == 0

    def test_scan_new_falls_back_without_manifest(self, monorepo):
        # No manifest exists — should fall back to full bootstrap
        rc = bootstrap.run(monorepo, dry_run=False, scan_new=True)
        assert rc == 0
        assert (monorepo / "repo-manifest.yaml").is_file()

    def test_scan_new_classifies_into_correct_domain(self, tmp_path):
        """New service added under a nested domain dir lands in that domain."""
        # Set up: domain/service structure
        be = tmp_path / "backend" / "api-svc"
        be.mkdir(parents=True)
        (be / "package.json").write_text('{"name": "api-svc"}')

        fe = tmp_path / "frontend" / "web-app"
        fe.mkdir(parents=True)
        (fe / "package.json").write_text('{"name": "web-app"}')

        # Full bootstrap
        bootstrap.run(tmp_path, dry_run=False, update=False)

        # Add new service under backend domain
        new_svc = tmp_path / "backend" / "billing-svc"
        new_svc.mkdir(parents=True)
        (new_svc / "requirements.txt").write_text("stripe\n")

        # Scan new
        rc = bootstrap.run(tmp_path, dry_run=False, scan_new=True)
        assert rc == 0

        # Verify it landed in backend domain in the manifest
        manifest_text = (tmp_path / "repo-manifest.yaml").read_text()
        assert "billing-svc" in manifest_text

        # CONTEXT.md generated in the right place
        assert (new_svc / "CONTEXT.md").is_file()
        ctx = (new_svc / "CONTEXT.md").read_text()
        assert "backend" in ctx
