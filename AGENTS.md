# Agents — Apocalypse

- **Jet** owns Apocalypse (spec). Helder runs and proves on the Jetson.
- **No bot flash.** Bots do not SSH-apply or install on the Jetson.
- This slice: MQTT status birth+LWT **only**. No OpenClaw, Frigate, or Ollama.
- MQTT freeze: `hcm1989/asteroid-m` @ `6eed42b` — `contracts/mqtt.md` § Apocalypse v0.22. One leaf: `qe/apocalypse/status`.
- Memory / chat is not source of truth; cite the freeze commit and this repo.
