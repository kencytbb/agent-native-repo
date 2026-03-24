# Changelog

All notable changes to the ANR (Agent-Native Repo) plugin are documented here.

This project follows [Semantic Versioning](https://semver.org/). The version is tracked in `plugins/anr/.claude-plugin/plugin.json`.

## How to upgrade

Re-run the install command in Claude Code:

```
/plugin install anr
```

This pulls the latest version from the marketplace repository.

---

## [1.6.6] - 2026-03-24

### Changed

- **Mermaid diagrams now mandatory** in breadboarding and shaping skills — every breadboard and every slice must include a Mermaid diagram, even for backend-only shapes with no UI affordances.

### Added

- **Breadboarding BDD tests** (`skill_breadboarding.feature`) — 5 scenarios covering mandatory Mermaid output for breadboards and slices.
- **Shaping BDD tests** — 2 new scenarios verifying mandatory Mermaid and per-slice diagram requirements.

---

## [1.6.4] - 2026-03-20

### Added

- **Domain boundary linter** (`lint-domain-boundary.py`) — mechanically validates imports don't cross defined domain boundaries in `.lint-config.yaml`. Supports Python and JS/TS imports. Agent-friendly VIOLATION/RULE/FIX error output.
- **Cross-service import linter** (`lint-cross-service-import.py`) — detects imports crossing sub-repo/service boundaries. Supports `shared: true` exemption for shared libraries.
- **Agent-friendly error formatter** (`format_agent_error.py`) — shared module producing standardized VIOLATION/RULE/FIX output across all linters, designed for agent context injection.
- **`make lint-arch`** — new Makefile target that runs all architectural linters (domain-boundary + cross-service). Wired into self-review Check 1.
- **Drift patrol script** (`drift-patrol.sh`) — background drift scanner that runs GC + self-evolve, collects violations, filters by severity, and optionally creates Bitbucket PRs. Supports `--dry-run` mode.
- **Bitbucket Pipeline template** (`templates/bitbucket-pipelines-drift.yml`) — weekly scheduled pipeline for automated drift scanning via drift-patrol.sh.
- **Golden principles enforcement shaping docs** — full shaping session (R0-R7, 3 shapes, fit check, breadboard with 2 closed loops: The Wall + The Sweeper) at `docs/design-docs/golden-principles-enforcement/`

---

## [1.6.3] - 2026-03-19

### Added

- **Multi-repo git scope check in RWL Phase 4** — runs `check-git-scope.sh --list-dirty` before committing, enforces per-sub-repo commit sequences
- **Cross-repo review strategy in RWL Phase 5** — reviews run per sub-repo independently; passing repos proceed without waiting for failing ones
- **Repo Mapping in shaping** — after slicing, maps N-affordances to sub-repos via `repo-manifest.yaml`; adds Repos column to slice summary table
- **Multi-repo awareness in execute-plan-phase** — Step 3b creates feature branches via `multi-repo-apply.sh`; Step 4 commits per git scope
- **Workflow diagram v2** — updated HTML infographic at `docs/anr-workflow-v2.html` reflecting v1.6.2 state (23 skills, 8 hooks, 2 QA agents)

---

## [1.6.2] - 2026-03-19

### Added

- **Auto-generated test cases** in shaping skill — agent derives test cases from breadboard affordances, wiring, and requirements after slicing
  - Detects scenario type from breadboard: BE only, BE+FE, FE only
  - 13 test types: API, Unit, Integration, Contract, UI, Navigation, Accessibility, Regression, Backward compat, E2E, Edge case, Data integrity, Performance
  - Platform-agnostic FE (Web, Mobile, Desktop)
  - Methodology-neutral test specifications (not BDD, not TDD)
  - Optional — user can skip test case generation
- **RWL Step D** — loads shaping test case tables from slice docs and routes to phases
  - Regression/backward compat → Phase 1 as scope guides
  - New behavior tests → Phase 2 as acceptance criteria
  - E2E/accessibility/performance → Phase 3 quality gate
- **RWL Phase 2.5: Shaping Test Coverage Check** — mandatory when shaping test cases exist, produces coverage table mapping every shaping TC to real test(s), flags gaps before Phase 3

---

## [1.6.1] - 2026-03-18

### Added

- **`--latest-code` flag** for bootstrap skill (`/anr:bootstrap --latest-code`) — sync all repos to latest `master` before any work
  - Auto-detects repo structure: monorepo (with sub-repos), single repo, flat repo
  - Uses `repo-manifest.yaml` when available for accurate repo discovery (`own_git: true` entries)
  - Falls back to `.git` directory scanning when no manifest exists
  - Stashes uncommitted changes before switching branches (nothing is lost)
  - Shows repo count upfront with `[N/M]` progress indicators
  - Handles repos without remote origin gracefully (skips pull)
  - Supports `--dry-run`, `--repo <path>` for single sub-repo sync
- **`sync-latest.sh`** script (`scripts/sync-latest.sh`) — reusable shell script powering the `--latest-code` flag
- **30 integration tests** (`tests/test_sync_latest.py`) — repo type detection, stash behavior, branch switching, monorepo sync, manifest discovery, dry-run, summary output, script properties
- **6 BDD scenarios** (`tests/features/skill_sync_latest.feature`) — SKILL.md documentation, script existence

### Changed

- **Sequential Execution key principle** added to ralph-wiggum-loop — phases must execute in strict order (0 → 0.5 → 1 → ... → 8), never skip unless the phase itself defines a skip condition

---

## [1.6.0] - 2026-03-18

### Added

- **Self-evolve skill** (`/anr:self-evolve`) — feedback loop where plugin users contribute learnings back to the ANR source repo
  - **Drift detection script** (`scripts/self-evolve/drift-detect.py`) — runs .feature specs, checks skill coverage, detects SKILL.md section drift; supports `--json` for machine-readable output
  - **Feedback writer script** (`scripts/self-evolve/write-feedback.py`) — creates `.anr/feedback/<date>-<skill>-<slug>.md` with YAML frontmatter (type, skill, project, date, plugin-version); auto-manages `.gitignore`
  - **Dogfood fix script** (`scripts/self-evolve/dogfood-fix.py`) — analyzes drift-detect output and generates step-by-step fix plans using ANR's own dev loop
- **Phase 7b — ANR Feedback Auto-Detect** in ralph-wiggum-loop — detects ANR-specific issues during retrospective (skill errors, user corrections, missing capabilities) and routes them as feedback
  - Path A: Jira ticket creation via Atlassian MCP (when available)
  - Path B: Local `.anr/feedback/` file fallback
- **Pre-commit test gate hook** (`pre-commit-test-gate.sh`) — `PreToolUse` hook on Bash that intercepts `git commit`, runs full plugin test suite, and blocks commit if any tests fail
- **Test coverage check hook** (`test-coverage-check.sh`) — `PostToolUse` hook on Write/Edit that warns when changed plugin files lack corresponding test specs
  - `skills/<name>/SKILL.md` → `tests/features/skill_<name>.feature`
  - `hooks/<name>.sh` → feature file mentioning the hook
  - `scripts/self-evolve/*.py` → `tests/test_<name>.py`
- **Skill-change nudge hook** (`skill-change-nudge.sh`) — reminds to run `/anr:self-evolve` after editing skill files
- **31 new unit/integration tests** for self-evolve scripts (drift-detect: 13, write-feedback: 10, dogfood-fix: 8)
- **57 new BDD scenarios** across 12 feature files covering self-evolve, Phase 7b feedback/Jira, skill-change nudge, pre-commit gate, and test coverage check
- Total test count: **188 tests passing**

---

## [1.5.0] - 2026-03-17

### Added

- **Plugin acceptance test suite** — 175 regression tests across 3 layers ensuring plugin changes don't break existing behavior
  - **Unit tests** (65 tests): hook scripts exercised via subprocess with controlled JSON stdin — review-enforcement (34), shaping-persistence (18), plan-activation (13)
  - **Structural validation** (39 tests): plugin.json, hooks.json, SKILL.md frontmatter, command-to-skill mapping, reference link resolution, agent file integrity
  - **Skill behavior simulation** (25 tests): TDD, self-review, agent-review, shaping, breadboarding, ralph-wiggum-loop, bootstrap, create-exec-plan — validates phases, references, tool allowlists
  - **BDD feature tests** (46 scenarios): Gherkin `.feature` files with pytest-bdd step definitions covering full lifecycle workflows
- **Test automation** — three levels of automatic test invocation
  - `Makefile` with targets: `test`, `test-unit`, `test-bdd`, `test-hooks`, `test-quick`, `test-structure`, `test-report`, `install-test-deps`
  - Git pre-commit hook (`pre-commit-test.sh`) — runs quick tests when plugin files are staged, blocks commit on failure
  - Claude Code hook (`plugin-test-guard.sh`) — runs structural tests after Write/Edit to plugin source files
- **HTML + JUnit XML test reports** — generated at `plugins/anr/tests/reports/`
- **Missing command files** for `android-sim`, `android-sim-setup`, `iphone-sim`, `iphone-sim-setup` skills

### Fixed

- `commit-to-subrepo/SKILL.md` missing YAML frontmatter — added name, description, user-invocable, allowed-tools
- `breadboard-reflection/SKILL.md` missing YAML frontmatter — added name, description, user-invocable, allowed-tools
- `execute-plan-phase/SKILL.md` broken `./v1-plan.md` reference in example table — removed `./` prefix

---

## [1.4.0] - 2026-03-16

### Added

- **Bug Hunt skill** (`/anr:bug-hunt`) — adversarial bug finding using 3 isolated AI agents that challenge each other's conclusions for high-fidelity results
  - **Hunter agent**: scans the codebase and reports all potential bugs, scored by severity (+1/+5/+10 for low/medium/critical)
  - **Skeptic agent**: rigorously challenges each finding with a 2x penalty for wrongly dismissing real bugs, creating calibrated caution
  - **Referee agent**: independently reads the code and makes final verdicts with symmetric scoring, producing a verified bug report
  - Each agent runs in complete context isolation to prevent anchoring bias
  - Supports scanning entire projects, specific directories, or individual files (`/anr:bug-hunt [path]`)
  - Outputs a structured report: confirmed bugs table sorted by severity, low-confidence items for manual review, and dismissed bugs for transparency
- **Phase B.5 — Folder reorganization** — after classification, the bootstrap script now physically moves flat service folders into their domain group folders for a uniform nested structure
  - All services get moved, including single-service domains, for consistent layout
  - Re-scans after moving so Phase C generates files with correct paths
  - Works with both full bootstrap and `--scan-new` (new services are moved into their classified domain before nav files are updated)
  - Respects `--dry-run` (prints what would move without touching disk)
  - Skips moves where the target folder already exists

### Changed

- `_group_flat_services()` no longer falls back to flat "services" bucket when every group has a single service — enables uniform domain nesting even for 1:1 groups
- `run()` inserts reorganization phase between classification (Phase B) and generation (Phase C), with automatic re-scan after moves

---

## [1.3.0] - 2026-03-13

### Added

- **Incremental scan** (`--scan-new`) — detect new sub-repos checked out into an existing workspace, classify them into the correct domain, and update nav files without re-bootstrapping everything
  - Reads existing `repo-manifest.yaml` to determine known services
  - Diffs fresh scan against manifest to identify new services only
  - New services are classified into the correct domain using `.domain-hints.yaml` or naming conventions
  - Regenerates `repo-manifest.yaml`, `AGENTS.md`, `ARCHITECTURE.md` with the full domain map
  - Generates `CONTEXT.md` only for new services
  - Skips skills, GOLDEN_PRINCIPLES.md, QUALITY_SCORE.md unless new languages are detected
  - Falls back to full bootstrap if no existing manifest is found
- **Auto-resolve bootstrap root** — running `/anr:bootstrap` from any subdirectory now walks up to find the workspace root (where `repo-manifest.yaml` or `.git` lives)
- `_load_existing_manifest()`, `_diff_services()`, `_resolve_bootstrap_root()` functions
- 15 new tests: manifest loading, service diffing, root resolution, and full integration tests for `--scan-new`

### Changed

- `run()` accepts new `scan_new` parameter; resolves repo path via `_resolve_bootstrap_root()` instead of bare `.resolve()`
- Manifest is always overwritten (not subject to `--update` marker logic) to ensure new services appear immediately

---

## [1.2.0] - 2026-03-13

### Added

- **Visual QA phase in ralph-wiggum-loop** (Phase 3.5) — automatically builds, launches, and verifies mobile apps in the iOS Simulator or Android Emulator as part of the dev loop
  - **4-gate smart skip**: Gate 0 (--all mode defers to last slice), Gate 1 (mobile project?), Gate 2 (UI files in git diff?), Gate 3 (U-prefixed affordances + demo criteria in shaping doc?)
  - Reads shaping/breadboarding structured output: `U`-prefixed affordances, demo statements, test case `Covers` column wiring
  - `--all` mode: defers Visual QA to the final slice, then runs one comprehensive pass across all demos (saves ~70% tokens vs per-slice QA)
  - Single slice mode: full check on current slice + smoke check on prior completed slices
  - Invokes `/iphone-sim-setup` or `/android-sim-setup` on first run to add missing accessibility metadata
  - Uses `/iphone-sim` or `/android-sim` to navigate, interact, screenshot, and verify each criterion
  - Max 2 fix-and-retry iterations before proceeding with warnings
- **iPhone Simulator skills** (`/iphone-sim`, `/iphone-sim-setup`) — interact with iOS Simulator via idb and accessibility tree; scan SwiftUI for missing accessibility modifiers
- **Android Emulator skills** (`/android-sim`, `/android-sim-setup`) — interact with Android Emulator via adb and uiautomator; scan Compose/XML for missing testTag and contentDescription
- Phase 6 summary report now includes `--- VISUAL QA (Phase 3.5) ---` section

## [1.1.0] - 2026-03-13

### Added

- **Domain hints system** (`.domain-hints.yaml`) — configuration-driven domain classification that captures semantic boundaries naming convention alone can't infer (e.g. `bank-payment` → Funding, `activation` → Account)
- Auto-generates a draft `.domain-hints.yaml` on first bootstrap run, with infrastructure keyword detection and compass.yml metadata enrichment
- Dash-boundary matching for hint prefixes — prefix-agnostic, longest-prefix-wins, works across product lines
- `_apply_domain_hints()`, `_load_domain_hints()`, `_scan_compass_metadata()`, `_auto_generate_domain_hints()`, `generate_domain_hints_file()`, `_classify_flat_services()` functions
- 19 new tests covering domain hints loading, application, cross-prefix domains, infrastructure detection, compass.yml enrichment, and full investment repo simulation (80+ services, 7 domains)
- Shaping skill: output directory convention and test case improvements

### Changed

- `discover_services()` now loads `.domain-hints.yaml` when present and uses it instead of naming convention heuristic
- Bootstrap `run()` generates a domain hints draft when the file doesn't exist yet
- SKILL.md updated with domain hints documentation for both plugin and project copies

## [1.0.0] - 2026-03-10

### Added

- Initial release of ANR plugin
- Bootstrap scanner: auto-generates AGENTS.md, ARCHITECTURE.md, CONTEXT.md, repo-manifest.yaml, GOLDEN_PRINCIPLES.md, QUALITY_SCORE.md
- 17 structured workflows: ralph-wiggum-loop, tdd, shaping, breadboarding, self-review, agent-review, create-exec-plan, execute-plan-phase, garbage-collection, doc-gardening, boot-and-validate, commit-to-subrepo, query-logs, query-metrics, breadboard-reflection, planning-task
- 3 enforcement hooks: shaping persistence, plan activation, review ordering
- Naming convention grouping for flat monorepos (prefix detection, suffix discovery, hierarchical merging)
- Nested domain detection, Maven/Gradle multi-module support, hybrid merge
- 11 language / 9 framework detection
- Portable bundle export (`--export-bundle`)
- Skills sourcing priority: `--skills-from` > bundle > project > global > generated stubs
- Marketplace installation via `/plugin marketplace add` + `/plugin install anr`
