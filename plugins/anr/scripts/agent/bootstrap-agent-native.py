#!/usr/bin/env python3
"""Bootstrap agent-native infrastructure for any repository.

Scans a repo, classifies its structure, and generates agent-native files
so agents can navigate and work autonomously.

Usage:
    python3 scripts/agent/bootstrap-agent-native.py <repo-path>
    python3 scripts/agent/bootstrap-agent-native.py <repo-path> --dry-run
    python3 scripts/agent/bootstrap-agent-native.py <repo-path> --update
"""

import argparse
import filecmp
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SKIP_DIRS = {
    ".git", ".github", ".gitlab", ".claude", ".vscode", ".idea",
    "node_modules", "__pycache__", ".serverless", ".terraform",
    "dist", "build", ".eggs", ".venv", "venv", ".tox", ".mypy_cache",
    ".pytest_cache", "coverage", ".next", ".nuxt", "target",
    "vendor", "Pods", ".gradle", ".build",
}

LANGUAGE_INDICATORS = {
    "python": ["requirements.txt", "Pipfile", "pyproject.toml", "setup.py", "setup.cfg"],
    "javascript": ["package.json"],
    "typescript": ["tsconfig.json"],
    "java": ["pom.xml", "build.gradle", "build.gradle.kts"],
    "kotlin": ["build.gradle.kts", "build.gradle"],
    "swift": ["Package.swift"],
    "go": ["go.mod"],
    "ruby": ["Gemfile"],
    "rust": ["Cargo.toml"],
    "terraform": ["main.tf", "variables.tf"],
    "docker": ["Dockerfile"],
}

FRAMEWORK_INDICATORS = {
    "fastapi": {"files": ["main.py", "app/main.py"], "imports": ["fastapi"]},
    "django": {"files": ["manage.py"], "imports": ["django"]},
    "flask": {"files": [], "imports": ["flask"]},
    "express": {"files": [], "imports": ["express"]},
    "nextjs": {"files": ["next.config.js", "next.config.mjs", "next.config.ts"], "imports": []},
    "rails": {"files": ["config/routes.rb", "Rakefile"], "imports": []},
    "spring-boot": {"files": [], "imports": ["org.springframework"]},
    "serverless": {"files": ["serverless.yml", "serverless.yaml"], "imports": []},
}

TOKEN_BUDGETS = {
    "AGENTS.md": 600,
    "repo-manifest.yaml": 400,
    "CONTEXT.md": 160,
}

DOMAIN_HINTS_FILE = ".domain-hints.yaml"

# Keywords that signal a service is infrastructure/shared (not a business domain)
INFRA_KEYWORDS = frozenset({
    "common", "shared", "infra", "cluster", "monitoring", "datadog",
    "platform", "appsync", "athena", "databricks", "gateway",
    "resources", "observability", "logging", "telemetry",
})


# ---------------------------------------------------------------------------
# Phase A — Scan
# ---------------------------------------------------------------------------

def detect_language(path: Path) -> str:
    """Detect primary language of a service directory."""
    # Check for language indicator files
    for lang, indicators in LANGUAGE_INDICATORS.items():
        for indicator in indicators:
            if (path / indicator).exists():
                # Disambiguate kotlin vs java (both use gradle)
                if lang in ("java", "kotlin"):
                    if any(path.rglob("*.kt")):
                        return "kotlin"
                    if any(path.rglob("*.java")):
                        return "java"
                    continue
                return lang
        # Check nested app/ dir for python
        if lang == "python":
            for indicator in indicators:
                if (path / "app" / indicator).exists():
                    return "python"

    # Fallback: check file extensions
    ext_counts = {}
    for f in path.rglob("*"):
        if f.is_file() and not any(d in f.parts for d in SKIP_DIRS):
            ext = f.suffix.lower()
            ext_counts[ext] = ext_counts.get(ext, 0) + 1

    ext_to_lang = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".java": "java", ".kt": "kotlin", ".swift": "swift",
        ".go": "go", ".rb": "ruby", ".rs": "rust", ".tf": "terraform",
    }
    best_lang, best_count = "unknown", 0
    for ext, count in ext_counts.items():
        lang = ext_to_lang.get(ext)
        if lang and count > best_count:
            best_lang, best_count = lang, count

    return best_lang


def detect_framework(path: Path, language: str) -> str | None:
    """Detect framework used in a service directory."""
    for framework, indicators in FRAMEWORK_INDICATORS.items():
        # Check indicator files
        for f in indicators.get("files", []):
            if (path / f).exists():
                return framework
        # Check imports in source files (sample first 5 files)
        if indicators.get("imports"):
            src_files = _find_source_files(path, language, limit=5)
            for src in src_files:
                try:
                    content = src.read_text(encoding="utf-8", errors="ignore")
                    for imp in indicators["imports"]:
                        if imp in content:
                            return framework
                except OSError:
                    continue
    return None


def _find_source_files(path: Path, language: str, limit: int = 10) -> list[Path]:
    """Find source files for a language."""
    ext_map = {
        "python": "*.py", "javascript": "*.js", "typescript": "*.ts",
        "java": "*.java", "kotlin": "*.kt", "go": "*.go",
        "ruby": "*.rb", "rust": "*.rs",
    }
    pattern = ext_map.get(language, "*.txt")
    files = []
    for f in path.rglob(pattern):
        if not any(d in f.parts for d in SKIP_DIRS):
            files.append(f)
            if len(files) >= limit:
                break
    return files


def detect_build_system(path: Path) -> str | None:
    """Detect build system."""
    if (path / "Makefile").exists() or (path / "makefile").exists():
        return "make"
    if (path / "package.json").exists():
        return "npm"
    if (path / "Pipfile").exists():
        return "pipenv"
    if (path / "pyproject.toml").exists():
        return "pyproject"
    if (path / "requirements.txt").exists() or (path / "app" / "requirements.txt").exists():
        return "pip"
    if (path / "build.gradle.kts").exists() or (path / "build.gradle").exists():
        return "gradle"
    if (path / "pom.xml").exists():
        return "maven"
    if (path / "Cargo.toml").exists():
        return "cargo"
    if (path / "go.mod").exists():
        return "go"
    if (path / "Gemfile").exists():
        return "bundler"
    return None


def detect_test_dir(path: Path) -> str | None:
    """Find test directory."""
    for candidate in [
        "tests", "test", "spec", "src/tests", "src/test", "__tests__",
        # Maven/Gradle conventional layout
        "src/test/java", "src/test/kotlin", "src/test/groovy",
    ]:
        if (path / candidate).is_dir():
            return candidate
    return None


def detect_deploy_method(path: Path) -> str | None:
    """Detect deployment method."""
    if (path / "serverless.yml").exists() or (path / "serverless.yaml").exists():
        return "serverless"
    if (path / "Dockerfile").exists():
        return "docker"
    if (path / "docker-compose.yml").exists() or (path / "docker-compose.yaml").exists():
        return "docker-compose"
    if any(path.glob("*.tf")):
        return "terraform"
    if (path / "Procfile").exists():
        return "heroku"
    if (path / "app.yaml").exists():
        return "gae"
    if (path / "fly.toml").exists():
        return "fly"
    return None


def find_src_dir(path: Path) -> str:
    """Find main source directory."""
    # Maven/Gradle conventional layout first (more specific)
    for candidate in ["src/main/java", "src/main/kotlin"]:
        if (path / candidate).is_dir():
            return candidate
    for candidate in ["src", "lib", "app", "resource", "pkg", "cmd"]:
        if (path / candidate).is_dir():
            return candidate
    return "."


def get_makefile_targets(path: Path) -> list[str]:
    """Extract Makefile targets."""
    makefile = None
    for name in ["Makefile", "makefile", "GNUmakefile"]:
        if (path / name).exists():
            makefile = path / name
            break
    if not makefile:
        return []
    targets = []
    try:
        for line in makefile.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("\t") and not line.startswith("#") and ":" in line:
                target = line.split(":")[0].strip()
                if target and not target.startswith(".") and not target.startswith("$"):
                    targets.append(target)
    except OSError:
        pass
    return targets


def find_key_modules(path: Path, src_dir: str, language: str, limit: int = 10) -> list[str]:
    """Find key entry-point/module files."""
    ext_map = {
        "python": "*.py", "javascript": "*.js", "typescript": "*.ts",
        "java": "*.java", "kotlin": "*.kt", "go": "*.go",
        "ruby": "*.rb", "rust": "*.rs",
    }
    skip_files = {"__init__.py", "conftest.py", "setup.py", "__pycache__"}
    pattern = ext_map.get(language, "*")
    src_path = path / src_dir if src_dir != "." else path
    if not src_path.is_dir():
        return []
    modules = []
    for f in sorted(src_path.rglob(pattern)):
        if f.name in skip_files or any(d in f.parts for d in SKIP_DIRS):
            continue
        rel = str(f.relative_to(src_path))
        modules.append(rel)
        if len(modules) >= limit:
            break
    return modules


def scan_service(path: Path) -> dict:
    """Scan a single service/project directory. Returns service metadata dict."""
    language = detect_language(path)
    framework = detect_framework(path, language)
    build = detect_build_system(path)
    test_dir = detect_test_dir(path)
    deploy = detect_deploy_method(path)
    src_dir = find_src_dir(path)
    targets = get_makefile_targets(path)
    modules = find_key_modules(path, src_dir, language)
    has_git = (path / ".git").exists()

    entry = {
        "language": language,
        "src_dir": src_dir,
        "own_git": has_git,
    }
    if framework:
        entry["framework"] = framework
    if build:
        entry["build"] = build
    if test_dir:
        entry["test_dir"] = test_dir
    if deploy:
        entry["deploy"] = deploy
    if targets:
        entry["makefile_targets"] = targets
    if modules:
        entry["key_modules"] = modules[:10]

    # Derive a type label
    entry["type"] = _derive_type(language, framework, test_dir, deploy)
    return entry


def _derive_type(language: str, framework: str | None, test_dir: str | None, deploy: str | None) -> str:
    """Derive a human-friendly type label."""
    if language == "terraform":
        return "terraform"
    if framework:
        suffix = "-service" if test_dir else "-minimal"
        return f"{framework}{suffix}"
    if language != "unknown":
        suffix = "-service" if test_dir else "-minimal"
        return f"{language}{suffix}"
    return "unknown"


# ---------------------------------------------------------------------------
# Phase B — Classify (group into domains)
# ---------------------------------------------------------------------------

def is_service_dir(path: Path) -> bool:
    """Heuristic: does this directory look like a service/project?"""
    indicators = [
        "requirements.txt", "package.json", "Pipfile", "pyproject.toml",
        "go.mod", "Cargo.toml", "Gemfile", "pom.xml",
        "build.gradle", "build.gradle.kts", "Package.swift",
        "serverless.yml", "serverless.yaml", "Dockerfile",
        "Makefile", "makefile", "main.tf",
        "app/requirements.txt", "app/pyproject.toml",
        # Spring Boot / Maven-Gradle conventional layout
        "src/main/java", "src/main/kotlin", "src/main/resources",
        # Gradle multi-module
        "settings.gradle", "settings.gradle.kts",
    ]
    for ind in indicators:
        if (path / ind).exists():
            return True
    return False


def _detect_multi_module_children(path: Path) -> list[str]:
    """Detect child module names from Maven parent pom.xml or Gradle settings.

    Returns list of module directory names declared in the build descriptor.
    """
    modules = []
    # Maven: parent pom.xml with <modules><module>...</module></modules>
    pom = path / "pom.xml"
    if pom.is_file():
        try:
            content = pom.read_text(encoding="utf-8", errors="ignore")
            import re
            for m in re.findall(r"<module>\s*([^<]+?)\s*</module>", content):
                modules.append(m.strip().strip("/"))
        except OSError:
            pass
    # Gradle: settings.gradle(.kts) with include(":module") or include ":module"
    for name in ("settings.gradle", "settings.gradle.kts"):
        gradle_settings = path / name
        if gradle_settings.is_file():
            try:
                content = gradle_settings.read_text(encoding="utf-8", errors="ignore")
                import re
                # Match include(":foo", ":bar") and include ":foo", ":bar"
                for m in re.findall(r"""['"]:?([a-zA-Z0-9_-]+)['"]""", content):
                    if m not in modules:
                        modules.append(m)
            except OSError:
                pass
    return modules


def _find_common_prefix(names: list[str]) -> str:
    """Find a common prefix ending at a '-' boundary.

    E.g. ['tc-mx-inv-account-sls', 'tc-mx-inv-activation-svc'] → 'tc-mx-inv-'
    Returns '' if no meaningful common prefix (must have at least 2 segments).
    """
    if len(names) < 2:
        return ""
    prefix = os.path.commonprefix(names)
    # Snap back to last '-' boundary so we don't split mid-word
    if prefix and not prefix.endswith("-"):
        idx = prefix.rfind("-")
        prefix = prefix[: idx + 1] if idx >= 0 else ""
    # Require at least 2 dash-segments to count (e.g. 'tc-mx-' not just 'tc-')
    if prefix.count("-") < 2:
        return ""
    return prefix


def _discover_type_suffixes(stripped_names: list[str]) -> list[str]:
    """Auto-discover type suffixes from a list of names (prefix already removed).

    Looks at the last 1-2 dash-segments of each name and picks segments that
    repeat across many services as type indicators (e.g. -svc, -infra, -sls).

    Also infers base suffixes from compound suffixes: if -sls-infra is discovered,
    -sls is added too (because X-sls-infra implies X-sls is the same domain as X).

    Returns discovered suffixes sorted longest-first for greedy matching.
    """
    from collections import Counter
    tail_counts: Counter = Counter()
    for name in stripped_names:
        parts = name.split("-")
        if len(parts) >= 2:
            tail_counts["-" + parts[-1]] += 1
        if len(parts) >= 3:
            tail_counts["-" + parts[-2] + "-" + parts[-1]] += 1

    # A suffix is a "type" if it appears in >= 15% of services (min 2)
    threshold = max(2, len(stripped_names) * 0.15)
    suffixes = set(s for s, c in tail_counts.items() if c >= threshold)

    # Infer base suffixes from compounds: -sls-infra → also add -sls
    inferred = set()
    for s in suffixes:
        seg = s.split("-")  # e.g. ['', 'sls', 'infra']
        if len(seg) >= 3:
            inferred.add("-" + seg[1])
    suffixes |= inferred

    # Sort longest-first for greedy stripping
    result = sorted(suffixes, key=lambda s: -len(s))
    return result


def _strip_type_suffix(name: str, suffixes: list[str]) -> str:
    """Strip discovered type suffixes to extract the domain core."""
    for suffix in suffixes:
        if name.endswith(suffix) and len(name) > len(suffix):
            return name[: -len(suffix)]
    return name


def _group_flat_services(flat_services: dict[str, dict]) -> dict[str, dict]:
    """Group flat services into domains using naming conventions.

    For repos where services share a common prefix, this:
    1. Finds the common prefix
    2. Auto-discovers type suffixes (segments like -svc, -infra that repeat)
    3. Strips prefix + suffixes to get domain cores
    4. Merges cores that are prefixes of longer cores (hierarchical grouping)
       e.g. 'alpaca-stream-proxy' merges under 'alpaca-stream'

    Falls back to a flat 'services' bucket when no common prefix exists.
    """
    names = sorted(flat_services.keys())
    if not names:
        return {"services": flat_services}

    prefix = _find_common_prefix(names)
    if not prefix:
        return {"services": flat_services}

    # Step 1: strip prefix, discover type suffixes, extract domain cores
    stripped = [name[len(prefix):] for name in names]
    suffixes = _discover_type_suffixes(stripped)

    name_to_core = {}
    for name, s in zip(names, stripped):
        core = _strip_type_suffix(s, suffixes)
        name_to_core[name] = core

    # Step 2: hierarchical prefix grouping
    # Sort unique cores shortest-first so parents come before children
    unique_cores = sorted(set(name_to_core.values()), key=lambda c: (len(c), c))
    core_to_group = {}
    for core in unique_cores:
        merged = False
        for shorter in unique_cores:
            if shorter == core:
                break
            group_target = core_to_group.get(shorter, shorter)
            if core.startswith(shorter + "-"):
                core_to_group[core] = group_target
                merged = True
                break
        if not merged:
            core_to_group[core] = core

    # Step 3: assign services to groups
    groups: dict[str, dict[str, dict]] = {}
    for name in names:
        core = name_to_core[name]
        group = core_to_group.get(core, core)
        groups.setdefault(group, {})[name] = flat_services[name]

    # Fall back only when all services collapse into a single group
    # (i.e. the naming convention found no meaningful domain split)
    if len(groups) <= 1:
        return {"services": flat_services}

    return groups


# ---------------------------------------------------------------------------
# Phase B.2 — Domain Hints (configuration-driven classification)
# ---------------------------------------------------------------------------

def _load_domain_hints(repo_path: Path) -> dict | None:
    """Load domain classification hints from .domain-hints.yaml.

    Returns dict mapping domain name -> {"prefixes": [...], "description": "..."}
    or None if no hints file exists.
    """
    hints_path = repo_path / DOMAIN_HINTS_FILE
    if not hints_path.is_file():
        return None
    try:
        content = hints_path.read_text(encoding="utf-8")
        if yaml:
            data = yaml.safe_load(content)
        else:
            data = json.loads(content)
        domains = data.get("domains") if data else None
        if not domains or not isinstance(domains, dict):
            return None
        return domains
    except Exception:
        return None


def _apply_domain_hints(
    flat_services: dict[str, dict],
    hints: dict,
    prefix: str,
) -> dict[str, dict[str, dict]]:
    """Classify flat services into domains using the hints file.

    Matching is **prefix-agnostic**: for each service name we check whether any
    hint prefix appears as a contiguous segment sequence at a dash boundary.
    We wrap both name and prefix in dashes so ``-<hint>-`` in ``-<name>-``
    guarantees a clean boundary match.

    Hint prefixes are tried longest-first so more specific prefixes win
    (e.g. ``alpaca-stream`` beats ``alpaca`` for ``inv-alpaca-stream-svc``).
    """
    groups: dict[str, dict[str, dict]] = {}
    unclassified: dict[str, dict] = {}

    # Build a flat lookup: (hint_prefix, domain_name) sorted longest-first
    lookup: list[tuple[str, str]] = []
    for domain_name, conf in hints.items():
        for p in conf.get("prefixes", []):
            lookup.append((p, domain_name))
    lookup.sort(key=lambda t: -len(t[0]))

    for name, info in flat_services.items():
        norm_name = f"-{name}-"
        matched_domain = None
        for hint_prefix, domain_name in lookup:
            pattern = f"-{hint_prefix}-"
            if pattern in norm_name:
                matched_domain = domain_name
                break

        if matched_domain:
            groups.setdefault(matched_domain, {})[name] = info
        else:
            unclassified[name] = info

    if unclassified:
        groups["unclassified"] = unclassified

    return groups


def _scan_compass_metadata(service_path: Path) -> dict:
    """Read compass.yml for domain/team metadata if present."""
    for name in ("compass.yml", "compass.yaml"):
        compass = service_path / name
        if compass.is_file():
            try:
                content = compass.read_text(encoding="utf-8", errors="ignore")
                if yaml:
                    data = yaml.safe_load(content) or {}
                    return {
                        "domain": data.get("domain", data.get("team", "")),
                        "description": data.get("description", ""),
                    }
            except Exception:
                pass
    return {}


def _auto_generate_domain_hints(
    groups: dict[str, dict[str, dict]],
    prefix: str,
    repo_path: Path,
) -> dict:
    """Build a domain hints draft from auto-detected fine-grained groups.

    Enriches with compass.yml metadata when available and merges
    infrastructure-related groups into a single ``shared-infra`` domain.
    """
    hints: dict[str, dict] = {}
    infra_groups: list[str] = []

    for group_name, services in groups.items():
        # Detect infrastructure by keyword match
        parts = set(group_name.split("-"))
        is_infra = bool(parts & INFRA_KEYWORDS)

        # Try compass.yml of first service for description
        description = ""
        domain_from_meta = ""
        for svc_name in services:
            svc_path = repo_path / svc_name
            if svc_path.is_dir():
                meta = _scan_compass_metadata(svc_path)
                if meta.get("description"):
                    description = meta["description"]
                if meta.get("domain"):
                    domain_from_meta = meta["domain"]
                break

        if is_infra:
            infra_groups.append(group_name)
        else:
            entry: dict = {
                "prefixes": [group_name],
                "description": description or f"TODO: describe {group_name} domain",
            }
            if domain_from_meta:
                entry["_metadata_domain"] = domain_from_meta
            hints[group_name] = entry

    # Merge all infra groups into one domain
    if infra_groups:
        hints["shared-infra"] = {
            "prefixes": sorted(infra_groups),
            "description": "Shared infrastructure, common libraries, monitoring",
        }

    return {"domains": hints}


def generate_domain_hints_file(
    groups: dict[str, dict[str, dict]],
    prefix: str,
    repo_path: Path,
) -> str:
    """Generate .domain-hints.yaml content as a human-editable draft."""
    data = _auto_generate_domain_hints(groups, prefix, repo_path)

    lines = [
        "# .domain-hints.yaml — Domain classification for bootstrap-agent-native",
        "# Auto-generated draft. Edit to refine domain groupings.",
        "#",
        "# Each domain maps a business capability to one or more service prefixes.",
        "# Prefixes are matched against service names after stripping the common prefix.",
        "#",
        "# To merge multiple fine-grained groups into one domain, list all their",
        "# prefixes under a single domain key. For example:",
        "#   funding:",
        "#     prefixes: [funding, bank-payment]",
        "#     description: Payment processing and funding workflows",
        "#",
        f"# Common prefix: '{prefix}'",
        "",
        "domains:",
    ]

    for domain_name, conf in data.get("domains", {}).items():
        prefixes = conf.get("prefixes", [])
        desc = conf.get("description", "")
        lines.append(f"  {domain_name}:")
        lines.append(f"    prefixes: [{', '.join(prefixes)}]")
        lines.append(f'    description: "{desc}"')
        if conf.get("_metadata_domain"):
            lines.append(f"    # compass.yml domain: {conf['_metadata_domain']}")
        lines.append("")

    return "\n".join(lines) + "\n"


def _classify_flat_services(
    flat_services: dict[str, dict],
    hints: dict | None,
) -> dict[str, dict[str, dict]]:
    """Classify flat services: use domain hints if available, else naming convention."""
    if not flat_services:
        return {}
    names = sorted(flat_services.keys())
    prefix = _find_common_prefix(names)
    if hints and prefix:
        return _apply_domain_hints(flat_services, hints, prefix)
    return _group_flat_services(flat_services)


def discover_services(repo_path: Path) -> dict[str, dict]:
    """Discover all services in a repo. Returns {domain: {name: scan_result}}.

    If a ``.domain-hints.yaml`` file exists at the repo root, it drives the
    domain classification for flat services instead of the naming-convention
    heuristic.  This gives stable, semantically correct domains across runs.
    """
    domains = {}

    # Load domain hints (configuration-driven classification)
    hints = _load_domain_hints(repo_path)

    # Check if this is a monorepo (has subdirs that are themselves services)
    top_level_dirs = sorted(
        d for d in repo_path.iterdir()
        if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith(".")
    )

    # --- Multi-module detection (Maven/Gradle) ---
    # If the repo root declares child modules, use those as the service list
    multi_module_children = _detect_multi_module_children(repo_path)
    if multi_module_children:
        child_services = {}
        for mod_name in multi_module_children:
            mod_path = repo_path / mod_name
            if mod_path.is_dir():
                child_services[mod_name] = scan_service(mod_path)
        if child_services:
            return _classify_flat_services(child_services, hints)

    # --- Strategy 1: Nested domains (repo/domain/service/) ---
    monorepo_domains = {}
    claimed_dirs = set()  # track which top-level dirs are used as domain containers
    for domain_dir in top_level_dirs:
        sub_services = {}
        # Also check if the domain_dir itself declares multi-module children
        domain_children = _detect_multi_module_children(domain_dir)
        if domain_children:
            for mod_name in domain_children:
                mod_path = domain_dir / mod_name
                if mod_path.is_dir():
                    sub_services[mod_name] = scan_service(mod_path)
        else:
            for sub in sorted(domain_dir.iterdir()):
                if sub.is_dir() and sub.name not in SKIP_DIRS and not sub.name.startswith("."):
                    if is_service_dir(sub):
                        sub_services[sub.name] = scan_service(sub)
        if sub_services:
            monorepo_domains[domain_dir.name] = sub_services
            claimed_dirs.add(domain_dir.name)

    # --- Strategy 2: Flat services at top level (repo/service/) ---
    # IMPORTANT: Only consider dirs NOT already claimed as domain containers
    flat_services = {}
    for d in top_level_dirs:
        if d.name in claimed_dirs:
            continue
        if is_service_dir(d):
            flat_services[d.name] = scan_service(d)

    # --- Merge both strategies ---
    if monorepo_domains and flat_services:
        # Merge: domain-grouped services + smart-grouped flat services
        domains = dict(monorepo_domains)
        grouped_flat = _classify_flat_services(flat_services, hints)
        for group_name, group_services in grouped_flat.items():
            if group_name in domains:
                # Merge into existing domain
                domains[group_name].update(group_services)
            else:
                domains[group_name] = group_services
    elif monorepo_domains:
        domains = monorepo_domains
    elif flat_services:
        domains = _classify_flat_services(flat_services, hints)
    elif is_service_dir(repo_path):
        domains = {"root": {repo_path.name: scan_service(repo_path)}}
    else:
        # Last resort: scan top-level as a single project
        domains = {"root": {repo_path.name: scan_service(repo_path)}}

    return domains


# ---------------------------------------------------------------------------
# Phase B.5 — Reorganize (move flat services into domain folders)
# ---------------------------------------------------------------------------

def _identify_flat_services(domains: dict[str, dict], repo_path: Path) -> dict[str, dict[str, Path]]:
    """Identify services that sit flat at repo root and need moving.

    Returns {domain: {service_name: current_path}} for services whose
    directory lives directly under repo_path (not already nested under
    a domain folder).  Skips the "root" domain (single-project repos).
    """
    to_move: dict[str, dict[str, Path]] = {}
    for domain, services in domains.items():
        if domain == "root":
            continue
        for name in services:
            svc_path = repo_path / name
            # Only move if the service currently sits flat at repo root
            if svc_path.is_dir() and svc_path.parent == repo_path:
                to_move.setdefault(domain, {})[name] = svc_path
    return to_move


def _dirs_are_equivalent(dir_a: Path, dir_b: Path) -> bool:
    """Return True if dir_a and dir_b have identical file trees and content."""
    cmp = filecmp.dircmp(str(dir_a), str(dir_b))
    # Any files only in one side means they differ
    if cmp.left_only or cmp.right_only or cmp.diff_files:
        return False
    # Recursively check subdirectories
    for subdir in cmp.common_dirs:
        if not _dirs_are_equivalent(dir_a / subdir, dir_b / subdir):
            return False
    return True


def reorganize_into_domains(
    domains: dict[str, dict],
    repo_path: Path,
    dry_run: bool = False,
) -> list[str]:
    """Move flat service folders into their classified domain folders.

    Returns a list of log messages describing what was (or would be) moved.
    """
    to_move = _identify_flat_services(domains, repo_path)
    if not to_move:
        return []

    log: list[str] = []
    for domain, services in sorted(to_move.items()):
        domain_dir = repo_path / domain
        for name, src_path in sorted(services.items()):
            dst_path = domain_dir / name
            if dst_path.exists():
                if src_path.is_dir() and _dirs_are_equivalent(src_path, dst_path):
                    if dry_run:
                        log.append(f"WOULD CLEANUP {name}/ (duplicate of {domain}/{name})")
                    else:
                        shutil.rmtree(src_path)
                        log.append(f"CLEANED UP {name}/ (duplicate of {domain}/{name})")
                else:
                    log.append(f"SKIPPED {name} → {domain}/{name} (target already exists, source differs)")
                continue
            if dry_run:
                log.append(f"WOULD MOVE {name}/ → {domain}/{name}/")
            else:
                domain_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src_path), str(dst_path))
                log.append(f"MOVED {name}/ → {domain}/{name}/")
    return log


# ---------------------------------------------------------------------------
# Phase C — Generate
# ---------------------------------------------------------------------------

def _load_existing_manifest(repo_path: Path) -> dict[str, set[str]]:
    """Load repo-manifest.yaml and return {domain: {service_name, ...}}.

    Returns empty dict if the manifest doesn't exist or can't be parsed.
    """
    manifest_path = repo_path / "repo-manifest.yaml"
    if not manifest_path.is_file():
        return {}
    try:
        content = manifest_path.read_text(encoding="utf-8")
        if yaml:
            data = yaml.safe_load(content)
        else:
            data = json.loads(content)
        if not data or "domains" not in data:
            return {}
        result = {}
        for domain, services in data["domains"].items():
            if isinstance(services, dict):
                result[domain] = set(services.keys())
        return result
    except Exception:
        return {}


def _diff_services(
    fresh_domains: dict[str, dict],
    existing_manifest: dict[str, set[str]],
) -> dict[str, dict]:
    """Return only new services not present in the existing manifest.

    A service is considered "new" if its name doesn't appear in ANY domain
    of the existing manifest — this handles the case where the service was
    previously unclassified but domain hints now place it correctly.

    Returns {domain: {name: scan_result}} with only the new entries,
    preserving the domain assignment from the fresh scan.
    """
    all_known = set()
    for names in existing_manifest.values():
        all_known.update(names)

    new_domains: dict[str, dict] = {}
    for domain, services in fresh_domains.items():
        for name, info in services.items():
            if name not in all_known:
                new_domains.setdefault(domain, {})[name] = info
    return new_domains


def generate_repo_manifest(domains: dict, repo_path: Path) -> str:
    """Generate repo-manifest.yaml content."""
    total = sum(len(repos) for repos in domains.values())
    manifest = {
        "_generated_by": "scripts/agent/bootstrap-agent-native.py",
        "_usage": "Agents: read this file instead of scanning directories. Re-run script when repos change.",
        "domains": {},
        "_total_repos": total,
    }
    for domain, repos in domains.items():
        domain_data = {}
        for name, info in repos.items():
            # Slim down for manifest (drop key_modules to save tokens)
            entry = {k: v for k, v in info.items() if k != "key_modules"}
            domain_data[name] = entry
        manifest["domains"][domain] = domain_data

    if yaml:
        return yaml.dump(manifest, default_flow_style=False, sort_keys=False, width=120)
    return json.dumps(manifest, indent=2)


def generate_agents_md(domains: dict, repo_path: Path) -> str:
    """Generate AGENTS.md content."""
    repo_name = repo_path.name
    lines = [
        f"# {repo_name} - Agent Guide",
        "",
        "> This file is the **table of contents**. Read the specific doc you need.",
        "",
        "## Workspace Layout",
        "",
        "```",
        f"{repo_name}/",
        f"├── AGENTS.md              ← You are here (map only)",
        f"├── ARCHITECTURE.md        ← System landscape, domain map",
        f"├── repo-manifest.yaml     ← Machine-readable service index",
    ]
    if len(domains) > 1 or list(domains.keys()) != ["root"]:
        for domain in domains:
            count = len(domains[domain])
            lines.append(f"├── {domain}/{'':14s} ← {count} repos")
    lines.append(f"├── docs/                  ← Design docs, plans, references")
    lines.append(f"└── .claude/skills/        ← Agent skills (self-review, agent-review)")
    lines.append("```")
    lines.append("")

    # Quick navigation
    lines.append("## Quick Navigation")
    lines.append("")
    lines.append("| If you need to... | Start here |")
    lines.append("|-------------------|------------|")
    lines.append("| Understand the system landscape | `ARCHITECTURE.md` |")
    lines.append("| Know every repo's type and structure | `repo-manifest.yaml` |")
    lines.append("| Check quality grades | `docs/QUALITY_SCORE.md` |")
    lines.append("| Review code before PR | `.claude/skills/` (`/self-review`, `/agent-review`) |")
    lines.append("| See golden principles | `docs/GOLDEN_PRINCIPLES.md` |")
    lines.append("")

    # Sub-repo inventory
    lines.append("## Sub-Repo Inventory")
    lines.append("")
    lines.append("**Read `repo-manifest.yaml` instead of scanning directories.**")
    lines.append("")
    for domain, repos in domains.items():
        lines.append(f"### {domain}/ ({len(repos)} repos)")
        lines.append("")
        lines.append("| Repo | Type | Language |")
        lines.append("|------|------|----------|")
        for name, info in repos.items():
            lines.append(f"| {name} | {info.get('type', 'unknown')} | {info.get('language', 'unknown')} |")
        lines.append("")

    return "\n".join(lines)


def generate_architecture_md(domains: dict, repo_path: Path) -> str:
    """Generate ARCHITECTURE.md content."""
    repo_name = repo_path.name
    lines = [
        f"# Architecture - {repo_name}",
        "",
        "## Domain Directory Index",
        "",
    ]
    for domain, repos in domains.items():
        lines.append(f"### {domain}/ ({len(repos)} repos)")
        lines.append("")
        lines.append("| Repo | Type | Deploy |")
        lines.append("|------|------|--------|")
        for name, info in repos.items():
            deploy = info.get("deploy", "-")
            lines.append(f"| {name} | {info.get('type', 'unknown')} | {deploy} |")
        lines.append("")

    lines.append("## Data Flow")
    lines.append("")
    lines.append("<!-- TODO: Document the main data flows in your system -->")
    lines.append("")
    lines.append("## Environment Model")
    lines.append("")
    lines.append("<!-- TODO: Document your environments (dev, staging, production, etc.) -->")
    lines.append("")
    return "\n".join(lines)


def generate_context_md(domain: str, name: str, info: dict, repo_path: Path) -> str:
    """Generate CONTEXT.md for a single service."""
    lines = [
        f"# {name}",
        "",
        f"**Domain**: {domain}",
        f"**Type**: {info.get('type', 'unknown')}",
        f"**Language**: {info.get('language', 'unknown')}",
    ]
    if info.get("framework"):
        lines.append(f"**Framework**: {info['framework']}")
    if info.get("deploy"):
        lines.append(f"**Deploy**: {info['deploy']}")
    lines.append("")

    # Structure
    lines.append("## Structure")
    if info.get("src_dir") and info["src_dir"] != ".":
        lines.append(f"- Source: `{info['src_dir']}/`")
    if info.get("test_dir"):
        lines.append(f"- Tests: `{info['test_dir']}/`")
    if info.get("makefile_targets"):
        lines.append(f"- Make targets: {', '.join(info['makefile_targets'])}")
    lines.append("")

    # Key modules
    if info.get("key_modules"):
        lines.append("## Key Modules")
        for m in info["key_modules"][:10]:
            lines.append(f"- `{m}`")
        lines.append("")

    return "\n".join(lines)


def generate_golden_principles(domains: dict) -> str:
    """Generate docs/GOLDEN_PRINCIPLES.md adapted to detected languages."""
    # Collect all languages
    languages = set()
    for repos in domains.values():
        for info in repos.values():
            lang = info.get("language", "unknown")
            if lang != "unknown":
                languages.add(lang)

    lines = [
        "# Golden Principles",
        "",
        "> Mechanical rules that keep the codebase legible and consistent.",
        "",
        "## Principles",
        "",
        "### GP-1: Shared utilities over hand-rolled helpers",
        "",
        "If a pattern appears in 2+ services, extract it to a shared library.",
        "",
        "---",
        "",
        "### GP-2: Validate at boundaries, trust internally",
        "",
        "Parse and validate incoming data at handlers and consumers. Internal code trusts typed objects.",
        "",
        "---",
        "",
        "### GP-3: Structured logging always",
        "",
        "Every log call must use structured format with required fields: `service`, `event_type`, `timestamp`.",
        "",
        "---",
        "",
        "### GP-4: Tests mirror code structure",
        "",
    ]
    if "python" in languages:
        lines.append("For every source file `src/handlers/foo.py`, there should be `tests/handlers/test_foo.py`.")
    elif "javascript" in languages or "typescript" in languages:
        lines.append("For every source file `src/foo.ts`, there should be `__tests__/foo.test.ts`.")
    else:
        lines.append("For every source file, there should be a corresponding test file.")
    lines.extend([
        "",
        "---",
        "",
        "### GP-5: Config via environment, not code",
        "",
        "No hardcoded URLs, API keys, or environment-specific strings in source files.",
        "",
        "---",
        "",
        "### GP-6: One concern per handler",
        "",
        "Each handler/endpoint should process a single responsibility. Split multi-purpose handlers.",
        "",
    ])
    return "\n".join(lines)


def generate_quality_score(domains: dict) -> str:
    """Generate docs/QUALITY_SCORE.md."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Quality Score",
        "",
        "Tracks quality status per domain. Updated by agents during audits.",
        "",
        "| Domain | Test Coverage | Lint Health | Doc Quality | Overall |",
        "|--------|--------------|-------------|-------------|---------|",
    ]
    for domain, repos in domains.items():
        total = len(repos)
        with_tests = sum(1 for r in repos.values() if r.get("test_dir"))
        with_lint = sum(1 for r in repos.values() if "lint" in r.get("makefile_targets", []))
        test_grade = "good" if total and with_tests / total >= 0.7 else "fair" if total and with_tests / total >= 0.3 else "needs-work"
        lint_grade = "good" if total and with_lint / total >= 0.7 else "fair" if total and with_lint / total >= 0.3 else "needs-work"
        lines.append(f"| {domain} | {test_grade} ({with_tests}/{total}) | {lint_grade} ({with_lint}/{total}) | needs-work | needs-work |")
    lines.extend([
        "",
        "**Grades**: `good` / `fair` / `needs-work`",
        "",
        f"**Last updated**: {now}",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Language-aware tooling reference (used by skill generators)
# ---------------------------------------------------------------------------

LANG_TOOLING = {
    "python": {
        "test_cmd": "pytest",
        "test_file_pattern": "test_*.py",
        "test_dir": "tests/",
        "lint_cmd": "ruff check . && ruff format --check .",
        "format_cmd": "ruff format . && ruff check --fix .",
        "run_cmd": "python -m uvicorn app.main:app --reload",
        "install_cmd": "pip install -r requirements.txt",
        "src_ext": "*.py",
        "test_example": 'def test_example():\n    assert 1 + 1 == 2',
        "characterization_tag": "@pytest.mark.characterization",
        "file_convention": "src/handlers/foo.py → tests/handlers/test_foo.py",
        "dead_code_tool": "vulture or ruff (F401 unused imports)",
    },
    "java": {
        "test_cmd": "mvn test  # or: gradle test",
        "test_file_pattern": "*Test.java",
        "test_dir": "src/test/java/",
        "lint_cmd": "mvn checkstyle:check  # or: gradle checkstyleMain",
        "format_cmd": "mvn spotless:apply  # or: google-java-format",
        "run_cmd": "mvn spring-boot:run  # or: gradle bootRun",
        "install_cmd": "mvn install -DskipTests  # or: gradle build -x test",
        "src_ext": "*.java",
        "test_example": '@Test\npublic void testExample() {\n    assertEquals(2, 1 + 1);\n}',
        "characterization_tag": "@Tag(\"characterization\")",
        "file_convention": "src/main/java/com/example/Foo.java → src/test/java/com/example/FooTest.java",
        "dead_code_tool": "IntelliJ inspections or SpotBugs",
    },
    "kotlin": {
        "test_cmd": "gradle test",
        "test_file_pattern": "*Test.kt",
        "test_dir": "src/test/kotlin/",
        "lint_cmd": "gradle ktlintCheck",
        "format_cmd": "gradle ktlintFormat",
        "run_cmd": "gradle bootRun",
        "install_cmd": "gradle build -x test",
        "src_ext": "*.kt",
        "test_example": '@Test\nfun `example test`() {\n    assertEquals(2, 1 + 1)\n}',
        "characterization_tag": "@Tag(\"characterization\")",
        "file_convention": "src/main/kotlin/com/example/Foo.kt → src/test/kotlin/com/example/FooTest.kt",
        "dead_code_tool": "detekt or ktlint",
    },
    "javascript": {
        "test_cmd": "npm test  # or: npx jest",
        "test_file_pattern": "*.test.js or *.spec.js",
        "test_dir": "__tests__/ or test/",
        "lint_cmd": "npx eslint .",
        "format_cmd": "npx prettier --write .",
        "run_cmd": "npm start  # or: node src/index.js",
        "install_cmd": "npm install",
        "src_ext": "*.js",
        "test_example": "test('example', () => {\n  expect(1 + 1).toBe(2);\n});",
        "characterization_tag": "describe.skip('characterization', ...)",
        "file_convention": "src/foo.js → __tests__/foo.test.js",
        "dead_code_tool": "eslint no-unused-vars or knip",
    },
    "typescript": {
        "test_cmd": "npm test  # or: npx jest --config jest.config.ts",
        "test_file_pattern": "*.test.ts or *.spec.ts",
        "test_dir": "__tests__/ or test/",
        "lint_cmd": "npx eslint . && npx tsc --noEmit",
        "format_cmd": "npx prettier --write .",
        "run_cmd": "npm start  # or: npx ts-node src/index.ts",
        "install_cmd": "npm install",
        "src_ext": "*.ts",
        "test_example": "test('example', () => {\n  expect(1 + 1).toBe(2);\n});",
        "characterization_tag": "describe.skip('characterization', ...)",
        "file_convention": "src/foo.ts → __tests__/foo.test.ts",
        "dead_code_tool": "eslint no-unused-vars, knip, or ts-prune",
    },
    "go": {
        "test_cmd": "go test ./...",
        "test_file_pattern": "*_test.go",
        "test_dir": "(same package, co-located)",
        "lint_cmd": "golangci-lint run",
        "format_cmd": "gofmt -w .",
        "run_cmd": "go run main.go",
        "install_cmd": "go mod download",
        "src_ext": "*.go",
        "test_example": 'func TestExample(t *testing.T) {\n    if 1+1 != 2 {\n        t.Fatal("math is broken")\n    }\n}',
        "characterization_tag": "// characterization test",
        "file_convention": "foo.go → foo_test.go (same directory)",
        "dead_code_tool": "deadcode or staticcheck",
    },
    "ruby": {
        "test_cmd": "bundle exec rspec",
        "test_file_pattern": "*_spec.rb",
        "test_dir": "spec/",
        "lint_cmd": "bundle exec rubocop",
        "format_cmd": "bundle exec rubocop -A",
        "run_cmd": "bundle exec rails server  # or: ruby app.rb",
        "install_cmd": "bundle install",
        "src_ext": "*.rb",
        "test_example": 'RSpec.describe "example" do\n  it "works" do\n    expect(1 + 1).to eq(2)\n  end\nend',
        "characterization_tag": "context 'characterization', :characterization do",
        "file_convention": "app/models/foo.rb → spec/models/foo_spec.rb",
        "dead_code_tool": "rubocop or debride",
    },
    "rust": {
        "test_cmd": "cargo test",
        "test_file_pattern": "#[test] in *.rs or tests/*.rs",
        "test_dir": "tests/ or inline #[cfg(test)]",
        "lint_cmd": "cargo clippy -- -D warnings",
        "format_cmd": "cargo fmt",
        "run_cmd": "cargo run",
        "install_cmd": "cargo build",
        "src_ext": "*.rs",
        "test_example": '#[test]\nfn test_example() {\n    assert_eq!(1 + 1, 2);\n}',
        "characterization_tag": "#[test] // characterization",
        "file_convention": "src/foo.rs → tests/foo.rs or inline #[cfg(test)] mod tests",
        "dead_code_tool": "cargo clippy (dead_code lint)",
    },
    "terraform": {
        "test_cmd": "terraform validate && terraform plan",
        "test_file_pattern": "*.tftest.hcl",
        "test_dir": "tests/",
        "lint_cmd": "tflint && terraform fmt -check",
        "format_cmd": "terraform fmt -recursive",
        "run_cmd": "terraform plan",
        "install_cmd": "terraform init",
        "src_ext": "*.tf",
        "test_example": "# terraform test or terratest in Go",
        "characterization_tag": "N/A",
        "file_convention": "modules/foo/ must have variables.tf, outputs.tf, README.md",
        "dead_code_tool": "tflint unused declarations",
    },
}


def _get_lang_tooling(languages: set[str]) -> dict:
    """Get merged tooling info for detected languages. Returns reference for the primary + extras."""
    result = {}
    for lang in sorted(languages):
        if lang in LANG_TOOLING:
            result[lang] = LANG_TOOLING[lang]
    if not result:
        result["python"] = LANG_TOOLING["python"]  # sensible default
    return result


def _lang_section(tooling: dict, field: str, header: str) -> str:
    """Build a per-language section for a skill."""
    if len(tooling) == 1:
        lang = list(tooling.keys())[0]
        return f"```bash\n{tooling[lang][field]}\n```"
    lines = []
    for lang, info in tooling.items():
        lines.append(f"**{lang.capitalize()}**: `{info[field]}`")
    return "\n".join(lines)


def _lang_table(tooling: dict, fields: list[tuple[str, str]]) -> str:
    """Build a table mapping language → commands."""
    langs = list(tooling.keys())
    header = "| Language | " + " | ".join(h for _, h in fields) + " |"
    sep = "|----------|" + "|".join("-" * (len(h) + 2) for _, h in fields) + "|"
    rows = []
    for lang in langs:
        info = tooling[lang]
        cells = " | ".join(f"`{info[f]}`" for f, _ in fields)
        rows.append(f"| {lang.capitalize()} | {cells} |")
    return "\n".join([header, sep] + rows)


def generate_skills(languages: set[str]) -> dict[str, str]:
    """Generate all skill SKILL.md contents, adapted to detected languages."""
    tooling = _get_lang_tooling(languages)
    lang_list = ", ".join(lang.capitalize() for lang in sorted(tooling.keys()))

    # Build per-language command quick-reference used across skills
    cmd_table = _lang_table(tooling, [
        ("test_cmd", "Test"),
        ("lint_cmd", "Lint"),
        ("format_cmd", "Format"),
    ])

    convention_lines = "\n".join(
        f"- **{lang.capitalize()}**: `{info['file_convention']}`"
        for lang, info in tooling.items()
    )

    char_tag_lines = "\n".join(
        f"- **{lang.capitalize()}**: `{info['characterization_tag']}`"
        for lang, info in tooling.items()
    )

    dead_code_lines = "\n".join(
        f"- **{lang.capitalize()}**: {info['dead_code_tool']}"
        for lang, info in tooling.items()
    )

    skills = {}

    # --- self-review ---
    skills["self-review"] = _make_skill(
        "self-review",
        "Run after writing code to validate quality before agent-review",
        ["Read", "Grep", "Glob", "Bash(make *)", "Bash(git *)"],
        f"""# Self-Review Skill

Run this skill after writing code. It validates changes against quality gates.

**Detected languages**: {lang_list}

## Language Commands

{cmd_table}

## Blocking Checks

1. **Linters pass**: Run the lint command for the affected service's language
2. **Tests pass**: Run the test command for the affected service's language
3. **New code has tests**: Every new source file has a corresponding test file
{convention_lines}
4. **Style lint**: Formatting checks pass

## Output

Produce a PASS/FAIL report for each check. Fix failures before requesting agent-review.
""")

    # --- agent-review ---
    skills["agent-review"] = _make_skill(
        "agent-review",
        "Review local commits against architecture, tests, docs, and code quality",
        ["Read", "Grep", "Glob", "Bash(git *)", "Bash(make *)"],
        f"""# Agent Review Skill

Reviews local commits against architectural principles and quality standards.

**Detected languages**: {lang_list}

## Review Categories

1. **Architectural Invariants** (BLOCKING): Domain boundaries, layer direction, config via environment
2. **Test Quality** (BLOCKING): Tests exist, assert behavior, cover edge cases
   - Test file conventions:
{convention_lines}
3. **Documentation** (WARNING): README updated, design docs for new patterns
4. **Code Quality** (WARNING): Structured logging, no duplication, error handling
   - Dead code detection:
{dead_code_lines}

## Verdict

- 0 BLOCKING findings → APPROVED
- 1+ BLOCKING findings → CHANGES REQUESTED
""")

    # --- ralph-wiggum-loop ---
    skills["ralph-wiggum-loop"] = _make_skill(
        "ralph-wiggum-loop",
        "Full development loop — implement, self-review, agent-review, prepare for PR",
        ["Read", "Grep", "Glob", "Bash(make *)", "Bash(git *)", "Edit", "Write"],
        f"""# Ralph Wiggum Loop

Full development loop: implement → self-review → agent-review → prepare for PR.

**Detected languages**: {lang_list}

## Phases

### Phase 0 — Impact Assessment
1. Read the task/ticket description
2. Identify affected services via `repo-manifest.yaml`
3. List business flows, data pipelines, and integrations at risk

### Phase 1 — Characterization Tests
1. Write tests that lock existing behavior of code you will modify
2. Tag characterization tests:
{char_tag_lines}
3. Commit: `test: characterize existing behavior of <module>`

### Phase 2 — Implementation (TDD)
1. Write failing test for new behavior → commit `test: <description>`
2. Write minimal code to pass → commit `feat:` or `fix:`
3. Refactor if needed → commit `refactor:`

### Phase 3 — Self-Review
Run `/self-review`. Fix all blocking issues. Max 3 iterations.

### Phase 4 — Agent Review
Run `/agent-review`. Fix all blocking findings. Max 3 iterations.

### Phase 5 — PR Preparation
1. Push branch
2. Generate PR description
3. Report status to human
""")

    # --- tdd ---
    first_lang = list(tooling.keys())[0]
    test_examples = "\n\n".join(
        f"**{lang.capitalize()}**:\n```\n{info['test_example']}\n```"
        for lang, info in tooling.items()
    )
    skills["tdd"] = _make_skill(
        "tdd",
        "Test-driven development with red-green-refactor loop",
        ["Read", "Grep", "Glob", "Bash(make *)", "Bash(git *)", "Edit", "Write"],
        f"""# TDD Skill

Test-driven development with red-green-refactor loop.

**Detected languages**: {lang_list}

## Loop

### 1. RED — Write a failing test
- Write a test that describes the desired behavior
- Run tests — confirm it FAILS
- Commit: `test: <what the test verifies>`

### 2. GREEN — Write minimal code to pass
- Write the simplest code that makes the test pass
- Run tests — confirm it PASSES
- Commit: `feat:` or `fix:`

### 3. REFACTOR — Clean up
- Improve code without changing behavior
- Run tests — confirm still PASSES
- Commit: `refactor:` (only if changes were made)

## Test Examples

{test_examples}

## Run Tests

{cmd_table}

## Rules
- Never write production code without a failing test first
- Each cycle should be small (5-15 minutes)
- Tests must assert on behavior, not implementation
""")

    # --- create-exec-plan (language-agnostic) ---
    skills["create-exec-plan"] = _make_skill(
        "create-exec-plan",
        "Create a phased execution plan from a feature description or product spec",
        ["Read", "Grep", "Glob", "Write"],
        """# Create Exec Plan Skill

Creates a phased execution plan from a feature description or product spec.

## Steps

1. **Read the input** — feature description, product spec, or ticket
2. **Identify affected services** — check `repo-manifest.yaml` and `ARCHITECTURE.md`
3. **Break into phases** — each phase is independently deployable and testable
4. **Write the plan** to `docs/exec-plans/active/<plan-name>.md`

## Plan Template

```markdown
# <Plan Name>

**Status**: active
**Created**: <date>

## Goal
<1-2 sentence summary>

## Phases

### Phase 1 — <name>
- **Scope**: <what changes>
- **Services**: <affected repos>
- **Deliverables**: <concrete outputs>
- **Tests**: <what to test>
- **Status**: pending
```

## Rules
- Each phase must be independently deployable
- Phase 1 should deliver value on its own
- Include test criteria for each phase
""")

    # --- execute-plan-phase (language-agnostic) ---
    skills["execute-plan-phase"] = _make_skill(
        "execute-plan-phase",
        "Execute the next uncompleted phase of an exec plan autonomously",
        ["Read", "Grep", "Glob", "Bash(make *)", "Bash(git *)", "Edit", "Write"],
        """# Execute Plan Phase Skill

Executes the next uncompleted phase of an execution plan.

## Steps

1. **Read the plan** file from `docs/exec-plans/active/`
2. **Find next pending phase** — first phase with status `pending`
3. **Create branch** — `feat/<plan-name>-phase<N>`
4. **Implement** — follow the phase deliverables using TDD
5. **Run self-review** → fix issues
6. **Run agent-review** → fix issues
7. **Mark phase complete** in the plan file
8. **Report status** to human

## Usage

```
/execute-plan-phase docs/exec-plans/active/<plan>.md
```
""")

    # --- garbage-collection ---
    skills["garbage-collection"] = _make_skill(
        "garbage-collection",
        "Scan for dead code, golden principle violations, and stale docs",
        ["Read", "Grep", "Glob", "Bash(make *)", "Bash(python3 *)"],
        f"""# Garbage Collection Skill

Scans the codebase for quality issues and produces a cleanup report.

**Detected languages**: {lang_list}

## Scanners

1. **Golden Principles** — check violations against `docs/GOLDEN_PRINCIPLES.md`
2. **Dead Code** — language-specific detection:
{dead_code_lines}
3. **Stale Docs** — broken links, outdated references, missing index entries
4. **Quality Scores** — recompute per-domain grades

## Usage

```bash
make gc          # Run all scanners + update quality scores
make gc-scan     # Scanners only (report mode)
make gc-quality  # Update quality scores only
```

## Output

Grouped report by domain and priority (blocking vs warning).
""")

    # --- doc-gardening (language-agnostic) ---
    skills["doc-gardening"] = _make_skill(
        "doc-gardening",
        "Detect stale docs, broken links, and missing index entries, then fix them",
        ["Read", "Grep", "Glob", "Edit", "Write"],
        """# Doc Gardening Skill

Detects and fixes documentation issues.

## Checks

1. **Broken links** — internal `docs/` links that point to missing files
2. **Stale references** — docs referencing deleted or renamed code/files
3. **Missing index entries** — docs not listed in their parent index.md
4. **Outdated dates** — docs with "Last updated" older than 90 days

## Steps

1. Scan all `.md` files in `docs/`
2. Validate internal links resolve to existing files
3. Check index files include all docs in their directory
4. Produce report of issues found
5. Auto-fix what can be fixed (broken links, missing index entries)
6. Flag remaining issues for human review
""")

    # --- boot-and-validate ---
    boot_lines = "\n".join(
        f"- **{lang.capitalize()}**: `{info['install_cmd']}` → `{info['run_cmd']}`"
        for lang, info in tooling.items()
    )
    skills["boot-and-validate"] = _make_skill(
        "boot-and-validate",
        "Boot a service locally, poll health endpoint, report status",
        ["Read", "Bash(make *)", "Bash(docker *)", "Bash(curl *)"],
        f"""# Boot and Validate Skill

Boots a service locally and validates it is healthy.

**Detected languages**: {lang_list}

## Steps

1. **Identify service** — read `repo-manifest.yaml` for type and deploy method
2. **Install dependencies** — language-specific:
{boot_lines}
3. **Start service** — `make run`, `docker-compose up`, or framework command above
4. **Poll health endpoint** — retry up to 30s for HTTP 200
5. **Report status** — healthy / unhealthy with error details

## Usage

```
/boot-service <service-path>
```
""")

    # --- commit-to-subrepo (language-agnostic) ---
    skills["commit-to-subrepo"] = _make_skill(
        "commit-to-subrepo",
        "Smart git commit with scope detection for monorepo workspaces",
        ["Read", "Bash(git *)", "Bash(scripts/*)"],
        """# Commit to Subrepo Skill

Handles git commits in monorepo workspaces with multiple git scopes.

## Steps

1. **Detect scope** — determine if changes are workspace-level or sub-repo-level
2. **Stage files** — add only files belonging to the correct scope
3. **Commit** — with conventional commit message
4. **Verify** — run `git status` to confirm clean state

## Rules

- Workspace changes (docs/, scripts/, Makefile) → commit from workspace root
- Sub-repo changes (service code) → `cd` into sub-repo, commit there
- Never mix scopes in one commit
- Use conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`
""")

    # --- query-logs (language-agnostic) ---
    skills["query-logs"] = _make_skill(
        "query-logs",
        "Query local log aggregator (Loki/LogQL) and format results",
        ["Bash(curl *)"],
        """# Query Logs Skill

Query local Loki via LogQL HTTP API, format results.

## Usage

```bash
curl -s 'http://localhost:3100/loki/api/v1/query_range' \\
  --data-urlencode 'query={service="<service-name>"}' \\
  --data-urlencode 'start=<epoch>' \\
  --data-urlencode 'end=<epoch>' \\
  --data-urlencode 'limit=100'
```

## Common Queries

- All errors: `{level="error"}`
- Specific service: `{service="<name>"}`
- Filter by text: `{service="<name>"} |= "timeout"`
""")

    # --- query-metrics (language-agnostic) ---
    skills["query-metrics"] = _make_skill(
        "query-metrics",
        "Query local Prometheus via PromQL HTTP API, format results",
        ["Bash(curl *)"],
        """# Query Metrics Skill

Query local Prometheus via PromQL HTTP API, format results.

## Usage

```bash
curl -s 'http://localhost:9090/api/v1/query' \\
  --data-urlencode 'query=<promql>'
```

## Common Queries

- Request rate: `rate(http_requests_total{service="<name>"}[5m])`
- Error rate: `rate(http_requests_total{status=~"5.."}[5m])`
- Latency p99: `histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))`
""")

    return skills


def _make_skill(name: str, description: str, tools: list[str], body: str) -> str:
    """Build a SKILL.md string."""
    tools_yaml = "\n".join(f"  - {t}" for t in tools)
    return f"""---
name: {name}
description: {description}
user-invocable: true
allowed-tools:
{tools_yaml}
---

{body}"""


# ---------------------------------------------------------------------------
# Local skill discovery — read existing SKILL.md files as templates
# ---------------------------------------------------------------------------

SCRIPT_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
USER_HOME_CLAUDE = Path.home() / ".claude"


def discover_local_skills(skills_from: Path | None = None) -> dict[str, dict[str, str]]:
    """Discover existing skill directories from multiple sources.

    Search order (first match wins per skill name):
    1. --skills-from path (if provided)
    2. The project where this script lives (.claude/skills/)
    3. User global skills (~/.claude/skills/)

    Returns {skill_name: {filename: content}} — entire directory contents per skill.
    """
    sources = []
    if skills_from and skills_from.is_dir():
        sources.append(skills_from / ".claude" / "skills")
    # Project-level skills
    project_skills = SCRIPT_REPO_ROOT / ".claude" / "skills"
    if project_skills.is_dir():
        sources.append(project_skills)
    # User-global skills (~/.claude/skills/)
    global_skills = USER_HOME_CLAUDE / "skills"
    if global_skills.is_dir():
        sources.append(global_skills)

    skills: dict[str, dict[str, str]] = {}
    for skills_dir in sources:
        if not skills_dir.is_dir():
            continue
        for skill_dir in sorted(skills_dir.iterdir()):
            if not skill_dir.is_dir():
                continue
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.is_file():
                continue
            name = skill_dir.name
            if name == "bootstrap-agent-native":
                continue
            if name in skills:
                continue  # First source wins
            # Read all text files in the skill directory (.md, .yaml, .yml, .txt)
            skill_files = {}
            text_exts = {".md", ".yaml", ".yml", ".txt", ".json", ".toml"}
            for f in sorted(skill_dir.iterdir()):
                if f.is_file() and f.suffix.lower() in text_exts:
                    try:
                        skill_files[f.name] = f.read_text(encoding="utf-8")
                    except (OSError, UnicodeDecodeError):
                        continue
            if skill_files:
                skills[name] = skill_files

    if skills:
        source_label = str(sources[0].parent.parent) if sources else "none"
        print(f"  Found {len(skills)} local skills (from {len(sources)} sources)")
    return skills


# ---------------------------------------------------------------------------
# File writer (with dry-run and update support)
# ---------------------------------------------------------------------------

# Markers for auto-generated sections in update mode
AUTO_START = "<!-- AUTO-GENERATED BY bootstrap-agent-native -->"
AUTO_END = "<!-- END AUTO-GENERATED -->"


def write_file(path: Path, content: str, dry_run: bool, update: bool) -> str:
    """Write a file, respecting dry-run and update modes. Returns status string."""
    if dry_run:
        line_count = len(content.splitlines())
        return f"WOULD WRITE {path} ({line_count} lines)"

    if update and path.exists():
        existing = path.read_text(encoding="utf-8")
        # If file has auto-generated markers, replace only that section
        if AUTO_START in existing and AUTO_END in existing:
            before = existing[:existing.index(AUTO_START)]
            after = existing[existing.index(AUTO_END) + len(AUTO_END):]
            content = f"{before}{AUTO_START}\n{content}\n{AUTO_END}{after}"
            path.write_text(content, encoding="utf-8")
            return f"UPDATED {path} (preserved human sections)"
        else:
            # Don't overwrite human-edited files in update mode
            return f"SKIPPED {path} (human-edited, no auto-generated markers)"

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"WROTE {path} ({len(content.splitlines())} lines)"


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def _looks_like_repo_root(path: Path) -> bool:
    """Return True if a directory looks like a valid bootstrap target.

    A directory is a plausible repo root if it:
    - Has its own .git directory, OR
    - Contains subdirectories that look like services, OR
    - Is itself a service directory (single-project repo)
    """
    if (path / ".git").exists():
        return True
    # Check if any immediate subdirectory is a service
    for child in path.iterdir():
        if child.is_dir() and child.name not in SKIP_DIRS and not child.name.startswith("."):
            if is_service_dir(child):
                return True
            # Check one level deeper (domain/service pattern)
            for grandchild in child.iterdir():
                if grandchild.is_dir() and grandchild.name not in SKIP_DIRS and not grandchild.name.startswith("."):
                    if is_service_dir(grandchild):
                        return True
    # Single-project repo
    if is_service_dir(path):
        return True
    return False


def _resolve_bootstrap_root(repo_path: Path, rerun: bool = False) -> Path:
    """Find the bootstrap root — where AGENTS.md and repo-manifest.yaml live.

    When ``rerun`` is False (first-time bootstrap / normal run):
      Respect the given path if it looks like a valid bootstrap target.
      Only walk up when the path doesn't look like a repo root.

    When ``rerun`` is True (--update or --scan-new):
      Prioritize finding the existing ``repo-manifest.yaml`` by walking up,
      since the user expects to operate on an already-bootstrapped repo.

    Search order (rerun=False):
      1. repo_path has ``repo-manifest.yaml`` → use it
      2. repo_path looks like a valid repo root → use it (first-time bootstrap)
      3. Walk up for ``repo-manifest.yaml``
      4. Walk up for ``.git``
      5. Fallback to repo_path

    Search order (rerun=True):
      1. repo_path has ``repo-manifest.yaml`` → use it
      2. Walk up for ``repo-manifest.yaml`` (find the existing bootstrap)
      3. repo_path looks like a valid repo root → use it
      4. Walk up for ``.git``
      5. Fallback to repo_path
    """
    resolved = repo_path.resolve()

    # 1. Already bootstrapped here — always wins
    if (resolved / "repo-manifest.yaml").is_file():
        return resolved

    if rerun:
        # 2 (rerun). Walk up first — find existing bootstrap root
        for parent in resolved.parents:
            if (parent / "repo-manifest.yaml").is_file():
                return parent

        # 3 (rerun). No manifest found anywhere — fall through to repo-root check
        if _looks_like_repo_root(resolved):
            return resolved
    else:
        # 2 (fresh). Looks like a valid target — respect the user's choice
        if _looks_like_repo_root(resolved):
            return resolved

        # 3 (fresh). Walk up looking for existing bootstrap
        for parent in resolved.parents:
            if (parent / "repo-manifest.yaml").is_file():
                return parent

    # 4. Walk up looking for .git
    for parent in resolved.parents:
        if (parent / ".git").exists():
            return parent

    # 5. Fallback
    return resolved


def run(repo_path: Path, dry_run: bool = False, update: bool = False,
        scan_new: bool = False, skills_from: Path | None = None) -> int:
    """Run the full bootstrap pipeline."""
    if not repo_path.is_dir():
        print(f"ERROR: {repo_path} is not a directory", file=sys.stderr)
        return 1

    # Resolve to bootstrap root (where AGENTS.md / manifest live)
    rerun = update or scan_new
    repo_path = _resolve_bootstrap_root(repo_path, rerun=rerun)
    results = []

    # Phase A + B: Scan and classify
    print(f"Phase A+B: Scanning {repo_path} ...")
    domains = discover_services(repo_path)

    total = sum(len(r) for r in domains.values())
    hints_loaded = _load_domain_hints(repo_path) is not None
    print(f"  Found {total} services in {len(domains)} domains"
          f"{' (using .domain-hints.yaml)' if hints_loaded else ''}")
    for domain, repos in domains.items():
        print(f"    {domain}: {', '.join(repos.keys())}")

    # --scan-new: only process new services
    new_services: dict[str, dict] = {}
    if scan_new:
        existing = _load_existing_manifest(repo_path)
        if not existing:
            print("\n  No existing repo-manifest.yaml found — running full bootstrap instead.")
            scan_new = False
        else:
            new_services = _diff_services(domains, existing)
            new_total = sum(len(s) for s in new_services.values())
            if new_total == 0:
                print("\n  No new services detected. Everything is up to date.")
                return 0
            print(f"\n  New services detected ({new_total}):")
            for domain, services in new_services.items():
                for name in services:
                    print(f"    + {domain}/{name}")

    # Phase B.5: Reorganize — move flat services into domain folders
    move_source = new_services if scan_new else domains
    move_log = reorganize_into_domains(move_source, repo_path, dry_run)
    if move_log:
        print(f"\nPhase B.5: Reorganizing folders into domain groups ...")
        for msg in move_log:
            print(f"  {msg}")
        results.extend(move_log)

        if not dry_run:
            # Re-scan so Phase C generates files with correct paths
            print(f"\n  Re-scanning after reorganization ...")
            domains = discover_services(repo_path)
            if scan_new:
                existing = _load_existing_manifest(repo_path)
                new_services = _diff_services(domains, existing) if existing else domains

    # Phase C: Generate
    print(f"\nPhase C: Generating agent-native files ...")

    # 0. Domain hints file (generate draft if it doesn't exist yet)
    hints_path = repo_path / DOMAIN_HINTS_FILE
    if not hints_path.exists() and len(domains) > 1:
        # Compute the common prefix from all service names for the draft
        all_svc_names = sorted(
            name for repos in domains.values() for name in repos
        )
        prefix = _find_common_prefix(all_svc_names)
        content = generate_domain_hints_file(domains, prefix, repo_path)
        results.append(write_file(hints_path, content, dry_run, update=True))
        print(f"  Generated {DOMAIN_HINTS_FILE} draft — edit it to refine domain groupings")

    # Always regenerate nav files with full domain map (so new repos appear)
    # 1. repo-manifest.yaml
    content = generate_repo_manifest(domains, repo_path)
    results.append(write_file(repo_path / "repo-manifest.yaml", content, dry_run, update=False))

    # 2. AGENTS.md — regenerate with full map but preserve human sections
    content = generate_agents_md(domains, repo_path)
    results.append(write_file(repo_path / "AGENTS.md", content, dry_run, update))

    # 3. ARCHITECTURE.md — regenerate with full map but preserve human sections
    content = generate_architecture_md(domains, repo_path)
    results.append(write_file(repo_path / "ARCHITECTURE.md", content, dry_run, update))

    # 4. CONTEXT.md per service
    if scan_new:
        # Only generate CONTEXT.md for NEW services
        context_domains = new_services
    else:
        context_domains = domains
    for domain, repos in context_domains.items():
        for name, info in repos.items():
            content = generate_context_md(domain, name, info, repo_path)
            # Determine service path
            if domain == "root":
                ctx_path = repo_path / "CONTEXT.md"
            else:
                ctx_path = repo_path / domain / name / "CONTEXT.md"
            results.append(write_file(ctx_path, content, dry_run, update))

    if scan_new:
        # Skip golden principles, quality score, and skills unless new languages
        existing_langs = set()
        for dom, svcs in domains.items():
            for name, info in svcs.items():
                if name not in {n for s in new_services.values() for n in s}:
                    lang = info.get("language", "unknown")
                    if lang != "unknown":
                        existing_langs.add(lang)
        new_langs = set()
        for svcs in new_services.values():
            for info in svcs.values():
                lang = info.get("language", "unknown")
                if lang != "unknown":
                    new_langs.add(lang)
        truly_new_langs = new_langs - existing_langs
        if truly_new_langs:
            print(f"\n  New languages detected: {', '.join(sorted(truly_new_langs))}")
            content = generate_golden_principles(domains)
            results.append(write_file(repo_path / "docs" / "GOLDEN_PRINCIPLES.md", content, dry_run, update))
            content = generate_quality_score(domains)
            results.append(write_file(repo_path / "docs" / "QUALITY_SCORE.md", content, dry_run, update))
        else:
            results.append(f"SKIPPED docs/GOLDEN_PRINCIPLES.md (no new languages)")
            results.append(f"SKIPPED docs/QUALITY_SCORE.md (no new languages)")
        results.append(f"SKIPPED skills (incremental scan)")
    else:
        # 5. docs/GOLDEN_PRINCIPLES.md
        content = generate_golden_principles(domains)
        results.append(write_file(repo_path / "docs" / "GOLDEN_PRINCIPLES.md", content, dry_run, update))

        # 6. docs/QUALITY_SCORE.md
        content = generate_quality_score(domains)
        results.append(write_file(repo_path / "docs" / "QUALITY_SCORE.md", content, dry_run, update))

        # 7-N. Skills — copy from local source or generate stubs
        detected_languages = set()
        for repos in domains.values():
            for info in repos.values():
                lang = info.get("language", "unknown")
                if lang != "unknown":
                    detected_languages.add(lang)

        # Try to read skills from --skills-from source, then script's own repo, then generate
        local_skills = discover_local_skills(skills_from)
        generated_skills = generate_skills(detected_languages)

        # Merge: local skills win, generated fill gaps
        all_skill_names = sorted(set(list(local_skills.keys()) + list(generated_skills.keys())))

        skill_source_local = 0
        skill_source_generated = 0
        for skill_name in all_skill_names:
            skill_dir = repo_path / ".claude" / "skills" / skill_name
            skill_path = skill_dir / "SKILL.md"
            if update and skill_path.exists():
                results.append(f"SKIPPED {skill_path} (already exists)")
                continue
            if skill_name in local_skills:
                # Copy all files in the skill directory (SKILL.md + reference docs)
                for filename, content in local_skills[skill_name].items():
                    file_path = skill_dir / filename
                    results.append(write_file(file_path, content, dry_run, update))
                skill_source_local += 1
            else:
                content = generated_skills.get(skill_name, "")
                if content:
                    results.append(write_file(skill_path, content, dry_run, update))
                    skill_source_generated += 1

        print(f"\n  Skills: {skill_source_local} from local, {skill_source_generated} generated")

    # Summary
    print(f"\n{'=' * 60}")
    if scan_new:
        new_total = sum(len(s) for s in new_services.values())
        print(f"INCREMENTAL SCAN SUMMARY — {new_total} new service(s)")
    else:
        print("BOOTSTRAP SUMMARY")
    print(f"{'=' * 60}")
    for r in results:
        print(f"  {r}")
    print(f"\nTotal: {len(results)} files processed")
    if dry_run:
        print("(dry-run mode — no files written)")
    print(f"{'=' * 60}")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Bootstrap agent-native infrastructure for any repository"
    )
    parser.add_argument("repo_path", type=Path, help="Path to the repository root")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    parser.add_argument("--update", action="store_true", help="Update mode: preserve human-edited sections")
    parser.add_argument("--scan-new", action="store_true",
                        help="Incremental scan: detect new services, classify into correct domains, update nav files")
    parser.add_argument("--skills-from", type=Path, default=None,
                        help="Copy skills from this repo's .claude/skills/ instead of generating stubs")
    args = parser.parse_args()

    sys.exit(run(args.repo_path, dry_run=args.dry_run, update=args.update,
                 scan_new=args.scan_new, skills_from=args.skills_from))


if __name__ == "__main__":
    main()
