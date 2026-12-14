"""Gossip node: verify, dedupe, merge, persist and re-broadcast envelopes."""

from __future__ import annotations

import json
import os
import threading
import time

from .state import empty_state, merge_envelope
from .wire import verify

SEEN_TTL = 900.0


class GossipNode:
    def __init__(self, signer, transport, *, state_path=None, relay=True, log=None):
        self.signer = signer
        self.transport = transport
        self.state_path = state_path
        self.relay = relay
        self.state = empty_state()
        self._seen = {}
        self._lock = threading.RLock()
        self._listeners = []
        self._log = log or (lambda *a: None)
        self.stats = {"received": 0, "rejected": 0, "sent": 0, "duplicates": 0}
        self._load()

    def add_listener(self, fn):
        self._listeners.append(fn)

    def _prune(self):
        cutoff = time.time() - SEEN_TTL
        for nonce, ts in list(self._seen.items()):
            if ts < cutoff:
                del self._seen[nonce]

    def _load(self):
        if self.state_path and os.path.exists(self.state_path):
            try:
                with open(self.state_path, "r", encoding="utf-8") as fh:
                    self.state = json.load(fh)
            except Exception:
                self.state = empty_state()

    def snapshot(self) -> dict:
        return {
            "node": self.signer.id,
            "pubkey": self.signer.pubkey,
            "updated": self.state.get("updated", 0),
            "global": self.state.get("global", {}),
            "nodes": self.state.get("nodes", {}),
            "pages": self.state.get("pages", []),
            "stats": dict(self.stats),
        }

    def persist(self):
        if not self.state_path:
            return
        os.makedirs(os.path.dirname(self.state_path) or ".", exist_ok=True)
        tmp = self.state_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.snapshot(), fh, indent=2)
        os.replace(tmp, self.state_path)

    def broadcast(self, mtype: str, payload: dict):
        env = self.signer.sign({"type": mtype, "payload": payload})
        with self._lock:
            self._seen[env["nonce"]] = time.time()
            merge_envelope(self.state, env)
        self.persist()
        result = self.transport.publish(env)
        self.stats["sent"] += 1
        return env, result

    def receive(self, env: dict):
        ok, reason = verify(env)
        if not ok:
            self.stats["rejected"] += 1
            self._log("reject", reason, env.get("origin"))
            return False, reason
        with self._lock:
            if env["nonce"] in self._seen:
                self.stats["duplicates"] += 1
                return False, "duplicate"
            self._seen[env["nonce"]] = time.time()
            self._prune()
            changed = merge_envelope(self.state, env)
            self.stats["received"] += 1
        if changed:
            self.persist()
            for fn in list(self._listeners):
                try:
                    fn(env, self.state)
                except Exception:
                    pass
            if self.relay:
                self.transport.publish(env)
        return True, "ok"

    def add_peer(self, peer: str) -> bool:
        peer = peer.rstrip("/")
        if peer and peer not in self.transport.peers:
            self.transport.peers.append(peer)
            return True
        return False

    def anti_entropy(self) -> int:
        try:
            found = self.transport.discover()
        except Exception:
            return 0
        return sum(1 for peer in found if self.add_peer(peer))
