#!/usr/bin/env python3
"""Write ANR feedback to local .anr/feedback/ directory.

Usage:
    python3 scripts/self-evolve/write-feedback.py \\
        --type bug|gap|unclear \\
        --skill <skill-name> \\
        --what "Description of the issue" \\
        --evidence "Session evidence" \\
        --expected "What should have happened" \\
        [--project <project-name>]

Creates a feedback markdown file in .anr/feedback/ with frontmatter.
Ensures .anr/feedback/ is in .gitignore.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent


def get_plugin_version() -> str:
    """Read plugin version from plugin.json."""
    pj = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
    if pj.exists():
        data = json.loads(pj.read_text())
        return data.get("version", "unknown")
    return "unknown"


def get_project_name(work_dir: Path) -> str:
    """Infer project name from the working directory."""
    return work_dir.name


def slugify(text: str) -> str:
    """Convert text to a filename-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s]+", "-", text)
    return text[:40].rstrip("-")


def ensure_gitignore(work_dir: Path) -> None:
    """Ensure .anr/feedback/ is in .gitignore."""
    gitignore = work_dir / ".gitignore"
    entry = ".anr/feedback/"

    if gitignore.exists():
        content = gitignore.read_text()
        if entry in content:
            return
        # Append
        if not content.endswith("\n"):
            content += "\n"
        content += f"\n# ANR feedback (local, not committed)\n{entry}\n"
        gitignore.write_text(content)
    else:
        gitignore.write_text(f"# ANR feedback (local, not committed)\n{entry}\n")


def write_feedback(
    work_dir: Path,
    feedback_type: str,
    skill: str,
    what: str,
    evidence: str,
    expected: str,
    project: str | None = None,
) -> Path:
    """Write feedback file and return the path."""
    today = date.today().isoformat()
    version = get_plugin_version()
    proj = project or get_project_name(work_dir)
    slug = slugify(what)

    feedback_dir = work_dir / ".anr" / "feedback"
    feedback_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{today}-{skill}-{slug}.md"
    filepath = feedback_dir / filename

    content = f"""---
type: {feedback_type}
skill: {skill}
project: {proj}
date: {today}
plugin-version: {version}
---

## What happened
{what}

## Session evidence
{evidence}

## Expected
{expected}
"""

    filepath.write_text(content)
    ensure_gitignore(work_dir)

    return filepath


def main():
    parser = argparse.ArgumentParser(description="Write ANR feedback locally")
    parser.add_argument("--type", required=True, choices=["bug", "gap", "unclear"])
    parser.add_argument("--skill", required=True, help="Skill name (e.g., tdd)")
    parser.add_argument("--what", required=True, help="What happened")
    parser.add_argument("--evidence", required=True, help="Session evidence")
    parser.add_argument("--expected", required=True, help="Expected behavior")
    parser.add_argument("--project", help="Project name (auto-detected if omitted)")
    parser.add_argument("--work-dir", type=Path, default=Path.cwd(), help="Working directory")

    args = parser.parse_args()

    filepath = write_feedback(
        work_dir=args.work_dir,
        feedback_type=args.type,
        skill=args.skill,
        what=args.what,
        evidence=args.evidence,
        expected=args.expected,
        project=args.project,
    )

    print(f"ANR feedback saved locally to {filepath.relative_to(args.work_dir)}")
    print()
    print("To submit automatically in future sessions, install Atlassian MCP:")
    print("claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp")


if __name__ == "__main__":
    main()
