"""Reproject GTDR, compare all five curves and distinguish missing from isolated cells."""
import math
import runpy
import unittest
from xml.etree import ElementTree

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B187-296-water.py'))


class Water187Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.z = water['terrain']()

    def test_strip_and_window_membership(self):
        height, width = self.z.shape
        lat = 90-(np.arange(height)+.5)*180/height
        lon = ((np.arange(width)+.5)*360/width - 180) % 360
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        for data in [self.doc, *self.doc['comparisons'].values()]:
            self.assertEqual(data['addedAreaKm2'], 0)
            all_cols = []
            for tile in g.windows(data['job']):
                a, b, w, h = tile['window']
                rows = np.flatnonzero((b <= y) & (y < b+h))
                cols = np.flatnonzero((a <= x) & (x < a+w))
                self.assertEqual(rows.tolist(), data['rows'])
                win = data['windows'][tile['id']]
                self.assertEqual(cols.tolist(), win['columns'])
                all_cols.extend(cols.tolist())
                patch = visual_features.height(lat[rows, None], lon[None, cols])
                for key, level in self.doc['levelsM'].items():
                    self.assertEqual(win['scenarios'][key]['wet'], int((patch < level).sum()))
            self.assertEqual(all_cols, data['columns'])
            heights = visual_features.height(lat[rows, None], lon[None, all_cols])
            self.assertEqual(heights.tolist(), data['heightsM'])
        self.assertEqual(self.doc['rows'], [614, 615, 616])
        self.assertEqual(self.doc['columns'], list(range(1934, 1986)))
        counts = self.doc['summary']
        self.assertEqual((counts['minM'], counts['maxM'], counts['missing']), (-1106, 4988, 0))
        self.assertEqual([v['wet'] for v in counts['scenarios'].values()], [31, 44, 45, 46, 52, 60])

    def test_all_steps_and_previous_curves(self):
        source = g.read(g.SURVEY/'B233-136-scale.json')
        scale = self.doc['scale']
        self.assertEqual(scale['levelM'], source['levelM'])
        self.assertEqual(len(scale['levelM']), 71)
        self.assertIsNone(scale['levelM'][0])
        self.assertEqual(set(source['strips']), set(self.doc['comparisons']))
        for job, prior in source['strips'].items():
            current = scale['strips'][job]
            self.assertEqual({key: current[key] for key in prior}, prior)
        for data in [self.doc, *self.doc['comparisons'].values()]:
            curve = scale['strips'][data['job']]
            heights = np.array(data['heightsM'])
            expected = [0]+[int((heights < h).sum()) for h in scale['levelM'][1:]]
            self.assertEqual(expected, curve['wet'])
            changes = np.diff(expected)
            self.assertEqual(changes.max(), curve['peakChange'])
            self.assertEqual(curve['fixedChanges'], {'300-310': changes[30], '310-320': changes[31]})
            self.assertEqual(curve['peakFraction'], round(max(changes)/heights.size, 6))
        self.assertEqual(scale['strips']['B187-296']['intervalsGELm'], [[0, 10]])
        self.assertEqual(scale['strips']['B187-296']['peakChange'], 11)
        self.assertEqual(scale['strips']['B219-160']['intervalsGELm'], [[320, 330], [330, 340]])
        self.assertEqual(scale['strips']['B161-232']['intervalsGELm'], [])

    def test_full_neighbourhoods(self):
        for data in [self.doc, *self.doc['comparisons'].values()]:
            result = data['neighbourhoods']
            self.assertEqual(result['complete'], data['summary']['cells'])
            self.assertFalse(result['incomplete'])
            for gel in ('300', '310', '320'):
                expected = dict(wet=0, dry=0, cells=[])
                for r in data['rows']:
                    for c in data['columns']:
                        square = self.z[r-1:r+2, c-1:c+2]
                        self.assertEqual(square.shape, (3, 3))
                        self.assertFalse((square == -32768).any())
                        wet = square < self.doc['levelsM'][gel]
                        if np.count_nonzero(wet != wet[1, 1]) == 8:
                            expected['wet' if wet[1, 1] else 'dry'] += 1
                            expected['cells'].append([r, c])
                self.assertEqual(expected, result['isolated'][gel])
        # The 822 m centre has a wet southern neighbour just outside the original strip.
        result = self.doc['neighbourhoods']
        self.assertEqual([entry['cells'] for entry in result['isolated'].values()], [[], [], [[614, 1967]]])
        high, low = result['details']
        self.assertEqual((high['window'], high['heightM']), ('V187-301', 842))
        self.assertEqual((low['window'], low['heightM']), ('V187-302', 822))
        self.assertEqual(low['adjacentM']['S'], 648)
        self.assertIn('S', low['outsideStrip'])
        self.assertEqual(len(low['scenarios']['310']['different']), 7)

    def test_missing_neighbour_and_equality(self):
        sample = dict(job='sample', rows=[1], columns=[1], windows={'sample': {'columns': [1]}})
        levels = {'300': 10, '310': 20, '320': 30}
        z = np.full((3, 3), 9)
        z[1, 1] = 20
        result = water['census'](sample, z, levels)
        self.assertEqual(result['isolated']['310']['dry'], 1)
        z[0, 2] = -32768
        result = water['census'](sample, z, levels)
        self.assertEqual(result['incomplete'], [[1, 1]])
        self.assertEqual(result['complete'], 0)
        self.assertEqual(result['isolated']['310']['dry'], 0)
        series = water['series'](z, {i: i for i in range(10, 701, 10)})
        self.assertEqual(series['valid'], 8)
        self.assertEqual(series['wet'][:4], [0, 7, 7, 8])
        self.assertEqual(water['position'](sample, 2, 1), dict(profileXY=None, stripXY=None))

    def test_all_profile_points_and_swatches(self):
        svg = water['profile'](self.doc)
        root = ElementTree.fromstring(svg)
        self.assertEqual(root.get('viewBox'), '0 0 1200 620')
        swatches = {(round(float(v.get('x'))+7.5, 2), int(v.get('y'))+9): v.get('fill')
                    for v in root.findall('.//{*}rect') if v.get('width') == '15'}
        self.assertEqual(len(swatches), 156)
        self.assertEqual(list(swatches.values()).count('#6ee6de'), 45)
        west, east = self.doc['boundsDeg']['west'], self.doc['boundsDeg']['east']
        for i, row in enumerate(self.doc['heightsM']):
            for lon, height in zip(self.doc['lonEastDeg'], row, strict=True):
                x = round(84+920*(lon-west)/(east-west), 2)
                y = 427-.05*(height+1300)
                colour = '#6ee6de' if height < self.doc['levelsM']['310'] else '#bd8550'
                self.assertEqual(swatches[(x, 501+24*i)], colour)
                self.assertIn(f'translate({x:.2f} {y:.2f})', svg)

    def test_signed_marks(self):
        data, svg = water['run']()
        self.assertEqual(data, g.read(water['OUTPUT']))
        self.assertEqual(svg.encode(), water['SVG'].read_bytes())
        self.assertEqual(data['profile']['sha256'], g.digest(svg.encode()))
        self.assertEqual(data['marks']['bf952718']['heightM'], 2439)
        self.assertEqual(len(data['marks']), 7)
        self.assertEqual(len({(v['row'], v['column']) for v in data['marks'].values()}), 6)
        self.assertEqual([code for code, mark in data['marks'].items()
                          if mark['scenarios']['310']['state'] == 'wet'], ['791b908e'])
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
