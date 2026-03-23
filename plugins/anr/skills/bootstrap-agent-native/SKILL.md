---
name: bootstrap-agent-native
description: Auto-scan any repo and generate agent-native infrastructure (AGENTS.md, manifest, CONTEXT.md, skills, hooks)
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(python3 scripts/agent/bootstrap-agent-native.py *)
  - Bash(ls *)
  - Bash(cat *)
---

# Bootstrap Agent-Native Skill

Scans any repository (monorepo or single-repo), classifies its structure, and generates all agent-native infrastructure files so agents can navigate and work autonomously.

## Usage

```bash
# Bootstrap from scratch (writes files)
python3 scripts/agent/bootstrap-agent-native.py <repo-path>

# Dry-run (preview only, no writes)
python3 scripts/agent/bootstrap-agent-native.py <repo-path> --dry-run

# Update mode (preserve human-edited sections)
python3 scripts/agent/bootstrap-agent-native.py <repo-path> --update

# Export bundle (snapshot skills + hooks for portability)
python3 scripts/agent/bootstrap-agent-native.py --export-bundle

# Use skills from another repo
python3 scripts/agent/bootstrap-agent-native.py <repo-path> --skills-from /path/to/source-repo
```

## What It Generates

### Documentation Files (7)

| File | Purpose | Token Budget |
|------|---------|-------------|
| `AGENTS.md` | Entry-point map for agents | ~600 tokens |
| `repo-manifest.yaml` | Machine-readable service index | ~400 tokens |
| `ARCHITECTURE.md` | System landscape with domain table | Variable |
| `<service>/CONTEXT.md` | Per-service context | ~160 tokens each |
| `docs/GOLDEN_PRINCIPLES.md` | Quality rules adapted to detected languages | Variable |
| `docs/QUALITY_SCORE.md` | Per-domain quality grades | Variable |
| `.claude/settings.local.json` | Hook wiring for the target repo | Small |

### Makefile Generation

Auto-generates Makefiles using detected language tooling:

| File | When | Targets |
|------|------|---------|
| `<service>/Makefile` | Per-service, if none exists | `test`, `lint`, `format`, `run`, `install`, `ci`, `help` |
| Root `Makefile` | Monorepo/flat-monorepo only, if none exists | `test-all`, `lint-all`, `format-all`, `test-changed`, `lint-changed`, `ci`, `help` |

- **Never overwrites** existing Makefiles — human edits are preserved
- Root Makefile dispatches to per-service Makefiles via `$(MAKE) -C`
- For single-repo, the per-service Makefile IS the root Makefile

### Doc Scaffolding

| File | Purpose |
|------|---------|
| `docs/design-docs/index.md` | Registry for architectural decision records — includes instructions and example format |
| `docs/references/index.md` | Registry for LLM-friendly vendor doc extracts (max 500 lines each) |
| `docs/exec-plans/active/.gitkeep` | Directory for in-progress execution plans |
| `docs/exec-plans/completed/.gitkeep` | Directory for finished execution plans |

- Existing index files are never overwritten
- Auto-detects existing `.md` files in design-docs and references directories and lists them
- exec-plans directories support the plan lifecycle: active plans are worked on, completed plans are archived

### Skills (up to 16) — from bundle or generated stubs

Skills are sourced in priority order:
1. `--skills-from` path (explicit override)
2. `bundle/` directory (travels with the script)
3. Project `.claude/skills/`
4. Global `~/.claude/skills/`
5. Generated language-adaptive stubs (fallback)

| # | Skill | Purpose |
|---|-------|---------|
| 1 | `self-review` | Quality gate — lint, test, coverage checks |
| 2 | `agent-review` | Architectural review — domain boundaries, test quality |
| 3 | `ralph-wiggum-loop` | Full dev loop: impact → characterization → TDD → review → PR |
| 4 | `tdd` | Test-driven development (red-green-refactor) + reference docs |
| 5 | `create-exec-plan` | Create phased execution plan from feature description |
| 6 | `execute-plan-phase` | Execute next uncompleted phase of a plan |
| 7 | `garbage-collection` | Scan for dead code, violations, stale docs |
| 8 | `doc-gardening` | Fix broken links, stale references, missing index entries |
| 9 | `boot-and-validate` | Boot service locally, poll health, report status |
| 10 | `commit-to-subrepo` | Smart git commit with scope detection for monorepos |
| 11 | `query-logs` | Query local Loki via LogQL |
| 12 | `query-metrics` | Query local Prometheus via PromQL |
| 13 | `shaping` | Shape Up methodology — problem/solution iteration |
| 14 | `breadboarding` | Map affordances and wiring for vertical slicing |
| 15 | `breadboard-reflection` | Reflect on breadboard quality |
| 16 | `planning-task` | Multi-deliverable task planning |

### Hooks

Discovers and copies hook scripts (`.sh`, `.py`) from the same sources as skills. Generates `settings.local.json` to wire hooks into the target repo.

## Portability — Export Bundle

Run `--export-bundle` to snapshot all your skills + hooks into `scripts/agent/bundle/`. This bundle travels with the script so another machine gets the same setup without needing global skills.

```bash
# 1. Export once (on your machine)
python3 scripts/agent/bootstrap-agent-native.py --export-bundle

# 2. Share the script + bundle/ directory (zip, git, etc.)

# 3. On another machine — full parity, no global setup needed
python3 scripts/agent/bootstrap-agent-native.py /path/to/new-repo
```

## When to Use

- Onboarding a new repository to agent-native workflows
- After significant repo restructuring (new services added, domains changed)
- When setting up a fresh monorepo or converting an existing one
- After adding/updating skills — re-run `--export-bundle` to refresh the portable bundle

## How It Works

1. **Phase A — Scan** (read-only): Walks directories, detects language, framework, build system, tests, deployment method, and key modules for each service
2. **Phase B — Classify**: Groups services into domains using multiple strategies:
   - **Nested domains**: `repo/domain-dir/service/` — uses the repo's own directory structure
   - **Multi-module projects**: Parses Maven `pom.xml` `<modules>` and Gradle `settings.gradle` `include()` to discover child modules
   - **Naming convention**: For flat repos with shared prefix (e.g. `tc-mx-inv-account-sls`, `acme-platform-billing-api`), auto-discovers prefix and type suffixes, extracts functional domain cores, and merges related services hierarchically
   - **Hybrid merge**: Nested domains and flat services coexist — no services are silently dropped
3. **Phase C — Generate**: Writes docs, copies skills (bundle > local > generated stubs), copies hooks, wires settings

## Classification Details

### Service Detection
Recognizes: `requirements.txt`, `package.json`, `pom.xml`, `build.gradle(.kts)`, `serverless.yml`, `Dockerfile`, `go.mod`, `Cargo.toml`, `Gemfile`, `Package.swift`, `main.tf`, `src/main/java`, `src/main/kotlin`, `settings.gradle(.kts)`

### Naming Convention Grouping (flat repos)
For flat monorepos where all services sit at the top level:
1. Detects common prefix across all names (e.g. `tc-mx-inv-`)
2. Auto-discovers type suffixes from frequency analysis (e.g. `-sls`, `-infra`, `-svc`, `-api`, `-worker`)
3. Strips prefix + suffixes to extract domain cores
4. Merges sub-components into parent domains (e.g. `stream-proxy` → `stream`)

### Supported Languages & Frameworks

Java, Python, TypeScript, Go, Kotlin, Ruby, Rust, Swift, Spring Boot, FastAPI, Flask, Django, Express, Next.js, Rails, Terraform, Docker — detected via config files and import scanning.

## After Running

1. Review generated files, especially `AGENTS.md` and `ARCHITECTURE.md`
2. Adjust domain names or service groupings if the heuristics miscategorized something
3. Add project-specific context to `CONTEXT.md` files (the generator provides a skeleton)
4. Run `/self-review` to validate the generated structure
