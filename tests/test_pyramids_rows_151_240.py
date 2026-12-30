"""Predetermined fourth-row targets, both signs and common support for controls."""
import runpy
import unittest
from unittest.mock import patch

import numpy as np
from scipy.ndimage import maximum_filter

from tools import survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B151-240-rows.py'))


class FourthRows(unittest.TestCase):
    def setUp(self):
        self.anchor = dict(start=[20, 32], step=[6, 0], sides=[[2, 2], [2, 2]])
        self.valid = np.ones((64, 64), bool)
        self.mask = np.zeros_like(self.valid)
        for y in (20, 26, 38, 44):
            self.mask[y, [20, 27]] = True

    def side(self, sign):
        return probe['side_counts'](self.anchor, sign, self.valid, maximum_filter(self.mask, 3), self.mask)

    def test_two_sides_shift_last_row_only(self):
        self.mask[14, [20, 27]] = True
        self.mask[50, [17, 23]] = True
        self.assertEqual(self.side(-1)['fourth'], dict(fixed=2, minus=0, plus=0))
        self.assertEqual(self.side(-1)['exact'], dict(fixed=1, minus=0, plus=0))
        self.assertEqual(self.side(1)['fourth'], dict(fixed=0, minus=2, plus=1))
        self.assertEqual(probe['half_step']([-5, 5]).tolist(), [-3, 3])
        self.assertEqual(probe['half_step']([0, 7]).tolist(), [0, 4])

    def test_invalid_control_excludes_whole_side_without_wrap(self):
        self.valid[14, 17] = False
        self.assertIsNone(self.side(-1))
        self.assertIsNotNone(self.side(1))
        self.anchor['start'] = [1, 32]
        self.assertIsNone(self.side(1))

    def test_no_forecast_if_one_parallel_fails(self):
        self.mask[20, 27] = False
        self.anchor['sides'][0][1] = 1
        self.assertEqual(self.side(-1), dict(parallels=[2, 1]))
        self.assertEqual(self.side(1)['fourth'], dict(fixed=0, minus=0, plus=0))

    def test_missing_tolerance_pixel_in_shifted_control(self):
        # Four exact mean peaks, two parallels on one side and two exact targets.
        # The excluded pixel lies outside the nominal control, in its tolerance box.
        self.mask[32, [20, 26, 32, 38]] = True
        self.mask[14, [20, 26]] = True
        self.mask[[20, 38], 20] = False
        self.mask[[20, 38], 19] = True
        view = dict(window='line', look='Left', sha256='fixture', anchors=[self.anchor])
        self.anchor['near'] = dict(raw=4, mean3=4, gauss=4)
        masks = {k: self.mask for k in self.anchor['near']}
        self.valid[13, 16] = False
        with patch.object(probe['point_matrix'], 'maxima', return_value=(masks, self.valid)):
            result = probe['trials'](None, view)
            self.assertEqual(result['counts']['missingSides'], 1)
            self.assertEqual(result['counts']['fixed'], 0)
            self.valid[13, 16] = True
            result = probe['trials'](None, view)
            self.assertEqual(result['counts']['fixed'], 1)
            self.assertEqual(result['counts']['forecasts'], 2)

    def test_empty_image(self):
        view = dict(window='blank', look='Left', sha256='fixture', anchors=[])
        result = probe['trials'](np.zeros((80, 80)), view)
        self.assertFalse(any(result['counts'].values()))
        self.assertEqual(result['cases'], [])
