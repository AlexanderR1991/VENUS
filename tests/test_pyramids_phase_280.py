"""Prespecified centre and phase controls for the dry profile."""
import runpy
import unittest

import numpy as np
from tools import survey_grid as g

scale = runpy.run_path(str(g.SURVEY/'B166-280-scale.py'))
parallel = runpy.run_path(str(g.SURVEY/'B166-280-parallel.py'))


class ProfileControls(unittest.TestCase):
    def test_reference_peak(self):
        old = g.read(g.SURVEY/'B137-040-scale.json')
        result = scale['describe'](old['trials'])
        self.assertEqual((result['passed'],result['centres'],result['stable']), (1,1,False))
        self.assertAlmostEqual(result['distanceM'],69)
        self.assertEqual(result['best'],old['strongest']['selected'])

    def test_distinct_centres(self):
        describe = scale['describe']
        a = [0,0,20,0,.65]
        b = [0,0,20,3,.65]
        c = [1,0,20,0,.65]
        self.assertIsNone(describe([]))
        self.assertIsNone(describe([a,b])['distanceM'])
        self.assertFalse(describe([a,a,b])['stable'])
        result = describe([a,b,c])
        self.assertEqual((result['best'],result['otherCentre'],result['difference']),(a,c,0))
        self.assertTrue(result['stable'])

    def test_half_phase(self):
        shifts = parallel['shifts']
        self.assertEqual(shifts((-5,5)),[(0,0),(2,-2),(-2,2),(3,-3),(-3,3)])
        self.assertEqual(shifts((6,0)),[(0,0),(-3,0),(3,0)])
        valid = np.ones((40,40),bool)
        mask = np.zeros_like(valid)
        mask[25,10:30:5] = True
        def run():
            return parallel['phases']({'raw':mask},valid,[dict(start=(10,20),step=(5,0))])
        self.assertEqual(run()[2]['counts']['raw'],[4,0,0,0,0])
        valid[25,7] = False  # loss of a shifted control excludes the aligned line too
        self.assertIsNone(run()[2]['counts'])
        self.assertEqual(parallel['summary'](run())['eligible'],3)
        self.assertEqual(parallel['summary'](run())['means']['raw']['aligned'],0)
        valid[:] = False
        self.assertEqual(parallel['summary'](run())['means'],{})

    def test_equal_line_weights(self):
        rows = [dict(counts=dict(raw=c)) for c in ([0,4,4],[4,0,0,0,0])]
        self.assertEqual(parallel['summary'](rows)['means']['raw']['difference'],0)
