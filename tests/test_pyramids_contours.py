"""Exploratory contrasts, with real missing-data semantics and fixed-pose repeats."""
import json
import unittest

import numpy as np

from tools.survey_contours import FAMILIES, scan


def disk(size=256, centre=128.5, radius=16):
    y, x = np.indices((size, size), dtype="f") - centre
    return np.where(np.hypot(x, y) <= radius, 60., 140.).astype("f")


class ContourTests(unittest.TestCase):
    def test_scales_and_contrast(self):
        for factor in (2, 4, 8):
            centre = (31+.5)*factor - .5
            z = disk(size=63*factor, centre=centre, radius=8*factor)
            result = scan(z, z)
            json.dumps(result, allow_nan=False)
            self.assertEqual(set(result), set(FAMILIES))
            best = result["dark"]["best"]
            self.assertEqual(best["radius_px"], 8*factor)
            self.assertEqual(best["score"], .8)
            self.assertEqual(best["opposite"], best["score"])
            self.assertEqual(best["controls"], 8)
            self.assertEqual(best["control_max"], 0.)
            self.assertLessEqual(abs(best["x"]-centre), factor*2)
            self.assertLessEqual(abs(best["y"]-centre), factor*2)

    def test_round_rim_and_inverted_or_shifted_look(self):
        y, x = np.indices((256, 256), dtype="f") - 128.5
        z = 80 + 95*(np.abs(np.hypot(x, y)-16) < 2)
        for other in (255-z, np.roll(z, 40, axis=1)):
            arc = scan(z, other)["arc"]["best"]
            self.assertEqual((arc["kind"], arc["sign"]), ("rim", 1))
            self.assertEqual((arc["x"], arc["y"]), (128.5, 128.5))
            self.assertGreater(arc["score"], .8)
            self.assertEqual(arc["opposite"], 0.)

    def test_turn_is_not_reoptimised(self):
        y, x = np.indices((256, 256), dtype="f") - 128.5

        def corner(x, y):
            return 80 + 100*(((abs(x)<2) & (y>=-2) & (y<=18)) |
                             ((abs(y)<2) & (x>=-2) & (x<=18)))

        z = corner(x, y)
        turn = scan(z, corner(-x, y))["junction"]["best"]
        self.assertEqual((turn["start_deg"], turn["opening_deg"]), (0, 90))
        self.assertGreater(turn["score"], .8)
        self.assertEqual(turn["opposite"], 0.)
        dark = scan(255-z)["junction"]["best"]
        self.assertEqual(dark["sign"], -1)
        self.assertIsNone(dark["opposite"])
        repeated = scan(np.maximum(z, corner(x-32, y)))["junction"]["best"]
        self.assertEqual(repeated["control_max"], repeated["score"])

    def test_flat_step_ramp_and_straight_stripe(self):
        _, x = np.indices((256, 256), dtype="f")
        for z in (0*x, .5*x, 60+100*(x>128), 60+100*(abs(x-128)<2)):
            self.assertTrue(all(v["best"] is None for v in scan(z).values()))

    def test_gaps_and_finite_zero(self):
        z = disk()
        self.assertEqual(scan(z, 0*z)["dark"]["best"]["opposite"], 0.)
        other = z.copy()
        other[129, 129] = np.nan
        result = scan(z, other)
        self.assertIsNone(result["dark"]["best"]["opposite"])
        self.assertEqual(result["arc"]["best"]["kind"], "edge")
        self.assertLess(scan(other)["dark"]["tested"], result["dark"]["tested"])
        for empty in [np.full_like(z, np.nan), np.zeros((53, 400))]:
            self.assertTrue(all(r == {"tested": 0, "best": None} for r in scan(empty).values()))
        # Exactly one centre fits. Even an off-axis void in a corner vetoes it.
        tiny = np.zeros((54, 54), "f")
        self.assertEqual(scan(tiny)["arc"]["tested"], 1)
        tiny[0, 0] = np.nan
        self.assertEqual(scan(tiny)["arc"]["tested"], 0)

    def test_invalid_inputs(self):
        for bad in (np.array([]), np.empty((1, 0)), [[-1]], [[256]], [[np.inf]]):
            with self.assertRaises(ValueError):
                scan(bad)
        with self.assertRaises(ValueError):
            scan(disk(), disk()[:-1])
