"""GTDR projection, dry highland and half-metre sensitivity at fixed levels."""
from itertools import combinations
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B166-280-water.py'))


class Water280Test(unittest.TestCase):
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
        for tile in g.windows('B166-280'):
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
        self.assertEqual(columns, list(range(1750, 1800)))
        self.assertEqual(columns, doc['columns'])
        self.assertEqual(lat[doc['rows']].tolist(), doc['latDeg'])
        self.assertEqual((lon[columns] % 360).tolist(), doc['lonEastDeg'])
        heights = z[np.ix_(doc['rows'], columns)]
        self.assertEqual(np.where(heights == -32768, None, heights).tolist(), doc['heightsM'])
        self.assertEqual(doc['missingCells'], [])
        self.assertEqual((heights.size, heights.min(), heights.max()), (150, 2900, 4581))
        levels = doc['scale']['levelM']
        self.assertIsNone(levels[0])
        self.assertEqual((len(levels), doc['checkedPositions']), (71, 71))
        loc = doc['example']
        self.assertEqual((loc['window'], loc['row'], loc['column'], loc['heightM']),
                         ('V166-287', 549, 1799, 2900))
        self.assertEqual(loc['adjacentM']['E'], 2874)
        self.assertIn('E', loc['outsideStrip'])
        self.assertEqual(doc['choice'], 'lowestInRasterOrder')
        self.assertEqual(doc['offsetM'], 0)
        self.assertEqual([s['offsetM'] for s in doc['sensitivity']], [-.5, .5])
        for record in [doc, *doc['sensitivity']]:
            curve = record.get('curve', doc['scale']['strips']['B166-280'])
            adjusted = heights+record['offsetM']
            wet = [0]+[int((adjusted < h).sum()) for h in levels[1:]]
            self.assertEqual(wet, [0]*71)
            self.assertEqual(curve['wet'], wet)
            self.assertEqual(curve['dry'], [150]*71)
            self.assertEqual(curve['peakChange'], 0)
            self.assertEqual(curve['intervalsGELm'], [])
            unranked = record['neighbourhoods']['equalHeightPairs']
            self.assertEqual(len(unranked), 12)
            for pair in unranked:
                self.assertEqual(pair['wet700'], [[0, 0], [0, 0]])
                self.assertAlmostEqual(pair['gap700M'],
                                       pair['heightM']+record['offsetM']-doc['levelsM']['700'], places=5)
            self.assertEqual(record['pairs'], [])
            self.assertEqual(record['ranking'], [])
            self.assertEqual(record['example'], record['nearest'])
            self.assertEqual(record['example'], record['lowest'])
            self.assertAlmostEqual(record['example']['gap700M'],
                                   adjusted.min()-doc['levelsM']['700'], places=5)
            self.assertIsNone(record['example']['firstWetGELm'])
            self.assertEqual(len(record['example']['neighbours700']['dry']), 8)

    def test_equal_but_dry_pairs_including_outer_rim(self):
        doc, z = self.doc, visual_features.terrain()
        cells = [[r, c] for r in doc['rows'] for c in doc['columns']]
        pairs = [[a, b] for a, b in combinations(cells, 2) if z[tuple(a)] == z[tuple(b)]]
        neighbours = doc['neighbourhoods']
        self.assertEqual(neighbours['complete'], 150)
        self.assertEqual(neighbours['incomplete'], [])
        self.assertEqual(len(pairs), 12)
        self.assertCountEqual([p['cells'] for p in neighbours['equalHeightPairs']], pairs)
        for row, col in cells:
            block = z[row-1:row+2, col-1:col+2]
            self.assertEqual(block.size, 9)
            self.assertGreater(block.min()-.5, doc['levelsM']['700'])
        for pair in neighbours['equalHeightPairs']:
            self.assertEqual(pair['missing'], [[], []])
            self.assertEqual(pair['wet700'], [[0, 0], [0, 0]])
            height = z[tuple(pair['cells'][0])]
            self.assertAlmostEqual(pair['gap700M'], height-doc['levelsM']['700'], places=5)

    def test_changed_switches_and_ranking_without_recomputing_levels(self):
        cols = [1, 4, 7, 10, 13, 16]
        doc = dict(rows=[1], columns=cols, latDeg=[0], lonEastDeg=cols,
                   windows={'sample': {'columns': cols}})
        levels = {k: k for k in range(10, 701, 10)}
        z = np.full((3, 18), 800)
        z[1, cols] = [20, 20, 9, 9, 700, 700]
        z[0, 4] = 24
        z[0, 7] = 10

        def test(offset):
            return water['compare'](doc, z, levels, water['sample'](doc, z), offset)

        normal, lower, higher = [test(x) for x in (0, -.5, .5)]
        self.assertEqual(normal['example']['column'], 1)  # Row order differs from height order.
        self.assertEqual(normal['lowest']['column'], 7)
        self.assertEqual(normal['nearest']['gap700M'], 0)
        self.assertEqual([p['heightM'] for p in normal['pairs']], [9, 20])
        self.assertEqual(normal['ranking'], [1, 0])
        self.assertEqual(higher['ranking'], [1, 0])
        self.assertEqual(lower['ranking'], [0, 1, 2])
        self.assertEqual(lower['pairs'][0]['full'], [[1, 0], [0, 0]])
        self.assertEqual(lower['pairs'][1]['toGELm'], 20)
        self.assertEqual(lower['pairs'][1]['gapAtSwitchM'], -.5)
        self.assertIsNone(lower['pairs'][2]['nextFull'])
        self.assertEqual([lower['curve']['wet'][-1], higher['curve']['wet'][-1]], [6, 4])
        z[0, 8] = -32768
        partial = test(-.5)
        self.assertFalse(partial['pairs'][0]['complete'])
        self.assertEqual(partial['ranking'], [1, 2])
        self.assertEqual(water['census'](water['sample'](doc, z), 700)['incomplete'],
                         [dict(cell=[1, 7], missing=['NE'])])
        self.assertEqual(levels[10], 10)
