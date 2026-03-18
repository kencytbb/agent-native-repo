---
shaping: true
---

# ANR Self-Evolve — Frame

## Source

> Compared engineering-system repo (which has .ac acceptance criteria, 3 completed
> self-evolution plan cycles, and formal system design) against bootstrap-agent-native
> (ANR). ANR has no acceptance specs for itself, no way to detect drift when skills
> change, and no mechanism for users to report ANR-specific issues back.
>
> "So what is plan to close GAP for ANR - some item I think we need focus: evolve
> itself, workflow automation, test infras"
>
> "but the plugin will use many project in case phase 7 it contribute to specific
> project not generic?"
>
> Key constraint: maintainer doesn't know which repos use the plugin. Feedback must
> be discoverable. User chose .feature (Gherkin) for specs so automation is possible
> later. Most Phase 7 learnings are project-specific (stay in the project via the
> existing promotion ladder). Only ANR-specific feedback should flow back.
>
> "I need to scan the bitbucket to get the feedback like that I can't scan local repo
> because I'm not sure which remote repo use my plugin"

---

## Problem

ANR has no feedback loop for improving itself. When users encounter ANR skill gaps, unclear instructions, or bugs during Phase 7 retrospectives, the learnings stay trapped in their local project. The maintainer has no way to discover which projects use ANR or collect their feedback. Skills can change without any check that they still match their intended behavior. ANR improves only when the maintainer manually notices a problem.

## Outcome

ANR can detect when its skills drift from their specs, users can contribute ANR-specific feedback without extra effort, and the maintainer can collect feedback from across Bitbucket to drive improvements — using ANR's own dev loop to fix itself.
