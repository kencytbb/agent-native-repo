#!/usr/bin/env python3
"""Drift detection: compare .feature specs against SKILL.md files.

Usage:
    python3 scripts/self-evolve/drift-detect.py [--json]

Scans plugins/anr/tests/features/skill_*.feature and compares against
plugins/anr/skills/*/SKILL.md. Outputs a drift report showing:
- SPECCED / UNSPECCED skills
- Scenario pass/fail status (runs pytest)
- SKILL.md sections not covered by any scenario
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"
FEATURES_DIR = PLUGIN_ROOT / "tests" / "features"
TESTS_DIR = PLUGIN_ROOT / "tests"


def find_all_skills() -> list[str]:
    """Return all skill directory names."""
    return sorted(
        d.name for d in SKILLS_DIR.iterdir()
        if d.is_dir() and (d / "SKILL.md").exists()
    )


def find_specced_skills() -> dict[str, Path]:
    """Return skill name -> .feature file path for skills with specs."""
    result = {}
    for f in FEATURES_DIR.glob("skill_*.feature"):
        # skill_tdd.feature -> tdd
        # skill_self_review.feature -> self-review
        # skill_ralph_wiggum_loop.feature -> ralph-wiggum-loop
        name = f.stem.replace("skill_", "").replace("_", "-")
        # Handle special cases
        if name == "phase7b-feedback" or name == "phase7b-jira":
            name = "ralph-wiggum-loop"
        elif name == "self-evolve-collection" or name == "self-evolve-fixloop":
            name = "self-evolve"
        elif name == "change-nudge":
            continue  # hook spec, not a skill spec
        elif name == "bootstrap":
            name = "bootstrap-agent-native"
        elif name == "create-exec-plan":
            name = "create-exec-plan"

        if (SKILLS_DIR / name).exists():
            if name not in result:
                result[name] = []
            result[name].append(f)
    return result


def count_scenarios(feature_path: Path) -> int:
    """Count Scenario: lines in a .feature file."""
    text = feature_path.read_text()
    return len(re.findall(r"^\s*Scenario:", text, re.MULTILINE))


def extract_skill_sections(skill_name: str) -> list[str]:
    """Extract ## and ### section headings from SKILL.md."""
    skill_md = SKILLS_DIR / skill_name / "SKILL.md"
    if not skill_md.exists():
        return []
    text = skill_md.read_text()
    return re.findall(r"^(#{2,3})\s+(.+)$", text, re.MULTILINE)


def extract_scenario_names(feature_paths: list[Path]) -> list[str]:
    """Extract scenario names from .feature files."""
    names = []
    for fp in feature_paths:
        text = fp.read_text()
        names.extend(re.findall(r"^\s*Scenario:\s*(.+)$", text, re.MULTILINE))
    return names


def check_section_coverage(skill_name: str, scenario_names: list[str]) -> list[str]:
    """Find SKILL.md sections not referenced by any scenario."""
    sections = extract_skill_sections(skill_name)
    scenario_text = " ".join(scenario_names).lower()
    unspecced = []
    for level, heading in sections:
        # Skip generic headings
        if heading.strip().lower() in ("usage", "overview", "prerequisites", "key principle"):
            continue
        # Check if any scenario references this concept
        words = re.findall(r"\w+", heading.lower())
        key_words = [w for w in words if len(w) > 3]
        if key_words and not any(w in scenario_text for w in key_words):
            unspecced.append(f"{level} {heading}")
    return unspecced


def run_specs() -> dict:
    """Run pytest on skill spec tests and return results."""
    test_files = sorted(TESTS_DIR.glob("step_defs/test_bdd_skill_*.py"))
    if not test_files:
        return {"total": 0, "passed": 0, "failed": 0, "failures": []}

    result = subprocess.run(
        [sys.executable, "-m", "pytest"] + [str(f) for f in test_files] +
        ["-v", "--no-header", "--tb=line", "-q"],
        capture_output=True, text=True, cwd=str(TESTS_DIR), timeout=60
    )

    output = result.stdout + result.stderr
    # Parse summary line like "146 passed" or "1 failed, 145 passed"
    passed = 0
    failed = 0
    m = re.search(r"(\d+) passed", output)
    if m:
        passed = int(m.group(1))
    m = re.search(r"(\d+) failed", output)
    if m:
        failed = int(m.group(1))

    failures = []
    for line in output.split("\n"):
        if "FAILED" in line:
            failures.append(line.strip())

    return {"total": passed + failed, "passed": passed, "failed": failed, "failures": failures}


def generate_report(as_json: bool = False) -> str:
    """Generate the full drift report."""
    all_skills = find_all_skills()
    specced = find_specced_skills()
    specced_names = set(specced.keys())
    unspecced_names = sorted(set(all_skills) - specced_names)

    # Run specs
    spec_results = run_specs()

    # Count scenarios per skill
    scenario_counts = {}
    for name, paths in specced.items():
        scenario_counts[name] = sum(count_scenarios(p) for p in paths)

    # Check section coverage
    unspecced_sections = {}
    for name in specced_names:
        scenario_names = []
        for fp in specced[name]:
            scenario_names.extend(extract_scenario_names([fp]))
        sections = check_section_coverage(name, scenario_names)
        if sections:
            unspecced_sections[name] = sections

    if as_json:
        return json.dumps({
            "spec_results": spec_results,
            "specced_skills": {k: v for k, v in scenario_counts.items()},
            "unspecced_skills": unspecced_names,
            "unspecced_sections": unspecced_sections,
        }, indent=2)

    # Text report
    lines = []
    lines.append("SELF-EVOLVE REPORT")
    lines.append("=" * 40)
    lines.append("")
    lines.append("SPEC RESULTS:")
    lines.append(f"  Total scenarios: {spec_results['total']}")
    lines.append(f"  Passed: {spec_results['passed']}")
    lines.append(f"  Failed: {spec_results['failed']}")
    if spec_results["failures"]:
        lines.append("")
        lines.append("VIOLATIONS (specs that fail):")
        for f in spec_results["failures"]:
            lines.append(f"  - {f}")

    lines.append("")
    lines.append(f"COVERAGE: {len(specced_names)}/{len(all_skills)} skills specced")
    lines.append("")
    lines.append(f"  SPECCED skills ({len(specced_names)}):")
    for name in sorted(specced_names):
        lines.append(f"    - {name}: {scenario_counts[name]} scenarios")
    lines.append("")
    lines.append(f"  UNSPECCED skills ({len(unspecced_names)}):")
    for name in unspecced_names:
        lines.append(f"    - {name}")

    if unspecced_sections:
        lines.append("")
        lines.append("UNSPECCED SECTIONS:")
        for skill, sections in sorted(unspecced_sections.items()):
            for s in sections:
                lines.append(f"  - {skill}/SKILL.md: {s}")

    lines.append("")
    lines.append("ACTIONS NEEDED:")
    actions = []
    if spec_results["failed"] > 0:
        actions.append(f"Fix {spec_results['failed']} violation(s)")
    if unspecced_names:
        actions.append(f"Write .feature specs for {len(unspecced_names)} unspecced skill(s)")
    if unspecced_sections:
        total = sum(len(v) for v in unspecced_sections.values())
        actions.append(f"Add scenarios for {total} unspecced section(s)")
    if not actions:
        actions.append("All specs pass. No drift detected.")
    for i, a in enumerate(actions, 1):
        lines.append(f"  {i}. {a}")

    return "\n".join(lines)


if __name__ == "__main__":
    as_json = "--json" in sys.argv
    print(generate_report(as_json=as_json))
