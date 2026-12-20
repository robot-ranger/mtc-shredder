# Device-model path support in pymtconnect

Hand-edits to the installed `pymtconnect` package (`.venv/.../pymtconnect`), not yet
upstreamed to the transpiler — will be lost on regen/reinstall. Added to support
`tests/shredder.py` publishing MQTT topics that retain the MTConnect device-model
path.

## Path format

```
{device_name or device_uuid}/{component_type or component_id}/.../{component_type or component_id}/{data_item_type}/{data_item_id}
```

Each tree level — device, then each ancestor component down to the one that owns
the data item — contributes exactly **one** segment. `Controller`'s own data items
sit directly under `.../Controller/...`; `Path` (a sub-component of `Controller`)
gets its own extra segment: `.../Controller/Path/...`. Same for `Axes` > `Linear`/`Rotary`.

Examples (live, demo.mtconnect.org):
```
OKUMA/Controller/EXECUTION/Lpexecution        # Controller's own item
OKUMA/Controller/Path/PATH_POSITION/Lp1LPathPos  # Path sub-component
Mazak/Axes/Linear/POSITION/Xabs
OKUMA/Resources/Personnel/USER/MachineOperator
```

## What changed

- **`Observation`** (`Classes/ObservationInformationModel/Observation.py`, base class
  of `Sample`/`Event`/`Condition`): new fields `device_name`, `device_uuid`,
  `component`, `component_name`, `component_id`, `full_path`; new `.path` property
  (prefers `full_path` if set, else builds a shallow device/component/dataItem path
  from the other fields).
- **`mtconnect_client.build_path_map(devices)`**: new function. Walks raw `/probe`
  JSON recursively (`Components` → `{type: [component,...]}`, arbitrarily deep) and
  returns `{"components": {id: path}, "data_items": {id: full_leaf_path}}`. Walks the
  *raw dicts*, not the generated `Device`/`Component` classes — their `has*`
  population expects transpiler-style keys (`hasController`, `hasAxis`, ...) that
  don't match real cppagent JSON (`"Components": {"Controller": [...]}`).
- **`probe()`** now returns `(header, devices, path_map)` — was `(header, devices)`.
- **`current()`, `sample()`, `stream_sample()`** take an optional `path_map=` kwarg
  (from `probe()`) and inject a resolved `fullPath` into each observation via
  `dataItemId` lookup before `Sample`/`Event`/`Condition.from_dict()`.

## Without a path_map

`.path` still works (shallow: device/immediate-component/dataItem-type/dataItem-id)
since `_parse_current` always injects `deviceName`/`deviceUuid`/`component`/
`componentId` from the streamed `ComponentStream`, regardless of whether `path_map`
was supplied. Full ancestor info is only available via `path_map`, since streamed
`ComponentStream` never carries parent components.

## Why probe-once, not streamed-only

`ComponentStream` in `/current` and `/sample` only carries the observation's
*immediate* component (type/name/id) — no ancestor chain. The full tree only exists
in `/probe`'s `Devices` document. `shredder.py` calls `probe()` once at startup and
passes the resulting `path_map` into `current()`/`stream_sample()`.

## Stale data items (seeding from /current)

`stream_sample()` (`/sample`) only emits observations as they *change* — a data item
whose last observation aged out of the agent's sample buffer (e.g. an operator login
that hasn't changed in months, like `Personnel`/`USER` above) never reappears in the
stream even though `/current` still reports it (a last-known-value snapshot, not the
ring buffer). `shredder.py` seeds every currently-known value via one `current()` call
at startup, then lets `stream_sample()` take over for updates.
