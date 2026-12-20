"""Shared fixtures and fakes for the mtc_shredder test suite.

Tests mock at the ``pymtconnect.mtconnect_client`` / ``paho.mqtt.client``
boundary rather than hitting real network services, except for tests marked
``integration`` which exercise the real demo.mtconnect.org agent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="also run tests marked 'integration' (hits demo.mtconnect.org over the network)",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-integration"):
        return
    skip_integration = pytest.mark.skip(reason="need --run-integration option to run")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip_integration)


def make_observation(path: str, result=None, state=None, timestamp: str = "2026-08-28T00:00:00Z"):
    """Build a fake observation object shaped like pymtconnect's Event/Condition.

    ``.path`` here mirrors the hand-patched pymtconnect install described in
    docs/pymtconnect-path.md (not upstreamed — see that doc and
    test_pymtconnect_path_patch.py for the dependency this suite pins down).
    """
    ns = SimpleNamespace(path=path, timestamp=timestamp)
    if state is not None:
        ns.state = state
    else:
        ns.result = result
    return ns


@dataclass
class FakeStreamHeader:
    first_sequence: int = 1
    last_sequence: int = 1
    next_sequence: int = 2


@dataclass
class FakePublishInfo:
    rc: int = 0


class FakeMqttClient:
    """Stand-in for paho.mqtt.client.Client that records publish calls."""

    def __init__(self, *_args, **_kwargs) -> None:
        self.published: list[tuple[str, str, int, bool]] = []
        self.on_connect = None
        self.on_disconnect = None
        self.connected_calls: list[tuple[str, int, int]] = []
        self.loop_started = False
        self.username = None
        self.password = None
        self.next_publish_rc = 0

    def username_pw_set(self, username=None, password=None) -> None:
        self.username = username
        self.password = password

    def connect(self, host, port, keepalive) -> None:
        self.connected_calls.append((host, port, keepalive))

    def loop_start(self) -> None:
        self.loop_started = True

    def publish(self, topic, payload=None, qos=0, retain=False):
        self.published.append((topic, payload, qos, retain))
        return FakePublishInfo(rc=self.next_publish_rc)

    def simulate_connect(self, reason_code: int = 0) -> None:
        self.on_connect(self, None, {}, reason_code, None)

    def simulate_disconnect(self, reason_code: int = 1) -> None:
        self.on_disconnect(self, None, {}, reason_code, None)


@pytest.fixture
def fake_mqtt_client(monkeypatch):
    """Patch mtc_shredder's paho Client with FakeMqttClient and return the instance."""
    import mtc_shredder

    created: list[FakeMqttClient] = []

    def factory(*args, **kwargs):
        inst = FakeMqttClient(*args, **kwargs)
        created.append(inst)
        return inst

    monkeypatch.setattr(mtc_shredder.mqtt, "Client", factory)
    yield created
