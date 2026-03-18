#!/usr/bin/env python3
"""Dogfood fix loop: run drift detection and output actionable fix commands.

Usage:
    python3 scripts/self-evolve/dogfood-fix.py

Runs drift-detect.py, analyzes the output, and prints the exact
commands to fix each issue using ANR's own tools.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = SCRIPT_DIR.parent.parent


def run_drift_detect() -> dict:
    """Run drift-detect.py and return JSON results."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "drift-detect.py"), "--json"],
        capture_output=True, text=True, cwd=str(PLUGIN_ROOT), timeout=120
    )
    if result.returncode != 0:
        print(f"ERROR: drift-detect.py failed:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout)


def main():
    print("Running drift detection...")
    print()

    data = run_drift_detect()
    spec_results = data["spec_results"]
    unspecced_skills = data["unspecced_skills"]
    unspecced_sections = data.get("unspecced_sections", {})

    # Summary
    total = spec_results["total"]
    passed = spec_results["passed"]
    failed = spec_results["failed"]
    specced = data["specced_skills"]

    print(f"Specs: {passed}/{total} passed, {failed} failed")
    print(f"Coverage: {len(specced)}/{len(specced) + len(unspecced_skills)} skills specced")
    print()

    if failed == 0 and not unspecced_skills and not unspecced_sections:
        print("All specs pass. No drift detected. Nothing to fix.")
        return

    # Generate fix plan
    print("=" * 40)
    print("DOGFOOD FIX PLAN")
    print("=" * 40)
    print()

    step = 1

    if failed > 0:
        print(f"Step {step}: Fix {failed} violation(s)")
        print("  These specs fail — SKILL.md has drifted from its spec:")
        for f in spec_results.get("failures", []):
            print(f"    {f}")
        print()
        print("  Fix by updating the SKILL.md to match the spec, or update the spec")
        print("  if the behavior intentionally changed.")
        print()
        print("  Commands:")
        print("    /anr:create-exec-plan 'Fix self-evolve violations: ...")
        print("    /anr:ralph-wiggum-loop docs/exec-plans/active/<plan>.md")
        print()
        step += 1

    if unspecced_skills:
        print(f"Step {step}: Write specs for {len(unspecced_skills)} unspecced skill(s)")
        for name in unspecced_skills:
            feature_name = name.replace("-", "_")
            print(f"    - {name} → tests/features/skill_{feature_name}.feature")
        print()
        print("  Each .feature file needs:")
        print("    1. Background: Given the ANR plugin directory")
        print("    2. Scenarios verifying key behaviors in SKILL.md")
        print("    3. A test_bdd_skill_<name>.py pairing file")
        print()
        step += 1

    if unspecced_sections:
        total_sections = sum(len(v) for v in unspecced_sections.values())
        print(f"Step {step}: Add scenarios for {total_sections} unspecced section(s)")
        for skill, sections in sorted(unspecced_sections.items()):
            for s in sections:
                print(f"    - {skill}: {s}")
        print()
        step += 1

    # Verify step
    print(f"Step {step}: Verify fixes")
    print("  python3 scripts/self-evolve/drift-detect.py")
    print("  Expected: 0 failures, 0 unspecced sections")
    print()

    # Re-run
    print("To run the full fix loop automatically:")
    print("  /anr:self-evolve")


if __name__ == "__main__":
    main()
