# Agent Native Repo — Claude Code Plugin Marketplace

A marketplace containing plugins for making repositories agent-native.

## Installation

### Step 1: Add the Marketplace

```
/plugin marketplace add git@bitbucket.org:tymerepos/agent-native-system.git
```

You should see: `Successfully added marketplace: agent-native-marketplace`

### Step 2: Install the Plugin

```
/plugin install anr
```

### Upgrading

Re-run the install command to pull the latest version:

```
/plugin install anr
```

See [CHANGELOG.md](./CHANGELOG.md) for release history.

## Plugins

| Plugin | Description |
|--------|-------------|
| [anr](./plugins/anr/) | Make any repository agent-native in minutes — bootstrap scanning, structured dev workflows (TDD, shaping, breadboarding), quality gates, and plan-driven execution |

## What is ANR?

ANR (Agent-Native Repo) gives your AI coding agent:

1. **A bootstrap scanner** that auto-generates navigation files (AGENTS.md, ARCHITECTURE.md, CONTEXT.md, manifest)
2. **17 structured workflows** — from shaping features to handing off PR-ready branches
3. **Enforcement hooks** — shaping persistence, plan activation, review gate ordering

After install, type `/anr:` to see all available commands.

See [plugins/anr/README.md](./plugins/anr/README.md) for full documentation.
