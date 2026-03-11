# Bootstrap Agent-Native — User Guide

> Make any repository agent-native in minutes. Agents stop asking "where is X?" and start shipping code.

## What's in the box

This package gives you two things:

1. **A bootstrap script** that scans any repo and generates agent-navigation files (AGENTS.md, ARCHITECTURE.md, CONTEXT.md per service, manifest, quality rules)
2. **16 skills** (slash commands for Claude Code) that give agents structured workflows — from TDD to full dev loops to observability queries

After setup, an agent dropped into your repo can: read the map, understand domain boundaries, run the dev loop, self-review, and hand off a PR-ready branch — without asking you for directions.

---

## Prerequisites

- **Python 3.10+**
- **PyYAML** (optional but recommended): `pip install pyyaml`
- **Claude Code** (for using the skills)

---

## Quick start

```bash
# 1. Unzip the package
unzip bootstrap-agent-native.zip
cd bootstrap-agent-native

# 2. Preview what will be generated (safe — writes nothing)
python3 scripts/agent/bootstrap-agent-native.py /path/to/your-repo --dry-run

# 3. Generate all files
python3 scripts/agent/bootstrap-agent-native.py /path/to/your-repo

# 4. Review and customize the generated files
# 5. Start using skills: /ralph-wiggum-loop, /tdd, /self-review, etc.
```

---

## The bootstrap script

### Usage modes

```bash
# Fresh bootstrap — generate everything from scratch
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo

# Dry run — preview without writing
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo --dry-run

# Update — re-scan and update auto-generated sections, preserve your edits
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo --update

# Export bundle — snapshot skills + hooks for portability
python3 scripts/agent/bootstrap-agent-native.py --export-bundle

# Use skills from another repo
python3 scripts/agent/bootstrap-agent-native.py /path/to/repo --skills-from /path/to/source-repo
```

### What gets generated

#### Documentation files

| File | Purpose |
|------|---------|
| `AGENTS.md` | Entry point for agents — table of contents and navigation |
| `repo-manifest.yaml` | Machine-readable service inventory (language, framework, paths) |
| `ARCHITECTURE.md` | System landscape, domain boundaries, dependency direction |
| `<service>/CONTEXT.md` | Per-service context — what it does, key files, dependencies |
| `docs/GOLDEN_PRINCIPLES.md` | Quality rules adapted to your detected languages |
| `docs/QUALITY_SCORE.md` | Per-domain quality grades |
| `.claude/settings.local.json` | Hook wiring for the target repo |

#### Skills (up to 16)

Skills are sourced in priority order:
1. `--skills-from` path (explicit override)
2. `bundle/` directory (travels with the script)
3. Project `.claude/skills/`
4. Global `~/.claude/skills/`
5. Generated language-adaptive stubs (fallback)

All skills auto-detect the language of your repo and adapt commands accordingly (test runner, linter, build tool).

### Supported languages

| Language | Detected via | Frameworks |
|----------|-------------|------------|
| Python | `requirements.txt`, `Pipfile`, `pyproject.toml` | FastAPI, Flask, Django |
| TypeScript/JS | `package.json`, `tsconfig.json` | Express, Next.js |
| Java | `pom.xml`, `build.gradle` | Spring Boot |
| Kotlin | `build.gradle.kts` + `*.kt` files | — |
| Go | `go.mod` | — |
| Ruby | `Gemfile` | Rails |
| Rust | `Cargo.toml` | — |
| Swift | `Package.swift` | — |
| Terraform | `*.tf` files | — |

### Supported repo structures

**Monorepo with domains** (nested):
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

**Flat monorepo**:
```
my-repo/
├── api-svc/              ← detected as service
├── worker-svc/           ← detected as service
└── web-app/              ← detected as service
```

**Single repo**:
```
my-repo/
├── src/
├── tests/
├── requirements.txt
└── Makefile
```

All three structures are auto-detected.

---

## The skills

### Overview

Skills are slash commands you invoke in Claude Code. They give the agent structured workflows instead of ad-hoc guessing.

| # | Skill | Command | What it does |
|---|-------|---------|-------------|
| 1 | **Ralph Wiggum Loop** | `/ralph-wiggum-loop` | Full dev loop: plan activation → context → characterize → TDD → self-review → agent-review → PR |
| 2 | **TDD** | `/tdd` | Red-green-refactor development loop |
| 3 | **Self-Review** | `/self-review` | Quality gate: 7 blocking checks + 4 warnings |
| 4 | **Agent Review** | `/agent-review` | Architectural review: domain boundaries, test quality, business logic |
| 5 | **Create Exec Plan** | `/create-exec-plan` | Generate phased execution plan from feature description |
| 6 | **Execute Plan Phase** | `/execute-plan-phase` | Execute next uncompleted phase of a plan |
| 7 | **Shaping** | `/shaping` | Shape Up methodology — iterate on problem + solution |
| 8 | **Breadboarding** | `/breadboarding` | Map affordances and wiring for vertical slicing |
| 9 | **Planning Task** | `/planning-task` | Decompose complex multi-deliverable tasks |
| 10 | **Garbage Collection** | `/gc` | Scan for dead code, violations, stale docs |
| 11 | **Doc Gardening** | `/doc-gardening` | Fix broken links, stale references |
| 12 | **Boot & Validate** | `/boot-and-validate` | Boot service locally, poll health, report status |
| 13 | **Commit to Sub-Repo** | `/commit-to-subrepo` | Smart git commit with scope detection for monorepos |
| 14 | **Query Logs** | `/query-logs` | Query local Loki via LogQL |
| 15 | **Query Metrics** | `/query-metrics` | Query local Prometheus via PromQL |
| 16 | **Bootstrap Agent-Native** | `/bootstrap-agent-native` | Re-run the bootstrap scan from within Claude Code |

---

### Skill details

#### 1. Ralph Wiggum Loop — `/ralph-wiggum-loop`

The main development skill. Orchestrates the entire flow from reading context to handing off a PR-ready branch.

```
/ralph-wiggum-loop                                    # Standalone task (no plan)
/ralph-wiggum-loop docs/exec-plans/active/my-plan.md  # Execute next phase from a plan
/ralph-wiggum-loop docs/exec-plans/active/my-plan.md --all  # Execute ALL remaining phases
```

**Accepts input from any upstream skill:**
- Exec plan from `/create-exec-plan`
- Shaping doc from `/shaping`
- Breadboard from `/breadboarding`
- No path = standalone task

**The loop:**

```
Plan Activation → Context Loading → Impact Assessment → Characterize →
TDD Implementation → Self-Review (3 tries) → Agent Review (3 tries) →
PR Code Review (3 tries) → Summary Report → Retrospective → Handoff → Plan Update
```

**Language detection** is automatic. The skill detects your repo's language from config files and uses the right test runner, linter, and build commands. Makefile targets always take priority.

**Retrospective** runs at the end of every session. Learnings are routed through a promotion ladder:
1. First occurrence → `docs/solutions/`
2. Second occurrence → `CLAUDE.md` rule
3. Third+ → hookify rule or linter

---

#### 2. TDD — `/tdd`

Test-driven development with strict red-green-refactor discipline.

```
/tdd
```

**Key principles:**
- Write ONE test → make it pass → repeat (vertical slicing, not horizontal)
- Tests verify behavior through public interfaces, not implementation details
- Never refactor while RED — get to GREEN first

**The cycle:**
```
RED:   Write a failing test for the next behavior
GREEN: Write minimal code to make it pass
CHECK: All tests pass (new + characterization + existing)
REFACTOR: Clean up while keeping tests green
```

Includes reference docs for mocking, deep modules, interface design, and refactoring.

---

#### 3. Self-Review — `/self-review`

Quality gate to run after writing code, before agent-review.

```
/self-review
```

**7 blocking checks** (all must pass):
1. Architectural linters
2. Tests pass for changed repos
3. New code has tests
4. Style lint
5. TDD compliance (test-first commit sequence)
6. New code coverage >= 80%
7. Characterization test safety net

**4 non-blocking warnings:**
1. Structured logging violations
2. Unlinked TODO/FIXME items
3. Secret detection
4. Dead code

Max 3 iterations. Auto-fixes and re-runs when issues are found.

---

#### 4. Agent Review — `/agent-review`

Architectural review against quality standards. Works on local diffs.

```
/agent-review
```

**Blocking categories:**
- Architectural invariants (domain boundaries, layer direction, no cross-service imports)
- Business logic integrity (data flow, API contracts, schema compatibility, idempotency)
- Test quality (tests exist, assert behavior, cover edge cases, characterization for modified code)

**Warning categories:**
- Documentation completeness
- Code quality (structured logging, duplication, error handling, dead code)

Produces a structured verdict: `APPROVED` or `CHANGES REQUESTED` with specific findings.

---

#### 5. Create Exec Plan — `/create-exec-plan`

Generates phased execution plans from feature descriptions.

```
/create-exec-plan "Add user authentication with JWT"
/create-exec-plan docs/product-specs/my-feature.md
/create-exec-plan docs/design-docs/my-feature-breadboard.md
```

Output goes to `docs/exec-plans/active/` and passes the exec-plan-validator linter.

---

#### 6. Execute Plan Phase — `/execute-plan-phase`

Picks up the next uncompleted phase from a plan and implements it.

```
/execute-plan-phase docs/exec-plans/active/my-plan.md       # Next phase
/execute-plan-phase docs/exec-plans/active/my-plan.md --all  # All remaining phases
```

---

#### 7. Shaping — `/shaping`

Shape Up methodology for collaboratively defining problems and exploring solutions.

```
/shaping
```

Produces a document hierarchy: Big Picture → Shaping doc → Slices → Individual slice plans. Changes ripple in both directions to keep all levels consistent.

---

#### 8. Breadboarding — `/breadboarding`

Maps workflows into affordance tables showing UI and Code affordances with their wiring.

```
/breadboarding
```

Two modes:
- **Map existing system**: Analyze code repos and produce affordance tables
- **Design new system**: Transform shaped parts into concrete affordances

---

#### 9-16. Utility skills

| Skill | Command | Use when |
|-------|---------|----------|
| Planning Task | `/planning-task` | Complex tasks with 3+ deliverables |
| Garbage Collection | `/gc` | Weekly cleanup, after refactoring, before audits |
| Doc Gardening | `/doc-gardening` | After renaming/moving files, after completing plan phases |
| Boot & Validate | `/boot-and-validate` | Testing a service locally with Docker + LocalStack |
| Commit to Sub-Repo | `/commit-to-subrepo` | Committing in monorepos (ensures correct git scope) |
| Query Logs | `/query-logs` | Query local Loki (service must be booted with `--with-observability`) |
| Query Metrics | `/query-metrics` | Query local Prometheus (service must be booted with `--with-observability`) |
| Bootstrap | `/bootstrap-agent-native` | Re-run bootstrap scan from within Claude Code |

---

## Typical workflows

### Workflow 1: New feature (plan-driven)

```
1. /shaping                    ← Define problem + solution
2. /breadboarding              ← Map affordances and slicing
3. /create-exec-plan           ← Generate phased plan
4. /ralph-wiggum-loop plan.md  ← Execute phase by phase
```

### Workflow 2: Quick fix (standalone)

```
1. /ralph-wiggum-loop          ← Full loop without a plan
```

### Workflow 3: TDD only

```
1. /tdd                        ← Red-green-refactor loop
2. /self-review                ← Quality gate
3. /agent-review               ← Architectural review
```

### Workflow 4: Onboard a new repo

```
1. python3 scripts/agent/bootstrap-agent-native.py /path/to/repo
2. Review AGENTS.md, ARCHITECTURE.md, CONTEXT.md files
3. Customize GOLDEN_PRINCIPLES.md for your team
4. Start using skills
```

### Workflow 5: Share setup with your team

```
1. python3 scripts/agent/bootstrap-agent-native.py --export-bundle
2. zip -r bootstrap-agent-native.zip bootstrap-agent-native/
3. Share the zip
4. Teammate: unzip + run the script on their repo
```

---

## Memory — how agents learn across sessions

The package does **not** include a pre-populated `MEMORY.md` because memory is personal and project-specific — it grows from real work, not from a template.

### How it works

Claude Code's auto-memory lives at `~/.claude/projects/<project-path>/memory/MEMORY.md`. It persists across conversations and is auto-loaded at the start of every session.

### What goes in memory

| Category | Examples |
|----------|---------|
| **User preferences** | "Always use TDD", "Never auto-commit", "Prefer bun over npm" |
| **Project context** | Key file paths, framework versions, gotchas |
| **Debugging insights** | Solutions to recurring problems |
| **Workflow preferences** | Token efficiency rules, tool call patterns |

### What does NOT go in memory

- Session-specific context (current task, in-progress work)
- Anything that duplicates CLAUDE.md instructions
- Speculative conclusions from reading a single file

### The learning promotion ladder

The ralph-wiggum-loop retrospective phase routes learnings through a promotion ladder — from informal notes to mechanically enforced rules:

```
First occurrence   → docs/solutions/<category>/<name>.md     (searchable record)
Second occurrence  → CLAUDE.md rule                           (auto-loaded every session)
Third+ occurrence  → hookify rule or linter                   (mechanically enforced)
```

This means the system gets smarter over time: mistakes are caught earlier, patterns are codified, and institutional knowledge compounds across the team.

### Starter template

After bootstrapping, Claude Code will create `MEMORY.md` automatically as you work. If you want to seed it, create `~/.claude/projects/<your-project>/memory/MEMORY.md` with:

```markdown
# Memory Index

## User Preferences
<!-- Added automatically as you work with Claude Code -->

## Project Context
- See ARCHITECTURE.md and repo-manifest.yaml for system landscape
- See docs/GOLDEN_PRINCIPLES.md for quality rules

## Debugging Insights
<!-- Promoted from docs/solutions/ after repeated patterns -->
```

---

## After bootstrapping — what to customize

1. **`AGENTS.md`** — Add project-specific navigation and team conventions
2. **`ARCHITECTURE.md`** — Add data flow diagrams and environment model (the script leaves TODO placeholders)
3. **`GOLDEN_PRINCIPLES.md`** — Adapt starter rules to your team's standards
4. **`CONTEXT.md` files** — Add business purpose, key dependencies, and deployment notes
5. **Skills** — Wire to your actual infrastructure:
   - `self-review` / `agent-review`: your CI pipeline
   - `ralph-wiggum-loop`: your characterization test tags
   - `boot-and-validate`: your health check endpoints
   - `query-logs` / `query-metrics`: your Loki/Prometheus URLs

---

## Portability

The bootstrap script carries its skills in a `bundle/` directory. To update:

```bash
# After modifying skills, refresh the bundle
python3 scripts/agent/bootstrap-agent-native.py --export-bundle

# The bundle now travels with the script
# No global ~/.claude/skills/ setup needed on the target machine
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: yaml` | `pip install pyyaml` (falls back to JSON without it) |
| Services not detected | Ensure each service has a build indicator file (requirements.txt, package.json, etc.) |
| Wrong domain grouping | Script uses directory structure as domains — reorganize dirs or edit generated files |
| `--update` skips a file | File needs `<!-- AUTO-GENERATED BY bootstrap-agent-native -->` markers |
| Skills not found | Check `--skills-from` path, or run `--export-bundle` first |
| Language not detected | Add a config file for the language (e.g., `pyproject.toml` for Python) |

---

## Package contents

```
bootstrap-agent-native/
├── USERGUIDE.md                          ← You are here
├── scripts/
│   └── agent/
│       ├── bootstrap-agent-native.py     ← The bootstrap script
│       ├── USERGUIDE.md                  ← Script-specific guide (legacy)
│       └── tests/
│           └── test_bootstrap_agent_native.py
├── .claude/skills/                       ← Agent-infrastructure skills
│   ├── ralph-wiggum-loop/SKILL.md        ← Full dev loop
│   ├── self-review/SKILL.md              ← Quality gate
│   ├── agent-review/SKILL.md             ← Architectural review
│   ├── create-exec-plan/SKILL.md         ← Plan generation
│   ├── execute-plan-phase/SKILL.md       ← Plan execution
│   ├── bootstrap-agent-native/SKILL.md   ← Re-bootstrap from Claude Code
│   ├── garbage-collection/SKILL.md       ← Dead code + violation scanner
│   ├── doc-gardening/SKILL.md            ← Stale docs fixer
│   ├── boot-and-validate/SKILL.md        ← Service health checker
│   ├── commit-to-subrepo/SKILL.md        ← Monorepo commit helper
│   ├── query-logs/SKILL.md               ← Loki LogQL queries
│   └── query-metrics/SKILL.md            ← Prometheus PromQL queries
└── skills/                               ← Methodology skills
    ├── tdd/                              ← TDD with reference docs
    │   ├── SKILL.md
    │   ├── tests.md
    │   ├── mocking.md
    │   ├── deep-modules.md
    │   ├── interface-design.md
    │   └── refactoring.md
    ├── shaping/SKILL.md                  ← Shape Up methodology
    ├── breadboarding/skill.md            ← Affordance mapping
    ├── breadboard-reflection/skill.md    ← Breadboard quality check
    └── planning-task/SKILL.md            ← Multi-deliverable decomposition
```
