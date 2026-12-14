"""URL validation for network-facing configuration."""

from __future__ import annotations

from urllib.parse import urlparse


def require_http_url(url: str) -> str:
    """Return url if it is an absolute http(s) URL, otherwise raise ValueError."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must be an absolute http(s) URL")
    return url
