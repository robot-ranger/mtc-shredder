# Coding Conventions

## Core Sections (Required)

### 1) Naming Rules

| Item | Rule | Example | Evidence |
|------|------|---------|----------|
| Files | snake_case, src-layout package | `src/mtc_shredder/__init__.py` | directory listing |
| Functions/methods | snake_case, verb-first for actions | `seed_current`, `run_stream`, `_on_connect` (leading underscore for internal callback) | `src/mtc_shredder/__init__.py:51,58,82,94` |
| Types/classes | PascalCase | `ShredderMqttClient`, `BrokerDisconnected` | `src/mtc_shredder/__init__.py:35,39` |
| Constants/env vars | UPPER_SNAKE_CASE at module scope, sourced via `os.environ.get(NAME, default)` | `AGENT_URL`, `MQTT_BROKER_HOST`, `RECONNECT_DELAY_S` | `src/mtc_shredder/__init__.py:26-32` |

### 2) Formatting and Linting

- Formatter: [TODO] — no formatter config (no `ruff.toml`, `pyproject.toml` `[tool.ruff]`/`[tool.black]` section, or `.flake8` found).
- Linter: [TODO] — none detected.
- Most relevant enforced rules: none enforced by tooling; observed style in the one source file: full type hints on public function signatures (`def publish(self, obs) -> None`, `def run_stream(...) -> int`), module-level docstring explaining protocol semantics, inline comments explaining *why* (not *what*) at non-obvious points.
- Run commands: [TODO] — none defined.

### 3) Import and Module Conventions

- Import grouping/order: standard library first (`json, os, threading, time`), then third-party (`dotenv, paho.mqtt.client as mqtt, requests`), then the specific third-party subpackage (`from pymtconnect import mtconnect_client`, `from pymtconnect.Classes...Condition import Condition`) — stdlib/third-party split matches PEP 8 convention, observed in `src/mtc_shredder/__init__.py:13-22`.
- Alias vs relative import policy: `paho.mqtt.client` is aliased to `mqtt`; otherwise no aliasing. No relative imports (single-module package).
- Public exports/barrel policy: none defined — package has no `__all__`; `main` is the only symbol consumed externally (via the `mtc-shredder` console script pointing at `mtc_shredder:main`, `pyproject.toml:18`).

### 4) Error and Logging Conventions

- Error strategy: a dedicated exception (`BrokerDisconnected`) is raised deliberately at the transport boundary instead of letting paho fail silently (`src/mtc_shredder/__init__.py:35-36,70-79`); this and network-related `requests` exceptions are caught centrally in `main()`'s loop rather than at each call site (`src/mtc_shredder/__init__.py:131-144`).
- Logging style: `print()` with a bracketed component tag prefix, e.g. `"[mqtt] ..."`, `"[shredder] ..."` (`src/mtc_shredder/__init__.py:53,56,59,128,129,135,143`). No logging library, no log levels, no structured fields.
- Sensitive-data redaction: none implemented — `BROKER_PASSWORD` is read from env but never printed; no other sensitive values appear in the one module. [TODO] confirm no future logging change would leak credentials.

### 5) Testing Conventions

- Test file naming/location rule: [TODO] — no test directory or test files exist in the repo.
- Mocking strategy norm: [TODO] — not established.
- Coverage expectation: [TODO] — not established.

### 6) Evidence

- `src/mtc_shredder/__init__.py`
- `pyproject.toml`

## Extended Sections (Optional)

Not applicable — single-file codebase, no observed convention violations to catalog yet.
