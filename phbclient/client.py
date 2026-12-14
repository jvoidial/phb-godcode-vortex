"""Minimal mesh client that runs anywhere Python runs.

No third-party packages, so it works on Linux, macOS, Windows, Termux, and
Python embedded in other apps. Use it to observe a node or push a signed
envelope produced elsewhere.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from phbnet.urlsafe import require_http_url


class MeshError(RuntimeError):
    pass


class MeshClient:
    def __init__(self, base_url: str = "http://127.0.0.1:7070", timeout: float = 10.0, token: str | None = None):
        self.base = require_http_url(base_url.rstrip("/"))
        self.timeout = float(timeout)
        self.token = token

    def _request(self, path: str, payload: dict | None = None) -> dict:
        headers = {"Accept": "application/json"}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        request = urllib.request.Request(
            self.base + path, data=data, headers=headers, method="POST" if data is not None else "GET"
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:  # nosec B310 - base validated in __init__
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            raise MeshError(f"HTTP {exc.code}: {body}") from exc
        except Exception as exc:
            raise MeshError(str(exc)) from exc

    def health(self) -> dict:
        return self._request("/phb/health")

    def peers(self) -> list:
        return self._request("/phb/peers").get("peers", [])

    def state(self) -> dict:
        return self._request("/phb/state")

    def push(self, envelope: dict) -> dict:
        return self._request("/phb/push", envelope)
