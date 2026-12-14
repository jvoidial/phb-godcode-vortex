import unittest

import phbnet.server as server


class ServerRateTests(unittest.TestCase):
    def setUp(self):
        server._mesh_hits.clear()
        self._old = server.MESH_RATE
        server.MESH_RATE = 2

    def tearDown(self):
        server.MESH_RATE = self._old
        server._mesh_hits.clear()

    def test_limits_after_threshold(self):
        self.assertFalse(server._rate_limited("1.2.3.4"))
        self.assertFalse(server._rate_limited("1.2.3.4"))
        self.assertTrue(server._rate_limited("1.2.3.4"))

    def test_limit_is_per_ip(self):
        server._rate_limited("1.1.1.1")
        server._rate_limited("1.1.1.1")
        self.assertFalse(server._rate_limited("2.2.2.2"))


if __name__ == "__main__":
    unittest.main()
