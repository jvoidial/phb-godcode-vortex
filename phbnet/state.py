"""Merge verified envelopes into a shared, aggregated network state."""

from __future__ import annotations

import time

MAX_PAGES = 50
LIVE_WINDOW = 120.0
_NODE_FIELDS = (
    "coherence", "stability", "energy", "temporal_resonance",
    "voxel_integrity", "label", "geo", "version",
)


def empty_state() -> dict:
    return {
        "updated": 0.0,
        "nodes": {},
        "pages": [],
        "global": {
            "nodes": 0, "known_nodes": 0, "coherence": 0.0, "stability": 0.0,
            "energy": 0.0, "temporal_resonance": 0.0, "voxel_integrity": 0.0,
        },
    }


def _num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def aggregate(state: dict) -> dict:
    nodes = state.get("nodes", {})
    now = time.time()
    live = [n for n in nodes.values() if now - _num(n.get("last_seen")) < LIVE_WINDOW]

    def avg(key):
        vals = [_num(n.get(key)) for n in live if key in n]
        return round(sum(vals) / len(vals), 6) if vals else 0.0

    return {
        "nodes": len(live),
        "known_nodes": len(nodes),
        "coherence": avg("coherence"),
        "stability": avg("stability"),
        "energy": avg("energy"),
        "temporal_resonance": avg("temporal_resonance"),
        "voxel_integrity": avg("voxel_integrity"),
    }


def merge_envelope(state: dict, env: dict) -> bool:
    """Merge one verified envelope. Returns True when the state changed."""
    payload = env.get("payload") or {}
    origin = env["origin"]
    ts = _num(env.get("ts"), time.time())

    node = state["nodes"].setdefault(origin, {"first_seen": ts})
    changed = False
    for key in _NODE_FIELDS:
        if key in payload and node.get(key) != payload[key]:
            node[key] = payload[key]
            changed = True
    if node.get("last_seen") != ts:
        node["last_seen"] = ts
        changed = True
    node["type"] = env.get("type")
    node["pubkey"] = env.get("pubkey")

    if env.get("type") == "page" and isinstance(payload.get("page"), dict):
        page = dict(payload["page"])
        page.setdefault("origin", origin)
        page["insight"] = payload.get("insight")
        state["pages"].insert(0, page)
        del state["pages"][MAX_PAGES:]
        changed = True

    if changed:
        state["updated"] = time.time()
        state["global"] = aggregate(state)
    return changed
