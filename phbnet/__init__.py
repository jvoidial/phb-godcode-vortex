"""PHB mesh: signed, transport-agnostic peer-to-peer state propagation.

Dependency-light (stdlib + PyNaCl) so a bare Termux node can run it. Optional
capabilities (liboqs post-quantum signatures, alternate transports) are detected
at runtime and enabled only when present.
"""

from .wire import PROTOCOL_VERSION, Signer, canonical, verify, node_id
from .identity import load_signer
from .state import empty_state, merge_envelope, aggregate
from .gossip import GossipNode
from .transport import make_transport, HttpTransport, register_transport

__all__ = [
    "PROTOCOL_VERSION", "Signer", "canonical", "verify", "node_id",
    "load_signer", "empty_state", "merge_envelope", "aggregate",
    "GossipNode", "make_transport", "HttpTransport", "register_transport",
]
