# PHB mesh — architecture

Four repositories, one node. Each runs as its own PM2 service.

| Repo | Role | Entry point |
|------|------|-------------|
| `phb-godcode-vortex` | engine + signed P2P mesh (`phbnet`) | `python -m engine.loop`, `python -m phbnet` |
| `phb-ai-os` | FastAPI command center + globe dashboard + tunnel | `uvicorn main:app` |
| `god-code-phb-system-AI-system` | vector memory + PM2 orchestration | `scripts/mem_worker.py` |
| `phb-gcs-rootless_phone_system_0dayvoid` | Iron Dome + PQ identity + vault | imported by the API |

## Data flow

```
engine.loop ──> ~/.phb/state/latest_page.json
                        │
                 phbnet (sign) ──HTTP gossip──> peers
                        │
            ~/.phb/state/network_state.json
                        │
              FastAPI /api/global_state ──WS──> dashboard
                        │
                 mem_worker ──> ~/.phb/state/memory.db
```

## Wire format

```json
{"v":1,"type":"page","origin":"phb-…","ts":0,"nonce":"…","payload":{…},
 "pubkey":"…","algo":"ed25519","sig":"…"}
```

The origin id is `sha256(pubkey)` truncated, so an envelope is self-certifying.
Receivers reject `bad_signature`, `origin_mismatch`, and `stale` (>300 s) before
merging. Replayed nonces are dropped. Optional `pq_sig`/`pq_pubkey` carry a
Dilithium signature when `liboqs` is installed.

## Capability matrix

| Capability | Status |
|------------|--------|
| Ed25519 signing + verification | shipped, unit-tested |
| HTTP gossip, merge, dedupe, anti-entropy | shipped, two-node tested |
| libp2p transport | **not installable**: absent from PyPI, requires Python < 3.12. Transport is pluggable via `PHB_TRANSPORT_MODULE`. |
| sqlite-vec KNN | shipped with pure-Python cosine fallback; aarch64 wheel loads in proot Debian |
| llama.cpp / Ollama insight | optional; deterministic template fallback ships |
| liboqs Dilithium | optional; Ed25519 fallback ships |
| IPFS dead-drop | shipped; needs a kubo daemon |

## Deployment

```bash
bash ~/.phb/vortex/scripts/setup_phb.sh       # tree, deps, wake lock, phantom-killer warning
pm2 start ~/.phb/ai/pm2-ecosystem.config.js   # engine, mesh, memory, api, tunnel
cat ~/.phb/state/tunnel_url.txt               # public HTTPS URL
```

Bootstrap a node by pointing it at an always-on relay:

```bash
~/.phb/vortex/scripts/add_peer.sh https://relay.example
# or: PHB_BOOTSTRAP=https://a,https://b python -m phbnet
```

Run the relay itself on any always-on host (a free VM, or a second phone) with
`python -m phbnet` behind an HTTPS tunnel; it needs no port forwarding.
