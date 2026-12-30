"""Regression and controls for dependent second-look crops."""
import unittest

import numpy as np

from tools.focus_overlap import check, control, group, report, shared_rims
from tools.survey_grid import SURVEY, read


class FocusOverlapTest(unittest.TestCase):
    def test_duplicates_overlap_touching_and_separate_looks(self):
        def square(x, y, kind='offset'):
            return dict(x=0, y=0, kind=kind, detail=dict(x=x, y=y, size=48))

        one = dict(items=[square(0, 0)])
        many = dict(items=[square(0, 0), square(0, 0, 'unusual'), square(24, 24), square(48, 0)])
        output = group([dict(id='a', views=dict(Left=many, Right=one)),
                        dict(id='b', views=dict(Left=one))])
        self.assertEqual(output['summary'], dict(boards=6, distinct=5, repeated=1,
                                                  pairs=3, intersecting=2, disjoint=1))
        self.assertEqual([p['cells'] for p in output['overlaps']], [576, 576])

    def test_one_unbroken_step_can_give_disjoint_crops(self):
        result = control()
        self.assertEqual(result['focus'], [[192, 24], [192, 216], [192, 408]])
        self.assertEqual(result['summary']['disjoint'], 3)

    def test_previous_field_collisions(self):
        result = report('B079-008')
        self.assertEqual(result['summary'], dict(boards=24, distinct=20, repeated=4,
                                                  pairs=19, intersecting=0, disjoint=19))

    def test_continuous_step_and_missing_pixels(self):
        image = np.full((192, 96), 80, dtype='uint8')
        image[:, 48:] = 150
        points = [(48, 24), (48, 168)]
        self.assertEqual(shared_rims(image, points), [[0, 1, 1]]*3)
        image[96] = 0
        self.assertIsNone(shared_rims(image, points))

    def test_all_boards_and_pairs(self):
        check('B079-016')
        saved = read(SURVEY/'B079-016-focus.json')
        self.assertEqual(saved['summary'], dict(boards=17, distinct=16, repeated=1,
                                                 pairs=9, intersecting=0, disjoint=9))
        pairs = saved['boundaries']['pairs']
        self.assertEqual(len(pairs), 9)
        persistent = [p['window'] for p in pairs if all(row[1] for row in p['shared'])]
        self.assertEqual(persistent, ['V079-020'])
