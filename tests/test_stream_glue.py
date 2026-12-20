"""Unit tests for seed_current() and run_stream(): sequence-number handling
and fan-out of samples/events/conditions to the MQTT client, independent of
any real MTConnect agent or MQTT broker."""

from __future__ import annotations

from unittest.mock import MagicMock

import mtc_shredder
from conftest import FakeStreamHeader, make_observation


def test_seed_current_publishes_all_observation_kinds_and_returns_next_seq(monkeypatch):
    header = FakeStreamHeader(next_sequence=42)
    samples = [make_observation("Dev/Path/Sspeed", result=1000)]
    events = [make_observation("Dev/Path/Mode", result="AUTOMATIC")]
    conditions = [make_observation("Dev/Path/System", state="Normal")]

    monkeypatch.setattr(
        mtc_shredder.mtconnect_client,
        "current",
        lambda agent_url, path_map: (header, samples, events, conditions),
    )

    client = MagicMock()
    result = mtc_shredder.seed_current(client, path_map={})

    assert result == 42
    published = [call.args[0] for call in client.publish.call_args_list]
    assert published == samples + events + conditions


def test_seed_current_with_no_observations_still_returns_next_seq(monkeypatch):
    header = FakeStreamHeader(next_sequence=7)
    monkeypatch.setattr(
        mtc_shredder.mtconnect_client,
        "current",
        lambda agent_url, path_map: (header, [], [], []),
    )

    client = MagicMock()
    result = mtc_shredder.seed_current(client, path_map={})

    assert result == 7
    client.publish.assert_not_called()


def test_run_stream_publishes_each_chunk_and_tracks_from_seq(monkeypatch):
    chunks = [
        (
            FakeStreamHeader(first_sequence=1, last_sequence=2, next_sequence=3),
            [make_observation("Dev/Sspeed", result=100)],
            [make_observation("Dev/Mode", result="AUTOMATIC")],
            [],
        ),
        (
            FakeStreamHeader(first_sequence=3, last_sequence=3, next_sequence=4),
            [],
            [],
            [make_observation("Dev/System", state="Warning")],
        ),
    ]

    def fake_stream_sample(agent_url, from_seq, path_map):
        assert from_seq == 10
        yield from chunks

    monkeypatch.setattr(mtc_shredder.mtconnect_client, "stream_sample", fake_stream_sample)

    client = MagicMock()
    result = mtc_shredder.run_stream(client, path_map={}, from_seq=10)

    assert result == 4
    published = [call.args[0] for call in client.publish.call_args_list]
    assert published == [chunks[0][1][0], chunks[0][2][0], chunks[1][3][0]]


def test_run_stream_with_empty_generator_returns_input_from_seq(monkeypatch):
    monkeypatch.setattr(
        mtc_shredder.mtconnect_client,
        "stream_sample",
        lambda agent_url, from_seq, path_map: iter(()),
    )

    client = MagicMock()
    result = mtc_shredder.run_stream(client, path_map={}, from_seq=99)

    assert result == 99
    client.publish.assert_not_called()


def test_run_stream_propagates_publish_errors(monkeypatch):
    chunk = (
        FakeStreamHeader(next_sequence=2),
        [make_observation("Dev/Sspeed", result=100)],
        [],
        [],
    )
    monkeypatch.setattr(
        mtc_shredder.mtconnect_client,
        "stream_sample",
        lambda agent_url, from_seq, path_map: iter([chunk]),
    )

    client = MagicMock()
    client.publish.side_effect = mtc_shredder.BrokerDisconnected("down")

    try:
        mtc_shredder.run_stream(client, path_map={}, from_seq=1)
        assert False, "expected BrokerDisconnected to propagate"
    except mtc_shredder.BrokerDisconnected:
        pass
