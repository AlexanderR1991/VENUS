"""Verify the GTDR transect independently of radar coverage or the local FMAP cache."""
import math
import runpy
import unittest
from xml.etree import ElementTree

import numpy as np

from tools import survey_grid as g, visual_features


water = runpy.run_path(str(g.SURVEY/'B219-160-water.py'))


class Water219Test(unittest.TestCase):
    def test_signed_marks_match_containing_cells(self):
        data, _ = water['run']()
        self.assertEqual(data, g.read(water['OUTPUT']))
        self.assertEqual(len(data['marks']), 3)
        changed = {}
        for mark in data['marks'].values():
            height = data['heightsM'][data['rows'].index(mark['row'])][data['columns'].index(mark['column'])]
            self.assertEqual(height, mark['heightM'])
            self.assertTrue(mark['cellCentreInWindow'])
            state = mark['scenarios']['310']
            self.assertEqual(state['state'], 'dry')
            if state['different']:
                changed[mark['window']] = state['different']
        self.assertEqual(changed, {'V219-163': ['E', 'SW']})

    def test_midpoints_and_levels(self):
        data, _ = water['terrain']()
        self.assertEqual(data['rows'], [714, 715, 716])
        self.assertEqual(data['columns'], list(range(1223, 1284)))
        lat, lon = np.array(data['latDeg']), np.array(data['lonEastDeg'])
        heights = visual_features.height(lat[:, None], lon[None, :])
        self.assertEqual(heights.tolist(), data['heightsM'])
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        # Back-project each centre to source pixels instead of testing geographic bounds.
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        totals = []
        for tile in g.windows('B219-160'):
            a, b, w, h = tile['window']
            self.assertTrue(((b <= y) & (y < b+h)).all())
            expected = np.array(data['columns'])[(a <= x) & (x < a+w)]
            record = data['windows'][tile['id']]
            self.assertEqual(expected.tolist(), record['columns'])
            totals.append(record['scenarios']['310']['wet'])
        self.assertEqual(totals, [0, 0, 4, 5, 2, 0, 8, 8])
        self.assertEqual(data['summary']['missing'], 0)
        self.assertEqual([v['dry'] for v in data['summary']['scenarios'].values()], [183, 156, 54, 3])
        svg = water['profile'](data)
        self.assertEqual(water['SVG'].read_bytes(), svg.encode())
        self.assertEqual(ElementTree.fromstring(svg).get('viewBox'), '0 0 1200 620')

    def test_equal_height_dry_and_missing_neighbour_excluded(self):
        z = np.full((3, 4), 800)
        z[0, -1], z[0, 1], z[2, 0] = 799, -32768, 801
        levels = {'sample': 800}
        record = water['neighbours'](z, 1, 0, levels)
        self.assertEqual(record['scenarios']['sample'], dict(state='dry', different=['NW']))
        self.assertIsNone(record['adjacentM']['NE'])
        missing = water['neighbours'](z, 0, 1, levels)
        self.assertEqual(missing['scenarios']['sample'], dict(state='missing', different=[]))
        total = water['summary'](z, levels)
        self.assertEqual(total['missing'], 1)
        self.assertEqual(total['scenarios']['sample'], dict(dry=10, wet=1))
