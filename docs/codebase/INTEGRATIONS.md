# External Integrations

## Core Sections (Required)

### 1) Integration Inventory

| System | Type | Purpose | Auth model | Criticality | Evidence |
|--------|------|---------|------------|-------------|----------|
| MTConnect agent (`AGENT_URL`, default `http://demo.mtconnect.org`) | HTTP/REST + long-poll streaming API | Source of machine-tool observation data (samples, events, conditions) via `probe`/`current`/`stream_sample` | None observed (public demo agent by default; no auth headers set in `pymtconnect` calls) | High — sole data source | `src/mtc_shredder/__init__.py:21-22,88-91,98-112` |
| MonsterMQ (MQTT broker, `BROKER_HOST`/`BROKER_PORT`) | MQTT broker (also acts as tag historian) | Sink for shredded observations, published as retained messages | Username/password (`BROKER_USERNAME`/`BROKER_PASSWORD`, default `Admin`/`Admin`) via `client.username_pw_set` | High — sole data sink | `src/mtc_shredder/__init__.py:27-30,46-47`, `docker-compose.yml` |
| PostgreSQL (`db` service) | Database | Backing store for MonsterMQ's session/retained/config state (`SessionStoreType/RetainedStoreType/ConfigStoreType: POSTGRES`) | Fixed credentials `postgres`/`postgres` in compose | High for MonsterMQ, but not accessed directly by the Python app | `docker-compose.yml`, `.devcontainer/monstermq/config.yaml`, `.devcontainer/db-init/01-create-monster-db.sql` |
| Claude (Anthropic) via MonsterMQ's GenAI module | LLM API | Optional GenAI assistant feature inside MonsterMQ's own dashboard/MCP server (commented out in config) | API key `GENAI_CLAUDE_API_KEY` in `.env` | Low — feature is commented out in `config.yaml`, and the Python app does not read this key at all | `.devcontainer/monstermq/config.yaml` (GenAI section, commented), `.env` |

### 2) Data Stores

| Store | Role | Access layer | Key risk | Evidence |
|-------|------|--------------|----------|----------|
| PostgreSQL (`monster` DB) | MonsterMQ's internal store | Not accessed by `mtc_shredder` directly — only by the MonsterMQ broker process | Default `postgres`/`postgres` credentials in compose; fine for local dev, unsafe if reused as-is in a real deployment | `docker-compose.yml`, `.devcontainer/db-init/01-create-monster-db.sql` |

The Python application itself is stateless and holds no database connection or ORM.

### 3) Secrets and Credentials Handling

- Credential sources: `.env` file loaded via `python-dotenv` (`dotenv.load_dotenv(dotenv.find_dotenv(), override=True)`, `src/mtc_shredder/__init__.py:24`), and `docker-compose.yml` environment defaults.
- Hardcoding checks: default MQTT credentials `Admin`/`Admin` are hardcoded as *fallback* defaults in both the compose file and the source (`os.environ.get("BROKER_USERNAME", "Admin")`), not as the only credential path — real deployments are expected to override via env. Postgres credentials (`postgres`/`postgres`) are hardcoded directly in `docker-compose.yml` and `.devcontainer/docker-compose.yml` with no env override.
- Rotation or lifecycle notes: [TODO] — none observed; no secrets manager integration.

### 4) Reliability and Failure Behavior

- Retry/backoff behavior: implemented at the top-level loop in `main()` — fixed 5-second sleep (`RECONNECT_DELAY_S`) on MQTT/network failure before retrying (`src/mtc_shredder/__init__.py:32,143-144`); no exponential backoff or jitter. MQTT reconnect itself is delegated to paho's background `loop_start()` thread (`src/mtc_shredder/__init__.py:67`, comment at `:61-63`).
- Timeout policy: not explicitly configured by the app; relies on `pymtconnect`/`requests` defaults. `keepalive=30` is set for the MQTT connection (`src/mtc_shredder/__init__.py:66`).
- Circuit-breaker or fallback: none — the app either publishes successfully or raises, with the outer loop treating every failure the same way (sleep and retry).

### 5) Observability for Integrations

- Logging around external calls: yes, via `print()` — connect/disconnect events (`src/mtc_shredder/__init__.py:53,56,59`), stream progress and each published sample/event/condition (`:101,104,107,110`), and retry/re-hydrate decisions (`:128,129,135,143`).
- Metrics/tracing coverage: none in the Python app. MonsterMQ itself has a `Metrics` block enabled in its own config (`.devcontainer/monstermq/config.yaml`), but that's the broker, not the shredder.
- Missing visibility gaps: no metrics on publish latency/failure rate, no structured logs, no health-check endpoint for the shredder process itself.

### 6) Evidence

- `src/mtc_shredder/__init__.py`
- `docker-compose.yml`
- `.devcontainer/monstermq/config.yaml`
- `.devcontainer/db-init/01-create-monster-db.sql`

## Extended Sections (Optional)

Not applicable at current scope.
