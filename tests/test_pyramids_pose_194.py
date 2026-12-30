"""Fixed masks, signed offsets and reader distance strata for B194-104."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g
from tools.pyramids import prepare


stereo = runpy.run_path(str(g.SURVEY/'B194-104-stereo-fields.py'))
readings = runpy.run_path(str(g.SURVEY/'B194-104-readings.py'))


class Support194Test(unittest.TestCase):
    def test_fixed_box_distinguishes_edge_and_hole(self):
        support = stereo['support']
        grid = np.ones((100, 100))
        self.assertEqual(support(None, 40, 40, 32)['state'], 'noLook')
        self.assertEqual(support(grid, 20, 40, 32)['state'], 'edge')
        self.assertEqual(support(grid, 40, 40, 32)['valid'], 4225)
        grid[72,72] = np.nan
        self.assertEqual(support(grid, 40, 40, 32),
                         dict(total=4225, valid=4224, state='gap', complete=False))
        self.assertTrue(support(grid, 39, 39, 32)['complete'])

    def test_pose_fractional_support(self):
        t = np.ones((100,100))
        pose = dict(x=49.5,y=49.9,deg=15,side_px=20)
        t[29,29] = np.nan
        data = stereo['check_pose'](pose, {'other': (t,prepare(t))})['other']
        self.assertFalse(data['complete'])
        self.assertIsNone(data['score'])
        self.assertEqual(data['total']-data['valid'], 1)
        self.assertIsNone(stereo['check_pose'](None, {}))

    def test_median_excludes_gaps_keeps_valid_unscored_marks(self):
        def row(dx, first, second, valid=True):
            return dict(best=None, marks=dict(first=dict(status=first, x=0, y=4, valid=True),
                                              second=dict(status=second, x=dx, y=4, valid=valid)))
        group = readings['compare_readers']({
            'a':row(13,'alarm','alarm'), 'b':row(14,'alarm','alarm'),
            'c':row(3,'alarm','alarm',False), 'd':row(0,'alarm','normal')})
        self.assertEqual(group['alarm']['medianKm'], 1.0125)
        self.assertEqual(group['alarm']['within1km'], 1)
        self.assertEqual(group['alarm']['missing'], ['c'])
        self.assertIsNone(group['normal']['medianKm'])
        self.assertEqual(group['different']['medianKm'], 0)
