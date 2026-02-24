#!/usr/bin/env python3
"""
Generates repo-manifest.yaml — a machine-readable inventory of every sub-repo.

Agents read this file instead of scanning 38+ directories. Re-run when repos change.

Usage:
    python3 scripts/generate-repo-manifest.py
"""

import os
from pathlib import Path

import yaml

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


def detect_type(repo_path: Path) -> str:
    has_requirements = (repo_path / "requirements.txt").exists() or (repo_path / "app" / "requirements.txt").exists()
    has_pipfile = (repo_path / "Pipfile").exists()
    has_pyproject = (repo_path / "pyproject.toml").exists() or (repo_path / "app" / "pyproject.toml").exists()

    if has_requirements or has_pipfile or has_pyproject:
        has_tests = (repo_path / "tests").is_dir() or (repo_path / "src" / "tests").is_dir()
        return "python-service" if has_tests else "python-minimal"

    if (repo_path / "package.json").exists():
        return "nodejs"

    if (repo_path / "build.gradle.kts").exists() or (repo_path / "build.gradle").exists():
        return "kotlin"
    if (repo_path / "Package.swift").exists() or any(repo_path.glob("*.podspec")):
        return "swift"

    if any(repo_path.glob("package-configuration-*.json")):
        return "json-config"
    if any((repo_path / f).exists() for f in ["package.yaml", "product-config.yaml", "toolkit-config.yaml"]):
        return "yaml-config"

    files = [f for f in repo_path.iterdir() if f.is_file()]
    if len(files) <= 3:
        return "stub"

    return "unknown"


def find_src_dir(repo_path: Path) -> str:
    for candidate in ["src", "resource", "app"]:
        if (repo_path / candidate).is_dir():
            return candidate
    return "."


def find_test_dir(repo_path: Path) -> str:
    if (repo_path / "tests").is_dir():
        return "tests"
    if (repo_path / "src" / "tests").is_dir():
        return "src/tests"
    return ""


def get_makefile_targets(repo_path: Path) -> list:
    makefile = None
    if (repo_path / "Makefile").exists():
        makefile = repo_path / "Makefile"
    elif (repo_path / "makefile").exists():
        makefile = repo_path / "makefile"

    if not makefile:
        return []

    targets = []
    for line in makefile.read_text().splitlines():
        if line and not line.startswith("\t") and not line.startswith("#") and ":" in line:
            target = line.split(":")[0].strip()
            if target and not target.startswith(".") and not target.startswith("$"):
                targets.append(target)
    return targets


def has_own_git(repo_path: Path) -> bool:
    return (repo_path / ".git").exists()


def scan_repo(repo_path: Path) -> dict:
    repo_type = detect_type(repo_path)
    entry = {
        "type": repo_type,
        "own_git": has_own_git(repo_path),
    }

    if repo_type in ("python-service", "python-minimal"):
        entry["src_dir"] = find_src_dir(repo_path)
        test_dir = find_test_dir(repo_path)
        if test_dir:
            entry["test_dir"] = test_dir

    targets = get_makefile_targets(repo_path)
    if targets:
        entry["makefile_targets"] = targets

    # Check for key config files
    if (repo_path / "serverless.yml").exists():
        entry["deploy"] = "serverless"
    if (repo_path / "compass.yml").exists():
        entry["has_compass"] = True

    return entry


def main():
    manifest = {
        "_generated_by": "scripts/generate-repo-manifest.py",
        "_usage": "Agents: read this file instead of scanning directories. Re-run script when repos change.",
        "domains": {},
    }

    total = 0
    for domain in DOMAINS:
        domain_path = REPO_ROOT / domain
        if not domain_path.is_dir():
            continue

        repos = {}
        for sub_repo in sorted(domain_path.iterdir()):
            if not sub_repo.is_dir():
                continue

            name = sub_repo.name
            # For mobile-sdks, scan one level deeper
            if domain == "mobile-sdks" and name in ("android", "ios", "kmp"):
                nested = {}
                for nested_repo in sorted(sub_repo.iterdir()):
                    if not nested_repo.is_dir() or nested_repo.name.startswith("."):
                        continue
                    nested[nested_repo.name] = scan_repo(nested_repo)
                    total += 1
                repos[name] = {
                    "type": "platform-group",
                    "repos": nested,
                }
            else:
                repos[name] = scan_repo(sub_repo)
                total += 1

        manifest["domains"][domain] = repos

    manifest["_total_repos"] = total

    output_path = REPO_ROOT / "repo-manifest.yaml"
    with open(output_path, "w") as f:
        yaml.dump(manifest, f, default_flow_style=False, sort_keys=False, width=120)

    print(f"Written: {output_path} ({total} repos)")


if __name__ == "__main__":
    main()
