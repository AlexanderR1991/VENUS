"""GTDR strips, fixed scenarios and SVG cell locations, independent of the raw FMAP cache."""
import math
import runpy
import unittest
from xml.etree import ElementTree

import numpy as np

from tools import survey_grid as g, visual_features


water = runpy.run_path(str(g.SURVEY/'B233-136-water.py'))


class Water233Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.z = water['terrain']()

    def test_regions_by_inverse_projection(self):
        # Project the *entire* GTDR grid into the four sets of FMAP rectangles.
        h, w = self.z.shape
        lat = 90-(np.arange(h)+.5)*180/h
        lon = ((np.arange(w)+.5)*360/w - 180) % 360
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        expected = {'B233-136': (207, [0, 137, 207, 207]),
                    'B161-232': (150, [0, 0, 0, 0]),
                    'B151-320': (147, [29, 71, 130, 139]),
                    'B219-160': (183, [0, 27, 129, 180])}
        for data in [self.doc, *self.doc['comparisons'].values()]:
            job = data['job']
            with self.subTest(job=job):
                self.assertEqual(data['addedAreaKm2'], 0)
                all_cols = []
                for tile in g.windows(job):
                    a, b, tw, th = tile['window']
                    rows = np.flatnonzero((b <= y) & (y < b+th))
                    cols = np.flatnonzero((a <= x) & (x < a+tw))
                    record = data['windows'][tile['id']]
                    self.assertEqual(rows.tolist(), data['rows'])
                    self.assertEqual(cols.tolist(), record['columns'])
                    all_cols.extend(cols.tolist())
                self.assertEqual(all_cols, data['columns'])
                heights = visual_features.height(lat[rows, None], lon[None, all_cols])
                self.assertEqual(heights.tolist(), data['heightsM'])
                n, wet = expected.pop(job)
                summary = data['summary']
                self.assertEqual((summary['cells'], summary['missing']), (n, 0))
                self.assertEqual(list(summary['dryToWet'].values()), np.diff(wet).tolist())
                for key, count in zip(('100', '310', '500', '700'), wet, strict=True):
                    self.assertEqual(summary['scenarios'][key],
                                     dict(wet=count, dry=n-count, wetFraction=round(count/n, 6)))
                    self.assertEqual(sum(r['scenarios'][key]['wet'] for r in data['windows'].values()), count)
        self.assertFalse(expected)

    def test_previous_strip_preserved(self):
        prior = water['water']['strip'](self.z, self.doc['levelsM'])
        current = self.doc['comparisons']['B219-160']
        for field in ('boundsDeg', 'lengthKm', 'rows', 'columns', 'latDeg', 'lonEastDeg', 'heightsM'):
            self.assertEqual(current[field], prior[field])
        for key, record in prior['windows'].items():
            window = current['windows'][key]
            self.assertEqual(window['columns'], record['columns'])
            for gel, counts in record['scenarios'].items():
                for state, count in counts.items():
                    self.assertEqual(window['scenarios'][gel][state], count)

    def test_missing_and_equal_values(self):
        levels = {'a': 100, 'b': 200, 'c': 300}
        counts = water['summary'](np.array([-32768, 99, 100, 199, 200, 300]), levels)
        self.assertEqual(counts['missing'], 1)
        self.assertEqual(counts['scenarios']['b'], dict(wet=3, dry=2, wetFraction=.6))
        self.assertEqual(counts['dryToWet'], {'a-b': 2, 'b-c': 1})
        missing = water['summary'](np.array([-32768]), levels)
        self.assertIsNone(missing['scenarios']['c']['wetFraction'])
        outside = water['position'](self.doc, self.doc['rows'][0]-1, self.doc['columns'][0])
        self.assertEqual(outside, dict(profileXY=None, stripXY=None))

    def test_profile_projection(self):
        data = self.doc
        svg = water['profile'](data)
        root = ElementTree.fromstring(svg)
        self.assertEqual(root.get('viewBox'), '0 0 1200 620')
        swatches = {(round(float(v.get('x'))+5.75, 2), int(v.get('y'))+9): v.get('fill')
                    for v in root.findall('.//{*}rect') if v.get('width') == '11.5'}
        self.assertEqual(len(swatches), 207)
        self.assertEqual(list(swatches.values()).count('#6ee6de'), 137)
        west, east = data['boundsDeg']['west'], data['boundsDeg']['east']
        for i, row in enumerate(data['heightsM']):
            for lon, height in zip(data['lonEastDeg'], row, strict=True):
                x = round(84+920*(lon-west)/(east-west), 2)
                y = 427-1.1*(height-670)
                colour = '#6ee6de' if height < data['levelsM']['310'] else '#bd8550'
                self.assertEqual(swatches[(x, 501+24*i)], colour)
                self.assertIn(f'translate({x:.2f} {y:.2f})', svg)

    def test_isolated_cells_after_inspecting_mark_139(self):
        """Exploratory comparison. Use the complete 3×3 neighbourhood beyond strip edges too."""
        level = self.doc['levelsM']['310']
        isolated = []
        for data in [self.doc, *self.doc['comparisons'].values()]:
            for r in data['rows']:
                for c in data['columns']:
                    square = self.z[r-1:r+2, c-1:c+2]
                    self.assertEqual(square.shape, (3, 3))
                    self.assertFalse((square == -32768).any())
                    wet = square < level
                    if np.count_nonzero(wet != wet[1, 1]) == 8:
                        isolated.append((data['job'], r, c, int(square[1, 1]), bool(wet[1, 1])))
        self.assertEqual(isolated, [('B233-136', 759, 1169, 829, True),
                                    ('B233-136', 759, 1190, 829, True),
                                    ('B233-136', 759, 1200, 834, False)])

    def test_signed_marks(self):
        data, svg = water['run']()
        self.assertEqual(data, g.read(water['OUTPUT']))
        self.assertEqual(svg.encode(), water['SVG'].read_bytes())
        self.assertEqual(data['profile']['sha256'], g.digest(svg.encode()))
        self.assertEqual(len(data['marks']), 5)
        self.assertEqual(len({(v['row'], v['column']) for v in data['marks'].values()}), 4)
        isolated = data['marks']['0ac11bdb']
        self.assertEqual((isolated['row'], isolated['column']), (759, 1190))
        self.assertEqual(len(isolated['scenarios']['310']['different']), 8)
        for mark in data['marks'].values():
            r, c = mark['row'], mark['column']
            self.assertEqual(int(visual_features.height(mark['lat'], mark['lonEast'])), mark['heightM'])
            self.assertEqual(len(mark['adjacentM']), 8)
            for gel, level in data['levelsM'].items():
                state = mark['scenarios'][gel]
                below = mark['heightM'] < level
                self.assertEqual(state['state'], 'wet' if below else 'dry')
                self.assertEqual(state['different'], [d for d, v in mark['adjacentM'].items()
                                                      if v is not None and (v < level) != below])
            if r not in data['rows'] or c not in data['columns']:
                self.assertIsNone(mark['profileXY'])
                self.assertIsNone(mark['stripXY'])
                continue
            self.assertEqual(data['heightsM'][data['rows'].index(r)][data['columns'].index(c)], mark['heightM'])
            x, y = mark['profileXY']
            self.assertIn(f'translate({x:.2f} {y:.2f})', svg)
            self.assertEqual([x, 501+24*data['rows'].index(r)], mark['stripXY'])
