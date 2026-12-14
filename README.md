# PHB God-Code Vortex

A distributed, evolving symbolic engine with signed peer-to-peer
synchronisation. The engine produces Codex pages; `phbnet` signs and gossips
them to other nodes.

## What it produces

Each tick emits a page containing coherence, stability, energy, temporal
resonance, voxel integrity, the veil state, thresholds, quantum control,
geometry, a chronovisor timeline, and a Prophetic Insight.

## Symbolic protocol (`phb_symbolic`)

`phb_symbolic` carries the bounded vortex, geometry, boundary, and ritual
vocabulary used by PHB God Code. Ritual names map to deterministic software
actions. The layer does not claim physical, medical, magical, or supernatural
effects.

```bash
python -m phb_symbolic describe
python -m phb_symbolic vortex
python -m phb_symbolic classify "quantum healing"
```

The API and the other PHB repos expose the same command names. See
[docs/SYMBOLIC_PROTOCOL.md](docs/SYMBOLIC_PROTOCOL.md).

## Requirements

- Termux (Android) or any Linux, Python 3.9+
- PyNaCl (the only hard dependency)
- Optional: `llama-cpp-python` or an Ollama server for real LLM insight;
  `liboqs` for Dilithium signatures; a libp2p transport module

## Install (this repo alone)

```bash
pkg install python git -y          # Termux
git clone https://github.com/jvoidial/phb-godcode-vortex.git
cd phb-godcode-vortex
pip install -r requirements.txt    # PyNaCl
```

## Install the full stack (all four repos)

```bash
pkg install python nodejs-lts openssh -y
pip install pynacl fastapi uvicorn websockets
npm install -g pm2

mkdir -p ~/phb_live && cd ~/phb_live
git clone https://github.com/jvoidial/phb-godcode-vortex
git clone https://github.com/jvoidial/phb-ai-os
git clone https://github.com/jvoidial/god-code-phb-system-AI-system
git clone https://github.com/jvoidial/phb-gcs-rootless_phone_system_0dayvoid

bash ~/phb_live/phb-godcode-vortex/scripts/setup_phb.sh
pm2 start ~/.phb/ai/pm2-ecosystem.config.js
pm2 status
cat ~/.phb/state/tunnel_url.txt     # public HTTPS URL once the tunnel is up
```

`setup_phb.sh` creates `~/.phb`, links the four repos into it, installs
dependencies, acquires `termux-wake-lock`, and warns about Android's phantom
process killer.

## Run

```bash
# engine only, continuous pages -> ~/.phb/state/latest_page.json
python -m engine.loop

# engine + mesh node in one process
python -m engine --node

# mesh node only (reads pages written by a separate engine process)
python -m phbnet

# classic one-shot symbolic report
python -m engine
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Configuration

| Variable | Default | Meaning |
|----------|---------|---------|
| `PHB_HOME` | `~/.phb` | unified data root |
| `PHB_MESH_PORT` | `7070` | mesh HTTP listener port |
| `PHB_MESH_HOST` | `127.0.0.1` | mesh bind address |
| `PHB_MESH_RATE` | `240` | max push requests/minute/IP |
| `PHB_TICK` | `10` | mesh loop interval (seconds) |
| `PHB_ENGINE_INTERVAL` | `15` | engine page interval (seconds) |
| `PHB_BOOTSTRAP` | - | comma-separated relay URLs |
| `PHB_TRANSPORT` | `http` | transport backend |
| `PHB_LABEL` | hostname | node display name |
| `PHB_LAT` / `PHB_LON` | derived | node position on the globe |
| `PHB_LLM_MODEL` | - | path to a `.gguf` for llama.cpp |
| `PHB_OLLAMA_URL` | - | Ollama base URL |
| `PHB_LLM_BASE_URL` | - | OpenAI-compatible base URL (Groq, etc.) |
| `PHB_LLM_API_KEY` | - | key for `PHB_LLM_BASE_URL` |
| `PHB_REMOTE_MODEL` | `openai/gpt-oss-20b` | remote model name |
| `PHB_REMOTE_MAX_TOKENS` | `512` | remote completion budget |
| `GROQ_API_KEY` | - | shortcut when `PHB_LLM_BASE_URL` points at Groq |
| `VOIDAI_WORKER_URL` | - | VOIDAI Worker base URL |
| `VOIDAI_WORKER_KEY` | - | Worker `X-VOID-KEY` |
| `PHB_PQ` | off | enable Dilithium signatures |

Insight order is local llama.cpp, then Ollama, then an OpenAI-compatible
endpoint (Groq or the VOIDAI Worker), then the offline template. A missing key
or a flaky connection falls through without stopping the engine.

## Peer-to-peer networking

The mesh uses signed HTTP gossip, which works through tunnels and NAT without
port forwarding.

| Endpoint | Purpose |
|----------|---------|
| `POST /phb/push` | receive a signed envelope |
| `GET /phb/peers` | peer discovery |
| `GET /phb/state` | node snapshot |
| `GET /phb/health` | liveness + counters |

Envelopes are self-certifying: the origin id is derived from the Ed25519 public
key, so forged ids, bad signatures, and stale timestamps (>300 s) are rejected.
Replayed nonces are dropped.

Add a relay:

```bash
scripts/add_peer.sh https://your-relay.example
# or
PHB_BOOTSTRAP=https://a.example,https://b.example python -m phbnet
```

Run the relay itself on any always-on host (a free VM or a second phone) with
`python -m phbnet` behind an HTTPS tunnel. No router port is opened.

## Capability notes

- `py-libp2p` is not published on PyPI and requires Python < 3.12, so it is not
  a dependency. The transport is pluggable via `PHB_TRANSPORT_MODULE`; see
  `requirements-optional.txt`.
- Dilithium needs the `liboqs` C library compiled first; otherwise Ed25519 is
  used.
- LLM insight falls back to a deterministic template when no model is available.

## Portable client

```bash
python -m phbclient --url http://127.0.0.1:7070 state
python -m phbclient --url https://<tunnel> watch --interval 5
```

Standard library only. See `docs/PORTABILITY.md` for the platform matrix,
including the iOS client-only path.

## Health check

```bash
bash scripts/doctor.sh
# or point it anywhere
python -m phbclient doctor --url http://127.0.0.1:7070 --api http://127.0.0.1:8000
```

Checks the mesh listener, peer count and reachability, state freshness, API
health, and the tunnel uplink. Exits non-zero when a check fails, so cron can
alert. `/phb/health` now reports `peers`, `peer_count`, `protocol`, `relay`, and
`state_updated`.

## Compatibility: rootless, root, Termux, proot, Linux

- Runs **rootless** by default. Root is never required; if the shell is already
  rooted, set `PHB_ROOT=1` so the report reflects it. Nothing here roots a device.
- **Termux native:** mesh, engine and API run. `sqlite-vec` needs proot Debian.
- **proot Debian / plain Linux:** `setup_phb.sh` creates `~/.phb/venv` and PM2
  uses it automatically, which avoids PEP 668.
- **aarch64, armv7 and x86_64** are supported. Dependencies are pure Python plus
  PyNaCl; no compiled binaries are required.
- Check any node with `python -m phbsec.environment` or `scripts/compat_scan.sh`.

## Local network and secret hygiene

- The API binds to `127.0.0.1` in the PM2 ecosystem, so only the HTTPS tunnel
  exposes it. Do not switch it to `0.0.0.0` on shared Wi-Fi.
- The mesh port (`7070`) also binds to `127.0.0.1` by default, so it is not
  reachable from the LAN. To accept peers on your own network, set
  `PHB_MESH_HOST=0.0.0.0` deliberately, or expose it through a tunnel/relay.
- Secrets live outside the repos in `~/.phb/keys` (mode 0600). Never commit
  `.env`, tokens, or private keys; `.gitignore` blocks common patterns.
- Rotate any token that was pasted into a chat, log, or screenshot.
- On the phone and router: use WPA3, disable WPS, change the router admin
  password, turn off UPnP and port forwarding, and keep Android updated.

## Project structure

```
phb-godcode-vortex/
├── engine/            symbolic engine, runtime, insight, loop
├── phbnet/            signed mesh: wire, identity, state, transport, gossip
├── bootstrap/         bootstrap peer template
├── scripts/           setup_phb.sh, add_peer.sh
├── docs/              ARCHITECTURE.md
└── tests/
```

## Author

Jacob — creator of the PHB symbolic engine and distributed Codex mesh.
