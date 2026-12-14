"""Transport abstraction.

HTTP gossip is the always-available default and works through tunnels/NAT
relays. Alternate transports (for example a libp2p host) can be registered at
runtime, so the node core never depends on a specific network stack.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request

from .urlsafe import require_http_url
from .wire import canonical


class TransportError(RuntimeError):
    pass


class HttpTransport:
    def __init__(self, peers, timeout=4.0, retries=2, **_):
        self.peers = [require_http_url(p.rstrip("/")) for p in peers if p]
        self.timeout = timeout
        self.retries = retries

    def _post(self, url, obj):
        url = require_http_url(url)
        req = urllib.request.Request(
            url, data=canonical(obj),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # nosec B310 - peers validated in __init__
            return json.loads(resp.read().decode() or "{}")

    def _get(self, url):
        url = require_http_url(url)
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # nosec B310 - peers validated in __init__
            return json.loads(resp.read().decode() or "{}")

    def publish(self, envelope) -> dict:
        results = {}
        for peer in list(self.peers):
            last_error = None
            for attempt in range(self.retries + 1):
                try:
                    self._post(peer + "/phb/push", envelope)
                    results[peer] = "ok"
                    last_error = None
                    break
                except Exception as exc:
                    last_error = exc
                    if attempt < self.retries:
                        time.sleep(0.5 * (2 ** attempt))
            if last_error is not None:
                results[peer] = f"error: {last_error}"
        return results

    def discover(self):
        found = set()
        for peer in list(self.peers):
            try:
                for item in self._get(peer + "/phb/peers").get("peers", []):
                    if item:
                        found.add(item.rstrip("/"))
            except Exception:
                continue
        return found

    def fetch_state(self):
        states = []
        for peer in list(self.peers):
            try:
                states.append(self._get(peer + "/phb/state"))
            except Exception:
                continue
        return states


_TRANSPORTS = {"http": HttpTransport}


def register_transport(name: str, factory) -> None:
    _TRANSPORTS[name.lower()] = factory


def make_transport(peers, mode=None, **kwargs):
    mode = (mode or os.environ.get("PHB_TRANSPORT", "http")).lower()
    if mode in _TRANSPORTS:
        return _TRANSPORTS[mode](peers, **kwargs)
    module_path = os.environ.get("PHB_TRANSPORT_MODULE")
    if module_path:
        import importlib
        module = importlib.import_module(module_path)
        return module.make(peers, **kwargs)
    raise TransportError(f"unknown transport '{mode}'; set PHB_TRANSPORT=http")
