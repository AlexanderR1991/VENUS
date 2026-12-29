"""Fixed arc controls for the terminal Magellan strip, offline."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as grid


class ArcControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(grid.SURVEY/'B078-240-offsets.py'))

    def test_intermediate_points_can_reject_weak_rim(self):
        points = [[48, 48], [48, 70], [70, 48], [70, 70], [90, 90], [110, 110]]
        p = dict(dx=0, dy=0, coherent=True,
                 controls=[dict(dx=i, dy=j) for i in (-32, 0, 32)
                           for j in (-32, 0, 32) if i or j])
        left = np.zeros((152, 152))
        for x, y in points[:5]:
            left[y-3:y+4, x-3:x+4] = 4
        stereo = left.copy()

        def run():
            proof = self.code['arc_checks'](left, stereo, (0, 0), dict(points=points, open='right'), p)
            return proof['three']['outcome'], proof['five']['outcome']

        self.assertEqual(run(), ('pass', 'pass'))
        stereo[87:94, 87:94] = -1
        self.assertEqual(run(), ('pass', 'fail'))
        stereo[90, 90] = np.nan
        self.assertEqual(run(), ('pass', 'missing'))

    def test_one_missing_corner(self):
        image = np.ones((100, 110))
        image[8, 92] = np.nan
        check = self.code['centre_coverage']
        self.assertEqual(check(image, 60, 40), dict(valid=4224, missing=1, gaps=[[92, 8]]))
        self.assertEqual(check(image, 59, 40)['missing'], 0)
        self.assertIsNone(check(image, 20, 40))

    def test_terminal_width_and_excluded_chip(self):
        reg = self.code['registration']
        a = np.random.default_rng(247).standard_normal((768, 2108)).astype('f')
        b = np.roll(a, (9, -23), (0, 1))
        x, y = 2010, 525
        u, v = reg['region'](x, y, a.shape[1])
        self.assertEqual((u, v), (1808, 375))
        before = reg['outside'](a, b, x, y)
        self.assertEqual({(r['dx'], r['dy']) for r in before}, {(-23, 9)})
        self.assertTrue(any(r['x'] > 1536 for r in before))
        for img in (a, b):
            img[v:v+300, u:u+300] = np.nan
        self.assertEqual(reg['outside'](a, b, x, y), before)
