"""B036-056. Check evidence without requiring the FMAP download in CI."""
import json
from pathlib import Path
import runpy
import unittest

import numpy as np

from tools import focus_overlap

JOB = 'B036-056'
SURVEY = Path(__file__).resolve().parents[1] / 'research' / 'survey'


def saved(name):
    return json.loads((SURVEY / f'{JOB}-{name}.json').read_text(encoding='utf-8'))


class NorthStrip(unittest.TestCase):
    def test_blind_marks_and_missing_look(self):
        compare = runpy.run_path(str(SURVEY / f'{JOB}-readings.py'))['compare']
        readings = compare()
        self.assertEqual(readings, saved('readings'))
        self.assertEqual((readings['views'], readings['bothAlerts'], readings['overlappingAlerts']),
                         (8, 6, 5))
        focus_overlap.check(JOB)
        stats = saved('focus')['summary']
        self.assertEqual((stats['boards'], stats['distinct'], stats['intersecting']), (23, 23, 0))
        stereo = saved('stereo')['records']
        self.assertEqual([r['id'] for r in stereo], [r['window'] for r in readings['records']])
        for record in stereo:
            self.assertEqual(record['valid'], 0)
            self.assertIsNone(record['pose']['opposite_score'])
            self.assertIsNone(record['stereo']['central'])
            self.assertEqual(record['stereo']['tested'], 0)

    def test_grain_before_and_after_resampling(self):
        stats = runpy.run_path(str(SURVEY / f'{JOB}-grain.py'))['stats']
        # A downward step in uint8 must not wrap around to a positive spike.
        z = np.array([[10, 7, 4], [11, 8, 5]], dtype='uint8')
        self.assertEqual((stats(z)['meanAbsDx'], stats(z)['meanAbsDy']), (3, 1))
        z[0, 0] = 0
        with self.assertRaises(AssertionError):
            stats(z)
        audit = saved('grain')
        self.assertTrue(audit['postHoc'])
        marks = next(r for r in saved('readings')['records'] if r['window'] == audit['window'])
        self.assertEqual(len(audit['marks']), 2)
        for row, (x, y) in zip(audit['marks'], marks['marks'], strict=True):
            self.assertEqual([(r['x']-x, r['y']-y) for r in row], [(-96, 0), (0, 0), (96, 0)])
            for grid in ('raw', 'metric'):
                lo, centre, hi = [r[grid]['meanAbsDx'] for r in row]
                self.assertGreater(centre, 2 * max(lo, hi))

    def test_gap_and_row_controls(self):
        rows = saved('four')['summary']['Left']
        self.assertEqual(rows['eligible'], 46)
        self.assertEqual(rows['allSides']['mean3'], [87, 85, 94])
        self.assertFalse(rows['beatsBoth'])
        pairs = [r for r in saved('gaps')['records'] if r['standard']['edges']]
        self.assertEqual([(r['window'], r['look'], r['mode']) for r in pairs],
                         [('V036-057', 'Left', 'dark')])
        self.assertEqual(pairs[0]['openGaps'], dict(cells=0, edges=[]))
        self.assertEqual(len(pairs[0]['standard']['edges']), 2)
        mark = saved('grain')['marks'][1][1]
        for edge in pairs[0]['standard']['edges']:
            self.assertEqual(len(edge), 8)
            for pixel in edge:
                y, x = divmod(pixel, pairs[0]['width'])
                self.assertLessEqual(max(abs(x-mark['x']), abs(y-mark['y'])), 32)

    def test_plan_and_native_height(self):
        water = saved('water')
        s = water['summary']
        self.assertEqual([s[level]['valid'] for level in ('probes', 'comparison', 'native',
                                                           'interpolated')], [72, 342, 5902, 8*1536*768])
        for level in s.values():
            self.assertEqual(level['wet'], [0] * len(water['gelM']))
            self.assertEqual(level['missing'], 0)
        self.assertEqual(s['probes']['minM']-s['native']['minM'], 578)
        self.assertAlmostEqual(s['native']['minM']-water['nativeLevelM']['700'], 607.04, places=2)
        self.assertTrue(water['northBoundary']['minOnNorthEdge'])
        self.assertEqual(water['addedAreaKm2'], 0)
