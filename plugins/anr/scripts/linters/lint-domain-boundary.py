#!/usr/bin/env python3
"""Domain boundary linter — validates imports don't cross defined domain boundaries.

Reads boundary definitions from .lint-config.yaml and scans source files for
import statements that violate domain boundaries.

Exit codes:
  0 — no violations
  1 — violations found
  2 — config error

Usage:
  python3 lint-domain-boundary.py --config .lint-config.yaml --root /path/to/repo
"""
import argparse
import os
import re
import sys

import yaml

# Add parent directory to path so we can import format_agent_error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from format_agent_error import format_violation

# Import patterns
# Python: import X.Y.Z  /  from X.Y import Z
PY_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.MULTILINE
)
# JS/TS: import ... from 'path'  /  require('path')
JS_IMPORT_RE = re.compile(
    r"""(?:import\s+.*?\s+from\s+['"]([^'"]+)['"]|require\s*\(\s*['"]([^'"]+)['"]\s*\))""",
    re.MULTILINE,
)

SCAN_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx"}


def load_config(config_path):
    """Load and validate .lint-config.yaml. Returns (config, error)."""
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


def get_domains(config):
    """Extract domain definitions from config. Returns list of domain dicts."""
    boundaries = config.get("boundaries", {})
    if not boundaries:
        return []
    domains = boundaries.get("domains", [])
    if not domains:
        return []
    return domains


def find_domain_for_file(file_rel_path, domains):
    """Find which domain a file belongs to. Returns domain dict or None."""
    for domain in domains:
        for path_prefix in domain.get("paths", []):
            if file_rel_path.startswith(path_prefix):
                return domain
    return None


def module_to_path_prefix(module_name):
    """Convert a Python module path to a directory prefix.

    Examples:
        regional_services.svc_au -> regional-services/svc-au/
        shared_libs.common -> shared-libs/common/
    """
    # Replace underscores with hyphens for directory names (common convention)
    parts = module_name.split(".")
    # Try both underscore and hyphen variants
    candidates = []
    hyphen_parts = [p.replace("_", "-") for p in parts]
    candidates.append("/".join(hyphen_parts) + "/")
    candidates.append("/".join(parts) + "/")
    return candidates


def resolve_js_import_to_domain(import_path, file_rel_path, domains):
    """Resolve a JS/TS relative import path to a domain.

    Returns the domain dict if the import resolves to a known domain, or None.
    """
    # Normalize the import path relative to the file's directory
    file_dir = os.path.dirname(file_rel_path)
    resolved = os.path.normpath(os.path.join(file_dir, import_path))
    # Check if resolved path falls under any domain
    for domain in domains:
        for path_prefix in domain.get("paths", []):
            prefix = path_prefix.rstrip("/")
            if resolved.startswith(prefix):
                return domain
    return None


def extract_imports_python(content):
    """Extract import module paths from Python source. Returns [(line_num, module_path)]."""
    results = []
    for i, line in enumerate(content.splitlines(), 1):
        m = PY_IMPORT_RE.match(line)
        if m:
            module = m.group(1) or m.group(2)
            if module:
                results.append((i, module))
    return results


def extract_imports_js(content):
    """Extract import paths from JS/TS source. Returns [(line_num, import_path)]."""
    results = []
    for i, line in enumerate(content.splitlines(), 1):
        for m in JS_IMPORT_RE.finditer(line):
            path = m.group(1) or m.group(2)
            if path:
                results.append((i, path))
    return results


def check_python_import(module_path, source_domain, domains):
    """Check if a Python import violates domain boundaries.

    Returns (violates: bool, target_domain_name: str or None).
    """
    candidates = module_to_path_prefix(module_path)
    for candidate in candidates:
        target_domain = find_domain_for_file(candidate, domains)
        if target_domain and target_domain["name"] != source_domain["name"]:
            allowed = source_domain.get("allowed_imports", [])
            # Check if any allowed import prefix matches
            for allowed_prefix in allowed:
                if candidate.startswith(allowed_prefix):
                    return False, None
            return True, target_domain["name"]
    return False, None


def check_js_import(import_path, file_rel_path, source_domain, domains):
    """Check if a JS/TS import violates domain boundaries.

    Returns (violates: bool, target_domain_name: str or None).
    """
    target_domain = resolve_js_import_to_domain(import_path, file_rel_path, domains)
    if target_domain and target_domain["name"] != source_domain["name"]:
        allowed = source_domain.get("allowed_imports", [])
        file_dir = os.path.dirname(file_rel_path)
        resolved = os.path.normpath(os.path.join(file_dir, import_path))
        for allowed_prefix in allowed:
            prefix = allowed_prefix.rstrip("/")
            if resolved.startswith(prefix):
                return False, None
        return True, target_domain["name"]
    return False, None


def scan_file(file_rel_path, root, domains):
    """Scan a single file for boundary violations. Returns list of violation strings."""
    full_path = os.path.join(root, file_rel_path)
    try:
        with open(full_path) as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return []

    source_domain = find_domain_for_file(file_rel_path, domains)
    if not source_domain:
        return []  # File not in any defined domain — skip

    ext = os.path.splitext(file_rel_path)[1]
    violations = []

    if ext == ".py":
        imports = extract_imports_python(content)
        for line_num, module_path in imports:
            violates, target_name = check_python_import(module_path, source_domain, domains)
            if violates:
                allowed = ", ".join(source_domain.get("allowed_imports", [])) or "(none)"
                violations.append(format_violation(
                    file_path=file_rel_path,
                    line_num=line_num,
                    description=f"imports from {target_name} domain (module: {module_path})",
                    rule_name=f"Domain boundary violation (domain-boundary).",
                    rule_explanation=(
                        f"{source_domain['name']}/ cannot import from {target_name}/.\n"
                        f"  Allowed imports for {source_domain['name']}: {allowed}"
                    ),
                    fix_steps=[
                        "Move shared logic to an allowed import target (e.g., shared-libs/)",
                        "Import from the allowed target in both services",
                        "Re-run: make lint-domain-boundary",
                    ],
                ))
    elif ext in (".js", ".ts", ".tsx", ".jsx"):
        imports = extract_imports_js(content)
        for line_num, import_path in imports:
            violates, target_name = check_js_import(import_path, file_rel_path, source_domain, domains)
            if violates:
                allowed = ", ".join(source_domain.get("allowed_imports", [])) or "(none)"
                violations.append(format_violation(
                    file_path=file_rel_path,
                    line_num=line_num,
                    description=f"imports from {target_name} domain (path: {import_path})",
                    rule_name=f"Domain boundary violation (domain-boundary).",
                    rule_explanation=(
                        f"{source_domain['name']}/ cannot import from {target_name}/.\n"
                        f"  Allowed imports for {source_domain['name']}: {allowed}"
                    ),
                    fix_steps=[
                        "Move shared logic to an allowed import target (e.g., shared-libs/)",
                        "Import from the allowed target in both services",
                        "Re-run: make lint-domain-boundary",
                    ],
                ))

    return violations


def scan_directory(root, domains):
    """Walk the directory tree and scan all source files. Returns list of violations."""
    all_violations = []
    for dirpath, dirnames, filenames in os.walk(root):
        # Skip hidden dirs and common non-source dirs
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("node_modules", "__pycache__", ".git", "venv", ".venv")]
        for filename in filenames:
            ext = os.path.splitext(filename)[1]
            if ext not in SCAN_EXTENSIONS:
                continue
            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, root)
            violations = scan_file(rel_path, root, domains)
            all_violations.extend(violations)
    return all_violations


def main():
    parser = argparse.ArgumentParser(description="Domain boundary linter")
    parser.add_argument("--config", required=True, help="Path to .lint-config.yaml")
    parser.add_argument("--root", default=".", help="Root directory to scan")
    args = parser.parse_args()

    config, error = load_config(args.config)
    if error:
        print(f"CONFIG ERROR: {error}", file=sys.stderr)
        sys.exit(2)

    domains = get_domains(config)
    if not domains:
        # No boundary rules defined — nothing to check
        sys.exit(0)

    violations = scan_directory(args.root, domains)
    if violations:
        for v in violations:
            print(v)
        print(f"\n{len(violations)} domain boundary violation(s) found.")
        sys.exit(1)
    else:
        print("Domain boundary check passed. No violations found.")
        sys.exit(0)


if __name__ == "__main__":
    main()
