"""Offline checks for two-ring relief ranking and shifted reference windows."""
import json
import math
from pathlib import Path
import sys
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import earth_rings as rings


class RingsTests(unittest.TestCase):
    def test_round_hill_and_sector_support(self):
        y, x = np.mgrid[-20:21, -20:21] * 20
        distance = np.hypot(x, y)
        hill = 60 * np.clip(1 - distance/70, 0, 1)
        result = rings.peaks(hill, 20, 20)
        self.assertEqual(result["centres_km2"], 13*13*20*20/1e6)
        self.assertEqual(len(result["hits"]), 1)  # relief alone admits a round hill
        for inner, outer in [(120, 180), (210, 270)]:
            for n in (1, 2):
                z = hill.copy()
                ring = (distance >= inner) & (distance <= outer)
                z[ring & (x > 0) & (abs(y) < .41*x)] = 40
                if n == 2:
                    z[ring & (x < 0) & (abs(y) < -.41*x)] = 40
                centres = [(p["row"], p["col"]) for p in rings.peaks(z, 20, 20)["hits"]]
                self.assertEqual((20, 20) in centres, n == 1)

    def test_invalid_grid_and_border(self):
        for z, dx in [(np.ones((10, 10)), 25), (np.ones((40, 40)), 0),
                      (np.full((40, 40), np.nan), 30)]:
            with self.assertRaises(ValueError):
                rings.peaks(z, dx, 25)
        z = np.zeros((40, 40))
        z[5, 5] = 160
        self.assertFalse(rings.peaks(z, 30, 30)["hits"])

    def test_shifted_references_on_synthetic_hgt(self):
        # Absolute indices from 30 N, 31 E, independent of the window helper.
        # Distinct offsets on either side expose swapped east and west windows.
        dem = np.zeros((3601, 3601), dtype=">i2")
        markers = [("dahshur", "bent", 29.7902357, 31.20946815),
                   ("dahshur", "red", 29.8085513, 31.20624445),
                   ("saqqara", "Djoser", 29.87122, 31.21657)]
        expected = []
        for field, name, lat, lon in markers:
            y, x = (30-lat)*3600, (lon-31)*3600
            for shift, suffix, offset in [(-216, "west", -1), (0, "", 0), (216, "east", 1)]:
                row, col = round(y)+offset, round(x)+shift
                dem[row, col] = 200
                key = field if not suffix else (suffix if field == "dahshur" else field+"_"+suffix)
                expected.append((key, name, row-y, round(x)-x))
        with mock.patch.object(rings, "read_tile", return_value=(dem, "synthetic")):
            report = rings.run(Path("."))
        for key, name, dr, dc in expected:
            dx, dy = report[key]["spacing_m"]
            match = report[key]["within_60m"][name]
            self.assertIsNotNone(match, (key, name))
            self.assertEqual(match["offset_m"], round(math.hypot(dc*dx, dr*dy), 1))

    def test_reference_and_separation(self):
        result = json.loads((ROOT / "research/earth-blind/rings.json").read_text())
        z, digest = rings.load_giza()
        self.assertEqual(result["giza_sha256"], digest)
        self.assertEqual(result["giza"], rings.evaluate(z, rings.DX, rings.DY, rings.landmarks()))
        for key in ["giza", "dahshur", "west", "east", "saqqara", "saqqara_west", "saqqara_east"]:
            dx, dy = result[key]["spacing_m"]
            hits = result[key]["hits"]
            for i, p in enumerate(hits):
                self.assertGreaterEqual(min(p["fall_m"]), 10)
                for q in hits[:i]:
                    self.assertGreaterEqual(min(q["fall_m"]), min(p["fall_m"]))
                    distance = math.hypot((p["col"]-q["col"])*dx, (p["row"]-q["row"])*dy)
                    self.assertGreaterEqual(distance, 180)
