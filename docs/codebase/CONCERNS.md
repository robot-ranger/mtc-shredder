# Codebase Concerns

## Core Sections (Required)

### 1) Top Risks (Prioritized)

| Severity | Concern | Evidence | Impact | Suggested action |
|----------|---------|----------|--------|------------------|
| High | Root `Dockerfile` is stale/broken relative to the actual project layout: it installs from a nonexistent `requirements.txt` and runs `python src/shredder.py`, but the repo has no `requirements.txt` and the real entry module is `src/mtc_shredder/__init__.py` (console script `mtc-shredder`) | `Dockerfile`, `pyproject.toml:17-18`, `src/mtc_shredder/__init__.py` | `docker-compose.yml`'s `shredder` service build would fail as-is | Rewrite `Dockerfile` to use `uv` (already used elsewhere in `.devcontainer/Dockerfile`) and invoke the `mtc-shredder` console script or `python -m mtc_shredder` |
| Medium | No automated tests of any kind | absence of `tests/`; see TESTING.md | Regressions in reconnect/retry logic or topic construction would only surface at runtime | Add unit tests around `run_stream`/`seed_current` sequence handling and `ShredderMqttClient.publish` topic/payload construction |
| Medium | Default broker/db credentials (`Admin`/`Admin`, `postgres`/`postgres`) are hardcoded as fallbacks in compose files and source | `docker-compose.yml`, `src/mtc_shredder/__init__.py:29-30` | Safe for local dev; risky if these composes are ever deployed unmodified | Document that production deployments must override `BROKER_USERNAME`/`BROKER_PASSWORD` and Postgres credentials via env/secrets |
| Low | No structured logging/metrics; all observability is `print()` | `src/mtc_shredder/__init__.py:53,56,59,101,104,107,110,128,135,143` | Harder to operate/debug in production, no alerting hook | Consider Python `logging` module with levels; consider basic publish-count/error metrics |

### 2) Technical Debt

| Debt item | Why it exists | Where | Risk if ignored | Suggested fix |
|-----------|---------------|-------|-----------------|---------------|
| Single-file module holding transport, protocol glue, and orchestration together | Project is very early-stage (one commit, ~150 lines) | `src/mtc_shredder/__init__.py` | Low today; will get harder to navigate/test as features are added | Split into submodules (mqtt client, mtconnect glue, entrypoint) once the file grows further |
| No `.env.example`/`.env.template` documenting required env vars | Not yet created | repo root | New contributors must read source to discover config knobs | Add `.env.example` listing `AGENT_URL`, `BROKER_HOST`, `BROKER_PORT`, `BROKER_USERNAME`, `BROKER_PASSWORD`, `TOPIC_PREFIX` |

### 3) Security Concerns

| Risk | OWASP category | Evidence | Current mitigation | Gap |
|------|--------------------------------|----------|--------------------|-----|
| Hardcoded default credentials for MQTT broker and Postgres | A07:2021 (Identification and Authentication Failures) | `docker-compose.yml`, `src/mtc_shredder/__init__.py:29-30` | Values are overridable via env vars (`${BROKER_USERNAME:-Admin}` etc.) | No enforcement that defaults are changed before any non-local deployment; no secrets manager integration |
| `.env` file exists locally with `GENAI_CLAUDE_API_KEY` | A02:2021 (Cryptographic/secrets exposure, if ever committed) | `.env` present in working tree | Confirmed excluded from version control (`.gitignore:151`, verified via `git check-ignore -v .env`) | None — mitigation confirmed in place |

### 4) Performance and Scaling Concerns

| Concern | Evidence | Current symptom | Scaling risk | Suggested improvement |
|---------|----------|-----------------|-------------|-----------------------|
| Single-threaded synchronous publish path; a slow/blocked broker could stall MTConnect stream consumption | `src/mtc_shredder/__init__.py:94-112` (publish called inline inside the stream loop) | None observed yet (no load testing present) | At high observation rates, backpressure isn't handled — no internal queue/buffer | Consider decoupling consume and publish with a bounded queue if throughput becomes an issue |
| Fixed 5s retry delay, no backoff/jitter | `src/mtc_shredder/__init__.py:32,143-144` | None observed | Repeated rapid reconnect attempts against a genuinely-down broker/agent | Add exponential backoff with a cap if this becomes operationally noisy |

### 5) Fragile/High-Churn Areas

| Area | Why fragile | Churn signal | Safe change strategy |
|------|-------------|-------------|----------------------|
| `main()`'s exception-routing/retry loop | Handles two independent failure domains (MTConnect HTTP/stream errors vs. MQTT/network errors) with subtly different recovery semantics (re-hydrate vs. resume) | Not yet measurable — only one commit in git history | Add tests before modifying; changes here risk silently breaking either the "resume from last seq" or "re-hydrate from /current" path |

Git history is a single "Initial commit" (`git log`), so no genuine high-churn file signal exists yet — this section will become more meaningful after more commits land.

### 6) `[ASK USER]` Questions

1. [ASK USER] Is the root `Dockerfile` intentionally stale/placeholder, or should it be fixed now to match the actual `uv`/`pyproject.toml`-based project layout? (It currently references a nonexistent `src/shredder.py` and `requirements.txt`.)
2. [ASK USER] Are automated tests planned/expected for this project, and if so, what's the priority — given it's a single-commit, very early-stage repo?
3. [ASK USER] Should `GENAI_CLAUDE_API_KEY` / MonsterMQ's GenAI integration be considered in-scope for this app's documentation/integration surface, or is it purely incidental to the MonsterMQ broker's own optional feature (currently commented out in its config)?

### 7) Evidence

- `Dockerfile`, `docker-compose.yml`, `pyproject.toml`
- `src/mtc_shredder/__init__.py`
- `.env` (existence and key names only)
- `git log` output (single commit)

## Extended Sections (Optional)

Not applicable at current project maturity.
