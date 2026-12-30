"""GTDR row boundaries, equal elevations and rim contacts for B052-016."""
from collections import Counter
from itertools import combinations
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B052-016-water.py'))
JOB = water['JOB']


class Water016Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()
        cls.z = visual_features.terrain()

    def test_four_rows_and_all_window_boundaries(self):
        doc, z = self.doc, self.z
        self.assertEqual(doc, g.read(water['OUTPUT']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        lat = 90-(np.arange(z.shape[0])+.5)*180/z.shape[0]
        lon = (np.arange(z.shape[1])+.5)*360/z.shape[1]-180
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        self.assertEqual(doc['rows'], [195, 196, 197, 198])
        self.assertEqual(doc['columns'], list(range(175, 262)))
        self.assertEqual(lat[doc['rows']].tolist(), doc['latDeg'])
        self.assertEqual((lon[doc['columns']] % 360).tolist(), doc['lonEastDeg'])
        columns = []
        for tile in g.windows(JOB):
            a, b, w, h = tile['window']
            rows = np.flatnonzero((b <= y) & (y < b+h))
            cols = np.flatnonzero((a <= x) & (x < a+w))
            self.assertEqual(rows.tolist(), doc['rows'])
            window = doc['windows'][tile['id']]
            self.assertEqual(cols.tolist(), window['columns'])
            columns.extend(cols.tolist())
            block = z[np.ix_(rows, cols)]
            self.assertEqual(window['missing'], 0)
            for k, level in doc['levelsM'].items():
                self.assertEqual(window['scenarios'][k]['wet'], int((block < level).sum()))
        self.assertEqual(columns, doc['columns'])
        heights = z[np.ix_(doc['rows'], columns)]
        self.assertEqual(doc['heightsM'], heights.tolist())
        self.assertEqual((heights.size, heights.min(), heights.max()), (348, 100, 1296))
        self.assertEqual(doc['missingCells'], [])
        self.assertEqual(doc['neighbourhoods']['complete'], 348)

    def test_all_steps_and_comparisons(self):
        scale = self.doc['scale']
        self.assertIsNone(scale['levelM'][0])
        self.assertEqual(len(scale['levelM']), 71)
        self.assertEqual(set(scale['strips']), {JOB, 'B166-280', 'B180-048', 'B194-104'})
        for name, curve in scale['strips'].items():
            old = g.read(g.SURVEY/(name+'-water.json'))
            self.assertEqual(curve['wet'], old['scale']['strips'][name]['wet'])
            self.assertEqual(curve['dry'], [curve['valid']-n for n in curve['wet']])
        for record in [self.doc, *self.doc['sensitivity']]:
            curve = record.get('curve', scale['strips'][JOB])
            heights = np.array(self.doc['heightsM'])+record['offsetM']
            wet = [0]+[int((heights < h).sum()) for h in scale['levelM'][1:]]
            self.assertEqual(curve['wet'], wet)
            self.assertEqual(wet[4:6], [0, 2])
            self.assertEqual(curve['intervalsGELm'], [[90, 100]])
            self.assertEqual(curve['peakChange'], 22)
            self.assertEqual(curve['allWetGELm'], 630 if record['offsetM'] < 0 else 640)

    def test_rim_and_first_contacts(self):
        for record in [self.doc, *self.doc['sensitivity']]:
            lowest = record['lowestRim']
            self.assertEqual([lowest[k] for k in ('window', 'row', 'column', 'heightM')],
                             ['V052-022', 195, 240, 100])
            self.assertEqual(lowest['outsideStrip'], ['N', 'NE', 'NW'])
            self.assertEqual([lowest['adjacentM'][d] for d in ('NW', 'N', 'NE')], [277, 275, 359])
            first, second = record['firstChange']
            self.assertEqual(first, lowest)
            self.assertEqual((second['row'], second['column'], second['heightM']), (195, 241, 113))
            self.assertEqual([first['sameStep'], second['sameStep']], [['E'], ['W']])
            self.assertEqual([first['earlierWet'], second['earlierWet']], [[], []])
            contacts = record['isolatedOnlyInStrip']
            self.assertEqual([(c['row'], c['column']) for c in contacts],
                             [(195, 255), (195, 261), (198, 212), (198, 250)])
            changed = contacts[2]
            self.assertEqual(changed['toGELm'], 320)
            self.assertEqual(changed['earlierWet'], ['SE'])
            self.assertEqual(changed['sameStep'], ['S'])
            self.assertEqual(changed['full']['direct'], ['S'])
            self.assertEqual(changed['profile']['wet'], [])

    def test_contact_classes_and_equal_pair_counts(self):
        points = [(r, c) for r in self.doc['rows'] for c in self.doc['columns']]
        pairs = [(a, b) for a, b in combinations(points, 2) if self.z[a] == self.z[b]]
        self.assertEqual(len(pairs), 68)
        for record in [self.doc, *self.doc['sensitivity']]:
            counts = {}
            totals = Counter()
            levels = self.doc['scale']['levelM'][1:]
            for r, c in points:
                offsets = record['offsetM']
                level = next(h for h in levels if self.z[r,c]+offsets < h)
                block = self.z[r-1:r+2, c-1:c+2]
                self.assertFalse((block == -32768).any())
                wet = block+offsets < level
                edge = int(wet[0,1])+int(wet[2,1])+int(wet[1,0])+int(wet[1,2])
                corner = int(wet[::2,::2].sum())
                totals['direct' if edge else 'diagonalOnly' if corner else 'isolated'] += 1
                counts[r,c] = [edge, corner]
            for k in ('direct', 'diagonalOnly', 'isolated'):
                self.assertEqual(record['contactCounts']['full'][k], totals[k])
            self.assertEqual(totals['isolated'], int(record['offsetM'] < 0))
            by_pair = {tuple(map(tuple, p['cells'])): p for p in record['pairs']}
            self.assertEqual(set(by_pair), set(pairs))
            for a, b in pairs:
                self.assertEqual(by_pair[a,b]['full'], [counts[a], counts[b]])
            best = record['pairs'][record['ranking'][0]]
            self.assertEqual(best['heightM'], 358)
            self.assertEqual(best['full'], [[1, 1], [4, 4]])
            self.assertEqual(best['cells'], [[196, 244], [197, 250]])

    def test_missing_and_equal_values(self):
        cell = dict(heightM=10, outsideStrip=['S'], adjacentM={'N': None, 'W': 10, 'S': 9, 'E': 20})
        result = water['transition'](cell, {10: 10, 20: 20})
        self.assertEqual(result['toGELm'], 20)
        self.assertEqual(result['full']['contact'], 'unknown')
        self.assertEqual(result['full']['missing'], ['N'])
        self.assertEqual(result['full']['dry'], ['E'])
        self.assertEqual(result['sameStep'], ['W'])
        self.assertEqual(result['earlierWet'], ['S'])
        self.assertIsNone(water['transition'](cell, {10: 10})['toGELm'])
