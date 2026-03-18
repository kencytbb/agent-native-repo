"""Shared BDD step definitions for all feature files."""

import json
import os
import re
import stat
import time
from pathlib import Path

import pytest
import yaml
from pytest_bdd import given, when, then, parsers

from conftest import (
    PLUGIN_ROOT, HOOKS_DIR, SKILLS_DIR, COMMANDS_DIR,
    HookRunner, read_review_state, write_review_state,
    create_shaping_doc, create_exec_plan,
)


# ---------------------------------------------------------------------------
# Shared context object passed between steps
# ---------------------------------------------------------------------------

@pytest.fixture
def ctx(tmp_path):
    """Mutable context dict shared across steps in a scenario."""
    (tmp_path / ".claude").mkdir()
    return {
        "work_dir": tmp_path,
        "state_file": tmp_path / ".claude" / "review-state.json",
        "hook_result": None,
        "last_state": None,
    }


def _runner(hook_name: str, ctx: dict) -> HookRunner:
    return HookRunner(HOOKS_DIR / hook_name, ctx["work_dir"])


# ---------------------------------------------------------------------------
# GIVEN steps
# ---------------------------------------------------------------------------

@given("a clean workspace")
def clean_workspace(ctx):
    pass  # ctx fixture already provides tmp_path with .claude/


@given(parsers.parse('the review state has {count:d} code edits'))
def review_state_edits(ctx, count):
    state = read_review_state(ctx["state_file"])
    state["code_edits_since_review"] = count
    write_review_state(ctx["state_file"], state)


@given(parsers.parse('the review state has self_review_passed as {val}'))
def review_state_self(ctx, val):
    state = read_review_state(ctx["state_file"])
    state["self_review_passed"] = val.lower() == "true"
    write_review_state(ctx["state_file"], state)


@given(parsers.parse('the review state has agent_review_passed as {val}'))
def review_state_agent(ctx, val):
    state = read_review_state(ctx["state_file"])
    state["agent_review_passed"] = val.lower() == "true"
    write_review_state(ctx["state_file"], state)


@given("no shaping documents exist")
def no_shaping_docs(ctx):
    pass  # clean workspace has no docs


@given(parsers.parse('a shaping document exists and was modified {minutes:d} minutes ago'))
def shaping_doc_aged(ctx, minutes):
    create_shaping_doc(ctx["work_dir"], age_minutes=minutes)


@given(parsers.parse('a shaping document "{name}" exists'))
def shaping_doc_named(ctx, name):
    create_shaping_doc(ctx["work_dir"], name=name)


@given(parsers.parse('no plan exists in docs/exec-plans/active/'))
def no_active_plan(ctx):
    pass  # clean workspace has no plans


@given(parsers.parse('a plan "{name}" exists in docs/exec-plans/active/ with backlink'))
def active_plan_with_backlink(ctx, name):
    create_exec_plan(ctx["work_dir"], name=name, with_backlink=True)


@given(parsers.parse('a plan "{name}" exists in docs/exec-plans/active/ without backlink'))
def active_plan_without_backlink(ctx, name):
    create_exec_plan(ctx["work_dir"], name=name, with_backlink=False)


@given("the ANR plugin directory")
def anr_plugin_dir(ctx):
    ctx["plugin_root"] = PLUGIN_ROOT


# ---------------------------------------------------------------------------
# WHEN steps
# ---------------------------------------------------------------------------

@when(parsers.parse('the agent edits "{file_path}"'))
def agent_edits(ctx, file_path):
    runner = _runner("review-enforcement.sh", ctx)
    ctx["hook_result"] = runner.run("PostToolUse", "Edit", {"file_path": file_path})


@when(parsers.parse('the agent runs the "{skill_name}" skill'))
def agent_runs_skill(ctx, skill_name):
    # Determine which hook to run based on skill
    shaping_skills = {"shaping", "breadboarding", "breadboard-reflection"}
    plan_skills = {"ralph-wiggum-loop", "execute-plan-phase"}
    review_skills = {"self-review", "agent-review", "ralph-wiggum-loop"}

    results = []

    if skill_name in shaping_skills:
        runner = _runner("shaping-persistence-check.sh", ctx)
        results.append(runner.run("PostToolUse", "Skill", {"skill_name": skill_name}))

    if skill_name in review_skills:
        runner = _runner("review-enforcement.sh", ctx)
        results.append(runner.run("PostToolUse", "Skill", {"skill_name": skill_name}))

    if skill_name in plan_skills:
        runner = _runner("plan-activation-check.sh", ctx)
        results.append(runner.run("PostToolUse", "Skill", {"skill_name": skill_name, "arguments": ""}))

    # Merge outputs
    if results:
        combined_stdout = "\n".join(r.stdout for r in results)
        ctx["hook_result"] = results[0]
        ctx["hook_result"] = type(results[0])(
            args=results[0].args,
            returncode=max(r.returncode for r in results),
            stdout=combined_stdout,
            stderr="\n".join(r.stderr for r in results),
        )


@when(parsers.parse('the agent runs "{skill_name}" with argument "{arg}"'))
def agent_runs_skill_with_arg(ctx, skill_name, arg):
    runner = _runner("plan-activation-check.sh", ctx)
    ctx["hook_result"] = runner.run("PostToolUse", "Skill", {"skill_name": skill_name, "arguments": arg})


@when(parsers.parse('the agent runs "{skill_name}" in standalone mode'))
def agent_runs_skill_standalone(ctx, skill_name):
    runner = _runner("plan-activation-check.sh", ctx)
    ctx["hook_result"] = runner.run("PostToolUse", "Skill", {"skill_name": skill_name, "arguments": ""})


@when(parsers.parse('the agent writes to "{file_path}"'))
def agent_writes_to(ctx, file_path):
    full_path = ctx["work_dir"] / file_path
    runner = _runner("plan-activation-check.sh", ctx)
    ctx["hook_result"] = runner.run("PostToolUse", "Write", {"file_path": str(full_path)})


@when(parsers.parse('the user submits "{message}"'))
def user_submits(ctx, message):
    runner = _runner("shaping-persistence-check.sh", ctx)
    ctx["hook_result"] = runner.run("UserPromptSubmit", "", extra_fields={"message": message})


@when("the session stops")
def session_stops(ctx):
    runner = _runner("review-enforcement.sh", ctx)
    ctx["hook_result"] = runner.run("Stop")


@when(parsers.parse('a plan "{name}" is created in docs/exec-plans/active/ with backlink'))
def create_plan_during_test(ctx, name):
    create_exec_plan(ctx["work_dir"], name=name, with_backlink=True)


# ---------------------------------------------------------------------------
# THEN steps
# ---------------------------------------------------------------------------

@then(parsers.parse('the review state shows {count:d} code edit'))
@then(parsers.parse('the review state shows {count:d} code edits'))
def check_edit_count(ctx, count):
    state = read_review_state(ctx["state_file"])
    assert state["code_edits_since_review"] == count


@then(parsers.parse('the review state shows self_review_passed as {val}'))
def check_self_review(ctx, val):
    state = read_review_state(ctx["state_file"])
    assert state["self_review_passed"] is (val.lower() == "true")


@then(parsers.parse('the review state shows agent_review_passed as {val}'))
def check_agent_review(ctx, val):
    state = read_review_state(ctx["state_file"])
    assert state["agent_review_passed"] is (val.lower() == "true")


@then(parsers.parse('the hook output contains "{text}"'))
def output_contains(ctx, text):
    assert ctx["hook_result"] is not None, "No hook was run"
    assert text in ctx["hook_result"].stdout, (
        f"Expected '{text}' in output, got:\n{ctx['hook_result'].stdout}"
    )


@then(parsers.parse('the hook output does not contain "{text}"'))
def output_not_contains(ctx, text):
    assert ctx["hook_result"] is not None, "No hook was run"
    assert text not in ctx["hook_result"].stdout, (
        f"Did not expect '{text}' in output, but found it:\n{ctx['hook_result'].stdout}"
    )


@then("the hook output is empty")
def output_is_empty(ctx):
    assert ctx["hook_result"] is not None, "No hook was run"
    assert ctx["hook_result"].stdout.strip() == ""


# ---------------------------------------------------------------------------
# Plugin structure THEN steps
# ---------------------------------------------------------------------------

@then(parsers.parse('plugin.json exists with name "{name}"'))
def plugin_json_name(ctx, name):
    data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert data["name"] == name


@then("plugin.json has a valid semver version")
def plugin_json_semver(ctx):
    data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
    parts = data["version"].split(".")
    assert len(parts) == 3 and all(p.isdigit() for p in parts)


@then("plugin.json has a description")
def plugin_json_desc(ctx):
    data = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert data.get("description")


@then("every command path in hooks.json resolves to an existing file")
def hooks_json_paths_exist(ctx):
    data = json.loads((HOOKS_DIR / "hooks.json").read_text())
    for event_name, event_hooks in data["hooks"].items():
        for group in event_hooks:
            for hook in group.get("hooks", []):
                cmd = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT))
                assert Path(cmd).exists(), f"Missing: {hook['command']}"


@then("every hook script has the executable permission bit set")
def hooks_executable(ctx):
    for sh in HOOKS_DIR.glob("*.sh"):
        assert sh.stat().st_mode & stat.S_IXUSR, f"{sh.name} not executable"


@then("every hook script starts with a shebang line")
def hooks_shebang(ctx):
    for sh in HOOKS_DIR.glob("*.sh"):
        assert sh.read_text().startswith("#!/"), f"{sh.name} missing shebang"


@then("every skill directory contains a SKILL.md file")
def skills_have_md(ctx):
    missing = [d.name for d in SKILLS_DIR.iterdir() if d.is_dir() and not (d / "SKILL.md").exists()]
    assert not missing, f"Missing SKILL.md: {missing}"


@then('every SKILL.md has YAML frontmatter with "name" and "description"')
def skills_have_frontmatter(ctx):
    bad = []
    for d in SKILLS_DIR.iterdir():
        if not d.is_dir():
            continue
        sf = d / "SKILL.md"
        if not sf.exists():
            continue
        text = sf.read_text()
        if not text.startswith("---"):
            bad.append(d.name)
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            bad.append(d.name)
            continue
        try:
            fm = yaml.safe_load(parts[1])
            if not fm or "name" not in fm or "description" not in fm:
                bad.append(d.name)
        except yaml.YAMLError:
            bad.append(d.name)
    assert not bad, f"Bad frontmatter: {bad}"


@then("every skill directory name matches its SKILL.md frontmatter name")
def skills_name_match(ctx):
    mismatched = []
    for d in SKILLS_DIR.iterdir():
        if not d.is_dir():
            continue
        sf = d / "SKILL.md"
        if not sf.exists():
            continue
        text = sf.read_text()
        if not text.startswith("---"):
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        try:
            fm = yaml.safe_load(parts[1])
            if fm and fm.get("name") != d.name:
                mismatched.append(f"{d.name} != {fm.get('name')}")
        except yaml.YAMLError:
            pass
    assert not mismatched, f"Mismatched: {mismatched}"


@then("every command .md file maps to an existing skill directory")
def commands_have_skills(ctx):
    alt_names = {"bootstrap": "bootstrap-agent-native", "gc": "garbage-collection"}
    orphaned = []
    for cmd in COMMANDS_DIR.glob("*.md"):
        name = cmd.stem
        if not (SKILLS_DIR / name).exists():
            alt = alt_names.get(name)
            if not alt or not (SKILLS_DIR / alt).exists():
                orphaned.append(cmd.name)
    assert not orphaned, f"Orphaned commands: {orphaned}"


@then("every relative link in SKILL.md files points to an existing file")
def skill_links_resolve(ctx):
    broken = []
    for d in SKILLS_DIR.iterdir():
        if not d.is_dir():
            continue
        sf = d / "SKILL.md"
        if not sf.exists():
            continue
        for match in re.finditer(r'\[.*?\]\(\./(.+?)\)', sf.read_text()):
            ref = d / match.group(1)
            if not ref.exists():
                broken.append(f"{d.name}: {match.group(1)}")
    assert not broken, f"Broken links: {broken}"


@then(parsers.parse('every skill with "user-invocable: true" has a matching command .md'))
def user_invocable_have_commands(ctx):
    alt_names = {"bootstrap-agent-native": "bootstrap", "garbage-collection": "gc"}
    missing = []
    for d in SKILLS_DIR.iterdir():
        if not d.is_dir():
            continue
        sf = d / "SKILL.md"
        if not sf.exists():
            continue
        text = sf.read_text()
        if not text.startswith("---"):
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        try:
            fm = yaml.safe_load(parts[1]) or {}
        except yaml.YAMLError:
            continue
        if fm.get("user-invocable") is True:
            name = fm["name"]
            cmd_name = alt_names.get(name, name)
            if not (COMMANDS_DIR / f"{cmd_name}.md").exists():
                missing.append(name)
    assert not missing, f"Missing commands: {missing}"


@then("every allowed-tools entry references a known Claude Code tool")
def allowed_tools_known(ctx):
    known = {"Read", "Write", "Edit", "Grep", "Glob", "Bash", "Agent",
             "Skill", "AskUserQuestion", "WebFetch", "LSP", "NotebookEdit"}
    bad = []
    for d in SKILLS_DIR.iterdir():
        if not d.is_dir():
            continue
        sf = d / "SKILL.md"
        if not sf.exists():
            continue
        text = sf.read_text()
        if not text.startswith("---"):
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        try:
            fm = yaml.safe_load(parts[1]) or {}
        except yaml.YAMLError:
            continue
        for tool_spec in fm.get("allowed-tools", []):
            base = tool_spec.split("(")[0].strip()
            if base not in known:
                bad.append(f"{d.name}: {tool_spec}")
    assert not bad, f"Unknown tools: {bad}"


@then(parsers.parse('the "{skill}" skill directory contains "{filename}"'))
def skill_has_file(ctx, skill, filename):
    assert (SKILLS_DIR / skill / filename).exists(), f"{skill}/{filename} not found"


@then(parsers.re(r'the "(?P<skill>[^"]+)" SKILL\.md mentions "Check 1" through "Check 7"'))
def skill_has_7_checks(ctx, skill):
    text = (SKILLS_DIR / skill / "SKILL.md").read_text()
    for i in range(1, 8):
        assert f"Check {i}" in text, f"Missing Check {i} in {skill}"


@then(parsers.re(r'the "(?P<skill>[^"]+)" SKILL\.md mentions "(?P<text>[^"]+)"'))
def skill_mentions(ctx, skill, text):
    body = (SKILLS_DIR / skill / "SKILL.md").read_text()
    assert text.lower() in body.lower(), f"'{text}' not found in {skill} SKILL.md"


@then(parsers.re(r'the "(?P<skill>[^"]+)" SKILL\.md contains a section matching "(?P<text>[^"]+)"'))
def skill_has_section(ctx, skill, text):
    body = (SKILLS_DIR / skill / "SKILL.md").read_text()
    pattern = re.compile(r'^#+\s+.*' + re.escape(text), re.MULTILINE | re.IGNORECASE)
    assert pattern.search(body), f"No section matching '{text}' in {skill} SKILL.md"


@then(parsers.re(r'the "(?P<skill>[^"]+)" SKILL\.md has "(?P<first>[^"]+)" before "(?P<second>[^"]+)"'))
def skill_has_order(ctx, skill, first, second):
    body = (SKILLS_DIR / skill / "SKILL.md").read_text().lower()
    pos_first = body.find(first.lower())
    pos_second = body.find(second.lower())
    assert pos_first != -1, f"'{first}' not found in {skill} SKILL.md"
    assert pos_second != -1, f"'{second}' not found in {skill} SKILL.md"
    assert pos_first < pos_second, f"'{first}' (pos {pos_first}) should come before '{second}' (pos {pos_second}) in {skill} SKILL.md"


# ---------------------------------------------------------------------------
# Skill-change nudge hook steps
# ---------------------------------------------------------------------------

@when(parsers.parse('a skill file "{file_path}" is written'))
def skill_file_written(ctx, file_path):
    runner = _runner("skill-change-nudge.sh", ctx)
    ctx["nudge_result"] = runner.run("PostToolUse", "Write", {"file_path": file_path})
    # Also set hook_result so generic output assertions work
    ctx["hook_result"] = ctx["nudge_result"]


@then("the skill-change-nudge output is empty")
def nudge_output_empty(ctx):
    assert ctx["nudge_result"] is not None, "No nudge hook was run"
    assert ctx["nudge_result"].stdout.strip() == "", (
        f"Expected empty nudge output, got:\n{ctx['nudge_result'].stdout}"
    )


# ---------------------------------------------------------------------------
# Script existence checks
# ---------------------------------------------------------------------------

@then(parsers.re(r'the "(?P<skill>[^"]+)" skill has script "(?P<script_path>[^"]+)"'))
def skill_has_script(ctx, skill, script_path):
    full_path = PLUGIN_ROOT / script_path
    assert full_path.exists(), f"Script not found: {script_path} (looked at {full_path})"


# ---------------------------------------------------------------------------
# Pre-commit test gate steps
# ---------------------------------------------------------------------------

@when(parsers.parse('the pre-commit gate checks "{command}" with timeout {timeout:d}'))
def pre_commit_gate_checks_timeout(ctx, command, timeout):
    runner = _runner("pre-commit-test-gate.sh", ctx)
    ctx["precommit_result"] = runner.run(
        "PreToolUse", "Bash", {"command": command},
        env_override={"ANR_TEST_GATE_DRY_RUN": "1"},
        timeout=timeout,
    )
    ctx["hook_result"] = ctx["precommit_result"]


@when(parsers.parse('the pre-commit gate checks "{command}"'))
def pre_commit_gate_checks(ctx, command):
    runner = _runner("pre-commit-test-gate.sh", ctx)
    ctx["precommit_result"] = runner.run(
        "PreToolUse", "Bash", {"command": command},
        env_override={"ANR_TEST_GATE_DRY_RUN": "1"},
    )
    ctx["hook_result"] = ctx["precommit_result"]


@then(parsers.parse('the pre-commit output contains "{text}"'))
def precommit_output_contains(ctx, text):
    assert ctx["precommit_result"] is not None, "No pre-commit hook was run"
    assert text in ctx["precommit_result"].stdout, (
        f"Expected '{text}' in pre-commit output, got:\n{ctx['precommit_result'].stdout}"
    )


@then("the pre-commit output is empty")
def precommit_output_empty(ctx):
    assert ctx["precommit_result"] is not None, "No pre-commit hook was run"
    assert ctx["precommit_result"].stdout.strip() == "", (
        f"Expected empty pre-commit output, got:\n{ctx['precommit_result'].stdout}"
    )


# ---------------------------------------------------------------------------
# Test coverage check steps
# ---------------------------------------------------------------------------

@when(parsers.parse('a plugin file "{file_path}" is changed'))
def plugin_file_changed(ctx, file_path):
    runner = _runner("test-coverage-check.sh", ctx)
    ctx["coverage_result"] = runner.run("PostToolUse", "Write", {"file_path": file_path})
    ctx["hook_result"] = ctx["coverage_result"]


@then(parsers.parse('the coverage output contains "{text}"'))
def coverage_output_contains(ctx, text):
    assert ctx["coverage_result"] is not None, "No coverage hook was run"
    assert text in ctx["coverage_result"].stdout, (
        f"Expected '{text}' in coverage output, got:\n{ctx['coverage_result'].stdout}"
    )


@then("the coverage output is empty")
def coverage_output_empty(ctx):
    assert ctx["coverage_result"] is not None, "No coverage hook was run"
    assert ctx["coverage_result"].stdout.strip() == "", (
        f"Expected empty coverage output, got:\n{ctx['coverage_result'].stdout}"
    )
