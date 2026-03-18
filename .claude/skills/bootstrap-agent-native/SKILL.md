---
name: bootstrap-agent-native
description: Auto-scan any repo and generate agent-native infrastructure (AGENTS.md, manifest, CONTEXT.md, skills, hooks)
user-invocable: true
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(python3 scripts/agent/bootstrap-agent-native.py *)
  - Bash(scripts/sync-latest.sh *)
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

# Incremental scan (detect new repos, classify into correct domains, update nav files)
python3 scripts/agent/bootstrap-agent-native.py <repo-path> --scan-new

# Export bundle (snapshot skills + hooks for portability)
python3 scripts/agent/bootstrap-agent-native.py --export-bundle

# Use skills from another repo
python3 scripts/agent/bootstrap-agent-native.py <repo-path> --skills-from /path/to/source-repo

# Sync to latest master before doing anything else
/anr:bootstrap --latest-code
/anr:bootstrap --latest-code --dry-run
```

## `--latest-code` — Sync to Latest Master

When `--latest-code` is provided, sync the current repo to latest `master` **before any other work**. Use this before running `/shaping`, `/ralph-wiggum-loop`, `/execute-plan-phase`, or any skill that reads code — so you're always working against the current truth.

### What it does

Runs `scripts/sync-latest.sh` which:

1. **Detects repo structure** automatically:
   - **Monorepo** (has `repo-manifest.yaml` or nested `.git` dirs) — syncs workspace root + all sub-repos
   - **Single repo** (one `.git`, has `src/`/`lib/`/`app/`) — syncs the single repo
   - **Flat repo** (one `.git`, no standard structure) — syncs the single repo

2. **Saves uncommitted work** — stashes any uncommitted changes (including untracked files) so nothing is lost

3. **Switches to `master`** in every repo/sub-repo

4. **Pulls latest** from `origin master`

5. **Reports status** — which repos synced, which had stashed changes, any failures

### Options

| Flag | Effect |
|------|--------|
| `--latest-code` | Run the sync (required to trigger this mode) |
| `--dry-run` | Preview what would happen without making changes |
| `--repo <path>` | Sync only a specific sub-repo (relative to workspace root) |

### Examples

```bash
# Sync everything to latest master
/anr:bootstrap --latest-code

# Preview what would happen
/anr:bootstrap --latest-code --dry-run

# Sync only one sub-repo in a monorepo
/anr:bootstrap --latest-code --repo backend-services/my-svc
```

### When to use

| Before this skill... | Run `--latest-code` when... |
|---|---|
| `/shaping` | Starting a new shaping session — ensures you read current code |
| `/ralph-wiggum-loop` | Starting implementation — ensures you build on latest master |
| `/execute-plan-phase` | Resuming plan execution — ensures no drift since last session |
| Any code reading | You suspect teammates merged to master since your last sync |

### Implementation

When `--latest-code` is detected in the arguments:

1. Parse additional flags (`--dry-run`, `--repo`)
2. Build the sync command:
   ```bash
   scripts/sync-latest.sh [--dry-run] [--repo <path>]
   ```
3. Run the sync script
4. If sync fails, **stop and report** — do not proceed with stale code
5. If sync succeeds and no other arguments are provided, report success and exit
6. If sync succeeds and other arguments are provided (e.g., `--latest-code <repo-path>`), proceed with the bootstrap after sync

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
   - **Domain hints** (highest priority): If `.domain-hints.yaml` exists, uses its prefix-to-domain mapping for stable, semantically correct classification
   - **Nested domains**: `repo/domain-dir/service/` — uses the repo's own directory structure
   - **Multi-module projects**: Parses Maven `pom.xml` `<modules>` and Gradle `settings.gradle` `include()` to discover child modules
   - **Naming convention** (fallback): For flat repos with shared prefix, auto-discovers prefix and type suffixes, extracts functional domain cores, and merges related services hierarchically
   - **Hybrid merge**: Nested domains and flat services coexist — no services are silently dropped
3. **Phase C — Generate**: Writes docs, generates domain hints draft (if missing), copies skills, copies hooks, wires settings

## Domain Hints — Configuration-Driven Classification

Pure naming convention can't capture semantic domain boundaries (e.g. `bank-payment` belongs to Funding, `activation` belongs to Account). The **domain hints file** solves this.

### How It Works

On first run, if no `.domain-hints.yaml` exists, the tool auto-generates a draft based on naming convention groups + infrastructure keyword detection. You then refine it to declare the real business domains:

```yaml
# .domain-hints.yaml
domains:
  account:
    prefixes: [inv-account, inv-activation, inv-activity]
    description: Account lifecycle, activation, activity tracking
  funding:
    prefixes: [inv-funding, inv-bank-payment]
    description: Payment processing, funding BFF, workflows
  foreign-exchange:
    prefixes: [foreign-exchange, fx-report, mambu-fx]
    description: FX core, ATP, reporting workflows, Mambu integration
  shared-infra:
    prefixes: [inv-common, inv-appsync, inv-cluster, inv-datadog]
    description: Common libs, AppSync, monitoring, data platform
```

### Matching Rules

- Hint prefixes are matched using **dash-boundary matching** against the full service name — no dependency on the common prefix
- Longest prefix wins (e.g. `alpaca-stream` beats `alpaca` for `inv-alpaca-stream-svc`)
- Works across product lines (`foreign-exchange`, `fx-report`, `mambu-fx` can all map to one domain)
- Services not matching any hint go to an `unclassified` bucket

### Metadata Enrichment

The draft generator also scans `compass.yml` files in each service for `domain` and `description` fields to enrich the hints automatically.

## Classification Details

### Service Detection
Recognizes: `requirements.txt`, `package.json`, `pom.xml`, `build.gradle(.kts)`, `serverless.yml`, `Dockerfile`, `go.mod`, `Cargo.toml`, `Gemfile`, `Package.swift`, `main.tf`, `src/main/java`, `src/main/kotlin`, `settings.gradle(.kts)`

### Naming Convention Grouping (flat repos, when no hints file)
For flat monorepos where all services sit at the top level:
1. Detects common prefix across all names (e.g. `tc-mx-inv-`)
2. Auto-discovers type suffixes from frequency analysis (e.g. `-sls`, `-infra`, `-svc`, `-api`, `-worker`)
3. Strips prefix + suffixes to extract domain cores
4. Merges sub-components into parent domains (e.g. `stream-proxy` → `stream`)

### Supported Languages & Frameworks

Java, Python, TypeScript, Go, Kotlin, Ruby, Rust, Swift, Spring Boot, FastAPI, Flask, Django, Express, Next.js, Rails, Terraform, Docker — detected via config files and import scanning.

## After Running

1. Review generated files, especially `AGENTS.md` and `ARCHITECTURE.md`
2. **Edit `.domain-hints.yaml`** to merge fine-grained groups into real business domains
3. Re-run the tool — it will now use your hints for stable domain classification
4. Add project-specific context to `CONTEXT.md` files (the generator provides a skeleton)
5. Run `/self-review` to validate the generated structure
