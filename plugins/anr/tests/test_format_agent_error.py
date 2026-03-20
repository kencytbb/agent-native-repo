"""Tests for format_agent_error.py shared module.

Covers V3: standardized VIOLATION/RULE/FIX format across all linters.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "linters"))
from format_agent_error import format_violation


class TestFormatViolation:
    def test_contains_violation_header(self):
        result = format_violation(
            file_path="src/handler.py",
            line_num=14,
            description="imports from forbidden module",
            rule_name="test-rule",
            rule_explanation="This is not allowed",
            fix_steps=["Fix step 1"],
        )
        assert "VIOLATION: src/handler.py:14" in result

    def test_contains_description(self):
        result = format_violation(
            file_path="src/handler.py",
            line_num=1,
            description="imports from forbidden module",
            rule_name="test-rule",
            rule_explanation="Explanation",
            fix_steps=["Step 1"],
        )
        assert "imports from forbidden module" in result

    def test_contains_rule_section(self):
        result = format_violation(
            file_path="src/handler.py",
            line_num=1,
            description="desc",
            rule_name="domain-boundary",
            rule_explanation="Cannot cross boundaries",
            fix_steps=["Step 1"],
        )
        assert "RULE: domain-boundary" in result
        assert "Cannot cross boundaries" in result

    def test_contains_fix_section(self):
        result = format_violation(
            file_path="src/handler.py",
            line_num=1,
            description="desc",
            rule_name="rule",
            rule_explanation="explanation",
            fix_steps=["Move the code", "Re-run linter"],
        )
        assert "FIX:" in result
        assert "1. Move the code" in result
        assert "2. Re-run linter" in result

    def test_multiple_fix_steps_numbered(self):
        result = format_violation(
            file_path="f.py",
            line_num=1,
            description="d",
            rule_name="r",
            rule_explanation="e",
            fix_steps=["Step A", "Step B", "Step C"],
        )
        assert "1. Step A" in result
        assert "2. Step B" in result
        assert "3. Step C" in result

    def test_sections_in_correct_order(self):
        result = format_violation(
            file_path="f.py",
            line_num=1,
            description="d",
            rule_name="r",
            rule_explanation="e",
            fix_steps=["s"],
        )
        v_pos = result.index("VIOLATION:")
        r_pos = result.index("RULE:")
        f_pos = result.index("FIX:")
        assert v_pos < r_pos < f_pos
