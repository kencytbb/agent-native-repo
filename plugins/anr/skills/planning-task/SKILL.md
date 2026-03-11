---
name: planning-task
description: Use this skill when receiving complex, multi-deliverable tasks — especially planning, architecture design, roadmap creation, or any request with 3+ distinct outputs. Triggers include words like "plan", "architecture", "roadmap", "design", "strategy", or when the user's prompt contains multiple distinct asks mixed together. Also triggers when the user says "plan for me", "create a plan", "build a roadmap", or references sprint planning, MVP scoping, or phased delivery.
---

# Planning Task Skill

## Core Behavior

When receiving a complex task, NEVER start executing immediately. First, decompose the request internally and present a short checkpoint to the user before doing any work.

## Decomposition Process

Analyze the user's prompt and extract ONLY what's present:

1. **Deliverables** — what distinct outputs are being asked for? Give each a short name and filename.
2. **Ambiguous decisions** — anything implied but not explicitly decided. What are you guessing?
3. **Constraints** — any boundaries mentioned (timeline, scope, tools, things to avoid)
4. **Sources** — any URLs, docs, or existing code referenced that should be read first

Not every task will have all four. Only include sections that apply.

## Checkpoint Format

Present your understanding before working. Adapt the format to what's relevant:

**Task with sources + phased delivery + constraints:**
```
📦 Deliverables:
1. Sprint roadmap → sprint-roadmap.md
2. MVP Architecture → architecture-mvp.md

🔍 Assumptions:
- MVP timeline is 4-6 weeks
- Vendor-agnostic via adapter pattern

🚫 Constraints:
- Don't over-research, use provided source

📄 Reading first:
- [url]

Proceed?
```

**Task with no sources, single phase, open-ended:**
```
📦 Deliverables:
1. Migration plan → migration-plan.md
2. Risk assessment → risks.md

🔍 Assumptions:
- Targeting completion within Q1
- Team size is current headcount

Proceed?
```

**Simple task, just needs confirmation:**
```
📦 Deliverable: Cost analysis → cost-analysis.md

🔍 Key assumption: Comparing last 3 months only

Proceed?
```

Rules:
- Keep checkpoint under 15 lines
- Only show sections that have content
- Don't pad with obvious statements
- One round of clarification max — if still unclear after checkpoint, make a reasonable choice and document it as a comment in the output

## If User Says "Just Go" or "Don't Ask"

Skip the checkpoint. Still do the internal decomposition but log assumptions as comments in the first deliverable file instead.

## Deliverable Guidelines

- One file per deliverable when 2+ deliverables exist
- If the task involves phases (MVP/future, current/target), label sections clearly with `[MVP SCOPE]` / `[TARGET STATE]` or `[CURRENT]` / `[FUTURE]` — but only when phases are part of the task
- If the task is single-phase, don't invent phases

## Anti-Patterns

- Don't add deliverables the user didn't ask for
- Don't repeat information across files
- Don't ask more than one round of clarification
- Don't force a structure that doesn't fit the task — adapt to what's actually being asked
- Don't over-research when user says not to
