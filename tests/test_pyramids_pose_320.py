"""Synthetic masks for the two readings, including controls outside valid radar pixels."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


pose = runpy.run_path(str(g.SURVEY/'B151-320-readings.py'))


class Pose320Test(unittest.TestCase):
    def setUp(self):
        self.mask = np.ones((101, 101), dtype=bool)
        self.row = dict(id='sample', shape=[101, 101], boundsDeg=dict(north=1, south=0, west=0, east=1))

    def mark(self, best, x=500, y=500, status='normal', valid=True):
        view = dict(observation=dict(x=x, y=y, status=status), check=dict(centreValid=valid))
        return pose['measure_mark'](self.mask, best, self.row, view)

    def test_exact_displacement_and_radius(self):
        mark = self.mark(dict(x=90, y=50))
        self.assertEqual(mark['distanceKm'], 3)
        controls = {(p['dxKm'], p['dyKm']): p for p in mark['controls']}
        self.assertEqual(len(mark['controls']), 8)
        self.assertEqual(set(controls), {(a, b) for a in (-2, 0, 2) for b in (-2, 0, 2) if a or b})
        east = controls[2, 0]
        self.assertEqual((east['x'], east['y']), (77, 50))
        self.assertEqual(east['distanceKm'], 1)
        self.assertTrue(east['within1km'])
        # At x=77 the next example would pass. The exact x=76 2/3 puts it outside.
        outside = pose['sample'](self.mask, dict(x=90, y=51), 50, 50, 2, 0)
        self.assertGreater(outside['distanceKm'], 1)
        self.assertFalse(outside['within1km'])
        self.assertEqual(controls[-2, 2]['distanceKm'], round(29**.5, 5))
        self.mask[50, 77] = False
        missing = pose['sample'](self.mask, dict(x=90, y=50), 50, 50, 2, 0)
        self.assertEqual(missing['reason'], 'missingCentre')
        self.assertIsNone(missing['distanceKm'])
        self.assertIsNone(missing['within1km'])

    def test_edge_and_missing_maximum(self):
        edge = self.mark(None, 0, 0)
        self.assertTrue(edge['valid'])
        self.assertEqual(edge['reason'], 'missingMaximum')
        self.assertIsNone(edge['within1km'])
        raw = pose['summary']([edge])['controls']
        self.assertEqual(raw, dict(total=8, measured=0, within1km=0, edge=5, missingCentre=0, missingMaximum=3))
        self.mask[50, 50] = False
        with self.assertRaisesRegex(ValueError, 'centre validity'):
            self.mark(None)

    def test_unfiltered_paired_and_complete_counts(self):
        complete = self.mark(dict(x=77, y=50))
        self.mask[27, 27] = False
        partial = self.mark(dict(x=0, y=0), 0, 0, 'alarm')
        self.mask[50, 50] = False
        gap = self.mark(dict(x=77, y=50), valid=False)
        self.assertEqual(gap['reason'], 'missingCentre')
        self.assertIsNone(gap['within1km'])
        result = pose['summary']([complete, partial, gap])
        self.assertEqual((result['normal'], result['alarm']), (2, 1))
        self.assertEqual(result['original'], dict(total=3, measured=2, within1km=1, edge=0,
                                                  missingCentre=1, missingMaximum=0))
        self.assertEqual(result['controls'], dict(total=24, measured=18, within1km=2, edge=5,
                                                  missingCentre=1, missingMaximum=0))
        self.assertEqual(result['paired'], dict(total=10, originalWithin1km=2, controlWithin1km=1))
        common = result['complete']
        self.assertEqual((common['original']['total'], common['original']['within1km']), (1, 0))
        self.assertEqual((common['controls']['total'], common['controls']['within1km']), (8, 1))
