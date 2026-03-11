---
name: create-exec-plan
description: Create a new exec plan from a feature description or product spec
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash(git *)
---

# Create Exec Plan

Generates a structured execution plan from a feature description, product spec, or brief requirements statement. The output plan follows the standard template and passes the `exec-plan-validator` linter.

## Usage

```
/create-exec-plan <feature description, spec path, or breadboard path>
```

If given a file path, read the spec/description from that file. If given inline text, use it as the feature description.

**Breadboard input**: If the input is a breadboard file (contains `## Slicing` or `### Slice Summary`), skip Steps 2-3 and generate phases directly from the breadboard slices (see Step 3b).

**Note**: `/shaping` and `/breadboarding` are methodology skills — they produce documents but do NOT move files. The file move to `docs/exec-plans/active/` is handled by `/execute-plan-phase` (Step 0) when you start executing. This skill creates the plan content; `/execute-plan-phase` activates it.

## Step 1: Gather Context

1. Read the template: `docs/exec-plans/TEMPLATE.md`
2. Read the architecture: `ARCHITECTURE.md`
3. Read the repo manifest: `repo-manifest.yaml`
4. Read golden principles: `docs/GOLDEN_PRINCIPLES.md`
5. If a product spec path is given, read it from `docs/product-specs/`
6. If a shaping doc is referenced, read it for requirements and decisions
7. If a breadboard is given, read it for slices, affordances, and data stores

## Step 2: Analyze Scope

From the feature description, determine:

- **Affected domains**: Which of the 7 domains (backend-services, regional-services, analytics-pipeline, data-platform, mobile-sdks, infrastructure, observability) are involved?
- **Affected repos**: Which specific sub-repos need changes? (Use `repo-manifest.yaml`)
- **Cross-cutting concerns**: Does this touch CI, docs, linters, or shared config?
- **Dependencies**: Are there external dependencies (APIs, services, infrastructure)?
- **Risk areas**: What could go wrong? What needs extra testing?

## Step 3: Design Phases (from scratch)

Use this step when NO breadboard exists. Break the work into phases following these principles:

1. **Each phase should be independently shippable** — it delivers value even if later phases are never started
2. **Phase 1 is always foundation** — scaffolding, config, infrastructure prerequisites
3. **Later phases build on earlier ones** — no circular dependencies
4. **Each phase has 3-7 deliverables** — too few means the phase is trivial, too many means it should be split
5. **Verification is concrete** — "run this command and see this output", not "verify it works"

Typical phase structure:
```
Phase 1: Foundation (scaffolding, config, infra)
Phase 2: Core Implementation (main logic, handlers, data flow)
Phase 3: Integration (cross-service wiring, end-to-end)
Phase 4: Hardening (edge cases, monitoring, docs)
```

Adjust the number of phases based on scope. Small features may need 2 phases, large ones may need 5+.

## Step 3b: Design Phases (from breadboard slices)

Use this step when a **breadboard with slices** exists. Each vertical slice (V1, V2, ...) becomes one exec plan phase.

For each slice in the breadboard:

1. **Phase name** = Slice name (e.g., "Register + Persist (V1)")
2. **Phase goal** = Slice demo statement
3. **Parts addressed** = Slice parts column
4. **Deliverables** = Translate each Code Affordance (N) and Data Store (S) in the slice into concrete implementation tasks:
   - Data stores → DynamoDB table definitions
   - Service methods (N in P3) → Service class methods
   - Client methods (N in P3 MoEngageClient) → Vendor client methods
   - API routes (N in P2) → FastAPI route handlers
   - External calls (N in P5, P6) → Egress configuration
   - Always include: "Write tests for [slice demo]"
5. **Prerequisites** = Slice dependency graph from breadboard
6. **Verification** = Testable assertions based on UI affordances (response codes)

**Link back to breadboard**: Include `**Breadboard affordances**: U1-U5, N1-N9, S1` in each phase so the agent can trace affordances when implementing.

**Status**: Set to `active` (not `draft`) — breadboard slices are already validated through the shaping process, so the plan is ready to execute immediately.

**Shaping doc link**: Include `**Design**:` pointing to the shaping doc.

**Output location**: When generating from a breadboard, the phases are written directly INTO the breadboard file and the file is moved to `docs/exec-plans/active/<slug>-breadboard.md`. This makes the breadboard the single source of truth — no separate plan document is created. The `/execute-plan-phase` skill discovers it automatically from the active folder.

## Step 4: Generate Plan

**If generating from a breadboard (Step 3b)**: Add plan metadata and phase sections directly into the breadboard file, then move it to `docs/exec-plans/active/<slug>-breadboard.md`. Skip the template below — the breadboard format with phases IS the plan.

**If generating from scratch (Step 3)**: Create the plan file at `docs/exec-plans/active/<slug>.md` using this structure:

```markdown
# Execution Plan: <Title>

- **Status**: draft
- **Owner**: {ask the user or leave as placeholder}
- **Spec**: {link to product spec, or "none"}
- **Design**: {link to design doc, or "none"}
- **Created**: <today's date YYYY-MM-DD>

## Goal

<One paragraph: what this plan achieves when complete.>

---

### Phase 1: <Phase Name>

**Goal**: <What this phase delivers.>

**Deliverables**:
- [ ] <deliverable 1>
- [ ] <deliverable 2>
- [ ] <deliverable 3>

**Verification**:
- [ ] <concrete verification step>

---

### Phase 2: <Phase Name>

...

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| <today> | Created plan from <source> | <why this approach> |

## Open Questions

- [ ] <question 1>
- [ ] <question 2>
```

## Step 5: Validate

Run the exec plan validator to confirm the plan passes all checks:

```bash
python3 scripts/linters/exec-plan-validator.py --plans-dir docs/exec-plans
```

If validation fails, fix the issues and re-run.

## Step 6: Commit

```bash
git add docs/exec-plans/active/<slug>.md
git commit -m "docs(exec-plans): create plan for <feature-name>"
```

## Step 7: Summary

```
============================================================
EXEC PLAN CREATED
============================================================

File: docs/exec-plans/active/<slug>.md
Title: <title>
Status: draft
Phases: <N>
Total deliverables: <count>

Phase breakdown:
  Phase 1: <name> (<N> deliverables)
  Phase 2: <name> (<N> deliverables)
  ...

Validation: PASSED

Next steps:
  1. Review the plan and adjust phases/deliverables as needed
  2. Set the Owner field
  3. Change Status from `draft` to `active` when ready to start
  4. Run `/execute-plan-phase docs/exec-plans/active/<slug>.md` to begin
============================================================
```

## Guidelines

- **Be specific in deliverables**: "Add campaign deduplication handler to growth-sls" not "implement the feature"
- **Include file paths when known**: "Create `src/handlers/dedupe.py` in `backend-services/tc-mx-growth-sls/`"
- **Verification must be runnable**: "Run `make test` in `backend-services/tc-mx-growth-sls/` — all tests pass"
- **Decision log captures the "why"**: Record key architectural choices and their rationale
- **Open questions flag unknowns**: Anything you can't determine from the spec/description goes here
- **Don't over-plan**: If a phase has unclear deliverables, mark them as open questions
