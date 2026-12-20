"""Integration tests against the real demo.mtconnect.org MTConnect agent.

Skipped by default (see conftest.py) — run explicitly with:

    pytest --run-integration tests/test_integration_demo_agent.py

These exercise the actual network boundary this app depends on: the public
demo agent's /probe, /current, and /sample?interval= endpoints, plus the
hand-patched pymtconnect path_map/.path support these tests pin down
(docs/pymtconnect-path.md). They intentionally do not touch MQTT — no
broker is assumed to be running.
"""

from __future__ import annotations

import pytest
import requests

from pymtconnect import mtconnect_client

AGENT_URL = "http://demo.mtconnect.org"

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def probe_result():
    try:
        return mtconnect_client.probe(AGENT_URL)
    except requests.exceptions.RequestException as exc:
        pytest.skip(f"demo.mtconnect.org unreachable: {exc!r}")


def test_probe_returns_header_devices_and_path_map(probe_result):
    header, devices, path_map = probe_result

    assert header.sender
    assert len(devices) > 0
    assert set(path_map.keys()) == {"components", "data_items"}
    assert len(path_map["data_items"]) > 0


def test_probe_path_map_covers_known_okuma_device_items(probe_result):
    _, devices, path_map = probe_result

    device_names = {dev.name for dev in devices}
    assert "OKUMA" in device_names

    # A nested Controller > Path data item and an Axes > Linear/Rotary one —
    # the whole reason probe()'s path_map exists (ComponentStream in /current
    # and /sample only carries the immediate component, not this ancestry).
    nested_paths = [p for p in path_map["data_items"].values() if p.count("/") >= 3]
    assert nested_paths, "expected at least one multi-level component path"


def test_current_returns_samples_events_and_resolves_full_paths(probe_result):
    _, _, path_map = probe_result

    header, samples, events, conditions = mtconnect_client.current(AGENT_URL, path_map=path_map)

    assert header.next_sequence > 0
    assert samples or events, "expected at least one sample or event from the live agent"
    for obs in (samples + events)[:20]:
        assert isinstance(obs.path, str)
        assert obs.path


def test_current_without_path_map_still_produces_shallow_path():
    header, samples, events, conditions = mtconnect_client.current(AGENT_URL)

    observations = samples + events
    assert observations
    for obs in observations[:20]:
        assert isinstance(obs.path, str)
        assert obs.path


def test_stream_sample_yields_at_least_one_chunk(probe_result):
    _, _, path_map = probe_result

    gen = mtconnect_client.stream_sample(AGENT_URL, interval=500, path_map=path_map, timeout=15)
    header, samples, events, conditions = next(gen)
    gen.close()

    assert header.next_sequence > 0


def test_stream_sample_resumes_from_a_recent_sequence(probe_result):
    _, _, path_map = probe_result

    header, _, _, _ = mtconnect_client.current(AGENT_URL, path_map=path_map)
    from_seq = header.next_sequence

    gen = mtconnect_client.stream_sample(AGENT_URL, interval=500, from_seq=from_seq, path_map=path_map, timeout=15)
    try:
        next_header, *_ = next(gen)
    finally:
        gen.close()

    assert next_header.next_sequence >= from_seq


def test_sample_with_stale_from_seq_raises_http_error(probe_result):
    """Exercises the same agent rejection main() treats as 'from_seq fell
    outside the buffer' and reacts to by re-hydrating from /current."""
    _, _, path_map = probe_result

    with pytest.raises(requests.exceptions.HTTPError):
        mtconnect_client.sample(AGENT_URL, from_seq=1, path_map=path_map)
