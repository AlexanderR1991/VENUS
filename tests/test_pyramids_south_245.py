"""B245-024. Keep fixed and translated comparisons and missing pixels distinct."""
import json
from pathlib import Path
import runpy
import unittest

import numpy as np

from tools import focus_overlap

JOB = 'B245-024'
SURVEY = Path(__file__).resolve().parents[1] / 'research' / 'survey'


def saved(name):
    return json.loads((SURVEY / f'{JOB}-{name}.json').read_text(encoding='utf-8'))


class SouthStrip(unittest.TestCase):
    def test_blind_and_detail_overlaps(self):
        compare = runpy.run_path(str(SURVEY / f'{JOB}-readings.py'))['compare']
        readings = compare()
        self.assertEqual(readings, saved('readings'))
        self.assertEqual((readings['views'], readings['bothAlerts'], readings['overlappingAlerts']),
                         (16, 8, 3))
        focus_overlap.check(JOB)
        stats = saved('focus')['summary']
        self.assertEqual((stats['boards'], stats['distinct'], stats['intersecting']), (50, 46, 0))

    def test_external_alignment_and_trace(self):
        arc = runpy.run_path(str(SURVEY / f'{JOB}-arc.py'))
        field = np.random.default_rng(42).standard_normal((768, 1536)).astype('f')
        other = np.roll(field, (9, -15), axis=(0, 1))
        # A change in the target area cannot influence the exterior estimate.
        other[400:620, 1080:1500] = 0
        ref = arc['reference_shift'](field, other)
        self.assertEqual(ref['median'], [-15, 9])
        self.assertEqual(ref['support3px'], 14)
        field.fill(0)
        x = np.arange(1080, 1500)
        y = np.rint(np.interp(x, *zip(*arc['PATH']))).astype(int)
        field[y[:, None] + np.arange(-3, 4), x[:, None]] = 10
        other = np.roll(field, (9, -15), axis=(0, 1))
        self.assertEqual(arc['trace'](other, 0, ref['median'])['blockMeanDN'], [10.] * 7)
        self.assertEqual(arc['trace'](field, 48)['meanDN'], 0)
        field[y[0], x[0]] = np.nan
        with self.assertRaises(AssertionError):
            arc['trace'](field, 0)

    def test_controls(self):
        arc = saved('arc')
        self.assertTrue(arc['postSelection'])
        self.assertEqual(arc['reference']['median'], [-18, 12])
        self.assertLess(arc['looks']['Right'][0]['meanDN'], 0)
        for side in ['Left', 'RightShifted']:
            centre, *controls = arc['looks'][side]
            self.assertEqual([x['shiftRows'] for x in controls], [-96, -48, 48, 96])
            self.assertGreater(min(centre['blockMeanDN']), 0)
            self.assertGreater(centre['meanDN'], max(x['meanDN'] for x in controls))
        for look in saved('four')['summary'].values():
            main, minus, plus = look['allSides']['mean3']
            self.assertLessEqual(main, max(minus, plus))
        pairs = [r for r in saved('gaps')['records'] if r['standard']['edges']]
        self.assertEqual([(r['window'], r['look'], r['mode']) for r in pairs],
                         [('V245-028', 'Left', 'dark')])
        self.assertEqual(pairs[0]['openGaps']['cells'], 0)
