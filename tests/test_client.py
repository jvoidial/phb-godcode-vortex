import unittest

from phbclient import MeshClient, MeshError, doctor
from phbnet.gossip import GossipNode
from phbnet.server import MeshServer
from phbnet.wire import Signer


class MemTransport:
    def __init__(self):
        self.peers = []

    def publish(self, envelope):
        return {}

    def discover(self):
        return set()

    def fetch_state(self):
        return []


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.node = GossipNode(Signer.generate(), MemTransport(), relay=False)
        self.server = MeshServer(self.node, host="127.0.0.1", port=0).start()
        self.url = f"http://127.0.0.1:{self.server.httpd.server_address[1]}"
        self.client = MeshClient(self.url, timeout=5)

    def tearDown(self):
        self.server.stop()

    def test_health(self):
        data = self.client.health()
        self.assertTrue(data["ok"])
        self.assertEqual(data["node"], self.node.signer.id)
        self.assertIn("peers", data)
        self.assertEqual(data["peer_count"], 0)
        self.assertIn("protocol", data)

    def test_state(self):
        data = self.client.state()
        self.assertIn("nodes", data)
        self.assertIn("pages", data)

    def test_push_signed_envelope(self):
        sender = GossipNode(Signer.generate(), MemTransport(), relay=False)
        envelope, _ = sender.broadcast("page", {"coherence": 0.7, "page": {"page_id": "c1"}})
        result = self.client.push(envelope)
        self.assertTrue(result["ok"])
        self.assertIn(sender.signer.id, self.client.state()["nodes"])

    def test_bad_url_raises(self):
        with self.assertRaises(MeshError):
            MeshClient("http://127.0.0.1:1", timeout=0.5).health()

    def test_doctor_ok(self):
        report = doctor(self.url, timeout=2, min_peers=0)
        self.assertTrue(report["ok"], report)
        names = {c["check"] for c in report["checks"]}
        self.assertIn("mesh.health", names)
        self.assertIn("mesh.state_fresh", names)

    def test_doctor_reports_failure(self):
        report = doctor("http://127.0.0.1:1", timeout=0.5, min_peers=0)
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"][0]["check"], "mesh.health")


if __name__ == "__main__":
    unittest.main()
