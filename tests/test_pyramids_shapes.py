"""Small local controls for directional replay. The full survey runs separately."""
import json
import unittest

import numpy as np

from tools import module_rows, pyramid_refine, pyramid_sidelook
from tools.benchmark_sidelook import render
from tools.pyramid_layers import pyramid_scan
from tools.pyramid_pairs import FixedLook
from tools.survey_shapes import scan


class DirectionalShapesTest(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 256), 120, 'f')
        self.truth = [(128, 128, 64, 135)]
        self.b = render(self.base, self.truth, 60, 'B')

    def test_strict_matches_frozen_sidelook_and_keeps_split_axis(self):
        # The equivalent square angle of 45 degrees describes the wrong split.
        for theta in (15, 123, 135):
            with self.subTest(angle=theta):
                z = render(self.base, [(128, 128, 64, theta)], 60, 'B')
                original, counts = pyramid_sidelook.sidelook_scan(z)
                expected, = pyramid_sidelook.strict_hits(original)
                r = scan(z, z)['sidelook']
                self.assertEqual(r['tested'], counts['tested'])
                self.assertEqual(r['proposed'], counts['proposed'])
                hit, = r['hits']
                for k in ('x', 'y', 'side_px', 'deg', 'split_deg', 'score', 'side_seams'):
                    self.assertEqual(hit[k], expected[k])
                self.assertTrue(hit['oppositeStrict'])
                self.assertAlmostEqual(hit['score'], hit['opposite'], places=4)
                self.assertEqual(hit['side_seams'], hit['oppositeSeams'])
                self.assertGreaterEqual(r['best']['score'], hit['score'])

    def test_high_diagnostic_score_is_not_a_strict_hit(self):
        fake = render(self.base, self.truth, 60, 'two_tone')
        r = scan(fake, self.b)['sidelook']
        self.assertGreaterEqual(r['best']['score'], pyramid_sidelook.LIMIT)
        self.assertFalse(r['best']['four_face'])
        self.assertFalse(r['best']['strict'])
        self.assertFalse(r['hits'])
        opposite = scan(self.b, fake)['sidelook']['hits'][0]
        self.assertGreaterEqual(opposite['opposite'], pyramid_sidelook.LIMIT)
        self.assertFalse(opposite['oppositeStrict'])

    def test_fixed_opposite_is_not_a_second_optimisation(self):
        shifted = np.roll(self.b, 35, axis=1)
        self.assertTrue(scan(shifted)['sidelook']['hits'])
        hit = scan(self.b, shifted)['sidelook']['hits'][0]
        self.assertIsNotNone(hit['opposite'])
        self.assertFalse(hit['oppositeStrict'])

    def test_missing_opposite_distinguished_from_flat_and_absent(self):
        single = scan(self.b)
        self.assertIsNone(single['pairedTests'])
        self.assertIsNone(single['pairPass'])
        self.assertIsNone(single['sidelook']['hits'][0]['opposite'])
        masked = self.b.copy()
        masked[128, 128] = np.nan
        hit = scan(self.b, masked)['sidelook']['hits'][0]
        self.assertIsNone(hit['opposite'])
        self.assertIsNone(hit['oppositeStrict'])
        hit = scan(self.b, self.base)['sidelook']['hits'][0]
        self.assertEqual(hit['opposite'], 0)
        self.assertFalse(hit['oppositeStrict'])
        empty = scan(np.full_like(self.b, np.nan), self.b)
        self.assertEqual(empty['pairedTests'], 0)
        self.assertEqual(empty['sidelook']['tested'], 0)
        self.assertIsNone(empty['sidelook']['best'])
        self.assertIsNone(empty['best'])
        json.dumps(empty, allow_nan=False)

    def test_parity_with_refinement_and_paired_observer(self):
        noisy = self.base + np.random.default_rng(42).normal(
            0, 24, self.base.shape).astype('f')
        weak = render(noisy, [(128, 128, 45, 38)], 20, 'A')
        strong = render(self.base, [(128, 128, 64, 18)], 65, 'A')
        for z, kind in ((weak, 'refine'), (strong, 'standard')):
            with self.subTest(kind=kind):
                before = z.copy()
                a, b, diag = pyramid_refine.scan(z)
                observer = FixedLook(z)
                pyramid_scan(z, observe=observer)
                r = scan(z, z)
                self.assertEqual(r['pairedTests'], observer.tested)
                self.assertEqual(r['pairPass'], observer.passed)
                self.assertEqual(r['standardHits'], len(a))
                self.assertEqual(r['refineHits'], len(a)+len(b))
                self.assertEqual(r['standardTests'], diag['proposals'])
                self.assertEqual(r['localPoses'], diag['poses'])
                hit, = r['reports'][kind]
                for k in ('x', 'y', 'deg', 'side_px', 'score'):
                    self.assertEqual(hit[k], (a+b)[0][k])
                self.assertGreaterEqual(hit['opposite'], .65)
                np.testing.assert_array_equal(before, z)
                json.dumps(r, allow_nan=False)

    def test_grid_and_module_locations_survive(self):
        z = self.base.copy()
        for a in (96, 128, 160):
            z[a-1:a+2, 96:161] = 205
            z[96:161, a-1:a+2] = 205
        g = scan(z, z)
        self.assertEqual(g['gridHits'], 1)
        grid, = g['reports']['grid']
        self.assertEqual(grid['score'], grid['opposite'])
        self.assertIn('width_px', grid)
        z = module_rows.inject(self.base, (56, 128), (48, 0))
        m = scan(z, self.base)
        self.assertEqual(m['moduleHits'], 1)
        row, = m['reports']['modules']
        self.assertFalse(row['opposite']['passed'])
        self.assertEqual(row['dx'], row['opposite']['dx'])
        json.dumps(m, allow_nan=False)

    def test_invalid_images(self):
        for bad in ([], self.base[:2], np.zeros((2, 64, 64)),
                    self.base+150, self.base-150, np.full_like(self.base, np.inf)):
            with self.assertRaises(ValueError):
                scan(bad)
            with self.assertRaises(ValueError):
                scan(self.base, bad)
        with self.assertRaises(ValueError):
            scan(self.base, self.base[:-1])


if __name__ == '__main__':
    unittest.main()
