# Apocalypse

QE CyberHome **Apocalypse** — Jetson MQTT status leaf (v0.22 hello).

| Role | Who |
| --- | --- |
| Spec / owner | **Jet** |
| Runs / proves on Jetson | **Helder** (bots do **not** flash or SSH-apply) |

## Freeze cite

`hcm1989/asteroid-m` @ `6eed42b` (parent `44702c4`), file `contracts/mqtt.md`, section **Apocalypse v0.22**.

Broker: existing **Magneto Mosquitto** only — host `192.168.68.109`, port `1883` (same LAN as magneto-api / mystique docs). Auth via env (`MQTT_USER` / `MQTT_PASSWORD`); never commit secrets. Prefix `qe/apocalypse/` for **this leaf only**. Do not invent further Apocalypse leaves.

| Topic | Payloads | Retain | QoS | Birth | LWT |
| --- | --- | --- | --- | --- | --- |
| `qe/apocalypse/status` | `online` \| `offline` | yes | 1 | `online` | `offline` |

**Asteroid M must keep working if the Jetson is off.** This leaf is independent; Magneto Mosquitto and Asteroid M (Sabretooth / Mystique) do not depend on Apocalypse being online.

## How to run on Jetson

```bash
# clone / pull this repo somewhere Helder chooses, e.g. /opt/apocalypse
cd /opt/apocalypse   # or your path
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env — set MQTT_USER / MQTT_PASSWORD (Helder fills; never commit .env)

set -a; source .env; set +a
# or: export $(grep -v '^#' .env | xargs)

python3 status_hello.py
```

Optional systemd example: `deploy/apocalypse-status.service` (Helder installs; bots do not).

## Ready-when prove (Helder)

On a machine that can reach Magneto Mosquitto (`192.168.68.109:1883`):

```bash
# terminal A — watch retained birth/LWT
mosquitto_sub -h 192.168.68.109 -p 1883 -u "$MQTT_USER" -P "$MQTT_PASSWORD" \
  -t 'qe/apocalypse/status' -v -q 1

# terminal B — start publisher on Jetson
set -a; source .env; set +a
python3 status_hello.py
# expect: qe/apocalypse/status online

# Ctrl+C / SIGTERM the publisher → expect retained offline (clean path).
# Kill -9 / yank power → LWT should publish retained offline.
```

## OUT of scope (this slice)

OpenClaw, Frigate, Ollama, FastAPI, HA, other Apocalypse leaves, Sabretooth/Mystique, kubectl/helm, model pulls, compose files, MicroK8s worker join, internet exposure. No bot flash / no SSH-apply on the Jetson.
