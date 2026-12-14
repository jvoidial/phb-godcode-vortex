# **PHB God‑Code Vortex**  
### *A distributed, evolving symbolic engine with real‑time P2P synchronisation*

---

## 📌 Overview

PHB God‑Code Vortex is a **modular, evolving symbolic engine** that generates:

- Coherence & Stability curves  
- Codex Pages  
- Voxel layers  
- Veil simulator states  
- Energy signatures  
- Portal states  
- Full JSON evolution packets  

The system includes a **P2P network layer** that allows multiple Termux devices to:

- broadcast their PHB evolution JSON  
- receive evolution packets from peers  
- store shared state in `gcs/network_state.json`  
- evolve together in real time  

This creates a **distributed Codex organism**.

---

# 📥 Installation (Termux)

### 1. Clone the repository

\`\`\`
git clone https://github.com/jvoidial/phb-godcode-vortex.git
cd phb-godcode-vortex
\`\`\`

### 2. Run the installer

\`\`\`
bash installer.sh
\`\`\`

This will:

- update Termux  
- install Python + git  
- sync the repository  
- prepare the P2P layer  
- create required directories  
- ensure all scripts are executable  
- create \`network_state.json\` if missing  

---

# ▶️ Running the System

\`\`\`
./gcs/run_phb_p2p.sh
\`\`\`

This will:

1. Run the PHB engine  
2. Start the P2P listener  
3. Auto‑extract FINAL JSON  
4. Auto‑broadcast to peers  
5. Store incoming JSON in \`gcs/network_state.json\`  

---

# 🌐 Multi‑Device Evolution

Every device running:

\`\`\`
./gcs/run_phb_p2p.sh
\`\`\`

will:

- generate its own PHB evolution  
- broadcast JSON  
- receive JSON  
- update shared state  

This forms a **distributed symbolic mesh**.

---

# 📁 Project Structure

\`\`\`
phb-godcode-vortex/
├── installer.sh
├── gcs/
│   ├── run_phb_p2p.sh
│   ├── network_state.json
│   ├── phb_auto_broadcast.py
│   └── scripts/
│       ├── p2p_listener.py
│       ├── p2p_send_auto.py
│       └── p2p_send.py
└── engine/
\`\`\`

---

# 🧙‍♂️ Author

Jacob — creator of the PHB symbolic engine and distributed Codex mesh.


---

## Mesh upgrade (phbnet)

`phbnet` turns the engine into a signed, transport-agnostic peer node.

* **Identity** - each node derives its id from an Ed25519 public key (`~/.phb/keys/node.key`, mode 0600). Every envelope is self-certifying.
* **Wire format** - `{v,type,origin,ts,nonce,payload}` plus `sig`; receivers reject bad signatures, spoofed ids, and stale timestamps (300 s window). Optional Dilithium signatures are attached when `liboqs` is installed.
* **Transport** - HTTP gossip by default (`POST /phb/push`, `GET /phb/peers`, `GET /phb/state`). Works through SSH/Cloudflare tunnels, so no port forwarding is needed. Alternate transports register via `PHB_TRANSPORT_MODULE`.
* **State** - verified pages merge into a shared `network_state.json` with live-node aggregation.

```bash
pip install -r requirements.txt          # PyNaCl only
python -m engine --node                  # run engine + mesh node
# or, if a separate engine process writes ~/.phb/state/latest_page.json:
python -m phbnet
```

Point a node at a relay with `scripts/add_peer.sh https://your-relay` or `PHB_BOOTSTRAP=url1,url2`.

> **Note on py-libp2p:** it is not published on PyPI and requires Python < 3.12, so it is not a dependency here. The transport layer is pluggable; a libp2p adapter can be registered when a compatible build exists. See `requirements-optional.txt`.
