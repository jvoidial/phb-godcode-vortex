import unittest

from engine.runtime import tick


class RuntimeTests(unittest.TestCase):
    def test_tick_shape(self):
        page = tick(seed=42)
        for key in ("page_id", "coherence", "stability", "sequence", "voxels",
                    "veil", "energy", "thresholds", "geometry",
                    "quantum_control", "chronovisor", "temporal_resonance"):
            self.assertIn(key, page)
        self.assertEqual(len(page["sequence"]), 7)
        self.assertTrue(page["chronovisor"]["samples"])

    def test_tick_is_deterministic_for_seed(self):
        self.assertEqual(tick(seed=7)["page_id"], tick(seed=7)["page_id"])


if __name__ == "__main__":
    unittest.main()
