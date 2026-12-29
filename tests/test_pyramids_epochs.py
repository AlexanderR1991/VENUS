"""Regression tests for the two independent geometry calculations."""
from math import dist, floor, hypot
from pathlib import Path
import shutil
import subprocess
import unittest

from tools.jelitto_epochs import CHAMBERS, MERCURY, PLATEAU, epoch, position, scan, shape


class EpochTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = list(scan())

    def test_interval(self):
        self.assertEqual(len(self.pairs), 1246)
        self.assertEqual([p.orbit for p in self.pairs], list(range(-19510, -18264)))
        self.assertTrue(all(-2699 <= p.aphelion_year < -2399 for p in self.pairs))
        self.assertLess(2000+100*epoch(-19511+.5), -2699)
        self.assertGreaterEqual(2000+100*epoch(-18264+.5), -2399)

    def test_mercury_apsides(self):
        for k in (-19510, -19231, -18265):
            self.assertAlmostEqual((epoch(k+.5)-epoch(k))*36525, 43.984674905, places=7)
            for turns, sign in ((k, -1), (k+.5, 1)):
                t = epoch(turns)
                ecc = .20563661 + t*.00002123
                self.assertAlmostEqual(hypot(*position(MERCURY, t)), .38709843*(1+sign*ecc))
        with self.assertRaises(ValueError):
            position(MERCURY, 10.88)  # 3088 requires the separate P5 vectors.

    def test_axis_fit(self):
        self.assertEqual(shape(((0, 0, 0), (3, 4, 0), (8, 0, 0))), (.375, .5))
        self.assertEqual(shape(((2, 1, 0), (2, 7, -8), (2, 17, 0))), (.375, .5))
        for p in self.pairs:
            self.assertAlmostEqual(p.worst_fraction,
                                   max(p.inside_m/dist(CHAMBERS[0], CHAMBERS[2]),
                                       p.plateau_m/dist(PLATEAU[0], PLATEAU[2])))

    def test_minima(self):
        joint = min(self.pairs, key=lambda p: p.worst_fraction)
        single = min(self.pairs, key=lambda p: p.plateau_m)
        for row, expected in ((joint, (2633, .83, 26.27, 2.81)), (single, (2673, 2.96, 20.97, 3.97))):
            self.assertEqual((1-floor(row.aphelion_year), round(row.inside_m, 2),
                              round(row.plateau_m, 2), round(row.worst_fraction*100, 2)), expected)

    @unittest.skipUnless(shutil.which('node'), 'Run the sun-model test separately with Node.js 22+')
    def test_interactive_geometry(self):
        subprocess.run(['node', 'tests/test_sun_model.mjs'], check=True,
                       cwd=Path(__file__).resolve().parents[1], timeout=30)


if __name__ == '__main__':
    unittest.main()
