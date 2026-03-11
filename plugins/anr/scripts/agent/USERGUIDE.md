# Bootstrap Agent-Native — User Guide

## What It Does

Scans any repository and generates agent-native infrastructure files so AI agents (Claude Code, Cursor, etc.) can navigate and work autonomously without asking you "where is X?" every time.

## Quick Start

```bash
# 1. Preview what will be generated (safe — writes nothing)
python3 scripts/agent/bootstrap-agent-native.py /path/to/your-repo --dry-run

# 2. Generate all files
python3 scripts/agent/bootstrap-agent-native.py /path/to/your-repo

# 3. Review and customize the generated files
```

## Requirements

- Python 3.10+
- PyYAML (`pip install pyyaml`) — optional but recommended for YAML output

## Usage Modes

### Fresh Bootstrap (default)

Generates all files from scratch (6 docs + 12 skills). Use when onboarding a new repo.

```bash
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo
```

### Dry Run

Preview everything without writing files. Shows file paths and line counts.

```bash
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo --dry-run
```

### Update Mode

Re-scans the repo and updates auto-generated sections while preserving your manual edits. Use after adding new services or restructuring.

```bash
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo --update
```

## What Gets Generated

### Documentation Files (6)

| File | Purpose | When to Edit |
|------|---------|-------------|
| `AGENTS.md` | Entry point for agents — table of contents | Add project-specific navigation links |
| `repo-manifest.yaml` | Machine-readable service inventory | Rarely — re-run the script instead |
| `ARCHITECTURE.md` | System landscape and domain tables | Add data flow diagrams and environment model |
| `<service>/CONTEXT.md` | Per-service context (language, structure, modules) | Add business context and dependencies |
| `docs/GOLDEN_PRINCIPLES.md` | Quality rules adapted to your languages | Customize rules to your team's standards |
| `docs/QUALITY_SCORE.md` | Per-domain quality grades | Auto-updated; add custom metrics if needed |

### Skills (12) — language-adaptive

All skills auto-adapt commands, test conventions, and examples to the languages detected in your repo (Python, Java, TypeScript, Go, etc.). Mixed-language monorepos get a per-language command table.

| # | Skill | Slash Command | Purpose |
|---|-------|--------------|---------|
| 1 | self-review | `/self-review` | Quality gate — lint, test, coverage checks before PR |
| 2 | agent-review | `/agent-review` | Architectural review — domain boundaries, test quality, code quality |
| 3 | ralph-wiggum-loop | `/ralph-wiggum-loop` | Full dev loop: impact assessment → characterization tests → TDD → self-review → agent-review → PR |
| 4 | tdd | `/tdd` | Test-driven development with red-green-refactor loop |
| 5 | create-exec-plan | `/create-exec-plan` | Create phased execution plan from feature description |
| 6 | execute-plan-phase | `/execute-plan-phase` | Execute the next uncompleted phase of a plan |
| 7 | garbage-collection | `/garbage-collection` | Scan for dead code, principle violations, stale docs |
| 8 | doc-gardening | `/doc-gardening` | Detect and fix broken links, stale references, missing index entries |
| 9 | boot-and-validate | `/boot-and-validate` | Boot a service locally, poll health, report status |
| 10 | commit-to-subrepo | `/commit-to-subrepo` | Smart git commit with scope detection for monorepos |
| 11 | query-logs | `/query-logs` | Query local Loki via LogQL, format results |
| 12 | query-metrics | `/query-metrics` | Query local Prometheus via PromQL, format results |

## Supported Repository Structures

### Monorepo with Domains (like growth-stack)

```
my-repo/
├── backend-services/
│   ├── api-svc/          ← detected as service
│   └── worker-svc/       ← detected as service
├── infrastructure/
│   └── vpc-module/       ← detected as service
└── frontend/
    └── web-app/          ← detected as service
```

### Flat Monorepo

```
my-repo/
├── api-svc/              ← detected as service
├── worker-svc/           ← detected as service
└── web-app/              ← detected as service
```

### Single Repo

```
my-repo/
├── src/
├── tests/
├── requirements.txt
└── Makefile
```

All three structures are auto-detected — no configuration needed.

## Supported Languages & Frameworks

| Language | Detected Via | Frameworks Detected |
|----------|-------------|-------------------|
| Python | `requirements.txt`, `Pipfile`, `pyproject.toml` | FastAPI, Flask, Django |
| JavaScript | `package.json` | Express, Next.js |
| TypeScript | `tsconfig.json` | Express, Next.js |
| Java | `pom.xml`, `build.gradle` | Spring Boot |
| Kotlin | `build.gradle.kts` + `*.kt` files | — |
| Swift | `Package.swift`, `*.podspec` | — |
| Go | `go.mod` | — |
| Ruby | `Gemfile` | Rails |
| Rust | `Cargo.toml` | — |
| Terraform | `*.tf` files | — |

## Makefile Targets (growth-stack)

If you're inside the growth-stack workspace:

```bash
make bootstrap          # Dry-run preview
make bootstrap-write    # Write files
make bootstrap-update   # Update (preserve edits)
```

## After Running

1. **Review `AGENTS.md`** — Add project-specific navigation and conventions
2. **Review `ARCHITECTURE.md`** — Add the data flow diagram and environment model (the script leaves TODO placeholders)
3. **Customize `GOLDEN_PRINCIPLES.md`** — Adapt the starter rules to your team's actual standards
4. **Enrich `CONTEXT.md` files** — Add business purpose, key dependencies, and deployment notes that only you know
5. **Customize the 12 skills** — The generated skills have language-correct commands (test, lint, format) but you should:
   - Wire `self-review` and `agent-review` to your actual CI pipeline
   - Add project-specific characterization test tags to `ralph-wiggum-loop`
   - Configure `boot-and-validate` with your actual health check endpoints
   - Adjust `query-logs` and `query-metrics` URLs to match your observability stack

## Example: Bootstrap a New Project

```bash
# Clone your repo
git clone git@github.com:myorg/my-project.git
cd my-project

# Run bootstrap (use absolute path to the script or copy it)
python3 /path/to/bootstrap-agent-native.py .

# Output:
# Phase A+B: Scanning /Users/you/my-project ...
#   Found 3 services in 2 domains
#     backend: api-svc, worker-svc
#     frontend: web-app
#
# Phase C: Generating agent-native files ...
# ...
# Total: 12 files processed

# Now agents can navigate your repo autonomously
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: yaml` | `pip install pyyaml` (falls back to JSON without it) |
| Services not detected | Ensure each service has a build indicator file (requirements.txt, package.json, etc.) |
| Wrong domain grouping | The script uses directory structure as domains — reorganize dirs or edit generated files |
| `--update` skips a file | File needs `<!-- AUTO-GENERATED BY bootstrap-agent-native -->` markers. Add them or use fresh mode. |
