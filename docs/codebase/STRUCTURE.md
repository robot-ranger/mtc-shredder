# Codebase Structure

## Core Sections (Required)

### 1) Top-Level Map

| Path | Purpose | Evidence |
|------|---------|----------|
| `src/mtc_shredder/__init__.py` | The entire application: MQTT client wrapper + MTConnect stream/retry loop | file contents |
| `pyproject.toml` | Package metadata, dependencies, console-script entry point (`mtc-shredder`) | `pyproject.toml` |
| `uv.lock` | Locked dependency versions for `uv` | `uv.lock` |
| `docker-compose.yml` (root) | Runs `shredder` app + `monstermq` broker together for local/prod-like use | `docker-compose.yml` |
| `Dockerfile` (root) | Container build for the shredder app — **currently broken/stale**, see CONCERNS.md | `Dockerfile` |
| `.devcontainer/` | VS Code devcontainer: Python 3.14 + Postgres + MonsterMQ services for development | `.devcontainer/devcontainer.json`, `.devcontainer/docker-compose.yml` |
| `.devcontainer/monstermq/config.yaml` | Config for the `rocworks/monstermq` MQTT broker/historian used as the message sink | file contents |
| `.devcontainer/db-init/01-create-monster-db.sql` | Creates the `monster` Postgres database MonsterMQ uses for session/retained/config storage | file contents |
| `.claude/`, `.agents/` | Claude Code skill definitions (tooling, not app code) | directory listing |
| `.env` | Local environment overrides (not committed to docs; contains `GENAI_CLAUDE_API_KEY` for MonsterMQ, not the app) | `.env` (name/keys only referenced) |
| `docs/codebase/` | This documentation set | — |

### 2) Entry Points

- Main runtime entry: `main()` in `src/mtc_shredder/__init__.py:115`, exposed as the `mtc-shredder` console script (`pyproject.toml:17-18`) and also runnable via `python -m mtc_shredder` (guarded by `if __name__ == "__main__":` at `src/mtc_shredder/__init__.py:149-150`).
- Secondary entry points: none. No CLI subcommands, no worker/job files.
- How entry is selected: `uv run mtc-shredder` (installed console script) is the intended path per `pyproject.toml`. The root `Dockerfile`'s `CMD ["python", "src/shredder.py"]` points at a file that does not exist in this repo (`src/shredder.py` vs. actual `src/mtc_shredder/__init__.py`) — see CONCERNS.md.

### 3) Module Boundaries

Single-file module; no internal boundaries yet.

| Boundary | What belongs here | What must not be here |
|----------|-------------------|------------------------|
| `src/mtc_shredder/__init__.py` | MQTT publishing (`ShredderMqttClient`), MTConnect polling/streaming glue (`seed_current`, `run_stream`), process entry (`main`) | Currently holds all responsibilities — no separation exists yet between transport, domain logic, and entrypoint |

### 4) Naming and Organization Rules

- File naming pattern: single package `mtc_shredder` (snake_case, matches PyPI/import convention), src-layout (`src/mtc_shredder/`).
- Directory organization pattern: none yet — flat, one file. Too small to have an established pattern.
- Import aliasing or path conventions: standard absolute imports (`import dotenv`, `from pymtconnect import mtconnect_client`); no path aliases or relative imports in use.

### 5) Evidence

- `src/mtc_shredder/__init__.py`
- `pyproject.toml`
- `Dockerfile`
- `docker-compose.yml`

## Extended Sections (Optional)

Not applicable given current single-file size (~150 lines).
