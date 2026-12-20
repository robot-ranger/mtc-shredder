# Architecture

## Core Sections (Required)

### 1) Architectural Style

- Primary style: single-process pipeline / protocol bridge ("shredder" pattern — flattens a hierarchical document stream into discrete topic-addressed messages).
- Why this classification: one blocking `main()` loop reads from one source (MTConnect agent) and writes to one sink (MQTT broker); there is no request/response server, no web framework, no persistence layer of its own. See `src/mtc_shredder/__init__.py:115-146`.
- Primary constraints:
  1. MTConnect's `/sample` stream only emits observations that *change*, so the app must separately hydrate baseline state from `/current` (`seed_current`, `src/mtc_shredder/__init__.py:82-91`) or late subscribers on MQTT would never see unchanged data items.
  2. MQTT "retained" semantics are used deliberately so each topic acts as a live current-value tag (`retain=True`, `src/mtc_shredder/__init__.py:77`) — this shapes the whole publish design.
  3. Both the MTConnect connection and the MQTT connection can independently drop; the retry loop must recover from either without losing the agent's sequence position (`from_seq`, `src/mtc_shredder/__init__.py:124-146`).

### 2) System Flow

```text
MTConnect agent (AGENT_URL, e.g. demo.mtconnect.org)
  -> pymtconnect.mtconnect_client.probe()      [build device/component path map once]
  -> pymtconnect.mtconnect_client.current()    [seed_current: baseline hydrate, from_seq=0 only]
  -> pymtconnect.mtconnect_client.stream_sample()  [run_stream: long-poll /sample from from_seq]
  -> ShredderMqttClient.publish(obs)           [build topic "{prefix}/{device}/{component}/{item}"]
  -> paho-mqtt client.publish(..., retain=True) -> MQTT broker (MonsterMQ)
```

Steps, in order:
1. `main()` constructs `ShredderMqttClient` and connects to the broker (`connect()`, `src/mtc_shredder/__init__.py:65-67`, uses `loop_start()` for paho's background network thread).
2. `mtconnect_client.probe(AGENT_URL)` builds a `path_map` once — needed because nested device components aren't visible in streamed data (`src/mtc_shredder/__init__.py:119-122`).
3. On first run (`from_seq == 0`), `seed_current()` pulls `/current` and publishes every known sample/event/condition once, capturing `next_sequence` to resume from (`src/mtc_shredder/__init__.py:82-91`).
4. `run_stream()` consumes `/sample` from that sequence forward indefinitely, publishing each new observation as it arrives (`src/mtc_shredder/__init__.py:94-112`).
5. On any interruption (`BrokerDisconnected`, MTConnect HTTP error, connection error, timeout), the outer loop in `main()` catches it, logs, and either resumes from the last `from_seq` or re-hydrates from `/current` if the agent rejected a stale sequence (`src/mtc_shredder/__init__.py:125-146`).
6. This loop runs forever — there is no exit condition other than an unhandled exception or process kill.

### 3) Layer/Module Responsibilities

| Layer or module | Owns | Must not own | Evidence |
|-----------------|------|--------------|----------|
| `ShredderMqttClient` | MQTT connect/publish, connection-state tracking via `threading.Event`, raising `BrokerDisconnected` on failure | MTConnect protocol details, retry/backoff policy | `src/mtc_shredder/__init__.py:39-79` |
| `seed_current` / `run_stream` (module-level functions) | Calling into `pymtconnect`, mapping observations to publish calls, tracking sequence numbers | MQTT transport details, top-level retry policy | `src/mtc_shredder/__init__.py:82-112` |
| `main` | Orchestration: connect, probe, outer retry/reconnect loop, exception routing | Protocol parsing, MQTT wire details | `src/mtc_shredder/__init__.py:115-146` |

### 4) Reused Patterns

| Pattern | Where found | Why it exists |
|---------|-------------|---------------|
| Thin wrapper over a stateful client to surface failures explicitly | `ShredderMqttClient` (`src/mtc_shredder/__init__.py:39-42`) | Comment states paho's default background reconnect silently swallows disconnects; the wrapper makes disconnects loud by raising `BrokerDisconnected` on publish attempts instead |
| Sequence-cursor resume loop | `from_seq` threaded through `main`/`run_stream`/exception handlers (`src/mtc_shredder/__init__.py:124-146`) | Lets the process resume streaming after a transient failure without reprocessing or dropping data, and re-hydrate only when the cursor is no longer valid |

### 5) Known Architectural Risks

- Single point of failure / no concurrency: one thread does everything except paho's own network thread; a slow or blocked MQTT publish can stall MTConnect stream consumption (both live inside the same `try` in `main`).
- No persistence or checkpointing of `from_seq` across process restarts — a full process restart always re-hydrates from `/current` (`from_seq: int = 0` at `src/mtc_shredder/__init__.py:124`), which is safe but means a restart always re-publishes every current value, not just changes.
- No structured logging/metrics — all observability is `print()` (`src/mtc_shredder/__init__.py:53,56,59,101,104,107,110,128,135,143`), which limits production debuggability.

### 6) Evidence

- `src/mtc_shredder/__init__.py`
- `.venv/lib/python3.14/site-packages/pymtconnect/mtconnect_client.py` (dependency's public functions: `probe`, `current`, `stream_sample`)
- `docker-compose.yml`

## Extended Sections (Optional)

Not applicable at current codebase size.
