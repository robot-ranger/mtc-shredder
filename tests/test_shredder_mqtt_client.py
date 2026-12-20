"""Unit tests for ShredderMqttClient: connect/disconnect wiring, topic and
payload construction, and the loud-failure behavior on a down broker."""

from __future__ import annotations

import json

import pytest

import mtc_shredder
from mtc_shredder import BrokerDisconnected, ShredderMqttClient

from conftest import make_observation


def test_connect_sets_credentials_and_starts_loop(fake_mqtt_client, monkeypatch):
    monkeypatch.setattr(mtc_shredder, "MQTT_BROKER_USERNAME", "Admin")
    monkeypatch.setattr(mtc_shredder, "MQTT_BROKER_PASSWORD", "secret")
    monkeypatch.setattr(mtc_shredder, "MQTT_BROKER_HOST", "broker.local")
    monkeypatch.setattr(mtc_shredder, "MQTT_BROKER_PORT", 1884)

    client = ShredderMqttClient()
    client.connect()

    fake = fake_mqtt_client[0]
    assert fake.username == "Admin"
    assert fake.password == "secret"
    assert fake.connected_calls == [("broker.local", 1884, 30)]
    assert fake.loop_started is True


def test_connect_skips_username_pw_set_when_no_username(fake_mqtt_client, monkeypatch):
    monkeypatch.setattr(mtc_shredder, "MQTT_BROKER_USERNAME", "")

    ShredderMqttClient()

    fake = fake_mqtt_client[0]
    assert fake.username is None


def test_on_connect_success_sets_connected_event(fake_mqtt_client):
    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]

    assert not client._connected.is_set()
    fake.simulate_connect(reason_code=0)
    assert client._connected.is_set()


def test_on_connect_failure_leaves_disconnected(fake_mqtt_client):
    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]

    fake.simulate_connect(reason_code=5)
    assert not client._connected.is_set()


def test_on_disconnect_clears_connected_event(fake_mqtt_client):
    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]

    fake.simulate_connect(reason_code=0)
    assert client._connected.is_set()

    fake.simulate_disconnect(reason_code=1)
    assert not client._connected.is_set()


def test_publish_raises_when_not_connected(fake_mqtt_client):
    client = ShredderMqttClient()
    obs = make_observation("Device1/Controller/Sspeed", result=1200)

    with pytest.raises(BrokerDisconnected):
        client.publish(obs)


def test_publish_builds_topic_with_prefix(fake_mqtt_client, monkeypatch):
    monkeypatch.setattr(mtc_shredder, "TOPIC_PREFIX", "shredder")

    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]
    fake.simulate_connect(reason_code=0)

    obs = make_observation("OKUMA/Controller/Path1/Sspeed", result=1200, timestamp="2026-08-28T00:00:00Z")
    client.publish(obs)

    assert len(fake.published) == 1
    topic, payload, qos, retain = fake.published[0]
    assert topic == "shredder/OKUMA/Controller/Path1/Sspeed"
    assert qos == 0
    assert retain is True
    assert json.loads(payload) == {"value": 1200, "timestamp": "2026-08-28T00:00:00Z"}


def test_publish_builds_topic_without_prefix(fake_mqtt_client, monkeypatch):
    monkeypatch.setattr(mtc_shredder, "TOPIC_PREFIX", "")

    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]
    fake.simulate_connect(reason_code=0)

    obs = make_observation("OKUMA/Controller/Path1/Sspeed", result=1200)
    client.publish(obs)

    topic, _, _, _ = fake.published[0]
    assert topic == "OKUMA/Controller/Path1/Sspeed"


def test_publish_condition_uses_state_not_result(fake_mqtt_client):
    """Condition payloads report .state; only non-Condition observations use .result."""
    from pymtconnect.Classes.ObservationInformationModel.Condition import Condition

    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]
    fake.simulate_connect(reason_code=0)

    cond = Condition.from_dict(
        {
            "value": "",
            "dataItemId": "x",
            "name": "n",
            "sequence": 1,
            "timestamp": "2026-08-28T00:00:00Z",
            "type": "SYSTEM",
        }
    )
    cond.state = "Normal"
    cond.full_path = "OKUMA/Controller/Path/System"

    client.publish(cond)

    _, payload, _, _ = fake.published[0]
    assert json.loads(payload)["value"] == "Normal"


def test_publish_raises_when_broker_rejects_publish(fake_mqtt_client):
    client = ShredderMqttClient()
    fake = fake_mqtt_client[0]
    fake.simulate_connect(reason_code=0)
    fake.next_publish_rc = 4  # MQTT_ERR_NO_CONN or similar non-zero rc

    obs = make_observation("Device1/Axis/Xpos", result=1.0)
    with pytest.raises(BrokerDisconnected):
        client.publish(obs)
