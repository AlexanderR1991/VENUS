"""Reproject B194-104 independently and check edge contacts, missing data and plan order."""
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B194-104-water.py'))


class Water194Test(unittest.TestCase):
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
        for tile in g.windows('B194-104'):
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
        self.assertEqual(columns, list(range(697, 750)))
        self.assertEqual(columns, doc['columns'])
        self.assertEqual(lat[doc['rows']].tolist(), doc['latDeg'])
        self.assertEqual((lon[columns] % 360).tolist(), doc['lonEastDeg'])
        heights = z[np.ix_(doc['rows'], columns)]
        self.assertEqual(np.where(heights == -32768, None, heights).tolist(), doc['heightsM'])
        self.assertEqual([(m['window'], m['row'], m['column']) for m in doc['missingCells']],
                         [('V194-111', r, c) for r in (636, 637, 638) for c in (746, 747)])
        known = heights[heights != -32768]
        self.assertEqual((heights.size, known.size, known.min(), known.max()), (159, 153, 354, 1233))
        levels = doc['scale']['levelM']
        self.assertIsNone(levels[0])
        self.assertEqual((len(levels), doc['checkedPositions']), (71, 71))
        wet = [0]+[int((known < h).sum()) for h in levels[1:]]
        self.assertEqual(wet, doc['scale']['strips']['B194-104']['wet'])
        self.assertEqual(wet[30:33], [57, 64, 67])
        self.assertEqual(wet[10:12], [2, 15])
        self.assertEqual((np.argmax(np.diff(wet)), max(np.diff(wet))), (10, 13))
        self.assertEqual(doc['strongestStepGELm'], [100, 110])

    def test_contacts_in_both_neighbourhoods(self):
        doc = self.doc
        z = visual_features.terrain()
        order = ('NW', 'N', 'NE', 'W', 'E', 'SW', 'S', 'SE')
        inside = {(r, c) for r in doc['rows'] for c in doc['columns']}
        windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
        for start, end, changes, isolated in [(300, 310, 7, 1), (310, 320, 3, 0), (100, 110, 13, 0)]:
            low, high = (doc['levelsM'][str(k)] for k in (start, end))
            group = [s for s in doc['switches'] if s['toGELm'] == end]
            self.assertEqual([(s['row'], s['column']) for s in group],
                             sorted((r, c) for r, c in inside if low <= z[r, c] < high))
            counts = doc['switchCounts'][f'{start}-{end}']
            self.assertEqual(counts['changes'], changes)
            for scope in ('profile', 'full'):
                self.assertEqual(counts[scope], dict(direct=changes-isolated, diagonalOnly=0,
                                                     isolated=isolated, unknown=0, missingNeighbours=0))
            for s in group:
                r, c = s['row'], s['column']
                self.assertEqual((s['window'], s['heightM']), (windows[c], z[r, c]))
                square = [(y, x) for y in range(r-1, r+2) for x in range(c-1, c+2) if (y, x) != (r, c)]
                cells = dict(zip(order, square, strict=True))
                self.assertEqual(s['adjacentM'], {d: z[p] for d, p in cells.items()})
                self.assertCountEqual(s['outsideStrip'], [d for d, p in cells.items() if p not in inside])
                for scope in ('profile', 'full'):
                    wet = {d for d, p in cells.items() if (scope == 'full' or p in inside) and z[p] < high}
                    direct = wet & {'N', 'W', 'E', 'S'}
                    self.assertCountEqual(s[scope]['direct'], direct)
                    self.assertCountEqual(s[scope]['diagonal'], wet-direct)
                    self.assertEqual(s[scope]['isolated'], not wet)
                    self.assertEqual(s[scope]['missing'], [])
        example = doc['switches'][doc['exampleIndex']]
        self.assertEqual((example['window'], example['row'], example['column'], example['heightM']),
                         ('V194-106', 636, 710, 825))
        self.assertEqual(example['full']['direct'], ['N', 'E', 'S', 'W'])
        self.assertEqual(example['full']['diagonal'], ['SW', 'NW'])
        isolated, = [s for s in doc['switches'] if s['full']['contact'] == 'isolated']
        self.assertEqual((isolated['row'], isolated['column'], isolated['heightM']), (638, 713, 817))
        self.assertEqual(isolated['adjacentM']['N'], 841)

    def test_direct_diagonal_equality_and_missing(self):
        contacts = water['contacts']
        self.assertEqual(contacts({'N': 20, 'NW': 19}, 20)['contact'], 'diagonalOnly')
        self.assertEqual(contacts({'N': 19, 'NW': 19}, 20)['contact'], 'direct')
        self.assertEqual(contacts({'N': 20, 'NW': 21}, 20)['contact'], 'isolated')
        partial = contacts({'N': None, 'NW': 19}, 20)
        self.assertEqual(partial['contact'], 'unknown')
        self.assertIsNone(partial['isolated'])
        self.assertEqual(partial['missing'], ['N'])

    def test_fixed_steps_before_peak_and_tie_order(self):
        cols = [1, 4, 7, 10]
        doc = dict(rows=[1], columns=cols, latDeg=[0], lonEastDeg=cols,
                   windows={'sample': {'columns': cols}})
        levels = {k: k for k in range(10, 701, 10)}
        z = np.full((3, 12), 800)

        def compare():
            curve = water['previous']['series'](z[1, cols], levels)
            return water['compare'](doc, z, {str(k): k for k in levels}, curve)

        z[1, cols] = [0, 300, 310, 320]
        z[0, 8] = 310
        result = compare()
        self.assertEqual(result['strongestStepGELm'], [0, 10])
        self.assertEqual([s['fromGELm'] for s in result['switches']], [300, 310, 0])
        self.assertEqual(result['exampleIndex'], 1)
        z[1, cols] = [0, -32768, 800, 800]
        result = compare()
        self.assertEqual(result['exampleIndex'], 0)
        self.assertEqual(result['switches'][0]['fromGELm'], 0)
        self.assertEqual(result['missingCells'][0]['column'], 4)
        z[1, cols] = [300, 300, 310, 800]
        result = compare()
        self.assertEqual(result['strongestStepGELm'], [300, 310])
        self.assertEqual(len(result['switches']), 3)
