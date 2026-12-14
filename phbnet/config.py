"""Filesystem layout and bootstrap configuration."""

from __future__ import annotations

import json
import os


def home() -> str:
    return os.path.expanduser(os.environ.get("PHB_HOME", "~/.phb"))


def path(*parts: str) -> str:
    return os.path.join(home(), *parts)


def ensure() -> None:
    for sub in ("keys", "state", "logs", "bootstrap"):
        os.makedirs(path(sub), exist_ok=True)


def bootstrap_peers() -> list[str]:
    raw = os.environ.get("PHB_BOOTSTRAP", "").strip()
    peers = [p.strip() for p in raw.split(",") if p.strip()]
    if peers:
        return peers
    for candidate in (path("bootstrap", "nodes.json"), path("bootstrap.json")):
        if os.path.exists(candidate):
            try:
                with open(candidate, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                return [p for p in data.get("peers", []) if isinstance(p, str) and p]
            except Exception:
                continue
    return []
