# ANR — Agent-Native Repo

A Claude Code plugin that makes any repository agent-native in minutes. Agents stop asking "where is X?" and start shipping code.

## What it does

ANR gives your AI coding agent two things:

1. **A bootstrap scanner** that auto-generates navigation files (AGENTS.md, ARCHITECTURE.md, CONTEXT.md, manifest) so the agent understands your codebase
2. **17 structured workflows** (slash commands) covering the full development lifecycle — from shaping features to handing off PR-ready branches

After setup, an agent dropped into your repo can read the map, understand domain boundaries, run TDD, self-review, and hand off a clean PR without asking you for directions.

---

## Installation

In Claude Code, run:

```
/plugin marketplace add git@bitbucket.org:tymerepos/agent-native-system.git
/plugin install anr
```

That's it. All 17 commands and 3 hooks are active immediately.

### Upgrading

Re-run the install command to get the latest version:

```
/plugin install anr
```

See [CHANGELOG.md](../../CHANGELOG.md) for what's new in each release.

### Adding new repos to an existing workspace

When you checkout a new sub-repo into your monorepo, run an incremental scan:

```
/anr:bootstrap /path/to/workspace --scan-new
```

This will:
1. Detect new service directories not in the current `repo-manifest.yaml`
2. Classify each new repo into the correct domain (using `.domain-hints.yaml` or naming conventions)
3. Update `repo-manifest.yaml`, `AGENTS.md`, and `ARCHITECTURE.md` with the full map
4. Generate `CONTEXT.md` only for new services
5. Skip skills and golden principles unless new languages are detected

You can also run `/anr:bootstrap` from any subdirectory — it automatically walks up to find the workspace root (where `repo-manifest.yaml` or `.git` lives).

### Prerequisites

- **Claude Code** CLI
- **Python 3.10+** (for the bootstrap script)
- **PyYAML** (optional): `pip install pyyaml`

---

## Quick start

```
# 1. Install
/plugin marketplace add git@bitbucket.org:tymerepos/agent-native-system.git
/plugin install anr

# 2. Bootstrap your repo (generates AGENTS.md, CONTEXT.md, manifest, etc.)
/anr:bootstrap /path/to/your-repo --dry-run   # Preview first
/anr:bootstrap /path/to/your-repo              # Generate files

# 3. Start using workflows
/anr:ralph-wiggum-loop                          # Full dev loop
/anr:tdd                                        # TDD cycle
/anr:shaping                                    # Shape a feature
```

---

## Commands

All commands are prefixed with `/anr:`. Type `/anr:` in Claude Code to see the full list.

### Core development workflows

| Command | What it does |
|---------|-------------|
| `/anr:ralph-wiggum-loop [plan-path]` | Full dev loop: context loading, impact assessment, characterization, TDD, self-review, agent-review, PR handoff |
| `/anr:tdd` | Red-green-refactor TDD cycle |
| `/anr:self-review` | Quality gate: 7 blocking checks (arch lint, tests, coverage, style) + 4 warnings |
| `/anr:agent-review` | Architectural review: domain boundaries, test quality, business logic |

### Planning and design

| Command | What it does |
|---------|-------------|
| `/anr:shaping` | Shape Up methodology — collaboratively define problem and solution |
| `/anr:breadboarding` | Map workflows into UI/Code affordance tables with wiring |
| `/anr:breadboard-reflection` | Find and fix design smells in a breadboard |
| `/anr:create-exec-plan <desc>` | Generate a phased execution plan from a feature description or spec |
| `/anr:execute-plan-phase <plan>` | Execute the next uncompleted phase of a plan |
| `/anr:planning-task <desc>` | Decompose a complex task with 3+ deliverables |

### Maintenance and observability

| Command | What it does |
|---------|-------------|
| `/anr:gc` | Scan for dead code, violations, stale docs |
| `/anr:doc-gardening` | Fix broken links, stale references |
| `/anr:boot-and-validate <svc>` | Boot a service locally, poll health, report status |
| `/anr:commit-to-subrepo` | Smart git commit with scope detection for monorepos |
| `/anr:query-logs <LogQL>` | Query local Loki |
| `/anr:query-metrics <PromQL>` | Query local Prometheus |

### Bootstrap

| Command | What it does |
|---------|-------------|
| `/anr:bootstrap <repo-path>` | Scan repo and generate agent-native infrastructure |

---

## Typical workflows

### New feature (plan-driven)

```
/anr:shaping                          # Define problem + solution
/anr:breadboarding                    # Map affordances and slicing
/anr:create-exec-plan                 # Generate phased plan
/anr:ralph-wiggum-loop plan.md        # Execute phase by phase
```

### Quick fix

```
/anr:ralph-wiggum-loop                # Full loop, no plan needed
```

### TDD only

```
/anr:tdd                              # Red-green-refactor
/anr:self-review                      # Quality gate
/anr:agent-review                     # Architectural review
```

### Onboard a new repo

```
/anr:bootstrap /path/to/repo          # Generate all navigation files
# Review AGENTS.md, ARCHITECTURE.md, CONTEXT.md
# Customize docs/GOLDEN_PRINCIPLES.md for your team
# Start using workflows
```

---

## What the bootstrap generates

When you run `/anr:bootstrap <repo-path>`, it scans the repo and generates:

| File | Purpose |
|------|---------|
| `AGENTS.md` | Entry point for agents — table of contents and navigation |
| `repo-manifest.yaml` | Machine-readable service inventory (language, framework, paths) |
| `ARCHITECTURE.md` | System landscape, domain boundaries, dependency direction |
| `<service>/CONTEXT.md` | Per-service context — what it does, key files, dependencies |
| `docs/GOLDEN_PRINCIPLES.md` | Quality rules adapted to detected languages |
| `docs/QUALITY_SCORE.md` | Per-domain quality grades |

### Supported languages

Python, TypeScript/JavaScript, Java, Kotlin, Go, Ruby, Rust, Swift, Terraform.

### Supported repo structures

- **Monorepo with domains** (nested directories)
- **Flat monorepo** (services at root level)
- **Single repo** (one service)

All three are auto-detected.

---

## Hooks (automatic)

The plugin includes three hooks that activate automatically when installed:

### Shaping persistence hook

Prevents shaping and breadboarding work from being lost:

- After `/anr:shaping` — warns if no document was saved
- During shaping discussions — reminds agent to persist changes when user challenges requirements or shapes
- After `/anr:breadboarding` — enforces that output goes INTO the associated shaping doc
- Staleness detection — nudges if shaping doc hasn't been updated in 15 minutes

### Plan activation hook

Enforces the ralph-wiggum-loop's plan activation step:

- After `/anr:ralph-wiggum-loop <path>` — checks that the design doc was copied to `docs/exec-plans/active/`
- On write to `docs/exec-plans/active/` — verifies back-link to original design doc exists
- In standalone mode — hints about unactivated design docs that might be relevant

### Review enforcement hook

Enforces the correct review order after implementation:

- After 5+ code file edits — reminds to run `/anr:self-review`
- After `/anr:self-review` completes — prompts to run `/anr:agent-review`
- If `/anr:agent-review` runs before `/anr:self-review` — warns about wrong order
- On session stop — warns if review chain is incomplete

---

## The Ralph Wiggum Loop

The main development orchestrator. Here's the full flow:

```
Plan Activation       Copy design doc to docs/exec-plans/active/
       |
Phase 0               Load context (AGENTS.md, manifest, CONTEXT.md)
       |              Create feature branches
Phase 0.5             Impact assessment — map business flows, check
       |              architecture boundaries, classify risk
Phase 1               Characterize existing behavior (safety net tests)
       |
Phase 2               TDD implementation (red-green-refactor)
       |              All code stays uncommitted
Phase 3               Pre-commit quality gate (lint, test, coverage)
       |              Fix issues on working tree, max 3 iterations
Phase 4               Commit clean (test files first, then implementation)
       |
Phase 5               Post-commit review (agent-review + PR code review)
       |              Max 3 iterations each
Phase 6               Summary report
       |
Phase 7               Retrospective — capture learnings
       |              Route to docs/solutions/ -> CLAUDE.md -> hookify
Phase 8               Handoff — push branch, generate PR URL + description
```

Key principles:
- Quality gates run **before** commits (cleaner git history)
- Language detection is automatic (Python, TS, Java, Go, etc.)
- Escalates to human instead of skipping quality checks
- Learnings compound across sessions via the promotion ladder

---

## Learning system

The plugin builds institutional knowledge over time through a promotion ladder:

| Level | Storage | Loaded when |
|-------|---------|-------------|
| 1st occurrence | `docs/solutions/<category>/<name>.md` | Agent searches for it |
| 2nd occurrence | `CLAUDE.md` rule | Auto-loaded every session |
| 3rd+ occurrence | hookify rule or linter | Mechanically enforced |

The retrospective phase (Phase 7) runs at the end of every ralph-wiggum-loop session and routes learnings through this ladder automatically.

---

## Plugin structure

```
plugins/anr/
├── .claude-plugin/
│   └── plugin.json              # Plugin manifest (name: "anr")
├── commands/                    # 17 slash commands (/anr:xxx)
├── skills/                      # Full skill instructions
│   ├── ralph-wiggum-loop/
│   ├── tdd/                     # Includes 5 reference docs
│   ├── shaping/
│   ├── breadboarding/
│   └── ... (17 total)
├── hooks/                       # Auto-registered hooks
│   ├── hooks.json
│   ├── shaping-persistence-check.sh
│   ├── plan-activation-check.sh
│   └── review-enforcement.sh
├── scripts/agent/
│   ├── bootstrap-agent-native.py
│   └── review-branch.sh
├── USERGUIDE.md                 # Detailed skill reference
└── README.md                    # This file
```

---

## After bootstrapping — what to customize

1. **`AGENTS.md`** — Add project-specific navigation and team conventions
2. **`ARCHITECTURE.md`** — Add data flow diagrams and environment model
3. **`docs/GOLDEN_PRINCIPLES.md`** — Adapt quality rules to your team's standards
4. **`CONTEXT.md` files** — Add business purpose, key dependencies, deployment notes
5. **Skill wiring** — Point `boot-and-validate` to your health endpoints, `query-logs`/`query-metrics` to your Loki/Prometheus URLs

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: yaml` | `pip install pyyaml` (falls back to JSON without it) |
| Services not detected | Ensure each service has a build indicator (requirements.txt, package.json, etc.) |
| Wrong domain grouping | Edit `.domain-hints.yaml` to define correct domains, then re-run bootstrap |
| Commands not appearing | Verify plugin is loaded: check `/anr:` autocomplete |
| Hooks not firing | Restart Claude Code session after first install |
| `--update` skips a file | File needs `<!-- AUTO-GENERATED BY bootstrap-agent-native -->` markers |
| `--scan-new` shows 0 new services | New dir must have a build indicator (package.json, requirements.txt, etc.) |

---

## License

MIT
