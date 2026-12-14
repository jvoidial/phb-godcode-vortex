#!/usr/bin/env bash
# Add a relay/peer base URL to ~/.phb/bootstrap/nodes.json
set -euo pipefail
URL="${1:-}"
[ -n "$URL" ] || { echo "usage: add_peer.sh https://relay.example"; exit 1; }
F="${PHB_HOME:-$HOME/.phb}/bootstrap/nodes.json"
mkdir -p "$(dirname "$F")"
python3 - "$F" "$URL" <<'PY'
import json, sys
path, url = sys.argv[1], sys.argv[2].rstrip("/")
try:
    with open(path) as fh:
        data = json.load(fh)
except Exception:
    data = {"peers": []}
peers = data.setdefault("peers", [])
if url not in peers:
    peers.append(url)
with open(path, "w") as fh:
    json.dump(data, fh, indent=2)
print("peers:", peers)
PY
