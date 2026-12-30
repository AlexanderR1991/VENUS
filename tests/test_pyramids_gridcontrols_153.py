"""All qualifying third rows contribute to overlap, not just displayed examples."""
import runpy
import unittest

import numpy as np
from scipy.ndimage import gaussian_filter

from tools import predict as p, survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B153-016-controls.py'))


class GridOverlap(unittest.TestCase):
    def test_multiple_possible_supports(self):
        points = probe['coordinates']((10, 10), (6, 0), (0, 7), (3, 0), 0)
        z = np.zeros((40, 40), bool)
        for x, y in points:
            z[y, x] = True
        z[10, 10] = False
        z[10, 9] = z[10, 11] = True
        z[24, 22] = False
        used = probe['support'](points, z, 8)
        self.assertEqual(used, (points-{(10, 10), (22, 24)}) | {(9, 10), (11, 10)})
        with self.assertRaises(ValueError):
            probe['support'](points, z, 9)

    def test_within_across_and_complete(self):
        def row(n, targets, peaks):
            return dict(score=n, targets=set(targets), peaks=set(peaks))
        cases = dict(forecast=[row(9, 'ab', 'AB'), row(8, 'cd', 'AD')],
                     minus=[row(9, 'be', 'BE')], plus=[row(8, 'fg', 'FG'), row(8, 'hg', 'HG')])
        all_hits = probe['overlaps'](cases, 8)
        self.assertEqual(all_hits['forecast']['targets'], dict(within=0, across=1, either=1))
        self.assertEqual(all_hits['forecast']['peaks'], dict(within=2, across=1, either=2))
        self.assertEqual(all_hits['minus']['peaks'], dict(within=0, across=1, either=1))
        self.assertEqual(all_hits['plus']['peaks'], dict(within=2, across=0, either=2))
        complete = probe['overlaps'](cases, 9)
        self.assertEqual(complete['forecast']['peaks'], dict(within=0, across=1, either=1))
        self.assertEqual(complete['plus']['poses'], 0)
        self.assertEqual(probe['sums']([complete, complete])['minus']['targets']['within'], 0)

    def test_count_all_before_suppressing_nearby_examples(self):
        data = np.zeros((80, 91))
        for j in range(3):
            for i in range(3):
                x = 45 + 5*i - 3*j + (3 if j == 2 else 0)
                y = 39 + 3*i + 5*j + (2 if j == 2 else 0)
                data[y, x] = 127
        old = probe['previous']
        masks = old['masks_for'](100+gaussian_filter(data, .9))['bright']
        panel = old['measure'](masks, None, 'bright')
        complete = probe['compare'](masks, panel)['complete']['plus']
        self.assertEqual(len(panel['plus']['examples']), 1)
        self.assertGreater(complete['poses'], 1)
        self.assertEqual(complete['poses'], complete['peaks']['within'])
        self.assertEqual(complete['peaks']['across'], 0)

    def test_registered_counts(self):
        data = g.read(probe['TARGET'])
        source = g.read(p.path(data['job'], p.method()))
        self.assertEqual(data['addedAreaKm2'], 0)
        self.assertEqual(data['forecast'], g.identity(source['views']))
        self.assertEqual(data['overlap'], probe['sums']([v['overlap'] for v in data['views']]))
        for key in p.POLARITIES:
            self.assertEqual(data['summary'][key], probe['previous']['summary'](data['views'], key))
            for view, reference in zip(data['views'], source['views'], strict=True):
                self.assertEqual((view['id'], view['look']), (reference['id'], reference['look']))
                probe['previous']['verify'](view[key], reference['lattice'][key], reference['opposite'][key])
                for arm in probe['ARMS']:
                    tab = view[key][arm]
                    totals = view['overlap'][key]
                    self.assertEqual(totals['atLeastEight'][arm]['poses'], tab['eight']+tab['complete'])
                    self.assertEqual(totals['complete'][arm]['poses'], tab['complete'])
                    for band in totals.values():
                        for kind in ('targets', 'peaks'):
                            counts = band[arm][kind]
                            self.assertLessEqual(max(counts.values()), band[arm]['poses'])
                            self.assertLessEqual(counts['either'], counts['within']+counts['across'])
                            self.assertGreaterEqual(counts['either'], max(counts['within'], counts['across']))
