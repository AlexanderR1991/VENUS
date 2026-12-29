"""Small, fixed ring comparisons and their two display samples."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


class FixedRing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = g.read(g.SURVEY/'B079-000-arcs.json')
        cls.probe = runpy.run_path(str(g.SURVEY/'B079-000-offsets.py'))

    def setUp(self):
        self.img = np.full((161, 161), 100.0)
        y, x = np.mgrid[-80:81, -80:81]
        self.rim = (x*x+y*y >= 49) & (x*x+y*y <= 144)
        self.img[self.rim] = 120
        self.d = x*x+y*y

    def compare(self):
        return self.probe['compare'](self.img, 80, 80, self.plan)

    def test_strict_inner_and_outer(self):
        self.assertEqual(self.compare()['outcome'], 'pass')
        self.img[self.d <= 16] = 120
        self.assertEqual(self.compare()['centre']['minimum'], 0)
        self.img[self.d <= 16] = 99
        self.img[(self.d >= 225) & (self.d <= 441)] = 121
        self.assertEqual(self.compare()['outcome'], 'fail')

    def test_tied_neighbour_and_missing_pixel(self):
        self.img[np.roll(self.rim, 48, axis=1)] = 120
        self.assertEqual(self.compare()['outcome'], 'fail')
        self.img[80, 128] = np.nan
        self.assertEqual(self.compare()['outcome'], 'missing')
        self.assertIsNone(self.probe['sectors'](self.img, 20, 80, self.plan))

    def test_angular_borders(self):
        self.img[:] = 100
        self.img[80, 90] = 140
        a, b = self.compare()['centre']['rotations']
        self.assertEqual([i for i,v in enumerate(a['sectors']) if v['above']], [0])
        self.assertEqual([i for i,v in enumerate(b['sectors']) if v['above']], [11])

    def test_registered_points_and_shift_counts(self):
        fixed = g.SURVEY/'B079-000-offsets.json'
        proof = g.read(fixed)
        extra = g.read(g.SURVEY/'B079-000-context.json')
        self.assertEqual(proof['plan'], g.identity(self.plan))
        self.assertEqual(extra['fixed'], g.digest(fixed.read_bytes()))
        self.assertEqual(set(extra['records']), set(self.plan['marks']))
        for key, entry in extra['records'].items():
            rec = proof['records'][key]
            self.assertEqual([entry['x'], entry['y']],
                             [a+b for a,b in zip(rec['origin'], self.plan['marks'][key]['centre'])])
            self.assertEqual(rec['ring']['stereo']['outcome'], 'missing')
            self.assertTrue((g.ROOT/'site'/entry['image']).is_file())
            self.assertEqual({(q['dx'], q['dy']) for q in entry['shifts']},
                             {(x, y) for d in (1, 2, 3) for y in (-d, 0, d)
                              for x in (-d, 0, d) if x or y})
