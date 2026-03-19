# Project Rules

## Testing Discipline (Mandatory)

Any change to this repo **must** have tests written and passing before committing. The only exceptions are:

- `CHANGELOG.md` — version changelog updates
- `plugins/anr/.claude-plugin/plugin.json` — version bumps

Everything else — skills, hooks, scripts, commands, features — requires:

1. **Write or update tests** that cover the change (BDD scenarios in `features/`, unit tests in `test_*.py`, or both)
2. **Run tests and confirm green** before committing
3. The pre-commit test gate (`pre-commit-test-gate.sh`) will block commits if tests fail

### Test locations

| Changed file | Test location |
|---|---|
| `skills/<name>/SKILL.md` | `tests/features/skill_<name>.feature` + `tests/test_skill_behavior.py` |
| `hooks/<name>.sh` | `tests/features/<name>.feature` + BDD step defs |
| `scripts/*.sh` or `scripts/*.py` | `tests/test_<name>.py` |
| `commands/<name>.md` | Covered by `skill_registration.feature` |

### Running tests

```bash
cd plugins/anr/tests
DD_TRACE_ENABLED=0 python3 -m pytest step_defs/ test_skill_behavior.py test_drift_detect.py test_write_feedback.py test_dogfood_fix.py -v -o "addopts=" -p no:ddtrace -p no:ddtrace.pytest_bdd
```
