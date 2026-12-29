"""Check the material of the browser experiment without a network or browser."""
import json
import unittest

import numpy as np

from tools.blind_trial import OUTPUT, SIZE, check, pixels
from tools.pyramid_layers import pyramid_scan
from tools.pyramid_sidelook import combined_scan
from tools.pyramid_recovery import matches


class BlindTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(OUTPUT.read_text(encoding="utf8"))["cases"]

    def test_published_data_reproduces_from_verified_tiles(self):
        check()
        self.assertLess(OUTPUT.stat().st_size, 500_000)
        self.assertEqual(len(self.cases), 7)
        self.assertEqual(len({case["tile"] for case in self.cases}), 7)

    def test_second_pattern_is_scored_at_the_right_location(self):
        for case in self.cases:
            pose = case["pose"]
            truth = tuple(pose[key] for key in ("x", "y", "side_px", "deg"))
            for key in ("base", "added", "adjacent"):
                hits, _ = combined_scan(pixels(case[key]).astype('f'))
                self.assertEqual(bool(hits), case[key]["strict"])
                if hits:
                    self.assertTrue(matches([truth], hits))
                if key == "base":
                    self.assertFalse(hits)

    def test_only_the_square_changes(self):
        y, x = np.indices((SIZE, SIZE))
        for case in self.cases:
            with self.subTest(case=case["id"]):
                pose = case["pose"]
                base, added = pixels(case["base"]), pixels(case["added"])
                radius = pose["side_px"]/2
                delta = ((x-pose["x"]) + 1j*(y-pose["y"])) * np.exp(-1j*np.deg2rad(pose["deg"]))
                outside = np.maximum(abs(delta.real), abs(delta.imag)) > radius + 1e-6
                self.assertTrue(np.array_equal(base[outside], added[outside]))
                self.assertGreater(np.count_nonzero(base != added), .95 * pose["side_px"]**2)
                self.assertTrue(np.all(added > 0) and np.all(base > 0))

    def test_reported_signals_are_at_the_inserted_location(self):
        found = 0
        for case in self.cases:
            with self.subTest(case=case["id"]):
                pose = case["pose"]
                truth = tuple(pose[key] for key in ("x", "y", "side_px", "deg"))
                hits, _ = pyramid_scan(pixels(case["added"]).astype('f'))
                self.assertEqual(bool(matches([truth], hits)), case["added"]["detected"])
                self.assertFalse(case["base"]["detected"])
                found += bool(hits)
        self.assertEqual(found, 6)


if __name__ == "__main__":
    unittest.main()
