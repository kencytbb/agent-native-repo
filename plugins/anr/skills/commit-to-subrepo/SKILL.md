---
name: commit-to-subrepo
description: "Commit to Sub-Repo — commit changes to the correct git scope (workspace or sub-repo)"
user-invocable: true
allowed-tools:
  - Bash(git *)
  - Bash(scripts/check-git-scope.sh *)
  - Bash(scripts/multi-repo-apply.sh *)
---

# Commit to Sub-Repo

Commit changes to the correct git scope (workspace or sub-repo) within growth-stack.

## When to Use

Use this skill whenever you need to commit changes. It ensures files are committed to the correct git repository — either the workspace git or a sub-repo's own git.

## How It Works

growth-stack has two git scopes:

1. **Workspace git** (`growth-stack/.git`) — tracks Makefile, scripts/, docs/, AGENTS.md, configs
2. **Sub-repo git** (43 repos, each with own `.git`) — each tracks its own service code and has its own Bitbucket remote

Files MUST be committed to the correct scope. Never mix scopes in one commit.

## Workflow

### Step 1: Identify scope for every changed file

Run the scope checker on each file you changed:

```bash
scripts/check-git-scope.sh <file-path>
```

Output will be either `workspace` or `subrepo:<domain>/<repo-name>`.

Or list all repos with uncommitted changes:

```bash
scripts/check-git-scope.sh --list-dirty
```

### Step 2: Group changes by scope

Group all changed files by their git scope. Each scope gets its own branch + commit + push.

### Step 3: Commit to each scope separately

**For workspace files:**

```bash
cd /path/to/growth-stack
git checkout -b feat/{ticket}-{short-desc}
git add <workspace-files>
git commit -m "feat: description of workspace change"
```

**For sub-repo files:**

```bash
cd /path/to/growth-stack/<domain>/<sub-repo>/
git checkout -b feat/{ticket}-{short-desc}
git add <files>
git commit -m "feat: description of change"
git push origin feat/{ticket}-{short-desc}
```

### Step 4: For cross-cutting tasks (multiple sub-repos)

If a task touches many sub-repos with the same type of change, use the multi-repo script:

```bash
scripts/multi-repo-apply.sh --branch feat/{ticket}-{desc} --repos "<domain>/<repo1> <domain>/<repo2> ..."
```

## Branch Naming Convention

Use the same branch name across all affected sub-repos for a single task:

```
feat/{ticket}-{short-desc}     — new feature
fix/{ticket}-{short-desc}      — bug fix
chore/{ticket}-{short-desc}    — maintenance
```

Examples:
- `feat/DATA-1234-structured-logging`
- `fix/DATA-5678-missing-market-field`

## Rules

1. **Never commit from growth-stack/ root if changes are in sub-repos** — cd into each sub-repo
2. **Never `git add -A` or `git add .` from growth-stack/ root** — this would add gitlinks
3. **One commit per scope** — if a task touches workspace + 2 sub-repos, that's 3 commits
4. **Same branch name across related repos** — makes cross-repo tasks traceable
5. **Always push sub-repo branches** — they have Bitbucket remotes; workspace may not
