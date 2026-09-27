#!/usr/bin/env python3
"""Apocalypse v0.22 — MQTT birth + LWT status publisher.

Cite: hcm1989/asteroid-m @ 6eed42b (contracts/mqtt.md § Apocalypse v0.22).
Topic: qe/apocalypse/status — online|offline, retain yes, QoS 1.
Broker: Magneto Mosquitto 192.168.68.109:1883 (env overrides).
"""

from __future__ import annotations

import logging
import os
import signal
import sys
import time

import paho.mqtt.client as mqtt

TOPIC = "qe/apocalypse/status"
PAYLOAD_ONLINE = "online"
PAYLOAD_OFFLINE = "offline"
QOS = 1
KEEPALIVE = 60

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("apocalypse.status")


def env(name: str, default: str | None = None) -> str | None:
    val = os.environ.get(name, default)
    if val is not None:
        val = val.strip()
    return val


def require_env(name: str) -> str:
    val = env(name)
    if not val:
        log.error("Missing required env %s (copy .env.example → .env and fill)", name)
        sys.exit(1)
    return val


def build_client() -> mqtt.Client:
    host = env("MQTT_HOST", "192.168.68.109") or "192.168.68.109"
    port_s = env("MQTT_PORT", "1883") or "1883"
    try:
        port = int(port_s)
    except ValueError:
        log.error("MQTT_PORT must be an integer, got %r", port_s)
        sys.exit(1)
    user = require_env("MQTT_USER")
    password = require_env("MQTT_PASSWORD")

    client_id = env("MQTT_CLIENT_ID", "qe-apocalypse-status") or "qe-apocalypse-status"

    # VERSION1 pinned for compatibility with paho-mqtt 2.x on the Jetson
    # (VERSION2 + int(reason_code) raised TypeError during the prove).
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
        client_id=client_id,
        clean_session=True,
    )
    client.username_pw_set(user, password)
    client.will_set(TOPIC, payload=PAYLOAD_OFFLINE, qos=QOS, retain=True)

    def on_connect(client, userdata, flags, rc):
        # VERSION1: rc is a plain int (0 = success).
        if rc != 0:
            log.error("Connect failed: rc=%s", rc)
            return
        log.info("Connected to %s:%s — publishing birth %s", host, port, PAYLOAD_ONLINE)
        info = client.publish(TOPIC, PAYLOAD_ONLINE, qos=QOS, retain=True)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            log.error("Birth publish failed rc=%s", info.rc)

    def on_disconnect(client, userdata, rc):
        log.warning("Disconnected: rc=%s", rc)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client._apocalypse_host = host  # type: ignore[attr-defined]
    client._apocalypse_port = port  # type: ignore[attr-defined]
    return client


def publish_offline(client: mqtt.Client) -> None:
    log.info("Publishing clean offline to %s", TOPIC)
    info = client.publish(TOPIC, PAYLOAD_OFFLINE, qos=QOS, retain=True)
    info.wait_for_publish(timeout=5.0)


def main() -> None:
    client = build_client()
    host = client._apocalypse_host  # type: ignore[attr-defined]
    port = client._apocalypse_port  # type: ignore[attr-defined]

    stopping = {"flag": False}

    def handle_signal(signum, frame):
        if stopping["flag"]:
            return
        stopping["flag"] = True
        log.info("Signal %s — clean offline then disconnect", signum)
        try:
            publish_offline(client)
        except Exception as exc:  # noqa: BLE001 — best-effort before exit
            log.warning("Clean offline publish failed: %s (LWT may cover unclean)", exc)
        try:
            client.disconnect()
        except Exception as exc:  # noqa: BLE001
            log.warning("Disconnect: %s", exc)
        # loop_forever will exit after disconnect

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    log.info("Connecting to %s:%s topic=%s", host, port, TOPIC)
    while not stopping["flag"]:
        try:
            client.connect(host, port, keepalive=KEEPALIVE)
            client.loop_forever()
            break
        except KeyboardInterrupt:
            handle_signal(signal.SIGINT, None)
            break
        except Exception as exc:  # noqa: BLE001 — reconnect
            if stopping["flag"]:
                break
            log.warning("Connection error: %s — retry in 5s", exc)
            time.sleep(5)

    log.info("Exited")


if __name__ == "__main__":
    main()
