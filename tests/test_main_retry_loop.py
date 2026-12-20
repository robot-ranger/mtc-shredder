"""Tests for main()'s retry/reconnect state machine: the two independent
failure domains (MTConnect HTTP/stream errors vs. MQTT/network errors) and
their differing recovery semantics (re-hydrate from /current vs. resume
from last-seen sequence). Flagged in CONCERNS.md as the most behaviorally
complex, previously-untested part of the app.

main() loops forever, so every test drives it with a run_stream/seed_current
fake that raises StopTest once enough iterations have been observed, then
asserts on the sequence of from_seq values each was called with.
"""

from __future__ import annotations

import requests

import mtc_shredder
from conftest import FakeMqttClient


class StopTest(Exception):
    """Sentinel used to break out of main()'s infinite loop for a test."""


def _drive_main(monkeypatch, seed_current=None, run_stream=None, probe_path_map="pm", mock_sleep=True):
    monkeypatch.setattr(mtc_shredder.mqtt, "Client", FakeMqttClient)
    monkeypatch.setattr(
        mtc_shredder.mtconnect_client, "probe", lambda agent_url: (None, None, probe_path_map)
    )
    if seed_current is not None:
        monkeypatch.setattr(mtc_shredder, "seed_current", seed_current)
    if run_stream is not None:
        monkeypatch.setattr(mtc_shredder, "run_stream", run_stream)
    if mock_sleep:
        monkeypatch.setattr(mtc_shredder.time, "sleep", lambda _seconds: None)

    try:
        mtc_shredder.main()
    except StopTest:
        pass


def test_first_iteration_hydrates_from_current_before_streaming(monkeypatch):
    calls: list[str] = []

    def fake_seed_current(client, path_map):
        calls.append(f"seed(path_map={path_map})")
        return 100

    def fake_run_stream(client, path_map, from_seq):
        calls.append(f"stream(from_seq={from_seq})")
        raise StopTest

    _drive_main(monkeypatch, seed_current=fake_seed_current, run_stream=fake_run_stream)

    assert calls == ["seed(path_map=pm)", "stream(from_seq=100)"]


def test_http_error_triggers_rehydrate_from_current(monkeypatch):
    iterations = {"n": 0}

    def fake_seed_current(client, path_map):
        return 50 if iterations["n"] == 0 else 999

    def fake_run_stream(client, path_map, from_seq):
        iterations["n"] += 1
        if iterations["n"] == 1:
            assert from_seq == 50
            raise requests.exceptions.HTTPError("bad from_seq")
        assert from_seq == 999
        raise StopTest

    _drive_main(monkeypatch, seed_current=fake_seed_current, run_stream=fake_run_stream)

    assert iterations["n"] == 2


def test_broker_disconnected_resumes_from_last_seq_without_rehydrating(monkeypatch):
    seed_calls = {"n": 0}
    stream_calls = {"n": 0}

    def fake_seed_current(client, path_map):
        seed_calls["n"] += 1
        return 10

    def fake_run_stream(client, path_map, from_seq):
        stream_calls["n"] += 1
        if stream_calls["n"] == 1:
            assert from_seq == 10
            raise mtc_shredder.BrokerDisconnected("broker down")
        # Resumed from last from_seq (10), not re-hydrated (which would be 0).
        assert from_seq == 10
        raise StopTest

    _drive_main(monkeypatch, seed_current=fake_seed_current, run_stream=fake_run_stream)

    assert seed_calls["n"] == 1
    assert stream_calls["n"] == 2


def test_connection_error_sleeps_before_retrying(monkeypatch):
    slept: list[float] = []
    monkeypatch.setattr(mtc_shredder.time, "sleep", lambda seconds: slept.append(seconds))

    calls = {"n": 0}

    def fake_run_stream(client, path_map, from_seq):
        calls["n"] += 1
        if calls["n"] == 1:
            raise requests.exceptions.ConnectionError("refused")
        raise StopTest

    _drive_main(monkeypatch, seed_current=lambda client, path_map: 1, run_stream=fake_run_stream, mock_sleep=False)

    assert slept == [mtc_shredder.RECONNECT_DELAY_S]


def test_timeout_and_chunked_encoding_error_also_retry_without_rehydrate(monkeypatch):
    for exc_type in (requests.exceptions.Timeout, requests.exceptions.ChunkedEncodingError):
        calls = {"n": 0}

        def fake_run_stream(client, path_map, from_seq, exc_type=exc_type):
            calls["n"] += 1
            if calls["n"] == 1:
                assert from_seq == 5
                raise exc_type("boom")
            assert from_seq == 5
            raise StopTest

        _drive_main(monkeypatch, seed_current=lambda client, path_map: 5, run_stream=fake_run_stream)
        assert calls["n"] == 2
