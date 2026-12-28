import json
import unittest

import numpy as np

from tools.giza_compass import SECTORS, historical, observe, select_sector
from tools.giza_geometry import Raster, measure, verdict
from tools.giza_pilot import ROOT, plant, recovery


class CompassTests(unittest.TestCase):
    def setUp(self):
        self.grid = np.full((512, 768), 120., dtype='f')

    def test_exact_sector_and_both_limits(self):
        for deg, target in [(t, t) for t in SECTORS] + [(-5, 0), (5, 0)]:
            with self.subTest(deg=deg):
                work, truth = plant(self.grid, 75, deg)
                raster = Raster(work)
                fit, count = select_sector(raster, target, (75,))
                self.assertGreater(count, 0)
                self.assertLessEqual(count, 11 * 12 * 9 * 9)
                self.assertAlmostEqual(np.angle(fit.axis, deg=True), deg)
                result = recovery(raster, fit, 75, truth, True)
                self.assertTrue(result['full_recovered'])
                self.assertFalse(result['measurement']['reflected'])

    def test_order_and_control_rotations(self):
        for deg, target in ((90, 0), (180, 0), (0, 30), (0, -30)):
            with self.subTest(deg=deg, target=target):
                grid, _ = plant(self.grid, 75, deg)
                raster = Raster(grid)
                fit, _ = select_sector(raster, target, (75,))
                self.assertLessEqual(abs(np.angle(fit.axis, deg=True)-target), 5 + 1e-8)
                self.assertFalse(verdict(measure(raster, fit))['layout'])

    def test_third_changes_verdict_while_anchor_pair_stays_fixed(self):
        fits = []
        for third in (True, False):
            grid, _ = plant(self.grid, 75, 0, third=third)
            raster = Raster(grid)
            fit, _ = select_sector(raster, 0, (75,))
            fits.append(fit)
            self.assertEqual(verdict(measure(raster, fit))['layout'], third)
        self.assertEqual(fits[0], fits[1])

    def test_no_valid_footprints(self):
        self.grid.fill(np.nan)
        self.assertEqual(select_sector(Raster(self.grid), 0, (75,)), (None, 0))

    def test_registered_source(self):
        tile = json.loads((ROOT/'research/compass/windows.json').read_text(encoding='utf8'))[0]
        for change in (dict(look='Right'), dict(north=tile['north']+.01), dict(sha256='')):
            with self.assertRaises(ValueError):
                observe({**tile, **change})

    def test_previous_sample_is_a_separate_axis_count(self):
        prior = historical()
        self.assertEqual((prior['fields'], prior['period_deg']), (36, 90))
        self.assertEqual([(r['target_deg'], r['coarse'], r['refined']) for r in prior['counts']],
                         [(0, 0, 1), (30, 6, 4), (-30, 8, 8)])
