"""B015-024. Keep the resolution and edge controls independent of new downloads."""
import json
from pathlib import Path
import runpy
import unittest

import numpy as np

from tools import focus_overlap

JOB = 'B015-024'
SURVEY = Path(__file__).resolve().parents[1] / 'research' / 'survey'


def saved(name):
    return json.loads((SURVEY / f'{JOB}-{name}.json').read_text(encoding='utf-8'))


class PolarStrip(unittest.TestCase):
    def test_model_and_sampling(self):
        water = saved('water')
        self.assertEqual(water['gelM'], [100, 310, 500, 700])
        groups = ['probes', 'comparison', 'native', 'interpolated']
        self.assertEqual([water['summary'][k]['valid'] for k in groups],
                         [72, 597, 9540, 8*1536*768])
        for k in groups:
            samples = [window[k] for window in water['windows']]
            self.assertEqual(sum(r['valid'] for r in samples), water['summary'][k]['valid'])
            self.assertEqual(sum(r['missing'] for r in samples), 0)
            for record in samples:
                for wet, label in zip(record['wet'], record['classes'], strict=True):
                    self.assertEqual(label, 'dry' if wet == 0 else
                                     'wet' if wet == record['valid'] else 'mixed')
        changes = water['classChanges']['probesToNative']
        self.assertEqual([r['count'] for r in changes], [0, 0, 1, 1])
        self.assertEqual(changes[2]['windows'], {'V015-026': ['dry', 'mixed']})
        self.assertEqual(changes[3]['windows'], {'V015-025': ['wet', 'mixed']})
        self.assertEqual(water['addedAreaKm2'], 0)

    def test_four_neighbours_and_coverage(self):
        audit = runpy.run_path(str(SURVEY / f'{JOB}-rim.py'))
        self.assertEqual(audit['components']([(0, 0), (1, 1), (2, 1)]), [2, 1])
        self.assertEqual(audit['components']([]), [])
        rim, water = saved('rim'), saved('water')
        grid = audit['native_heights']()
        bounds = next(w['boundsDeg'] for w in water['windows'] if w['id'] == rim['window'])
        for result, key, n in zip(rim['boundary'], ('nativeLevelM', 'comparisonLevelM'),
                                  (23, 22), strict=True):
            self.assertEqual(audit['rim'](grid, bounds, water[key]['700']), result)
            self.assertEqual(result['components'], [n])
            self.assertEqual(result['dryNeighbours'], dict(north=10, east=2, south=0, west=0))
        self.assertEqual([row[:3] for row in rim['rows']], water['boundary']['dryRowColHeightM'])
        self.assertEqual(len(set(tuple(r[3:5]) for r in rim['rows'])), 23)
        for side, n in rim['validAtCentres'].items():
            self.assertEqual(n, sum(side in r[-1] for r in rim['rows']))
        self.assertEqual(rim['addedAreaKm2'], 0)

    def test_blind_marks_and_missing_look(self):
        compare = runpy.run_path(str(SURVEY / f'{JOB}-readings.py'))['compare']
        readings = saved('readings')
        self.assertEqual(compare(), readings)
        self.assertEqual((readings['views'], readings['bothAlerts'], readings['overlappingAlerts']),
                         (8, 7, 4))
        focus_overlap.check(JOB)
        stats = saved('focus')['summary']
        self.assertEqual((stats['boards'], stats['distinct'], stats['intersecting']), (18, 18, 0))
        stereo = saved('stereo')['records']
        self.assertEqual([r['id'] for r in stereo], [r['window'] for r in readings['records']])
        for record in stereo:
            self.assertEqual(record['valid'], 0)
            self.assertIsNone(record['pose']['opposite_score'])
            self.assertIsNone(record['stereo']['central'])
            self.assertEqual(record['stereo']['tested'], 0)

    def test_profile_sign_and_resolution(self):
        match = runpy.run_path(str(SURVEY / f'{JOB}-step.py'))['match']
        line = np.random.default_rng(28).normal(size=128)
        for dx in (-11, 0, 10):
            a = np.stack((line, np.roll(line, dx)))
            self.assertEqual(match(a, 1, (22, 105))['dx'], dx)
            a[1, 50] = np.nan
            with self.assertRaises(ValueError):
                match(a, 1, (22, 105))
        data = saved('step')
        ratio = data['originalWidth']/data['metricWidth']
        self.assertEqual([c['rank'] for c in data['comparisons']], [1, 2, 3])
        for item, dx in zip(data['comparisons'], (10, -8, 12), strict=True):
            self.assertEqual(item['metric'][1]['dx'], dx)
            self.assertEqual(item['metric'][3]['dx'], dx)
            self.assertAlmostEqual(item['beforeResampling'][1]['dx']/ratio, dx, delta=.1)
            for i in (0, 2):
                self.assertLessEqual(abs(item['metric'][i]['dx']), 1)
        self.assertEqual(data['addedAreaKm2'], 0)

    def test_counts_are_positions_and_not_complete_rows(self):
        rows = saved('four')
        summarize = runpy.run_path(str(SURVEY / f'{JOB}-four.py'))['prior']['summarize']
        left = summarize(rows['records'], 'Left')
        self.assertEqual(rows['summary'], {'Left': left})
        self.assertEqual([left['anchors'], left['eligible'], left['stableEligible']], [22, 19, 3])
        self.assertEqual(left['allSides']['mean3'], [36, 28, 30])
        self.assertEqual(left['allSides']['atLeastTwo'], [6, 8, 6])
        self.assertTrue(left['beatsBoth'])
        hits = [side['parallels'][2][1] for r in rows['records'] if r['result']
                for side in r['result']['sides']]
        self.assertEqual([hits.count(i) for i in range(5)], [10, 22, 4, 2, 0])
        for window in {row['window'] for row in rows['records']}:
            kept = [row for row in rows['records'] if row['window'] != window]
            self.assertTrue(summarize(kept, 'Left')['beatsBoth'])
        gaps = saved('gaps')['records']
        self.assertEqual(len(gaps), 16)
        for k, expected in [('standard', 11), ('openGaps', 1)]:
            self.assertEqual(sum(r[k]['cells'] for r in gaps), expected)
            self.assertFalse(any(r[k]['edges'] for r in gaps))
