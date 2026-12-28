import unittest

import numpy as np

from tools.giza_geometry import (
    AB, BC, B_RATIO, C_RATIO, Fit, Raster, edge_values, measure, refine, select, verdict,
)
from tools.giza_pilot import plant


class GizaTests(unittest.TestCase):
    def test_survey(self):
        self.assertAlmostEqual(abs(AB), 2.113665, places=6)
        self.assertAlmostEqual(abs(BC)/B_RATIO, 2.108944, places=6)
        self.assertAlmostEqual(np.angle(BC/AB, deg=True), -11.460898, places=6)
        for t in (0, 37, 135, 287):
            u = 73*np.exp(1j*np.deg2rad(t))
            a = 34+97j
            fit = Fit(a, a+AB*u, 1, 1, 64)
            self.assertAlmostEqual(abs(fit.c-a-u*complex(-22616, 29102)/9068.8), 0)
            self.assertAlmostEqual(abs(fit.c-fit.b), abs(fit.mirror-fit.b))
            self.assertGreater(abs(fit.c-fit.mirror), 1.7*abs(u)*C_RATIO)

    def test_missing_is_not_negative(self):
        grid = np.full((400, 400), 100.)
        grid[200, 202] = np.nan
        r = Raster(grid)
        self.assertFalse(r.valid(np.array(200+200j), 24))
        self.assertFalse(r.valid(np.array(10+4j), 24))
        self.assertIsNone(verdict([.8, .8, None, .8])['layout'])
        self.assertTrue(verdict([.8, .8, None, .8])['reflected'])

    def test_linear_ramp_and_no_edges(self):
        y, x = np.indices((320, 320), dtype='f')
        self.assertLess(edge_values(x+2*y, 150+150j, 42+27j), .0001)
        self.assertEqual(select(Raster(x*0+120), (48,), (0,)), (None, 0))

    def test_prediction_with_and_without_third(self):
        z = np.full((480, 540), 125., dtype='f')
        for third in (True, False):
            work, truth = plant(z, 64, 30, third)
            r = Raster(work)
            fit, n = select(r, (64,), (30,))
            self.assertGreater(n, 0)
            self.assertLess(abs(fit.c-truth[2]), .15*64*C_RATIO)
            scores = measure(r, fit)
            self.assertEqual(verdict(scores), dict(layout=third, reflected=False))
        self.assertTrue((z == 125).all())

    def test_refine_uses_only_two_anchors(self):
        z = np.full((480, 540), 125., dtype='f')
        fits = []
        for third in (True, False):
            work, (a, b, c) = plant(z, 68, 17, third)
            s = Raster(work)
            seed = Fit(a+1-1j, b+3+2j, .7, .7, 64)
            fit = refine(s, seed)
            self.assertLess(abs(fit.c-c), 2)
            self.assertEqual(verdict(measure(s, fit))['layout'], third)
            fits.append(fit)
        self.assertEqual(*fits)
