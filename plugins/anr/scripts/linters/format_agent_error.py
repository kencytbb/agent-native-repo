"""Shared agent-friendly error formatting for ANR linters.

All linters emit errors in this standardized format:
  VIOLATION: <file>:<line> — <what happened>
  RULE: <which rule was violated and why>
  FIX:
    1. <step>
    2. <step>
    3. Re-run: <command>
"""


def format_violation(file_path, line_num, description, rule_name, rule_explanation, fix_steps):
    """Format a single violation in agent-friendly format.

    Args:
        file_path: Relative path to the violating file
        line_num: Line number of the violation
        description: What the violation is (e.g., "imports from regional-services/svc-au/utils.py")
        rule_name: Short rule identifier (e.g., "domain-boundary")
        rule_explanation: Why the rule exists and what it prohibits
        fix_steps: List of strings, each a concrete remediation step

    Returns:
        Formatted string ready for stdout
    """
    lines = [
        f"VIOLATION: {file_path}:{line_num}",
        f"  {description}",
        "",
        f"RULE: {rule_name}",
        f"  {rule_explanation}",
        "",
        "FIX:",
    ]
    for i, step in enumerate(fix_steps, 1):
        lines.append(f"  {i}. {step}")
    lines.append("")
    return "\n".join(lines)
