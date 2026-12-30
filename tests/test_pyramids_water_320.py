"""Recount all GTDR settings and independently reconstruct the two switch neighbourhoods."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B151-320-water.py'))


class Water320Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()

    def test_profile_and_71_settings(self):
        doc = self.doc
        self.assertEqual(doc, g.read(water['OUTPUT']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        self.assertEqual(doc['rows'], [503, 504, 505])
        self.assertEqual(doc['columns'], list(range(1986, 2035)))
        heights = visual_features.height(np.array(doc['latDeg'])[:, None], np.array(doc['lonEastDeg']))
        self.assertEqual(heights.tolist(), doc['heightsM'])
        self.assertEqual((heights.size, int(heights.min()), int(heights.max())), (147, 85, 1848))
        self.assertEqual(doc['summary']['missing'], 0)
        levels = doc['scale']['levelM']
        self.assertIsNone(levels[0])
        self.assertEqual(len(levels), 71)
        self.assertEqual(doc['checkedPositions'], 71)
        counts = [0]+[int((heights < level).sum()) for level in levels[1:]]
        previous = g.read(water['BASELINE'])['scale']['strips']['B151-320']
        self.assertEqual(counts, previous['wet'])
        self.assertEqual(counts, doc['scale']['strips']['B151-320']['wet'])
        self.assertEqual(counts[30:33], [65, 71, 76])

    def test_switches_against_full_grid(self):
        doc = self.doc
        z = visual_features.terrain()
        directions = ('NW', 'N', 'NE', 'W', 'E', 'SW', 'S', 'SE')
        inside = {(r, c) for r in doc['rows'] for c in doc['columns']}
        windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
        low, middle, high = (doc['levelsM'][k] for k in ('300', '310', '320'))
        switches = doc['switches']
        self.assertEqual([(s['row'], s['column']) for s in switches],
                         sorted((r, c) for r, c in inside if low <= z[r, c] < high))
        for s in switches:
            r, c = s['row'], s['column']
            self.assertEqual(s['window'], windows[c])
            self.assertEqual((s['latDeg'], s['lonEastDeg']), (90-(r+.5)*180/1024, (c+.5)*360/2048-180))
            self.assertEqual(s['heightM'], z[r, c])
            end = 310 if z[r, c] < middle else 320
            self.assertEqual((s['fromGELm'], s['toGELm']), (end-10, end))
            level = doc['levelsM'][str(end)]
            square = [(y, x) for y in range(r-1, r+2) for x in range(c-1, c+2) if (y, x) != (r, c)]
            pairs = dict(zip(directions, square, strict=True))
            self.assertEqual(s['adjacentM'], {d: z[p] for d, p in pairs.items()})
            self.assertCountEqual(s['outsideStrip'], [d for d, p in pairs.items() if p not in inside])
            for scope in ('profile', 'full'):
                group = {d: z[p] for d, p in pairs.items() if scope == 'full' or p in inside}
                wet = [d for d, h in group.items() if h < level]
                self.assertCountEqual(s[scope]['wet'], wet)
                self.assertCountEqual(s[scope]['dry'], [d for d, h in group.items() if h >= level])
                self.assertEqual(s[scope]['missing'], [])
                self.assertEqual(s[scope]['isolated'], not wet)

    def test_first_loss_of_isolation(self):
        for step, n, isolated in [('300-310', 6, 0), ('310-320', 5, 1)]:
            counts = self.doc['switchCounts'][step]
            self.assertEqual(counts['changes'], n)
            self.assertEqual(counts['profile'], dict(isolated=isolated, incomplete=0, missingNeighbours=0))
            self.assertEqual(counts['full'], dict(isolated=0, incomplete=0, missingNeighbours=0))
        example = self.doc['switches'][self.doc['exampleIndex']]
        self.assertEqual((example['window'], example['row'], example['column']), ('V151-321', 505, 1993))
        self.assertEqual((example['heightM'], example['toGELm']), (844, 320))
        self.assertTrue(example['profile']['isolated'])
        self.assertEqual(len(example['profile']['dry']), 5)
        self.assertEqual(example['full']['wet'], ['S'])
        self.assertEqual(example['adjacentM']['S'], 309)

    def test_missing_data_and_equality(self):
        # A solitary switch at the lower threshold. Its north neighbour is outside the profile.
        doc = dict(rows=[1, 2], columns=[1, 2, 3], latDeg=[1, 0], lonEastDeg=[0, 1, 2],
                   windows={'sample': {'columns': [1, 2, 3]}})
        levels = {'300': 10, '310': 20, '320': 30}
        z = np.full((4, 5), 30)
        z[1, 2] = 20
        z[0, 2] = -32768
        result = water['compare'](doc, z, levels)
        self.assertEqual(result['exampleIndex'], 0)
        switch, = result['switches']
        self.assertEqual(switch['toGELm'], 320)
        self.assertTrue(switch['profile']['isolated'])
        self.assertIsNone(switch['full']['isolated'])
        self.assertEqual(switch['full']['missing'], ['N'])
        self.assertEqual(result['switchCounts']['310-320']['full'],
                         dict(isolated=0, incomplete=1, missingNeighbours=1))
        z[1, 2] = -32768
        result = water['compare'](doc, z, levels)
        self.assertEqual(result['switches'], [])
        self.assertIsNone(result['exampleIndex'])
