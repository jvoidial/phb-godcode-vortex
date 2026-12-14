"""Self-certifying signed envelopes.

A node id is derived from its Ed25519 public key, so every envelope carries its
own proof of authorship: anyone recomputes the id and rejects a message whose
signature or identity does not match. Post-quantum signatures (liboqs) ride
along as an optional extra field when the library is available.
"""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid

from nacl.exceptions import BadSignatureError
from nacl.signing import SigningKey, VerifyKey

PROTOCOL_VERSION = 1
CLOCK_SKEW = 300.0
_SIGNED_FIELDS = ("v", "type", "origin", "ts", "nonce", "payload")


def canonical(obj) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))


def node_id(pubkey_hex: str) -> str:
    digest = hashlib.sha256(bytes.fromhex(pubkey_hex)).digest()
    body = base64.b32encode(digest).decode("ascii").lower().rstrip("=")
    return "phb-" + body[:32]


def new_nonce() -> str:
    return uuid.uuid4().hex


class PQSigner:
    """Optional liboqs wrapper. Constructing it raises if liboqs is absent."""

    def __init__(self, algorithm: str = "Dilithium3"):
        import oqs  # raises ImportError when liboqs is unavailable

        self.algorithm = algorithm
        self._sig = oqs.Signature(algorithm)
        self.public_key = self._sig.generate_keypair()
        self._secret_key = self._sig.export_secret_key()

    def sign(self, message: bytes):
        return self.algorithm, b64e(self._sig.sign(message))


class Signer:
    def __init__(self, signing_key: SigningKey, pq: PQSigner | None = None):
        self._sk = signing_key
        self._vk = signing_key.verify_key
        self.pubkey = bytes(self._vk).hex()
        self.id = node_id(self.pubkey)
        self._pq = pq

    @classmethod
    def generate(cls, pq: PQSigner | None = None) -> "Signer":
        return cls(SigningKey.generate(), pq)

    @classmethod
    def from_hex(cls, secret_hex: str, pq: PQSigner | None = None) -> "Signer":
        return cls(SigningKey(bytes.fromhex(secret_hex)), pq)

    def secret_hex(self) -> str:
        return bytes(self._sk).hex()

    def sign(self, env: dict) -> dict:
        env = dict(env)
        env["v"] = PROTOCOL_VERSION
        env["origin"] = self.id
        env["pubkey"] = self.pubkey
        env["algo"] = "ed25519"
        if env.get("ts") is None:
            env["ts"] = time.time()
        if not env.get("nonce"):
            env["nonce"] = new_nonce()
        body = {k: env[k] for k in _SIGNED_FIELDS}
        env["sig"] = b64e(self._sk.sign(canonical(body)).signature)
        if self._pq is not None:
            try:
                env["pq_algo"], env["pq_sig"] = self._pq.sign(canonical(body))
                env["pq_pubkey"] = self._pq.public_key
            except Exception:
                for k in ("pq_algo", "pq_sig", "pq_pubkey"):
                    env.pop(k, None)
        return env


def _verify_pq(env: dict, body: bytes) -> bool:
    if not env.get("pq_sig"):
        return True
    try:
        import oqs

        verifier = oqs.Signature(env.get("pq_algo", "Dilithium3"))
        return verifier.verify(body, b64d(env["pq_sig"]), bytes.fromhex(env["pq_pubkey"]))
    except Exception:
        # liboqs missing: the Ed25519 layer still authenticates the message.
        return True


def verify(env: dict, *, now: float | None = None, max_skew: float = CLOCK_SKEW):
    """Return (ok, reason). Rejects forged, stale, or identity-mismatched data."""
    if not isinstance(env, dict):
        return False, "not_object"
    for key in ("v", "type", "origin", "ts", "nonce", "payload", "pubkey", "sig"):
        if key not in env:
            return False, f"missing_{key}"
    if env["v"] != PROTOCOL_VERSION:
        return False, "bad_version"
    try:
        VerifyKey(bytes.fromhex(env["pubkey"]))
    except Exception:
        return False, "bad_pubkey"
    if node_id(env["pubkey"]) != env["origin"]:
        return False, "origin_mismatch"
    now = time.time() if now is None else now
    try:
        ts = float(env["ts"])
    except (TypeError, ValueError):
        return False, "bad_ts"
    if abs(now - ts) > max_skew:
        return False, "stale"
    body = {k: env[k] for k in _SIGNED_FIELDS}
    try:
        VerifyKey(bytes.fromhex(env["pubkey"])).verify(canonical(body), b64d(env["sig"]))
    except BadSignatureError:
        return False, "bad_signature"
    except Exception:
        return False, "sig_error"
    if not _verify_pq(env, canonical(body)):
        return False, "bad_pq_signature"
    return True, "ok"
