"""PHB mesh: signed, transport-agnostic peer-to-peer state propagation.

Dependency-light (stdlib + PyNaCl) so a bare Termux node can run it. Optional
capabilities (liboqs post-quantum signatures, alternate transports) are detected
at runtime and enabled only when present.

Public names are imported lazily so lightweight helpers such as
``phbnet.urlsafe`` do not pull in PyNaCl.
"""

from __future__ import annotations

from importlib import import_module

__all__ = [
    "PROTOCOL_VERSION", "Signer", "canonical", "verify", "node_id",
    "load_signer", "empty_state", "merge_envelope", "aggregate",
    "GossipNode", "make_transport", "HttpTransport", "register_transport",
]

_EXPORTS = {
    "PROTOCOL_VERSION": (".wire", "PROTOCOL_VERSION"),
    "Signer": (".wire", "Signer"),
    "canonical": (".wire", "canonical"),
    "verify": (".wire", "verify"),
    "node_id": (".wire", "node_id"),
    "load_signer": (".identity", "load_signer"),
    "empty_state": (".state", "empty_state"),
    "merge_envelope": (".state", "merge_envelope"),
    "aggregate": (".state", "aggregate"),
    "GossipNode": (".gossip", "GossipNode"),
    "make_transport": (".transport", "make_transport"),
    "HttpTransport": (".transport", "HttpTransport"),
    "register_transport": (".transport", "register_transport"),
}


def __getattr__(name: str):
    try:
        module_name, attribute = _EXPORTS[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    value = getattr(import_module(module_name, __name__), attribute)
    globals()[name] = value
    return value
