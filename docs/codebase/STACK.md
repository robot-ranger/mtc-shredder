# Technology Stack

## Core Sections (Required)

### 1) Runtime Summary

| Area | Value | Evidence |
|------|-------|----------|
| Primary language | Python | `pyproject.toml`, `src/mtc_shredder/__init__.py` |
| Runtime + version | Python >= 3.14 (pyproject); devcontainer/`.python-version` pin `3.14` | `pyproject.toml:9`, `.python-version` |
| Package manager | uv (`uv.lock` present, `uv_build` backend) | `uv.lock`, `pyproject.toml:20-22` |
| Module/build system | `uv_build` (PEP 517 backend), single package `mtc_shredder` under `src/` (src-layout) | `pyproject.toml:20-22`, `src/mtc_shredder/__init__.py` |

Note: the standalone `Dockerfile` at the repo root targets `python:3.13-slim` and installs from a `requirements.txt` that does not exist in the repo — see [ASK USER] items in CONCERNS.md.

### 2) Production Frameworks and Dependencies

| Dependency | Version constraint | Role in system | Evidence |
|------------|---------|----------------|----------|
| paho-mqtt | >=2.1.0 | MQTT client used to connect/publish retained messages to the broker | `pyproject.toml:11`, `src/mtc_shredder/__init__.py:19,45` |
| pymtconnect | >=1.0.0 | MTConnect agent client: `probe`, `current`, `stream_sample` against an agent's REST/SHDR endpoints | `pyproject.toml:12`, `src/mtc_shredder/__init__.py:21-22` |
| python-dotenv | >=1.2.3 | Loads `.env` into process environment at startup | `pyproject.toml:13`, `src/mtc_shredder/__init__.py:18,24` |
| requests | >=2.34.2 | HTTP dependency of `pymtconnect`; exceptions from it are also caught directly in the retry loop | `pyproject.toml:14`, `src/mtc_shredder/__init__.py:131-142` |

No web framework, ORM, or auth library is present — this is a single long-running worker process, not a web service.

### 3) Development Toolchain

| Tool | Purpose | Evidence |
|------|---------|----------|
| uv | dependency resolution/lockfile, build backend | `uv.lock`, `pyproject.toml:20-22` |
| [TODO] | No linter/formatter/test-runner config found in repo root (no ruff/black/pytest config detected by scan) | scan output: "No linting or formatting config files found" |

### 4) Key Commands

```bash
uv sync                 # install dependencies from uv.lock
uv run mtc-shredder      # run the console-script entry point (pyproject.toml:17-18)
uv run python -m mtc_shredder  # equivalent, invokes package __main__ path via main()
# No test or lint commands found in the repo.
```

### 5) Environment and Config

- Config sources: `.env` (loaded via `python-dotenv`, not committed — present locally but excluded from docs), `docker-compose.yml` environment block.
- Required/used env vars (all read in `src/mtc_shredder/__init__.py:26-31`, all have defaults so none are strictly required to start):
  - `AGENT_URL` (default `http://demo.mtconnect.org`)
  - `BROKER_HOST` (default `localhost`)
  - `BROKER_PORT` (default `1883`)
  - `BROKER_USERNAME` (default `Admin`)
  - `BROKER_PASSWORD` (default `Admin`)
  - `TOPIC_PREFIX` (default `shredder`)
  - `GENAI_CLAUDE_API_KEY` is present as a key in the local `.env` but is not read anywhere in `src/` — it appears to be consumed by the MonsterMQ broker's GenAI integration instead (see `.devcontainer/monstermq/config.yaml`), not by this Python app.
- Deployment/runtime constraint: process is a single blocking infinite loop (`main()` in `src/mtc_shredder/__init__.py:115-146`); no signal handling, no graceful shutdown path evident.

### 6) Evidence

- `pyproject.toml`
- `uv.lock`
- `src/mtc_shredder/__init__.py`
- `docker-compose.yml`
- `.python-version`

## Extended Sections (Optional)

Not applicable — dependency set is small (4 production deps) and does not warrant a full taxonomy.
