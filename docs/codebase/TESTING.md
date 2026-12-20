# Testing Patterns

## Core Sections (Required)

### 1) Test Stack and Commands

- Primary test framework: [TODO] — no test framework dependency present (`pytest`, `unittest` config, etc. not found in `pyproject.toml` or elsewhere).
- Assertion/mocking tools: [TODO] — none present.
- Commands:

```bash
# No test commands exist in this repository.
```

### 2) Test Layout

- Test file placement pattern: [TODO] — no `tests/`, `test_*.py`, or `*_test.py` files found anywhere under the project (excluding the `.venv` and skill-tooling directories, which are not part of this codebase).
- Naming convention: [TODO] — not established.
- Setup files and where they run: [TODO] — none.

### 3) Test Scope Matrix

| Scope | Covered? | Typical target | Notes |
|-------|----------|----------------|-------|
| Unit | No | — | No tests exist for `ShredderMqttClient`, `seed_current`, or `run_stream` |
| Integration | No | — | No tests against a real/mocked MTConnect agent or MQTT broker |
| E2E | No | — | `docker-compose.yml` can run the full stack manually, but there is no automated E2E harness |

### 4) Mocking and Isolation Strategy

- Main mocking approach: [TODO] — not established, no tests to derive a pattern from.
- Isolation guarantees: [TODO]
- Common failure mode in tests: [TODO] — not applicable, no tests exist.

### 5) Coverage and Quality Signals

- Coverage tool + threshold: [TODO] — none configured.
- Current reported coverage: [TODO] — 0% (no tests).
- Known gaps/flaky areas: The entire reconnect/retry state machine in `main()` (`src/mtc_shredder/__init__.py:115-146`) is untested and is the most behaviorally complex part of the codebase — worth prioritizing if tests are added.

### 6) Evidence

- Absence of `tests/` directory (verified via repo-wide `find`)
- `pyproject.toml` (no test dependency group)
- `src/mtc_shredder/__init__.py` (only source file, contains no test code)

## Extended Sections (Optional)

Not applicable — there is no existing test suite to extend documentation for.
