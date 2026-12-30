"""Fixed support and scale controls for the polar network."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B298-016-scale.py'))


class PolarScale(unittest.TestCase):
    def test_phase_and_hole(self):
        z = np.arange(36, dtype=float).reshape(6, 6)
        z[0, 0] = np.nan
        a = probe['reduce2'](z, 0, 0)
        self.assertTrue(np.isnan(a[0, 0]))
        self.assertEqual(a[2, 2], 31.5)
        np.testing.assert_array_equal(probe['reduce2'](z, 1, 1), [[10.5, 12.5], [22.5, 24.5]])

    def test_small_interior_and_invalid_neighbourhood(self):
        valid = np.zeros((20, 20), bool)
        valid[2:-2, 2:-2] = True
        ring = valid.copy()
        ring[4:-4, 4:-4] = False
        ring[6:-6, 6:-6] = True
        ring[7:-7, 7:-7] = False
        graph = dict(pixels=np.flatnonzero(ring), cells=[80])
        labels, sizes, _ = probe['interiors'](valid, graph)
        self.assertEqual(sizes[labels[9, 9]], 36)
        valid[9, 9] = False
        labels, sizes, _ = probe['interiors'](valid, graph)
        self.assertEqual(sizes[labels[9, 8]], 0)
