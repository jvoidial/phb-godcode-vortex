import unittest

import phb_symbolic as symbolic


class SymbolicProtocolTests(unittest.TestCase):
    def test_describe(self):
        report = symbolic.describe()
        self.assertEqual(report["protocol"], "phb-symbolic")
        self.assertGreaterEqual(len(report["commands"]), 8)
        self.assertIn("vortex_disclosure", report)

    def test_vortex_is_deterministic(self):
        first = symbolic.execute("VORTEX", {"seed": "same"})
        second = symbolic.execute("vortex", {"seed": "same"})
        self.assertTrue(first["ok"])
        self.assertEqual(first["anchor"], second["anchor"])
        self.assertEqual(first["sequence"], second["sequence"])

    def test_geometry_catalog(self):
        result = symbolic.execute("GEOMETRY")
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(result["count"], 10)
        self.assertIn("platonic", result["families"])

    def test_boundary_does_not_confirm_magic(self):
        result = symbolic.execute("CLASSIFY", {"text": "quantum healing and detox"})
        self.assertTrue(result["ok"])
        self.assertIn(result["category"], {"pseudoscience", "magic"})
        self.assertEqual(result["label"], "not science")

    def test_alias_and_ephemeral_cleanse(self):
        portal = symbolic.execute("portal", {"tunnel_url": "https://example.test"})
        self.assertEqual(portal["status"], "open")
        cleanse = symbolic.execute("cleanse")
        self.assertFalse(cleanse["persisted"])
        self.assertNotIn("token", cleanse)

    def test_unknown_command(self):
        result = symbolic.execute("not-a-command")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "unknown_command")


if __name__ == "__main__":
    unittest.main()
