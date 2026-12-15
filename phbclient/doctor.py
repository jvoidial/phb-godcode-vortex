"""One-command health check for a live node.

Checks the mesh listener, peer reachability, state freshness, the API, and the
public tunnel. Returns a machine-readable report so it can run from cron.
"""

from __future__ import annotations

import time
import urllib.request

from phbnet.urlsafe import require_http_url

from .client import MeshClient, MeshError


def _http_ok(url: str, timeout: float) -> tuple[bool, str]:
    try:
        require_http_url(url)
        with urllib.request.urlopen(url, timeout=timeout) as response:  # nosec B310 - URL validated above
            return response.status == 200, f"HTTP {response.status}"
    except Exception as exc:
        return False, str(exc)


def doctor(mesh_url: str, api_url: str | None = None, tunnel_file: str | None = None,
           timeout: float = 5.0, max_age: float = 120.0, min_peers: int = 1) -> dict:
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    try:
        client = MeshClient(mesh_url, timeout=timeout)
    except ValueError as exc:
        add("mesh.client", False, str(exc))
        return {"ok": False, "checks": checks}

    health = {}
    try:
        health = client.health()
        add("mesh.health", health.get("ok") is True, health.get("node", ""))
    except MeshError as exc:
        add("mesh.health", False, str(exc))

    peers = health.get("peers", []) or []
    add("mesh.peers", len(peers) >= min_peers, f"{len(peers)} peer(s), need {min_peers}")

    reachable = 0
    for peer in peers[:10]:
        ok, _ = _http_ok(peer.rstrip("/") + "/phb/health", timeout)
        reachable += 1 if ok else 0
    if peers:
        add("mesh.peer_reachability", reachable > 0, f"{reachable}/{min(len(peers), 10)} reachable")

    try:
        state = client.state()
        updated = float(state.get("updated") or 0)
        age = time.time() - updated if updated else None
        fresh = age is None or age <= max_age
        add("mesh.state_fresh", fresh, "no pages yet" if age is None else f"{age:.0f}s old")
    except MeshError as exc:
        add("mesh.state_fresh", False, str(exc))

    if api_url:
        ok, detail = _http_ok(api_url.rstrip("/") + "/health", timeout)
        add("api.health", ok, detail)

    if tunnel_file:
        try:
            with open(tunnel_file, "r", encoding="utf-8") as fh:
                url = fh.read().strip()
        except Exception as exc:
            url, add_err = "", str(exc)
            add("tunnel.url", False, add_err)
        else:
            if url:
                ok, detail = _http_ok(url.rstrip("/") + "/health", timeout)
                add("tunnel.uplink", ok, detail)
            else:
                add("tunnel.url", False, "empty tunnel file")

    return {"ok": all(c["ok"] for c in checks), "checks": checks}
