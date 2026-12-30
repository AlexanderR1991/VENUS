"""Coverage of the 72 probes and the unsampled GTDR centres near the equator."""
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B153-016-water.py'))
JOB = water['JOB']


class Water153Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()
        cls.z = visual_features.terrain()

    def test_records_and_comparisons(self):
        doc = self.doc
        self.assertEqual(doc, g.read(water['OUTPUT']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        self.assertEqual(doc['checkedPositions'], 71)
        self.assertIsNone(doc['scale']['levelM'][0])
        for name in ('B052-016', 'B166-280'):
            source = g.read(g.SURVEY/(name+'-water.json'))
            self.assertEqual(source['scale']['strips'][name], doc['scale']['strips'][name])
            self.assertEqual(source['scale']['levelM'], doc['scale']['levelM'])

    def test_centres_and_sampling_positions(self):
        doc, z = self.doc, self.z
        lat = 90-(np.arange(z.shape[0])+.5)*180/z.shape[0]
        lon = (np.arange(z.shape[1])+.5)*360/z.shape[1]-180
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x, y = (lon*scale-x0)/dx, (lat*scale-y0)/dy
        cols, points = [], []
        for tile in g.windows(JOB):
            a, b, w, h = tile['window']
            rows = np.flatnonzero((b <= y) & (y < b+h))
            inside = np.flatnonzero((a <= x) & (x < a+w))
            self.assertEqual(rows.tolist(), doc['rows'])
            self.assertEqual(inside.tolist(), doc['windows'][tile['id']]['columns'])
            cols.extend(inside.tolist())
            for i in (1, 3, 5):
                for j in (1, 3, 5):
                    r = int(np.abs(y - (b+h*i/6)).argmin())
                    c = int(np.abs(x - (a+w*j/6)).argmin())
                    points.append([r, c])
        self.assertEqual(cols, doc['columns'])
        self.assertEqual(points, doc['probes']['centres'])
        self.assertEqual(len(points), 72)
        probe_cells = set(map(tuple, points))
        self.assertEqual(len(probe_cells), doc['probes']['unique'])
        self.assertEqual(doc['heightsM'], z[np.ix_(rows, cols)].tolist())
        profile = {(r, c) for r in rows for c in cols}
        for subset, key in [(profile & probe_cells, 'covered'), (profile-probe_cells, 'other')]:
            report = doc['probes'][key]
            self.assertEqual(len(subset), report['total'])
            self.assertEqual(report['dry700'], sum(z[p] >= doc['levelsM']['700'] for p in subset))
            self.assertEqual(report['minM'], min(z[p] for p in subset))
            self.assertEqual(report['maxM'], max(z[p] for p in subset))
        self.assertEqual((len(probe_cells), len(profile-probe_cells)), (72, 78))
        self.assertEqual(max((z[p], p) for p in probe_cells), (5378, (511, 127)))
        self.assertEqual(max((z[p], p) for p in profile), (5518, (511, 128)))
        # East-west spacing rounds to one cell in this equatorial band.
        neighbours = {(r+dr, c+dc) for r, c in points
                      for dr, dc in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))}
        self.assertEqual(neighbours & profile, profile)
        check = doc['probes']['neighbourCheck']
        self.assertEqual(check['unique'], len(neighbours))
        self.assertEqual(check['inside']['total'], 150)
        self.assertEqual(check['outside']['total'], 48)
        self.assertEqual(check['outside']['minM'], min(z[p] for p in neighbours-profile))
        self.assertEqual(check['unseen']['total'], 0)

    def test_all_steps_and_offsets(self):
        doc, z = self.doc, self.z
        heights = z[np.ix_(doc['rows'], doc['columns'])]
        self.assertEqual((heights.size, heights.min(), heights.max()), (150, 1880, 5518))
        minima = [[doc['rows'][i], doc['columns'][j]] for i, j in np.argwhere(heights == heights.min())]
        self.assertEqual(doc['minimumCells'], minima)
        self.assertEqual(minima, [[510, 147]])
        r, c = minima[0]
        self.assertEqual([e['offsetM'] for e in doc['sensitivity']], [-.5, .5])
        for record in [doc, *doc['sensitivity']]:
            h = heights+record['offsetM']
            wet = [0]+[int((h < level).sum()) for level in doc['scale']['levelM'][1:]]
            self.assertEqual(wet, [0]*71)
            curve = record.get('curve', doc['scale']['strips'][JOB])
            self.assertEqual(curve['wet'], wet)
            self.assertEqual(curve['dry'], [h.size-n for n in wet])
            self.assertEqual(record['isolatedInStrip'], [])
            self.assertEqual(record['isolatedOnlyInStrip'], [])
            self.assertEqual(record['firstChange'], [])
            low = record['lowest']
            self.assertEqual([low['row'], low['column']], [r, c])
            self.assertAlmostEqual(low['gap700M'], h.min()-doc['levelsM']['700'], places=5)
            self.assertEqual(len(low['neighbours700']['dry']), 8)
            rim = record['lowestRim']
            self.assertEqual((rim['row'], rim['column'], rim['heightM']), (511, 147, 1910))
            self.assertEqual(rim['adjacentM']['S'], 1676)
            for cell in (low, rim):
                for dr, dc, key in ((-1, 0, 'N'), (-1, 1, 'NE'), (0, 1, 'E'), (1, 1, 'SE'),
                                    (1, 0, 'S'), (1, -1, 'SW'), (0, -1, 'W'), (-1, -1, 'NW')):
                    i, j = cell['row']+dr, cell['column']+dc
                    self.assertEqual(cell['adjacentM'][key], z[i, j])
                    self.assertEqual(key in cell['outsideStrip'],
                                     (i not in doc['rows']) or (j not in doc['columns']))

    def test_first_wet_event_can_contact_only_an_outer_corner(self):
        z = np.full((5, 5), 900)
        z[1, 2] = z[0, 1] = 15
        doc = dict(rows=[1, 2, 3], columns=[1, 2, 3], latDeg=[1, 0, -1], lonEastDeg=[1, 2, 3],
                   windows={'sample': {'columns': [1, 2, 3]}})
        levels = {k: k for k in range(10, 701, 10)}
        cells = water['baseline']['sample'](doc, z)
        record = water['compare'](doc, z, levels, cells, 0)
        self.assertEqual(record['isolatedInStrip'], record['isolatedOnlyInStrip'])
        changed, = record['isolatedInStrip']
        self.assertEqual(changed['toGELm'], 20)
        self.assertEqual(changed['profile']['contact'], 'isolated')
        self.assertEqual(changed['full']['contact'], 'diagonalOnly')
        self.assertEqual(changed['sameStep'], ['NW'])
