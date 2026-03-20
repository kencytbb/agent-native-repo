"""Tests for lint-cross-service-import.py linter.

Covers V2 test cases T1-T8 from golden-principles-enforcement shaping.
"""
import os
import subprocess
import sys
import textwrap

import pytest
import yaml

LINTER_PATH = os.path.join(
    os.path.dirname(__file__), "..", "scripts", "linters", "lint-cross-service-import.py"
)


@pytest.fixture
def workspace(tmp_path):
    return tmp_path


def write_config(workspace, config_dict):
    config_path = workspace / ".lint-config.yaml"
    config_path.write_text(yaml.dump(config_dict))
    return config_path


def write_file(workspace, rel_path, content):
    full_path = workspace / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(textwrap.dedent(content))
    return full_path


def run_linter(workspace, extra_args=None):
    cmd = [sys.executable, LINTER_PATH, "--config", str(workspace / ".lint-config.yaml"), "--root", str(workspace)]
    if extra_args:
        cmd.extend(extra_args)
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


STANDARD_CONFIG = {
    "services": [
        {"name": "svc-orders", "path": "backend-services/svc-orders/"},
        {"name": "svc-notifications", "path": "backend-services/svc-notifications/"},
        {"name": "svc-au", "path": "regional-services/svc-au/"},
        {"name": "common-utils", "path": "shared-libs/common/", "shared": True},
    ]
}


# T1: Catches Python import from svc-orders to svc-notifications
class TestCatchesCrossServicePython:
    def test_python_import_cross_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_notifications import sender
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1, f"Expected exit 1, got {exit_code}. stdout: {stdout}"
        assert "VIOLATION" in stdout
        assert "svc-orders" in stdout or "svc-notifications" in stdout

    def test_python_from_import_cross_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            import backend_services.svc_notifications.sender
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout


# T2: Catches JS import from svc-orders to svc-au
class TestCatchesCrossServiceJS:
    def test_js_import_cross_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { helper } from '../../regional-services/svc-au/utils';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout

    def test_js_require_cross_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            const sender = require('../svc-notifications/sender');
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION" in stdout


# T3: Passes when import is within same service
class TestPassesSameService:
    def test_python_same_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_orders.models import Order
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0, f"Expected pass, got {exit_code}. stdout: {stdout}"

    def test_js_same_service(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { Order } from './models';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0


# T4: Passes when importing from shared service
class TestPassesSharedImport:
    def test_python_shared_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from shared_libs.common import utils
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0, f"Expected pass for shared import, got {exit_code}. stdout: {stdout}"

    def test_js_shared_import(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.js", """\
            import { helper } from '../../../shared-libs/common/utils';
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0


# T5: Error output matches VIOLATION/RULE/FIX format
class TestAgentFriendlyFormat:
    def test_output_has_violation_rule_fix(self, workspace):
        write_config(workspace, STANDARD_CONFIG)
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_notifications import sender
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 1
        assert "VIOLATION:" in stdout
        assert "RULE:" in stdout
        assert "FIX:" in stdout


# T7: Missing config exits 2
class TestMissingConfig:
    def test_missing_config_exits_2(self, workspace):
        cmd = [sys.executable, LINTER_PATH, "--config", str(workspace / ".lint-config.yaml"), "--root", str(workspace)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        assert result.returncode == 2


# T8: Empty services section passes
class TestEmptyServices:
    def test_empty_services_passes(self, workspace):
        write_config(workspace, {"services": []})
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_notifications import sender
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0

    def test_no_services_key_passes(self, workspace):
        write_config(workspace, {"other_config": True})
        write_file(workspace, "backend-services/svc-orders/handler.py", """\
            from backend_services.svc_notifications import sender
        """)
        exit_code, stdout, stderr = run_linter(workspace)
        assert exit_code == 0
