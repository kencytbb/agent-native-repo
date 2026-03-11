---
description: "Scan any repo and generate agent-native infrastructure"
argument-hint: "<repo-path> [--dry-run] [--update]"
allowed-tools: ["Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/agent/bootstrap-agent-native.py:*)"]
---

Bootstrap a repository with agent-native infrastructure.

Load and follow the skill instructions from `${CLAUDE_PLUGIN_ROOT}/skills/bootstrap-agent-native/SKILL.md`.

Arguments provided: $ARGUMENTS
