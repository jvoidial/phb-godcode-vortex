import time
import unittest

from phbnet.wire import Signer, canonical, node_id, verify


class WireTests(unittest.TestCase):
    def setUp(self):
        self.signer = Signer.generate()

    def _env(self, payload=None, ts=None):
        return self.signer.sign({"type": "page", "payload": payload or {"coherence": 0.9}, "ts": ts})

    def test_roundtrip(self):
        env = self._env()
        ok, reason = verify(env)
        self.assertTrue(ok, reason)
        self.assertEqual(env["origin"], node_id(env["pubkey"]))

    def test_tampered_payload_rejected(self):
        env = self._env()
        env["payload"]["coherence"] = 1.0
        ok, reason = verify(env)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_signature")

    def test_identity_spoof_rejected(self):
        env = self._env()
        other = Signer.generate()
        env["origin"] = other.id
        ok, reason = verify(env)
        self.assertFalse(ok)
        self.assertEqual(reason, "origin_mismatch")

    def test_stale_rejected(self):
        env = self._env(ts=time.time() - 10_000)
        ok, reason = verify(env)
        self.assertFalse(ok)
        self.assertEqual(reason, "stale")

    def test_missing_field(self):
        env = self._env()
        del env["sig"]
        ok, reason = verify(env)
        self.assertFalse(ok)
        self.assertEqual(reason, "missing_sig")

    def test_canonical_is_order_independent(self):
        self.assertEqual(canonical({"a": 1, "b": 2}), canonical({"b": 2, "a": 1}))


if __name__ == "__main__":
    unittest.main()
