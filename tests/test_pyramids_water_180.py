"""Independent GTDR projection, unordered equal-height pairs and choice of example."""
from itertools import combinations
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B180-048-water.py'))


class Water180Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()

    def test_profile_and_71_positions(self):
        doc = self.doc
        self.assertEqual(doc, g.read(water['OUTPUT']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        z = visual_features.terrain()
        lat = 90-(np.arange(z.shape[0])+.5)*180/z.shape[0]
        lon = (np.arange(z.shape[1])+.5)*360/z.shape[1]-180
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        columns = []
        for tile in g.windows('B180-048'):
            a, b, w, h = tile['window']
            rows = np.flatnonzero((b <= y) & (y < b+h))
            cols = np.flatnonzero((a <= x) & (x < a+w))
            self.assertEqual(rows.tolist(), doc['rows'])
            window = doc['windows'][tile['id']]
            self.assertEqual(cols.tolist(), window['columns'])
            columns.extend(cols.tolist())
            block = z[np.ix_(rows, cols)]
            self.assertEqual(window['missing'], int((block == -32768).sum()))
            for k, level in doc['levelsM'].items():
                wet = int(((block != -32768) & (block < level)).sum())
                self.assertEqual(window['scenarios'][k]['wet'], wet)
        self.assertEqual(columns, list(range(308, 359)))
        self.assertEqual(columns, doc['columns'])
        self.assertEqual(lat[doc['rows']].tolist(), doc['latDeg'])
        self.assertEqual((lon[columns] % 360).tolist(), doc['lonEastDeg'])
        heights = z[np.ix_(doc['rows'], columns)]
        self.assertEqual(np.where(heights == -32768, None, heights).tolist(), doc['heightsM'])
        self.assertEqual([(m['window'], m['row'], m['column']) for m in doc['missingCells']],
                         [('V180-049', 594, 317)])
        known = heights[heights != -32768]
        self.assertEqual((heights.size, known.size, known.min(), known.max()), (153, 152, -377, 2702))
        levels = doc['scale']['levelM']
        self.assertIsNone(levels[0])
        self.assertEqual((len(levels), doc['checkedPositions']), (71, 71))
        wet = [0]+[int((known < h).sum()) for h in levels[1:]]
        curve = doc['scale']['strips']['B180-048']
        self.assertEqual(wet, curve['wet'])
        self.assertEqual(wet[30:33], [89, 92, 95])
        self.assertEqual(curve['intervalsGELm'], [[80, 90], [180, 190]])
        self.assertEqual(doc['strongestStepGELm'], [80, 90])
        self.assertEqual(np.flatnonzero(np.diff(wet) == max(np.diff(wet))).tolist(), [8, 18])
        for end, changes, isolated in ((90, 6, 1), (190, 6, 1), (310, 3, 0), (320, 3, 0)):
            entry = doc['switchCounts'][f'{end-10}-{end}']
            self.assertEqual(entry['changes'], changes)
            self.assertEqual(entry['full']['isolated'], isolated)
            self.assertEqual(entry['full']['direct'], changes-isolated)

    def test_pairs_with_neighbours_beyond_profile(self):
        doc, z = self.doc, visual_features.terrain()
        levels = doc['scale']['levelM']
        cells = [(r, c) for r in doc['rows'] for c in doc['columns'] if -32768 < z[r, c] < levels[-1]]
        expected = [(a, b) for a, b in combinations(cells, 2) if z[a] == z[b]]
        actual = []
        for pair in doc['pairs']:
            marks = [doc['switches'][i] for i in pair['indices']]
            xy = [(s['row'], s['column']) for s in marks]
            actual.append(tuple(xy))
            step = pair['toGELm']//10
            complete = True
            for i, (r, c) in enumerate(xy):
                self.assertEqual(z[r, c], pair['heightM'])
                self.assertLess(z[r, c], levels[step])
                self.assertGreaterEqual(z[r, c], levels[step-1])
                block = z[r-1:r+2, c-1:c+2]
                self.assertEqual([marks[i]['adjacentM'][d]
                                  for d in ('NW', 'N', 'NE', 'W', 'E', 'SW', 'S', 'SE')],
                                 [None if v == -32768 else v for j, v in enumerate(block.flat) if j != 4])
                if -32768 in block:
                    complete = False
                for field, height in [('full', levels[step]), ('nextFull', levels[step+1])]:
                    wet = (block != -32768) & (block < height)
                    self.assertEqual(pair[field][i], [wet.flat[1::2].sum(), wet.flat[::2].sum()-1])
            self.assertEqual(pair['complete'], complete)
            self.assertEqual(pair['directDifference'],
                             abs(pair['full'][0][0]-pair['full'][1][0]) if complete else None)
        self.assertCountEqual(actual, expected)
        self.assertEqual(doc['pairSummary'], dict(groups=8, total=10, complete=7, distinctDirect=5))
        a, b = [doc['switches'][i] for i in doc['exampleIndices']]
        self.assertEqual([(s['row'], s['column']) for s in (a, b)], [(593, 319), (595, 332)])
        self.assertTrue(a['full']['isolated'])
        self.assertEqual(b['full']['direct'], ['E', 'S'])
        self.assertEqual(b['full']['diagonal'], ['NE', 'SE', 'SW'])
        self.assertEqual(b['profile']['direct'], ['E'])

    def test_equal_level_last_step_ties_and_fallback(self):
        cols = [1, 4, 7, 10, 13, 16]
        doc = dict(rows=[1], columns=cols, latDeg=[0], lonEastDeg=cols,
                   windows={'sample': {'columns': cols}})
        levels = {k: k for k in range(10, 701, 10)}
        z = np.full((3, 18), 800)

        def compare():
            curve = water['previous']['series'](z[1, cols], levels)
            return water['compare'](doc, z, levels, curve)

        def selected():
            result = compare()
            return [result['switches'][i]['column'] for i in result['exampleIndices']]

        z[1, cols] = [690, 690, 22, 22, 21, 21]
        self.assertEqual(selected(), [7, 10])  # Same step, different heights, first in raster order.
        z[0, 4] = 100
        self.assertEqual(selected(), [1, 4])  # Larger difference beats earlier tied steps.
        last = compare()['pairs'][-1]
        self.assertEqual(last['toGELm'], 700)
        self.assertIsNone(last['nextFull'])
        z[0, 5] = -32768
        self.assertEqual(selected(), [7, 10])  # Incomplete pair excluded from the ranking.
        z[1, cols] = [700, 700, 6, 1, 25, 800]
        self.assertEqual(compare()['pairs'], [])
        self.assertEqual(selected(), [7])  # First cell at first peak, even when a lower cell follows.
        z[1, cols] = 700
        self.assertEqual(selected(), [])
