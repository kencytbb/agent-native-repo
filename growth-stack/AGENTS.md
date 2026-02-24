# Growth Stack - Agent Guide

> This file is the **table of contents**. Do NOT put all context here.
> Read the specific doc you need from `docs/` or `ARCHITECTURE.md`.
> See `docs/guides/harness-engineering-principles.md` for agent-first operating philosophy.

## Workspace Layout

```
growth-stack/
├── AGENTS.md              ← You are here (map only)
├── ARCHITECTURE.md        ← System landscape, domain map, data flows
├── docs/                  ← Deep knowledge base (progressive disclosure)
│   ├── design-docs/       ← Architectural decisions (indexed)
│   ├── exec-plans/        ← Active plans, completed plans, tech debt
│   ├── product-specs/     ← Feature specifications
│   ├── references/        ← LLM-friendly vendor/framework docs
│   ├── guides/            ← Operating principles and process guides
│   └── QUALITY_SCORE.md   ← Per-domain quality grades
│
├── backend-services/      ← Core serverless + ECS services (9 repos)
├── regional-services/     ← Region-specific deployments: PH, TB, TC (5 repos)
├── analytics-pipeline/    ← Segment analytics + tracking plans (4 repos)
├── data-platform/         ← Databricks notebooks, DynamoDB lib (3 repos)
├── mobile-sdks/           ← Android, iOS, KMP client libraries (8 repos)
├── infrastructure/        ← IaC: Terraform, resource groups (11 repos)
└── observability/         ← Datadog monitors + dashboards (3 repos)
```

## Sub-Repo Inventory

**Read `repo-manifest.yaml` instead of scanning directories.** It lists every sub-repo with its type, source/test directories, Makefile targets, and deploy method. Re-generate with `python3 scripts/generate-repo-manifest.py` when repos change.

## Quick Navigation

| If you need to...                          | Start here                                         |
|--------------------------------------------|-----------------------------------------------------|
| Understand the system landscape            | `ARCHITECTURE.md`                                   |
| Know every sub-repo's type and structure   | `repo-manifest.yaml`                                |
| Understand agent-first principles          | `docs/guides/harness-engineering-principles.md`     |
| See the transformation roadmap             | `docs/exec-plans/active/harness-engineering-plan.md`|
| Check domain quality grades                | `docs/QUALITY_SCORE.md`                             |
| See known technical debt                   | `docs/exec-plans/tech-debt-tracker.md`              |
| Read design decisions                      | `docs/design-docs/index.md`                         |
| Read product specifications                | `docs/product-specs/index.md`                       |
| Find vendor/framework reference docs       | `docs/references/index.md`                          |
| Find a backend service                     | `backend-services/`                                 |
| Work on Segment analytics pipeline         | `analytics-pipeline/`                               |
| Modify mobile SDK (Android/iOS/KMP)        | `mobile-sdks/{platform}/`                           |
| Change infrastructure/Terraform            | `infrastructure/`                                   |
| Update Datadog monitors                    | `observability/`                                    |
| Deploy region-specific service (PH/TB/TC)  | `regional-services/`                                |
| Work on Databricks notebooks               | `data-platform/tc-mx-growth-dbc-master/`            |

## Repo Naming Convention

All repos follow the pattern: `{region}-{team}-{domain}-{function}`

- **tc-mx** = TymeCentral platform (shared across markets)
- **ph** = Philippines (GoTyme PH)
- **tb** = TymeBank (South Africa)
- **tc** = TymeCentral (legacy/standalone)
- **sls** = Serverless (AWS Lambda)
- **svc** = ECS/Container service
- **infra** = Terraform IaC
- **rgp** = Resource Group Provisioning
- **crs** = Campaign Rule Service
- **rsc** = Remote Segment Config
- **dbc** = Databricks

## Key Constraints

- All backend services deploy via **Serverless Framework** or **ECS**
- Infrastructure managed with **Terraform** (via toolkit-config.yaml / compass.yml)
- Multi-environment: dev, tst, stg, prd (per region)
- Analytics pipeline: Mobile SDK → Segment → Firehose → Databricks
- Engagement pipeline: Backend → MoEngage → Notification Center → Push/Email

## How Agents Work in This Repo

1. Start with `ARCHITECTURE.md` for the big picture
2. Pick the domain directory that matches your task
3. Each sub-repo has its own `README.md` for repo-specific context
4. Check `docs/` for cross-cutting decisions, plans, and specs
5. Before opening a PR, run linters and tests for affected services
6. When creating new design decisions, add them to `docs/design-docs/` and update the index
7. When discovering tech debt, add an entry to `docs/exec-plans/tech-debt-tracker.md`
8. Keep `docs/QUALITY_SCORE.md` current when auditing domains
