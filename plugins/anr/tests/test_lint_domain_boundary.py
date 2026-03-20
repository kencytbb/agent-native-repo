"""Tests for lint-domain-boundary.py linter.

Covers V1 test cases T1-T8 from golden-principles-enforcement shaping.
"""
import os
import subprocess
import sys
import textwrap
import tempfile
import shutil

import pytest
import yaml

LINTER_PATH = os.path.join(
    os.path.dirname(__file__), "..", "scripts", "linters", "lint-domain-boundary.py"
)


@pytest.fixture
def workspace(tmp_path):
    """Create a temporary workspace with domain structure."""
    return tmp_path


def write_config(workspace, config_dict):
    """Write .lint-config.yaml to workspace."""
    config_path = workspace / ".lint-config.yaml"
    config_path.write_text(yaml.dump(config_dict))
    return config_path


def write_file(workspace, rel_path, content):
    """Write a file at a relative path inside the workspace."""
    full_path = workspace / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(textwrap.dedent(content))
    return full_path


def run_linter(workspace, extra_args=None):
    """Run the linter and return (exit_code, stdout, stderr)."""
    cmd = [sys.executable, LINTER_PATH, "--config", str(workspace / ".lint-config.yaml"), "--root", str(workspace)]
    if extra_args:
        cmd.extend(extra_args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


STANDARD_CONFIG = {
    "boundaries": {
        "domains": [
            {
                "name": "backend-services",
                "paths": ["backend-services/"],
                "allowed_imports": ["shared-libs/"],
            },
            {
                "name": "regional-services",
                "paths": ["regional-services/"],
                "allowed_imports": ["shared-libs/"],
            },
            {
                "name": "shared-libs",
                "paths": ["shared-libs/"],
                "allowed_imports": [],
            },
        ]
    }
}


# T1: Linter catches import from backend-services/ to regional-services/
class TestCatchesCrossBoundaryImport:
    def test_python_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        write_file(workspace, "regional-services/svc-au/utils.py", """\
            def helper(): pass
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1, f"Expected exit 1, got {exit_code}. stdout: {stdout}"
        assert "VIOLATION" in stdout
        assert "backend-services" in stdout

    def test_js_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { helper } from '../../regional-services/svc-au/utils';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout

    def test_python_from_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            import regional_services.svc_au.utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout

    def test_js_require(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            const utils = require('../../regional-services/svc-au/utils');
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout


# T2: Linter passes when import is within same domain
class TestPassesSameDomainImport:
    def test_python_same_domain(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_shared import utils
        """)
        write_file(workspace, "backend-services/svc-shared/utils.py", """\
            def helper(): pass
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0, f"Expected pass, got exit {exit_code}. stdout: {stdout}"

    def test_js_same_domain(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { helper } from '../svc-shared/utils';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0


# T3: Linter passes when import is to allowed_imports domain
class TestPassesAllowedImport:
    def test_python_allowed_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from shared_libs.common import utils
        """)
        write_file(workspace, "shared-libs/common/utils.py", """\
            def helper(): pass
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0, f"Expected pass, got exit {exit_code}. stdout: {stdout}"

    def test_js_allowed_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { helper } from '../../shared-libs/common/utils';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0


# T5: Linter reads config from --config flag (portable)
class TestConfigFlag:
    def test_custom_config_path(self, workspace):
        custom_dir = workspace / "custom"
        custom_dir.mkdir()
        config_path = custom_dir / "my-lint.yaml"
        config_path.write_text(yaml.dump(STANDARD_CONFIG))
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        cmd = [sys.executable, LINTER_PATH, "--config", str(config_path), "--root", str(workspace)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 1
        assert "VIOLATION" in result.stdout


# T6: Error output matches VIOLATION/RULE/FIX format
class TestAgentFriendlyFormat:
    def test_output_has_violation_rule_fix(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION:" in stdout
        assert "RULE:" in stdout
        assert "FIX:" in stdout

    def test_output_includes_file_and_line(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert "backend-services/svc-orders/handler.py" in stdout

    def test_output_includes_allowed_imports(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert "shared-libs/" in stdout


# T7: Linter handles missing .lint-config.yaml gracefully (exit 2)
class TestMissingConfig:
    def test_missing_config_exits_2(self, workspace):
        cmd = [sys.executable, LINTER_PATH, "--config", str(workspace / ".lint-config.yaml"), "--root", str(workspace)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 2
        assert "config" in result.stderr.lower() or "config" in result.stdout.lower()


# T8: Linter handles empty boundaries section (passes, no rules to check)
class TestEmptyBoundaries:
    def test_empty_boundaries_passes(self, workspace):
        write_config(workspace, {"boundaries": {"domains": []}})
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0

    def test_no_boundaries_key_passes(self, workspace):
        write_config(workspace, {"other_config": True})
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from regional_services.svc_au import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0
