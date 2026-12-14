"""Mesh node process: emit engine pages, sign them, broadcast, persist."""

from __future__ import annotations

import hashlib
import json
import os
import signal
import socket
import time

from . import config
from .gossip import GossipNode
from .identity import load_signer
from .server import MeshServer
from .transport import make_transport


def _geo(node: str) -> dict:
    lat, lon = os.environ.get("PHB_LAT"), os.environ.get("PHB_LON")
    if lat and lon:
        try:
            return {"lat": float(lat), "lon": float(lon)}
        except ValueError:
            pass
    h = int(hashlib.sha256(node.encode()).hexdigest(), 16)
    return {
        "lat": round((h % 180000) / 1000.0 - 90.0, 3),
        "lon": round(((h >> 20) % 360000) / 1000.0 - 180.0, 3),
    }


def _latest_page():
    f = config.path("state", "latest_page.json")
    if os.path.exists(f):
        try:
            with open(f, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None
    return None


def _engine_tick():
    try:
        from engine.runtime import tick

        return tick()
    except Exception as exc:
        print(f"[mesh] engine tick failed: {exc}")
        return None


def _insight(page, gstate):
    try:
        from engine.insight import get_insight

        return get_insight(page, gstate)
    except Exception:
        return None


def build_payload(page, node, insight):
    energy = page.get("energy") or {}
    return {
        "coherence": page.get("coherence", 0),
        "stability": page.get("stability", 0),
        "energy": energy.get("magnitude", 0) if isinstance(energy, dict) else 0,
        "temporal_resonance": page.get("temporal_resonance", 0),
        "voxel_integrity": page.get("voxel_integrity", 0),
        "label": os.environ.get("PHB_LABEL") or socket.gethostname(),
        "version": "1.0",
        "geo": _geo(node.signer.id),
        "page": page,
        "insight": insight,
    }


def main(argv=None):
    config.ensure()
    signer = load_signer(config.path("keys", "node.key"))
    transport = make_transport(config.bootstrap_peers())
    node = GossipNode(
        signer, transport, state_path=config.path("state", "network_state.json")
    )
    port = int(os.environ.get("PHB_MESH_PORT", "7070"))
    server = MeshServer(node, port=port).start()
    interval = float(os.environ.get("PHB_TICK", "10"))

    stop = {"flag": False}

    def _stop(*_):
        stop["flag"] = True

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    print(f"[mesh] node {signer.id} on :{port} peers={transport.peers}", flush=True)
    last_key = None
    while not stop["flag"]:
        try:
            page = _latest_page() or _engine_tick()
            if page:
                key = page.get("page_id") or hashlib.sha256(
                    json.dumps(page, sort_keys=True).encode()
                ).hexdigest()[:16]
                if key != last_key:
                    insight = page.get("insight") or _insight(page, node.state.get("global", {}))
                    payload = build_payload(page, node, insight)
                    _, result = node.broadcast("page", payload)
                    last_key = key
                    ok = sum(1 for v in result.values() if v == "ok")
                    print(f"[mesh] broadcast {key} -> {ok}/{len(result)} peers", flush=True)
            added = node.anti_entropy()
            if added:
                print(f"[mesh] discovered {added} peer(s)", flush=True)
        except Exception as exc:
            print(f"[mesh] loop error: {exc}", flush=True)

        slept = 0.0
        while slept < interval and not stop["flag"]:
            time.sleep(min(1.0, interval - slept))
            slept += 1.0

    server.stop()
    node.persist()
    print("[mesh] stopped", flush=True)
