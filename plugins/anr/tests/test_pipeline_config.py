"""Tests for pipeline configuration.

Covers V5: Bitbucket Pipeline scheduled trigger for drift-patrol.
Validates the pipeline template YAML is well-formed and contains
the expected structure.
"""
import os

import pytest
import yaml

TEMPLATE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "templates", "bitbucket-pipelines-drift.yml"
)


class TestPipelineTemplate:
    def test_template_exists(self):
        assert os.path.exists(TEMPLATE_PATH), f"Pipeline template not found at {TEMPLATE_PATH}"

    def test_template_is_valid_yaml(self):
        with open(TEMPLATE_PATH) as f:
            config = yaml.safe_load(f)
        assert isinstance(config, dict)

    def test_has_definitions_section(self):
        with open(TEMPLATE_PATH) as f:
            config = yaml.safe_load(f)
        assert "definitions" in config or "pipelines" in config

    def test_has_scheduled_trigger(self):
        with open(TEMPLATE_PATH) as f:
            config = yaml.safe_load(f)
        # Check for schedule in definitions or custom pipelines
        has_schedule = False
        if "definitions" in config:
            has_schedule = "schedule" in str(config["definitions"]).lower()
        if "pipelines" in config:
            pipelines = config["pipelines"]
            if "custom" in pipelines:
                has_schedule = has_schedule or "drift-patrol" in pipelines["custom"]
        assert has_schedule, "Pipeline template must include a scheduled trigger"

    def test_drift_patrol_step_runs_script(self):
        with open(TEMPLATE_PATH) as f:
            content = f.read()
        assert "drift-patrol.sh" in content, "Pipeline must invoke drift-patrol.sh"
