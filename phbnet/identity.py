"""Persistent node identity stored under ~/.phb/keys."""

from __future__ import annotations

import os

from .wire import PQSigner, Signer


def _pq_from_env():
    if os.environ.get("PHB_PQ", "").lower() in ("1", "true", "yes"):
        try:
            return PQSigner(os.environ.get("PHB_PQ_ALGO", "Dilithium3"))
        except Exception:
            return None
    return None


def load_signer(path: str, *, create: bool = True) -> Signer:
    """Load an Ed25519 key from `path`, creating it (mode 0600) if absent."""
    path = os.path.expanduser(path)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            secret = fh.read().strip()
        return Signer.from_hex(secret, _pq_from_env())

    if not create:
        raise FileNotFoundError(path)

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    signer = Signer.generate(_pq_from_env())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(signer.secret_hex())
    return signer
