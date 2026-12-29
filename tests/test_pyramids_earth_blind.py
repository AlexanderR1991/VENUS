"""Regression, geometric controls and an external-grid smoke test."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import earth_blind as earth


class EarthBlindTests(unittest.TestCase):
    def test_reference(self):
        ref = json.loads((ROOT / "research/earth-blind/results.json").read_text())
        self.assertEqual(earth.benchmark(), ref)
        self.assertEqual([w["after_control"] for w in ref["windows"][-6:]], [3, 5, 0, 0, 0, 0])
        self.assertEqual(len(ref["hits"]), 99)
        self.assertEqual(ref["unmatched"], 98)

    def test_flat_top_vs_hills_on_slope(self):
        y, x = np.indices((63, 63)) - 31
        plane = .1*x + .3*y
        for ratio in [1, 2]:
            for box in [True, False]:
                with self.subTest(ratio=ratio, box=box):
                    radius = np.maximum(abs(x), ratio*abs(y)) if box else np.hypot(x, ratio*y)
                    z = plane + 20*np.clip(2*(1-radius/10), 0, 1)
                    report = earth.search(z, 10, 10, [200], ratio)
                    self.assertEqual(report["windows"][0]["centres"], 31**2)
                    if box:
                        hit, = report["hits"]
                        self.assertEqual((hit["col"], hit["row"], hit["flat_fraction"]), (31, 31, .5))
                    else:
                        self.assertFalse(report["hits"])

    def test_no_data_and_invalid_sizes(self):
        for grid, lengths in [(np.full((30, 30), np.nan), [100]),
                              (np.ones((30, 30)), [20]), (np.ones((30, 30)), [900])]:
            with self.assertRaises(ValueError):
                earth.search(grid, 10, 10, lengths)

    def test_external_csv(self):
        y, x = np.indices((63, 63)) - 31
        z = 20*np.clip(2*(1-np.maximum(abs(x), 2*abs(y))/10), 0, 1)
        with tempfile.TemporaryDirectory() as folder:
            csv = Path(folder) / "grid.csv"
            np.savetxt(csv, z, delimiter=",")
            output = subprocess.check_output([
                sys.executable, str(ROOT / "tools/earth_blind.py"), "--csv", str(csv),
                "--dx", "10", "--dy", "10", "--lengths", "200", "--aspect", "2"])
        report = json.loads(output)
        self.assertEqual(report["hits"][0]["r"], 1.)
        self.assertNotIn("landmarks", report)
