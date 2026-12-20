# mtc-shredder

A small worker process that "shreds" an [MTConnect](https://www.mtconnect.org/) data stream into individual, topic-addressed MQTT messages.

It streams observations (samples, events, conditions) from an MTConnect agent and republishes each one as a **retained** MQTT message, so every data item behaves like a live current-value tag:

```text
{topic_prefix}/{device}/{component}/{data_item_id}
```

This makes machine-tool data from any MTConnect-compliant agent directly consumable by MQTT-based historians, dashboards, and tag brokers — no polling required on the consumer side.

## How it works

```text
MTConnect agent  --probe-->  device/component path map (built once)
                 --current-->  seed_current() hydrates every known value
                 --stream-->  run_stream() long-polls /sample forever
                                       |
                                       v
                          ShredderMqttClient.publish()
                                       |
                                       v
                        MQTT broker (retain=True per topic)
```

- **Seeding**: MTConnect's `/sample` stream only emits observations that *change*. On first run, `/current` is used to publish a baseline value for every known data item so late MQTT subscribers still see a full picture.
- **Streaming**: after seeding, `/sample` is long-polled from the last known sequence number, publishing each new observation as it arrives.
- **Resilience**: the MTConnect connection and the MQTT connection can each drop independently. The retry loop resumes streaming from the last sequence number when possible, and re-hydrates from `/current` only when the agent rejects a stale sequence.

See [docs/codebase/ARCHITECTURE.md](docs/codebase/ARCHITECTURE.md) for the full breakdown.

## Getting started

### Prerequisites

- Python >= 3.14
- [uv](https://docs.astral.sh/uv/) for dependency management
- An MQTT broker to publish to (the included [docker-compose.yml](docker-compose.yml) provisions [MonsterMQ](https://github.com/rocworks/MonsterMQ) with a Postgres-backed store)

### Install dependencies

```bash
uv sync
```

### Configure

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
|----------|---------|---------|
| `AGENT_URL` | `http://demo.mtconnect.org` | MTConnect agent to read from |
| `BROKER_HOST` | `localhost` | MQTT broker host |
| `BROKER_PORT` | `1883` | MQTT broker port |
| `BROKER_USERNAME` | `Admin` | MQTT broker username |
| `BROKER_PASSWORD` | `Admin` | MQTT broker password |
| `TOPIC_PREFIX` | `shredder` | Prefix applied to every published topic |

> [!NOTE]
> All variables have defaults, so the app runs out of the box against the public `demo.mtconnect.org` agent and a local broker.

### Run

```bash
uv run mtc-shredder
```

Or run the whole stack (shredder + MonsterMQ + Postgres) with Docker Compose:

```bash
docker compose up
```

> [!WARNING]
> The root [Dockerfile](Dockerfile) is currently stale — it references a `requirements.txt` and `src/shredder.py` that don't exist in this repo. Use `uv run mtc-shredder` directly until it's updated, or fix the Dockerfile to install via `uv` and invoke the `mtc-shredder` console script.

## Testing

```bash
uv run pytest              # unit tests
uv run pytest --run-integration  # also exercises the real demo.mtconnect.org agent
```

Integration tests are skipped by default since they depend on network access to the public demo agent.

## Project layout

| Path | Purpose |
|------|---------|
| [src/mtc_shredder/\_\_init\_\_.py](src/mtc_shredder/__init__.py) | Application code: MQTT client wrapper, MTConnect streaming glue, retry/orchestration loop |
| [docker-compose.yml](docker-compose.yml) | Runs the shredder alongside MonsterMQ and Postgres |
| [.devcontainer/](.devcontainer/) | VS Code devcontainer with Python 3.14, Postgres, and MonsterMQ services |
| [docs/codebase/](docs/codebase/) | Generated architecture, stack, and convention docs |
| [tests/](tests/) | Unit tests plus opt-in integration tests against the public demo agent |

## Learn more

- [MTConnect Standard](https://www.mtconnect.org/)
- [MonsterMQ](https://github.com/rocworks/MonsterMQ)
- [docs/codebase/ARCHITECTURE.md](docs/codebase/ARCHITECTURE.md) — system flow and design constraints
- [docs/codebase/CONCERNS.md](docs/codebase/CONCERNS.md) — known risks and open items
