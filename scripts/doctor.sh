#!/usr/bin/env bash
# Check that the mesh, peers, API and tunnel uplink are online.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PHB_PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
MESH="${PHB_MESH_URL:-http://127.0.0.1:7070}"
API="${PHB_API_URL:-http://127.0.0.1:8000}"
TUNNEL="${PHB_TUNNEL_FILE:-$HOME/.phb/state/tunnel_url.txt}"

ARGS=(doctor --url "$MESH" --api "$API" --min-peers "${PHB_MIN_PEERS:-1}")
if [ -f "$TUNNEL" ]; then
  ARGS+=(--tunnel-file "$TUNNEL")
else
  echo "note: no tunnel URL at $TUNNEL (local-only node)" >&2
fi

PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}" "$PY" -m phbclient "${ARGS[@]}"
