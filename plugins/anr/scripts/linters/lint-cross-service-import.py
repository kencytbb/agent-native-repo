#!/usr/bin/env python3
"""Cross-service import linter — detects imports crossing sub-repo/service boundaries.

Reads service definitions from .lint-config.yaml and scans source files for
import statements that cross service boundaries.

Exit codes:
  0 — no violations
  1 — violations found
  2 — config error

Usage:
  python3 lint-cross-service-import.py --config .lint-config.yaml --root /path/to/repo
"""
import argparse
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from format_agent_error import format_violation

# Import patterns (shared with domain-boundary linter)
PY_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.MULTILINE
)
JS_IMPORT_RE = re.compile(
    r"""(?:import\s+.*?\s+from\s+['"]([^'"]+)['"]|require\s*\(\s*['"]([^'"]+)['"]\s*\))""",
    re.MULTILINE,
)

SCAN_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx"}


def load_config(config_path):
    if not os.path.exists(config_path):
        return None, f"Config file not found: {config_path}"
    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
    except yaml.YAMLError as e:
        return None, f"Invalid YAML in {config_path}: {e}"
    if not isinstance(config, dict):
        return None, f"Config must be a YAML mapping, got {type(config).__name__}"
    return config, None


def get_services(config):
    services = config.get("services", [])
    if not services:
        return []
    return services


def find_service_for_file(file_rel_path, services):
    """Find which service a file belongs to. Returns service dict or None."""
    for svc in services:
        svc_path = svc.get("path", "")
        if file_rel_path.startswith(svc_path):
            return svc
    return None


def module_to_path_candidates(module_name):
    """Convert Python module to potential path prefixes."""
    parts = module_name.split(".")
    hyphen_parts = [p.replace("_", "-") for p in parts]
    candidates = []
    # Build progressively longer prefixes
    for length in range(len(parts), 0, -1):
        candidates.append("/".join(hyphen_parts[:length]) + "/")
        candidates.append("/".join(parts[:length]) + "/")
    return candidates


def find_service_for_module(module_name, services):
    """Find which service a Python module belongs to. Returns service dict or None."""
    candidates = module_to_path_candidates(module_name)
    for candidate in candidates:
        for svc in services:
            svc_path = svc.get("path", "")
            if candidate.startswith(svc_path) or svc_path.startswith(candidate):
                return svc
    return None


def resolve_js_import(import_path, file_rel_path):
    """Resolve a relative JS import to a normalized path."""
    file_dir = os.path.dirname(file_rel_path)
    return os.path.normpath(os.path.join(file_dir, import_path))


def find_service_for_path(resolved_path, services):
    """Find which service a resolved path belongs to."""
    for svc in services:
        svc_path = svc.get("path", "").rstrip("/")
        if resolved_path.startswith(svc_path):
            return svc
    return None


def check_violation(source_svc, target_svc):
    """Check if importing from target_svc into source_svc is a violation."""
    if target_svc is None:
        return False  # Target not in any defined service
    if source_svc["name"] == target_svc["name"]:
        return False  # Same service
    if target_svc.get("shared", False):
        return False  # Shared services can be imported by anyone
    return True


def extract_imports_python(content):
    results = []
    for i, line in enumerate(content.splitlines(), 1):
        m = PY_IMPORT_RE.match(line)
        if m:
            module = m.group(1) or m.group(2)
            if module:
                results.append((i, module))
    return results


def extract_imports_js(content):
    results = []
    for i, line in enumerate(content.splitlines(), 1):
        for m in JS_IMPORT_RE.finditer(line):
            path = m.group(1) or m.group(2)
            if path:
                results.append((i, path))
    return results


def scan_file(file_rel_path, root, services):
    full_path = os.path.join(root, file_rel_path)
    try:
        with open(full_path) as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return []

    source_svc = find_service_for_file(file_rel_path, services)
    if not source_svc:
        return []

    ext = os.path.splitext(file_rel_path)[1]
    violations = []

    if ext == ".py":
        for line_num, module_path in extract_imports_python(content):
            target_svc = find_service_for_module(module_path, services)
            if check_violation(source_svc, target_svc):
                violations.append(format_violation(
                    file_path=file_rel_path,
                    line_num=line_num,
                    description=f"imports from service {target_svc['name']} (module: {module_path})",
                    rule_name="Cross-service import violation (cross-service-import).",
                    rule_explanation=(
                        f"{source_svc['name']} cannot import from {target_svc['name']}.\n"
                        f"  Each service is an independent boundary. Use shared services or messaging."
                    ),
                    fix_steps=[
                        f"Extract shared logic into a service marked shared: true",
                        f"Or communicate via events/messaging instead of direct imports",
                        "Re-run: make lint-cross-service",
                    ],
                ))
    elif ext in (".js", ".ts", ".tsx", ".jsx"):
        for line_num, import_path in extract_imports_js(content):
            resolved = resolve_js_import(import_path, file_rel_path)
            target_svc = find_service_for_path(resolved, services)
            if check_violation(source_svc, target_svc):
                violations.append(format_violation(
                    file_path=file_rel_path,
                    line_num=line_num,
                    description=f"imports from service {target_svc['name']} (path: {import_path})",
                    rule_name="Cross-service import violation (cross-service-import).",
                    rule_explanation=(
                        f"{source_svc['name']} cannot import from {target_svc['name']}.\n"
                        f"  Each service is an independent boundary. Use shared services or messaging."
                    ),
                    fix_steps=[
                        f"Extract shared logic into a service marked shared: true",
                        f"Or communicate via events/messaging instead of direct imports",
                        "Re-run: make lint-cross-service",
                    ],
                ))

    return violations


def scan_directory(root, services):
    all_violations = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("node_modules", "__pycache__", ".git", "venv", ".venv")]
        for filename in filenames:
            ext = os.path.splitext(filename)[1]
            if ext not in SCAN_EXTENSIONS:
                continue
            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, root)
            violations = scan_file(rel_path, root, services)
            all_violations.extend(violations)
    return all_violations


def main():
    parser = argparse.ArgumentParser(description="Cross-service import linter")
    parser.add_argument("--config", required=True, help="Path to .lint-config.yaml")
    parser.add_argument("--root", default=".", help="Root directory to scan")
    args = parser.parse_args()

    config, error = load_config(args.config)
    if error:
        print(f"CONFIG ERROR: {error}", file=sys.stderr)
        sys.exit(2)

    services = get_services(config)
    if not services:
        sys.exit(0)

    violations = scan_directory(args.root, services)
    if violations:
        for v in violations:
            print(v)
        print(f"\n{len(violations)} cross-service import violation(s) found.")
        sys.exit(1)
    else:
        print("Cross-service import check passed. No violations found.")
        sys.exit(0)


if __name__ == "__main__":
    main()
