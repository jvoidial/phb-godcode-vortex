"""Stdlib HTTP surface for a mesh node (no web framework required)."""

from __future__ import annotations

import json
import os
import threading
import time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .wire import PROTOCOL_VERSION

MAX_BODY = 1 << 20
MESH_RATE = int(os.environ.get("PHB_MESH_RATE", "240"))
_mesh_hits = defaultdict(deque)


def _rate_limited(ip: str) -> bool:
    now = time.time()
    queue = _mesh_hits[ip]
    while queue and queue[0] < now - 60:
        queue.popleft()
    queue.append(now)
    return len(queue) > MESH_RATE


def make_handler(node):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def _send(self, code, obj):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/phb/health":
                return self._send(200, {
                    "ok": True,
                    "node": node.signer.id,
                    "protocol": PROTOCOL_VERSION,
                    "relay": node.relay,
                    "peers": list(node.transport.peers),
                    "peer_count": len(node.transport.peers),
                    "state_updated": node.state.get("updated", 0),
                    "stats": node.stats,
                })
            if path == "/phb/peers":
                return self._send(200, {
                    "peers": node.transport.peers,
                    "count": len(node.transport.peers),
                })
            if path == "/phb/state":
                return self._send(200, node.snapshot())
            return self._send(404, {"error": "not_found"})

        def do_POST(self):
            if urlparse(self.path).path != "/phb/push":
                return self._send(404, {"error": "not_found"})
            if _rate_limited(self.client_address[0]):
                return self._send(429, {"error": "rate_limited"})
            try:
                length = int(self.headers.get("Content-Length", 0))
            except (TypeError, ValueError):
                length = 0
            if length <= 0 or length > MAX_BODY:
                return self._send(413, {"error": "bad_length"})
            try:
                env = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception:
                return self._send(400, {"error": "bad_json"})
            ok, reason = node.receive(env)
            return self._send(200 if ok else 400, {"ok": ok, "reason": reason})

    return Handler


class MeshServer:
    def __init__(self, node, host=None, port=7070):
        host = host or os.environ.get("PHB_MESH_HOST", "127.0.0.1")
        self.node = node
        self.httpd = ThreadingHTTPServer((host, port), make_handler(node))
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
