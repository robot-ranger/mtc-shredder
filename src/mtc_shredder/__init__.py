"""Relay MTConnect observations to MonsterMQ as retained MQTT tags.

Streams /sample from an MTConnect agent and republishes each observation to
an MQTT topic that mirrors its position in the device model:

    {topic_prefix}/{device}/{component}/{data_item_id}

Retained messages act as the "current value" tag for that topic, matching
how MonsterMQ (and MQTT tag historians generally) expect one retained
message per addressable point.
"""

import json
import os
import threading
import time

import dotenv
import paho.mqtt.client as mqtt
import requests
from pymtconnect import mtconnect_client
from pymtconnect.Classes.ObservationInformationModel.Condition import Condition

env = dotenv.load_dotenv(dotenv.find_dotenv(), override=True)

AGENT_URL = os.environ.get("AGENT_URL", "http://demo.mtconnect.org")
MQTT_BROKER_HOST = os.environ.get("BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.environ.get("BROKER_PORT", "1883"))
MQTT_BROKER_USERNAME = os.environ.get("BROKER_USERNAME", "Admin")
MQTT_BROKER_PASSWORD = os.environ.get("BROKER_PASSWORD", "Admin")
TOPIC_PREFIX = os.environ.get("TOPIC_PREFIX", "shredder")
RECONNECT_DELAY_S = 5


class BrokerDisconnected(Exception):
    """Raised when a publish is attempted while the MQTT connection is down."""


class ShredderMqttClient:
    """Thin wrapper that makes broker disconnects loud instead of silently
    swallowed by paho's default background reconnect-on-failure behavior."""

    def __init__(self) -> None:
        self._connected = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2) # type: ignore
        if MQTT_BROKER_USERNAME:
            self.client.username_pw_set(username=MQTT_BROKER_USERNAME, password=MQTT_BROKER_PASSWORD)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code == 0:
            print(f"[mqtt] connected to {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}")
            self._connected.set()
        else:
            print(f"[mqtt] connect failed: {reason_code}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties) -> None:
        print(f"[mqtt] DISCONNECTED from broker (reason={reason_code})")
        self._connected.clear()
        # Let loop_start()'s background thread handle reconnect-on-failure;
        # calling client.reconnect() synchronously from here runs on paho's
        # own network thread and can deadlock or race with it.

    def connect(self) -> None:
        self.client.connect(host=MQTT_BROKER_HOST, port=MQTT_BROKER_PORT, keepalive=30)
        self.client.loop_start()

    def publish(self, obs) -> None:
        if not self._connected.is_set():
            raise BrokerDisconnected(f"broker at {MQTT_BROKER_HOST} is not connected")
        topic = f"{TOPIC_PREFIX}/{obs.path}" if TOPIC_PREFIX else obs.path
        payload = json.dumps({
            "value": obs.state if isinstance(obs, Condition) else obs.result,
            "timestamp": obs.timestamp,
        })
        info = self.client.publish(topic, payload=payload, qos=0, retain=True)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise BrokerDisconnected(f"publish to {topic!r} failed: rc={info.rc}")


def seed_current(client: ShredderMqttClient, path_map: dict) -> int | None:
    # Seed every currently-known value once via /current: stream_sample()
    # (/sample) only emits observations that change from here on, so a data
    # item whose last observation aged out of the agent's sample buffer
    # (e.g. an operator login that hasn't changed in months) would never
    # otherwise reach the broker.
    header, seed_samples, seed_events, seed_conditions = mtconnect_client.current(AGENT_URL, path_map=path_map)
    for obs in seed_samples + seed_events + seed_conditions:
        client.publish(obs)
    return header.next_sequence


def run_stream(client: ShredderMqttClient, path_map: dict, from_seq: int) -> int:
    """Consume /sample from from_seq onward. Raises on either an MTConnect
    agent stream drop or an MQTT broker disconnect so the caller can resume
    from the last-seen sequence number."""
    for header, samples, events, conditions in mtconnect_client.stream_sample(
        AGENT_URL, from_seq=from_seq, path_map=path_map
    ):
        print(f"seq {header.first_sequence}-{header.last_sequence} (next={header.next_sequence})")
        from_seq = header.next_sequence
        for sample in samples:
            print(f"  SAMPLE    {sample.path} = {sample.result}")
            client.publish(sample)
        for evt in events:
            print(f"  EVENT     {evt.path} = {evt.result}")
            client.publish(evt)
        for cond in conditions:
            print(f"  CONDITION {cond.path} = {cond.state}")
            client.publish(cond)
    return from_seq


def main() -> None:
    client = ShredderMqttClient()
    client.connect()

    # Probe once for the full device-model path map (nested components like
    # Controller > Path or Axes > Linear/Rotary aren't visible in streamed
    # ComponentStreams, only in the Devices document).
    _, _, path_map = mtconnect_client.probe(AGENT_URL)

    from_seq: int = 0
    while True:
        try:
            if from_seq == 0:
                print("[shredder] from_seq = 0; hydrating from /current")
                from_seq = seed_current(client, path_map)
            from_seq = run_stream(client, path_map, from_seq)
        except requests.exceptions.HTTPError as exc:
            # from_seq fell outside the agent's sample buffer (e.g. we were
            # disconnected longer than the buffer's retention) — the agent
            # rejects it. Re-hydrate from /current instead of resuming.
            print(f"[shredder] from_seq={from_seq} rejected by agent ({exc!r}); re-hydrating from /current")
            from_seq = 0
        except (
            BrokerDisconnected,
            requests.exceptions.ConnectionError,
            requests.exceptions.ChunkedEncodingError,
            requests.exceptions.Timeout,
        ) as exc:
            print(f"[shredder] stream interrupted: {exc!r}; retrying in {RECONNECT_DELAY_S}s")
            time.sleep(RECONNECT_DELAY_S)
        # from_seq is preserved across the exception, so the retry resumes
        # /sample from where we left off instead of reseeding from scratch.


if __name__ == "__main__":
    main()
