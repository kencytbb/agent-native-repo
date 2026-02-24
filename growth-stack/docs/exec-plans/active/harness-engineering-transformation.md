# Harness Engineering Transformation — Actionable Plan

- **Status**: active
- **Base plan**: `docs/exec-plans/active/harness-engineering-plan.md`
- **Principles**: `docs/guides/harness-engineering-principles.md`
- **Source**: [OpenAI Harness Engineering](https://openai.com/index/harness-engineering/) (Feb 2026)

This document refines the existing draft plan into concrete, executable work. It adds a gap scorecard, identifies blind spots, and sequences work for a single engineer steering agents.

---

## Gap Scorecard: Article vs Current State

Each row maps an article practice to what we have, what's missing, and which phase closes the gap.

| # | Article Practice | We Have | Gap | Severity | Phase |
|---|-----------------|---------|-----|----------|-------|
| 1 | AGENTS.md as ~100-line table of contents | `AGENTS.md` (84 lines, progressive disclosure) | None — strong | -- | done |
| 2 | ARCHITECTURE.md with domain map | `ARCHITECTURE.md` (198 lines, system landscape) | None — strong | -- | done |
| 3 | `docs/` structured knowledge base | Full directory tree with design-docs, exec-plans, specs, refs | Design docs & product specs empty | medium | 1A |
| 4 | Execution plans as first-class artifacts | Exec plan framework exists, this plan + draft | No lifecycle validator, no plan-driven agent workflow | medium | 4 |
| 5 | Tech debt tracker | `tech-debt-tracker.md` with 6 items | Working — keep updating | -- | done |
| 6 | Quality score per domain | `QUALITY_SCORE.md` template exists | All scores are placeholder dashes, no automation | high | 3 |
| 7 | Bitbucket Pipelines CI on every PR | Nothing | No CI at all | **critical** | 1A |
| 8 | Pre-commit hooks | Nothing | No local gatekeeping | **critical** | 1A |
| 9 | Custom architectural linters | Nothing | No dependency-direction or naming enforcement | **critical** | 1B |
| 10 | Lint error messages as remediation instructions | Nothing | Agents get cryptic errors, not corrective guidance | high | 1B |
| 11 | Agent-to-agent review (Ralph Wiggum Loop) | Nothing | Every PR requires human review | **critical** | 2 |
| 12 | Self-review before opening PR | Nothing | No pre-PR quality gate | high | 2 |
| 13 | App bootable per git worktree | No local dev setup | Agents can't run/test the app | high | 3 |
| 14 | Browser automation wired to agent | `.playwright-mcp/` exists | Not wired into agent workflows | medium | 3 |
| 15 | Local observability stack (LogQL, PromQL) | Datadog repos exist (production) | No local ephemeral stack agents can query | high | 3 |
| 16 | LLM-friendly reference docs | Only `moengage-business-events-llms.txt` | Missing 6+ critical vendor docs | medium | 1A |
| 17 | Golden principles encoded as linters | Nothing | Principles are prose, not code | high | 1B |
| 18 | Garbage collection agent (recurring cleanup) | Nothing | No automated drift detection or cleanup | high | 3 |
| 19 | Doc-gardening agent (stale doc detection) | Nothing | No freshness checking | medium | 3 |
| 20 | Repo-root Makefile for orchestration | Nothing | No centralized test/lint/deploy command | high | 1A |
| 21 | Makefiles for all services | 5 of 43 have Makefiles | 38 services have no standardized targets | high | 1A |
| 22 | PR template for agent-authored PRs | Nothing | No structured PR format | medium | 2 |
| 23 | "Boring" tech preference documented | Not explicit | No tech selection principles for agents | low | 1A |
| 24 | Minimal blocking merge gates (block arch, warn style) | No gates at all | Need to implement with right philosophy | high | 1A |
| 25 | Video recording for bug validation | No capability | Agent can't record before/after videos | low | 3 |

**Summary**: 2 items done, 4 critical gaps, 10 high gaps, 7 medium gaps, 2 low gaps.

---

## What the Existing Draft Plan Misses

The draft in `harness-engineering-plan.md` is solid. These additions close the remaining blind spots:

1. **Repo-root Makefile** — The article's team has centralized orchestration. We need `make ci`, `make lint-all`, `make test-all` at the root that delegates to sub-repos.

2. **Makefile generation for all 43 sub-repos** — Only 5 have Makefiles. Agents need a consistent interface (`make test`, `make lint`, `make deploy`) for every service. Agent should generate the remaining 38.

3. **Lint error messages as remediation** — The draft mentions custom linters but doesn't specify the error message format. The article is explicit: error messages should be **instructions**, not descriptions. Example: not "import violation on line 42" but "Import direction violation: `handlers/` cannot import from `models/` directly. Create a function in `services/` that wraps this logic, then import from `services/`."

4. **Block vs warn philosophy** — The draft treats CI as a binary pass/fail. The article's philosophy is nuanced: **block on architectural violations**, **warn on style** (fix in follow-up). This maps to two CI tiers.

5. **Agent-generated CI/tooling** — The plan says "create CI" but doesn't specify that agents should write it. The article's constraint is zero manually-written code. Every script, CI config, and linter should be agent-authored.

6. **`scripts/` directory structure** — The draft references various script paths but doesn't define the top-level layout. Define it once, use it everywhere.

7. **Recurring agent tasks** — The draft mentions daily GC but doesn't define how to trigger it. We need a concrete mechanism (Bitbucket Pipelines scheduled build, or manual `make gc` that agents run).

---

## Revised Phase Plan

### Phase 1A: Foundation — CI + Orchestration (Start Here)

**Goal**: Every PR gets automated checks. Agents have a consistent interface to every service.

**Deliverables (all agent-authored)**:

```
growth-stack/
├── Makefile                              ← NEW: repo-root orchestration
├── bitbucket-pipelines.yml               ← NEW: PR checks (path-filtered) + doc validation
├── .pre-commit-config.yaml               ← NEW: local commit hooks
├── scripts/
│   ├── ci/
│   │   ├── detect-changed-repos.sh       ← NEW: path-based change detection
│   │   └── run-service-checks.sh         ← NEW: lint + test per service
│   └── generate-makefiles.py             ← NEW: generates Makefiles for services that lack them
└── [43 sub-repos each get a Makefile with: test, lint, clean]
```

**Root Makefile targets**:
```makefile
lint-all       # runs lint in every sub-repo
test-all       # runs tests in every sub-repo (parallel where possible)
ci             # what Bitbucket Pipelines runs: lint-all + test-all + doc-validate
doc-validate   # checks docs/ structure, links, frontmatter
changed-repos  # lists sub-repos with changes vs main branch
```

**CI philosophy** (two tiers):
- **Blocking**: architectural linter violations, test failures, broken imports, security checks
- **Non-blocking (warnings)**: style issues (black/isort), doc coverage gaps, file size warnings

**Local CI environment**: host-native, not Docker.

The custom linters and test runners are Python scripts — they run in milliseconds directly on the host. Docker adds 3-10s container startup overhead per run plus 2-4GB background RAM for Docker Desktop on Mac. That cost is unjustified for linters and pytest.

Required tools (one-time install):
```bash
pip3 install black isort pylint pre-commit
```

Python 3.11, make, black, and pytest are already available on the development machine. Docker is reserved for Phase 3 only, where agents need real infrastructure dependencies (LocalStack for DynamoDB, S3, SQS, SNS) that can't be installed natively.

**Important**: CI's value comes from the rules it runs (linters, validators, tests), not from the pipeline infrastructure. The Bitbucket pipeline and `make ci` are just runners. Without rules worth enforcing (Phase 1B), CI is an empty pipeline that passes everything. Phase 1A sets up the runner; Phase 1B fills it with signal.

**Pre-commit hooks** (`.pre-commit-config.yaml`):
- Python: black, isort (formatting only — fast)
- YAML/JSON: syntax validation
- Secrets: detect AWS keys, API tokens (trufflehog or similar)
- File size: warn on files > 500 lines

**Concrete next actions**:
1. [x] Agent creates root `Makefile` with `ci`, `lint-all`, `test-all`, `doc-validate`, `changed-repos`
2. [x] Agent creates `scripts/generate-makefiles.py` and runs it — generated Makefiles for 33 sub-repos (5 already had them, 8 mobile SDK sub-repos deferred). Repo type auto-detected: python-service, python-minimal, json-config, yaml-config, nodejs, stub.
3. [x] Agent creates `scripts/ci/detect-changed-repos.sh` — path-based change detection (bash 3.2 compatible for macOS)
4. [x] Agent creates `scripts/ci/run-service-checks.sh` — runs lint/test/validate per repo type
5. [x] Agent creates `bitbucket-pipelines.yml` with path-filtered pipeline definitions
6. [x] Agent creates `.pre-commit-config.yaml` (black, isort, yaml/json validation, detect-secrets, large file check)
7. [ ] Agent populates missing `docs/references/` files (Segment, Terraform, Serverless Framework, Datadog, DynamoDB, Databricks)

> **Note on PR templates**: Bitbucket Cloud doesn't support PR templates natively like GitHub. Instead, encode the expected PR format in a Claude Code skill (`.claude/skills/open-pr.md`) that agents use when opening PRs via the Bitbucket API. This also applies formatting, labels, and reviewer assignment.

**Resolves**: TD-001 (CI/CD), TD-002 (pre-commit hooks), TD-006 (reference docs)

---

### Phase 1B: Domain-Scoped Linters with Remediation Messages

**Goal**: Structural rules enforced mechanically, scoped per domain. Lint errors teach agents how to fix violations.

**Key insight**: Not every domain needs every linter. The 7 domain folders have fundamentally different content (Python services vs JSON configs vs YAML monitors vs Kotlin SDKs). Linters are organized into 3 tiers.

#### Linter-to-Domain Matrix

| Linter | backend-services | regional-services | analytics-pipeline | data-platform | mobile-sdks | infrastructure | observability | docs/ |
|--------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **doc-structure.py** | | | | | | | | x |
| **naming-conventions.py** | x | x | x | x | x | x | x | |
| **structured-logging.py** | x | x | x | | | | | |
| **dependency-direction.py** | x | x | | | | | | |
| **json-schema-validation.py** | | | | | | x | | |
| **yaml-schema-validation.py** | | | | | | | x | |
| **Standard Python (black, isort, pylint)** | x | x | x | x | | | | |
| **Kotlin (ktlint, detekt)** | | | | | deferred | | | |

#### Tier 1 — Global linters (run at repo root)

```
scripts/linters/
├── doc-structure.py              ← validates docs/ structure, cross-links, frontmatter
├── naming-conventions.py         ← enforces {region}-{team}-{domain}-{function} repo naming
└── README.md                     ← how to add a new linter (for future agents)
```

These run on every PR regardless of which domain changed.

#### Tier 2 — Python domain linters (backend-services, regional-services, analytics-pipeline)

```
scripts/linters/
├── structured-logging.py         ← all log calls use structured format (service, event_type, market)
└── dependency-direction.py       ← validates import direction within Python services
```

These only run when Python service files change. The `dependency-direction.py` linter must handle the **three different Python patterns** discovered in the codebase:
- **Flat pattern**: `resource/` + `macro/` (tc-mx-growth-crs)
- **Src pattern**: `src/handler/` + `src/aws/` + `src/common/` (ph-growth-sls)
- **Module pattern**: `src/handler/` + `src/segment/` + `src/utils/` (tc-mx-growth-segment-sls)

The linter reads a `.lint-config.yaml` in each sub-repo (or falls back to auto-detection) to know which pattern applies.

#### Tier 3 — Config domain linters (infrastructure, observability)

```
scripts/linters/
├── json-config-validation.py     ← validates package-configuration-*.json schema (infrastructure)
└── yaml-config-validation.py     ← validates package.yaml structure (observability/Datadog)
```

These only run when config files in those domains change.

> **Note**: `infrastructure/` contains JSON config files, NOT Terraform `.tf` files. The originally planned `terraform-conventions.py` linter is **not applicable**. Replaced with `json-config-validation.py`.

> **Note**: `mobile-sdks/` (Kotlin/Gradle) is **deferred** — requires ktlint/detekt toolchain setup, separate from the Python ecosystem.

#### Error message format (all tiers)

Every linter error must be a **remediation instruction**, not just a description:

```
# BAD (typical linter output):
ERROR: Import violation in handlers/campaign.py:12

# GOOD (remediation instruction for agent context):
VIOLATION: dependency-direction
  File: backend-services/tc-mx-growth-crs/resource/growth_connector.py:12
  Rule: In flat-pattern repos, resource/ files cannot import from macro/ directly.

  FIX: Extract the shared logic into a utility function.
  1. Check if the needed function already exists in a shared module
  2. If not, create a helper in a common/ or utils/ module within the same repo
  3. Import from that shared module instead

  Pattern: flat (detected from repo structure: resource/ + macro/)
  See: docs/guides/harness-engineering-principles.md#5-enforce-invariants-not-implementations
```

#### How each linter gets validated before going into CI

For each linter, the build process is:

1. **Sample**: read 2-3 repos in the applicable domain to understand real patterns
2. **Fixtures**: create `scripts/linters/tests/fixtures/{linter_name}/` with:
   - `valid/` — code samples that should pass
   - `invalid/` — code samples that should fail (with expected error messages)
3. **Tests**: `scripts/linters/tests/test_{linter_name}.py` — pytest suite against fixtures
4. **Dry run**: run against all applicable sub-repos in report-only mode (exit 0 always)
5. **Triage**: review dry-run output, fix false positives, re-run
6. **Enforce**: wire into `bitbucket-pipelines.yml` as blocking only after dry run is clean

```
scripts/linters/
├── tests/
│   ├── fixtures/
│   │   ├── doc_structure/
│   │   │   ├── valid/          ← docs/ tree that should pass
│   │   │   └── invalid/        ← docs/ tree with missing links, bad frontmatter
│   │   ├── naming_conventions/
│   │   │   ├── valid/
│   │   │   └── invalid/
│   │   ├── structured_logging/
│   │   │   ├── valid/
│   │   │   └── invalid/
│   │   └── dependency_direction/
│   │       ├── valid/
│   │       └── invalid/
│   ├── test_doc_structure.py
│   ├── test_naming_conventions.py
│   ├── test_structured_logging.py
│   └── test_dependency_direction.py
├── doc-structure.py
├── naming-conventions.py
├── structured-logging.py
├── dependency-direction.py
├── json-config-validation.py
├── yaml-config-validation.py
└── README.md
```

**Concrete next actions (ordered by risk, lowest first)**:
1. Agent builds `doc-structure.py` + tests + dry run (structural, no code analysis — safest)
2. Agent builds `naming-conventions.py` + tests + dry run (regex-based — predictable)
3. Agent builds `json-config-validation.py` + `yaml-config-validation.py` + tests (schema checks)
4. Agent builds `structured-logging.py` + tests + dry run (AST grep for log calls — medium complexity)
5. Agent builds `dependency-direction.py` + tests + dry run (AST import graph — highest complexity, handles 3 patterns)
6. After each linter passes dry run: wire into `bitbucket-pipelines.yml`

**Resolves**: TD-003 (architectural linters)

---

### Phase 2: Agent-to-Agent Review Loop

**Goal**: PRs reviewed by agents before human eyes. Most routine PRs can merge without human review.

**Deliverables**:

```
.claude/
├── skills/
│   ├── self-review.md            ← agent runs after writing code, before PR
│   ├── agent-review.md           ← agent reviews another agent's PR
│   ├── open-pr.md                ← agent opens PRs via Bitbucket API (includes PR template formatting)
│   └── ralph-wiggum-loop.md      ← orchestrates: write → self-review → PR → agent-review → iterate → merge
├── hooks/
│   └── pre-pr-check.sh           ← hook that runs self-review automatically
└── settings.local.json           ← permissions for Bitbucket API/CLI operations
```

**The Ralph Wiggum Loop** (concrete workflow):

```
1. Human writes a prompt describing the task
2. Agent implements the change (code + tests + doc updates)
3. Agent runs self-review skill:
   - Runs `make ci` locally
   - Runs architectural linters
   - Checks test coverage for new code
   - Checks doc consistency
   - If issues found → fixes them → re-runs self-review
4. Agent opens PR using Bitbucket API (via open-pr skill)
5. Bitbucket Pipelines runs (Phase 1A checks)
6. Agent-review skill runs on the PR diff:
   - Checks against golden principles
   - Checks architectural invariants
   - Reviews test quality
   - Leaves structured comments
7. If changes requested → original agent addresses feedback → goto 6
8. When agent-reviewer approves:
   - If blocking CI passes → auto-merge (or human click, initially)
   - If non-blocking warnings exist → merge anyway, open follow-up issue
9. Human spot-checks a sample of merged PRs (decreasing over time)
```

**Maturity ladder**:
- **Week 1-2**: Human reviews every PR, agent self-review runs but doesn't block
- **Week 3-4**: Agent review runs, human reviews only if agent flags concerns
- **Week 5+**: Agent review loop is default, human reviews <20% of PRs

**Resolves**: TD-005 (agent-to-agent review)

---

### Phase 3: Agent Legibility + Entropy Management

**Goal**: Agents can boot, observe, and validate the running app. Automated garbage collection maintains quality.

**Deliverables — Agent Legibility**:

```
scripts/dev/
├── boot-service.sh               ← boots a service + LocalStack per worktree
├── teardown-service.sh            ← tears down isolated environment
├── docker-compose.agent.yml       ← LocalStack (DynamoDB, S3, SQS, SNS) + service
└── observability-stack.yml        ← Vector + Loki + Prometheus (ephemeral per worktree)

.claude/skills/
├── boot-and-validate.md           ← skill: boot service, hit endpoints, check health
├── query-logs.md                  ← skill: query local Loki via LogQL
└── query-metrics.md               ← skill: query local Prometheus via PromQL
```

**Deliverables — Entropy Management**:

```
docs/GOLDEN_PRINCIPLES.md          ← mechanical rules (see below)

scripts/gc/
├── scan-golden-principles.py      ← scans for violations
├── update-quality-scores.py       ← audits domains, fills QUALITY_SCORE.md
├── detect-dead-code.py            ← unused imports, orphaned files
├── detect-stale-docs.py           ← docs referencing nonexistent code
└── README.md                      ← how GC works

.claude/skills/
├── garbage-collection.md          ← orchestrates: scan → open cleanup PRs
└── doc-gardening.md               ← scans for stale docs → opens fix PRs

bitbucket-pipelines.yml              ← add scheduled pipeline for weekly GC trigger
```

**Golden Principles** (to encode in `docs/GOLDEN_PRINCIPLES.md`):

1. Shared utilities over hand-rolled helpers — if a pattern appears in 2+ services, extract to shared lib
2. Validate at boundaries, trust internally — parse incoming data at handlers/consumers, internal code trusts typed objects
3. Structured logging always — every log: `service`, `event_type`, `market`, `timestamp`, `correlation_id`
4. No YOLO data access — never hit DynamoDB/S3/API without schema validation on the response
5. Tests mirror code structure — `src/handlers/foo.py` → `tests/handlers/test_foo.py`
6. Config via environment, not code — no hardcoded URLs, keys, or environment-specific values
7. One concern per Lambda — if it does two things, split it
8. Terraform modules are self-contained — each has `variables.tf`, `outputs.tf`, `README.md`

Each golden principle gets a corresponding check in `scripts/gc/scan-golden-principles.py`.

**Resolves**: TD-004 (quality scores)

---

### Phase 4: Plan-Driven Development

**Goal**: Humans write execution plans, agents execute them phase by phase. The full Harness Engineering loop.

**Deliverables**:

```
docs/exec-plans/
└── TEMPLATE.md                    ← standardized plan format

scripts/linters/
└── exec-plan-validator.py         ← validates plan structure and progress tracking

.claude/skills/
├── execute-plan-phase.md          ← agent picks up next uncompleted phase and implements it
└── create-exec-plan.md            ← agent creates a plan from a feature description
```

**Execute-plan-phase skill** (the highest-leverage skill):

```
1. Read the specified exec plan
2. Find the next uncompleted phase
3. Read all linked specs, design docs, references
4. Implement the phase (code + tests + docs)
5. Update the exec plan checklist
6. Open a PR via Ralph Wiggum loop (Phase 2)
7. On merge, move to next phase (or mark plan complete)
```

This is the endgame: a human writes "build feature X" as an exec plan, and agents execute it to completion.

---

## Autonomy Level Tracking

| Level | Name | What It Means | Gate Criteria |
|-------|------|---------------|---------------|
| L0 | Manual | Humans write all code | *current baseline for some work* |
| L1 | Assisted | Agents write code, humans review every PR | CI passes, all PRs human-reviewed |
| L2 | Supervised | Agent self-review + CI, humans spot-check | Agent review running, <50% human review |
| L3 | Autonomous | Agent-to-agent review loop, humans review exceptions | <10% human review, GC agents running |
| L4 | Self-Improving | Agents fix regressions, update docs, run GC unprompted | Agent-initiated PRs > human-initiated |
| L5 | Full Harness | Prompt → plan → implement → review → merge | Humans only write exec plans |

**Current**: L0-L1 (agents write code but no enforcement or review loop)
**Phase 1 complete**: L1
**Phase 2 complete**: L2
**Phase 3 complete**: L3-L4
**Phase 4 complete**: L4-L5

---

## Execution Sequence

```
PHASE 1A: Foundation                      ← IMMEDIATE — unblocks everything
├── Root Makefile
├── Generate Makefiles for 38 services
├── Bitbucket Pipelines CI (path-filtered)
├── Pre-commit hooks
├── Open-PR skill (Bitbucket API + PR template)
└── Reference docs population

PHASE 1B: Architectural Linters           ← NEXT — enforces structure
├── 6 custom linters with remediation messages
├── Wire into CI as blocking checks
└── Linter development guide

PHASE 2: Agent Review Loop                ← THEN — unlocks L2 autonomy
├── Self-review skill
├── Agent-review skill
├── Ralph Wiggum Loop skill
└── Maturity ladder (human → agent review)

PHASE 3: Legibility + Entropy Mgmt       ← PARALLEL — two independent tracks
├── Track A: Boot/observe/validate
│   ├── docker-compose.agent.yml
│   ├── Local observability stack
│   └── Boot-and-validate skill
├── Track B: Garbage collection
│   ├── Golden principles doc
│   ├── GC scanner scripts
│   ├── Quality score automation
│   └── Weekly GC scheduled pipeline

PHASE 4: Plan-Driven Development          ← ENDGAME — full harness
├── Exec plan template + validator
├── Execute-plan-phase skill
└── Create-exec-plan skill
```

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-02-19 | Start with CI + linters (Phase 1) | Without enforcement, all other phases build on sand |
| 2026-02-19 | Claude Code as primary agent | Already in use, good skill/MCP/hook ecosystem |
| 2026-02-19 | Keep 43 sub-repo structure | Restructuring is orthogonal — layer automation on top |
| 2026-02-19 | Phase 3 tracks run in parallel | Legibility and entropy management are independent |
| 2026-02-19 | Golden principles as lint rules | "When documentation falls short, promote the rule into code" |
| 2026-02-21 | Two-tier CI: blocking vs warning | Article philosophy: block architecture violations, warn style. Waiting is expensive. |
| 2026-02-21 | Lint errors as remediation instructions | Article is explicit: error messages inject corrective guidance into agent context |
| 2026-02-21 | All tooling agent-authored | Zero manually-written code constraint — agents write CI, linters, scripts, docs |
| 2026-02-21 | Maturity ladder for review handoff | Don't flip from 100% human review to 0% overnight — ramp down over weeks |
| 2026-02-21 | Defer mobile SDKs (Kotlin/Swift) | Different toolchain — focus on Python/Node.js/Terraform first, add mobile later |
| 2026-02-21 | Bitbucket Pipelines for CI (not GitHub Actions) | Team uses Bitbucket — use `bitbucket-pipelines.yml` with path-filtered steps and scheduled builds |
| 2026-02-21 | PR template via Claude skill, not native template | Bitbucket Cloud lacks native PR templates — encode format in `.claude/skills/open-pr.md` that agents use via Bitbucket REST API |
| 2026-02-21 | Domain-scoped linters (not one-size-fits-all) | Codebase exploration revealed: infrastructure/ has JSON configs not .tf files, observability/ is YAML, mobile-sdks/ is Kotlin. Each domain gets only the linters that apply to it. |
| 2026-02-21 | Drop terraform-conventions.py linter | infrastructure/ repos contain `package-configuration-*.json` config files, not Terraform `.tf` modules. Replace with `json-config-validation.py`. |
| 2026-02-21 | Defer mobile-sdks/ linting | Kotlin/Gradle requires separate toolchain (ktlint, detekt). Focus on Python domains first. |
| 2026-02-21 | dependency-direction.py must handle 3 Python patterns | Services use flat (resource/macro/), src (handler/aws/common/), or module (handler/segment/utils/) patterns. Linter uses per-repo config or auto-detection. |
| 2026-02-21 | Test-driven linter development | Each linter gets fixture dirs (valid/invalid), pytest suite, and a dry-run against real repos before it enters CI as blocking. Prevents false positives. |
| 2026-02-24 | Host-native local CI, not Docker | Linters and pytest are Python scripts that run in milliseconds on the host. Docker adds 3-10s startup + 2-4GB RAM for Docker Desktop on Mac — unjustified for this. Docker reserved for Phase 3 (LocalStack infrastructure dependencies only). |
| 2026-02-24 | CI value comes from rules, not the pipeline | Without linters and tests (Phase 1B), CI is an empty runner that passes everything. Phase 1A sets up the runner; Phase 1B fills it with signal. The pipeline is delivery mechanism, the linters are the value. |

## Open Questions

- [x] ~~GitHub Actions or alternative CI?~~ → **Bitbucket Pipelines** (team already uses Bitbucket)
- [ ] Minimum test coverage threshold? (Suggest: 60% for new code, aspirational 80%)
- [ ] Auto-merge agent-approved PRs or human click? (Start with human click, relax at L3)
- [ ] Slack/Teams notifications for agent PRs? (Useful for spot-checking during L1-L2 transition)
- [ ] Mobile SDK integration timeline? (Defer to post-L3 milestone)
- [ ] Bitbucket API auth for agent PR operations — app password, repository access token, or OAuth consumer? (Suggest: repository access token scoped to PR read/write)
