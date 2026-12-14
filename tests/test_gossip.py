import unittest

from phbnet.gossip import GossipNode
from phbnet.wire import Signer


class MemTransport:
    def __init__(self):
        self.peers = []
        self.outbox = []

    def publish(self, envelope):
        self.outbox.append(envelope)
        return {}

    def discover(self):
        return set()

    def fetch_state(self):
        return []


class GossipTests(unittest.TestCase):
    def setUp(self):
        self.a = Signer.generate()
        self.b = Signer.generate()
        self.ta, self.tb = MemTransport(), MemTransport()
        self.na = GossipNode(self.a, self.ta, relay=False)
        self.nb = GossipNode(self.b, self.tb, relay=False)

    def test_broadcast_is_merged_by_peer(self):
        env, _ = self.na.broadcast("page", {"coherence": 0.91, "page": {"page_id": "p1"}})
        ok, reason = self.nb.receive(env)
        self.assertTrue(ok, reason)
        self.assertIn(self.a.id, self.nb.state["nodes"])
        self.assertEqual(self.nb.state["pages"][0]["page_id"], "p1")

    def test_duplicate_is_ignored(self):
        env, _ = self.na.broadcast("page", {"coherence": 0.5})
        self.assertTrue(self.nb.receive(env)[0])
        self.assertFalse(self.nb.receive(env)[0])
        self.assertEqual(self.nb.stats["duplicates"], 1)

    def test_forged_message_rejected(self):
        env, _ = self.na.broadcast("page", {"coherence": 0.5})
        env["payload"]["coherence"] = 0.99
        ok, reason = self.nb.receive(env)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_signature")
        self.assertEqual(self.nb.stats["rejected"], 1)

    def test_relay_forwarding(self):
        relay = GossipNode(self.a, self.ta, relay=True)
        env = self.b.sign({"type": "page", "payload": {"coherence": 0.7}})
        before = len(self.ta.outbox)
        relay.receive(env)
        self.assertEqual(len(self.ta.outbox), before + 1)


if __name__ == "__main__":
    unittest.main()
