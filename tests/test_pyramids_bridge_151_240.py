"""Fixed-grid controls for the B151-240 face comparison."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B151-240-bridge.py'))
compare = probe['compare']


def region(start, end):
    return np.arange(start, end), np.array([start-1, end])


class FaceComparison(unittest.TestCase):
    def test_equal_split_and_merge(self):
        valid = np.ones(120, bool)
        whole, parts = [region(10, 110)], [region(10, 60), region(60, 110)]
        split = compare(whole, parts, valid)
        self.assertEqual(split['matches'][0]['best']['iou'], 0.5)
        self.assertEqual(split['matches'][0]['assigned'], 0)
        merged = compare(parts, whole, valid)
        self.assertEqual(merged['stable'], 1)
        self.assertEqual([r['assigned'] for r in merged['matches']], [0, None])
        self.assertEqual(merged['matches'][1]['best']['index'], 0)

    def test_partial_coverage_and_no_overlap(self):
        valid = np.ones(400, bool)
        valid[28] = False
        rows = [region(10, 110), region(120, 220), region(230, 330)]
        result = compare(rows, [region(158, 258)], valid)
        self.assertEqual(result['eligible'], 2)
        self.assertIsNone(result['matches'][0])
        self.assertEqual(result['matches'][1]['best']['intersectionPx'], 62)
        self.assertEqual(result['stable'], 0)
        self.assertIsNone(compare(rows, [], valid)['matches'][2]['best'])

    def test_closed_face_with_gap_and_invalid_support(self):
        valid = np.ones((24, 24), bool)
        valid[[0, -1], :] = valid[:, [0, -1]] = False
        line = np.zeros_like(valid)
        line[5:16, 5:16] = True
        line[6:15, 6:15] = False
        graph = dict(pixels=np.flatnonzero(line), cells=[81])
        faces = probe['regions'](valid, graph)
        result = compare(faces, faces, valid)
        self.assertEqual(result['matches'][0]['best']['commonBorderPx'], 36)
        graph['cells'] = []
        valid[12, 12] = False
        self.assertEqual(probe['regions'](valid, graph), [])
        valid[12, 12] = True
        line[5, 6] = False
        graph['pixels'] = np.flatnonzero(line)
        self.assertEqual(probe['regions'](valid, graph), [])
