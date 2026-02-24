#!/usr/bin/env python3
"""
Generates Makefiles for sub-repos that don't have one.

Detects repo type and generates appropriate targets:
- python-service: test, lint, format, clean
- python-minimal: lint, format, clean (no tests dir)
- yaml-config: validate
- json-config: validate
- stub: minimal (just .PHONY)
- kotlin/swift: skipped (deferred per plan)
- nodejs: minimal

Usage:
    python3 scripts/generate-makefiles.py [--dry-run]
"""

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOMAINS = [
    "backend-services",
    "regional-services",
    "analytics-pipeline",
    "data-platform",
    "mobile-sdks",
    "infrastructure",
    "observability",
]

DRY_RUN = "--dry-run" in sys.argv


def detect_type(repo_path: Path) -> str:
    """Detect the type of a sub-repo based on its contents."""
    # Python indicators — check root and app/ (some services nest code in app/)
    has_requirements = (repo_path / "requirements.txt").exists() or (repo_path / "app" / "requirements.txt").exists()
    has_pipfile = (repo_path / "Pipfile").exists()
    has_pyproject = (repo_path / "pyproject.toml").exists() or (repo_path / "app" / "pyproject.toml").exists()

    if has_requirements or has_pipfile or has_pyproject:
        has_tests = (repo_path / "tests").is_dir() or (repo_path / "src" / "tests").is_dir()
        return "python-service" if has_tests else "python-minimal"

    # Node.js
    if (repo_path / "package.json").exists():
        return "nodejs"

    # Mobile
    if (repo_path / "build.gradle.kts").exists() or (repo_path / "build.gradle").exists():
        return "kotlin"
    if (repo_path / "Package.swift").exists() or any(repo_path.glob("*.podspec")):
        return "swift"

    # Config repos
    if any(repo_path.glob("package-configuration-*.json")):
        return "json-config"
    if any((repo_path / f).exists() for f in ["package.yaml", "product-config.yaml", "toolkit-config.yaml"]):
        return "yaml-config"

    # Stub
    files = [f for f in repo_path.iterdir() if f.is_file()]
    if len(files) <= 3:
        return "stub"

    return "unknown"


def find_python_src_dir(repo_path: Path) -> str:
    """Find the main source directory for a Python repo."""
    for candidate in ["src", "resource", "app"]:
        if (repo_path / candidate).is_dir():
            return candidate
    return "."


def find_python_test_dir(repo_path: Path) -> str:
    """Find the test directory for a Python repo."""
    if (repo_path / "tests").is_dir():
        return "tests"
    if (repo_path / "src" / "tests").is_dir():
        return "src/tests"
    return ""


def generate_python_service(repo_path: Path) -> str:
    src_dir = find_python_src_dir(repo_path)
    test_dir = find_python_test_dir(repo_path)

    lines = []
    lines.append(f"SRC_DIR = {src_dir}")
    if test_dir:
        lines.append(f"TEST_DIR = {test_dir}")
    lines.append("")

    lines.append("lint:")
    lines.append("\tpython3 -m black --check $(SRC_DIR)")
    lines.append("\tpython3 -m isort --check-only $(SRC_DIR)")
    lines.append("")

    lines.append("format:")
    lines.append("\tpython3 -m black $(SRC_DIR)")
    lines.append("\tpython3 -m isort $(SRC_DIR)")
    lines.append("")

    if test_dir:
        lines.append("test:")
        lines.append("\tpython3 -m pytest $(TEST_DIR) -q")
        lines.append("")
        lines.append("coverage:")
        lines.append("\tpython3 -m coverage run -m pytest $(TEST_DIR)")
        lines.append("\tpython3 -m coverage report -m")
        lines.append("")

    lines.append("clean:")
    lines.append("\trm -rf .coverage .pytest_cache __pycache__")
    lines.append("")

    phony_targets = "lint format clean"
    if test_dir:
        phony_targets = "lint format test coverage clean"
    lines.append(f".PHONY: {phony_targets}")
    lines.append("")

    return "\n".join(lines)


def generate_python_minimal(repo_path: Path) -> str:
    src_dir = find_python_src_dir(repo_path)

    lines = []
    lines.append(f"SRC_DIR = {src_dir}")
    lines.append("")

    lines.append("lint:")
    lines.append("\tpython3 -m black --check $(SRC_DIR)")
    lines.append("\tpython3 -m isort --check-only $(SRC_DIR)")
    lines.append("")

    lines.append("format:")
    lines.append("\tpython3 -m black $(SRC_DIR)")
    lines.append("\tpython3 -m isort $(SRC_DIR)")
    lines.append("")

    lines.append("clean:")
    lines.append("\trm -rf __pycache__")
    lines.append("")

    lines.append(".PHONY: lint format clean")
    lines.append("")

    return "\n".join(lines)


def generate_yaml_config(repo_path: Path) -> str:
    yaml_files = sorted(
        [f.name for f in repo_path.glob("*.yaml")] + [f.name for f in repo_path.glob("*.yml")]
    )
    file_list = " ".join(yaml_files) if yaml_files else "*.yaml *.yml"

    lines = []
    lines.append("validate:")
    lines.append(f'\t@for f in {file_list}; do \\')
    lines.append('\t\tif [ -f "$$f" ]; then \\')
    lines.append('\t\t\tpython3 -c "import yaml; yaml.safe_load(open(\'$$f\'))" && echo "  OK: $$f" || echo "  FAIL: $$f"; \\')
    lines.append("\t\tfi; \\")
    lines.append("\tdone")
    lines.append("")
    lines.append(".PHONY: validate")
    lines.append("")

    return "\n".join(lines)


def generate_json_config(repo_path: Path) -> str:
    json_files = sorted([f.name for f in repo_path.glob("package-configuration-*.json")])
    file_list = " ".join(json_files) if json_files else "package-configuration-*.json"

    lines = []
    lines.append("validate:")
    lines.append(f'\t@for f in {file_list}; do \\')
    lines.append('\t\tif [ -f "$$f" ]; then \\')
    lines.append('\t\t\tpython3 -c "import json; json.load(open(\'$$f\'))" && echo "  OK: $$f" || echo "  FAIL: $$f"; \\')
    lines.append("\t\tfi; \\")
    lines.append("\tdone")
    lines.append("")
    lines.append(".PHONY: validate")
    lines.append("")

    return "\n".join(lines)


def generate_stub(repo_path: Path) -> str:
    lines = []
    lines.append("# Stub repo — no checks to run")
    lines.append("")
    lines.append(".PHONY: validate")
    lines.append("validate:")
    lines.append("\t@echo 'No checks for stub repo'")
    lines.append("")
    return "\n".join(lines)


def generate_nodejs(repo_path: Path) -> str:
    lines = []
    lines.append("install:")
    lines.append("\tnpm install")
    lines.append("")
    lines.append("clean:")
    lines.append("\trm -rf node_modules")
    lines.append("")
    lines.append(".PHONY: install clean")
    lines.append("")
    return "\n".join(lines)


GENERATORS = {
    "python-service": generate_python_service,
    "python-minimal": generate_python_minimal,
    "yaml-config": generate_yaml_config,
    "json-config": generate_json_config,
    "stub": generate_stub,
    "nodejs": generate_nodejs,
}


def main():
    created = 0
    skipped_existing = 0
    skipped_mobile = 0
    skipped_unknown = 0

    for domain in DOMAINS:
        domain_path = REPO_ROOT / domain
        if not domain_path.is_dir():
            continue

        for sub_repo in sorted(domain_path.iterdir()):
            if not sub_repo.is_dir():
                continue

            rel_path = sub_repo.relative_to(REPO_ROOT)

            # Skip if Makefile already exists
            if (sub_repo / "Makefile").exists() or (sub_repo / "makefile").exists():
                print(f"  SKIP (existing): {rel_path}")
                skipped_existing += 1
                continue

            repo_type = detect_type(sub_repo)

            # Skip mobile SDKs (deferred)
            if repo_type in ("kotlin", "swift"):
                print(f"  SKIP (mobile):   {rel_path} ({repo_type})")
                skipped_mobile += 1
                continue

            generator = GENERATORS.get(repo_type)
            if generator is None:
                print(f"  SKIP (unknown):  {rel_path} ({repo_type})")
                skipped_unknown += 1
                continue

            content = generator(sub_repo)
            makefile_path = sub_repo / "Makefile"

            if DRY_RUN:
                print(f"  WOULD CREATE:    {rel_path}/Makefile ({repo_type})")
            else:
                makefile_path.write_text(content)
                print(f"  CREATED:         {rel_path}/Makefile ({repo_type})")
            created += 1

    print(f"\n--- Summary ---")
    print(f"Created:          {created}")
    print(f"Skipped existing: {skipped_existing}")
    print(f"Skipped mobile:   {skipped_mobile}")
    print(f"Skipped unknown:  {skipped_unknown}")
    if DRY_RUN:
        print("(dry run — no files written)")


if __name__ == "__main__":
    main()
