"""B298-016. Reconstruct the sampling locations and verify both sides of the last dry rim."""
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B298-016-water.py'))
JOB = water['JOB']


class Water298Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()
        cls.z = visual_features.terrain()

    def test_registration_and_direct_samples(self):
        doc, z = self.doc, self.z
        self.assertEqual(doc, g.read(water['OUTPUT']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        self.assertEqual(doc['missingCells'], [])
        self.assertEqual(doc['rows'], [959, 960, 961])
        self.assertEqual(doc['columns'], list(range(511, 767)))
        self.assertEqual(doc['heightsM'], z[959:962, 511:767].tolist())
        # Invert the FMAP transform and find the nearest GTDR centre to each probe.
        dx, _, x0, _, dy, y0 = g.read(g.ROOT/'atlas/sources.json')['Left']['transform'][:6]
        scale = math.radians(6051000)
        x = (((np.arange(z.shape[1])+.5)*360/z.shape[1]-180)*scale-x0)/dx
        y = ((90-(np.arange(z.shape[0])+.5)*180/z.shape[0])*scale-y0)/dy
        points = []
        for tile in g.windows(JOB):
            a, b, w, h = tile['window']
            cols = np.flatnonzero((a <= x) & (x < a+w))
            self.assertEqual(cols.tolist(), doc['windows'][tile['id']]['columns'])
            self.assertEqual(len(cols), 32)
            self.assertEqual(np.flatnonzero((b <= y) & (y < b+h)).tolist(), doc['rows'])
            for i in (1, 3, 5):
                for j in (1, 3, 5):
                    row = int(np.abs(y - (b+h*i/6)).argmin())
                    col = int(np.abs(x - (a+w*j/6)).argmin())
                    points.append([row, col])
        self.assertEqual(points, doc['probes']['centres'])
        self.assertEqual(len(set(map(tuple, points))), 72)
        footprint = {(r, c) for r in doc['rows'] for c in doc['columns']}
        # The planner uses five east-west steps in this band, unlike the immediate rim.
        support = {(r+dr, c+dc) for r, c in points
                   for dr, dc in ((0, 0), (0, 5), (0, -5), (1, 0), (-1, 0))}
        for key, subset in [('inside', footprint & support), ('outside', support-footprint),
                            ('unseen', footprint-support)]:
            check = doc['probes']['neighbourCheck'][key]
            self.assertEqual(check['total'], len(subset))
            self.assertEqual(check['maxM'], max(z[p] for p in subset))

    def test_extremes_and_nearest_probe(self):
        doc, z = self.doc, self.z
        points = np.array(doc['probes']['centres'])
        values = z[tuple(points.T)]
        for label, fn in [('minimum', min), ('maximum', max)]:
            ext = doc['extremes'][label]
            self.assertEqual(ext['probeHeightM'], fn(values))
            self.assertEqual(ext['probeCells'], points[values == fn(values)].tolist())
            self.assertEqual(ext['errorM'], fn(values) - fn(np.array(doc['heightsM']).ravel()))
            for mark in ext['cells']:
                r, c = mark['cell']
                self.assertEqual(z[r, c], ext['heightM'])
                # Independent spherical law of cosines.
                lat = np.pi/2 - np.pi*(r+.5)/1024
                lats = np.pi/2 - np.pi*(points[:, 0]+.5)/1024
                along = np.cos(np.pi*(c-points[:, 1])/1024)
                d = 6051*np.arccos(np.sin(lat)*np.sin(lats)+np.cos(lat)*np.cos(lats)*along)
                self.assertAlmostEqual(mark['distanceKm'], d.min(), places=5)
                self.assertEqual(mark['nearestProbe'], points[d.argmin()].tolist())
        self.assertEqual(doc['extremes']['minimum']['errorM'], 16)
        self.assertEqual(doc['extremes']['maximum']['errorM'], -53)

    def test_all_steps_and_last_dry_boundary(self):
        doc, z = self.doc, self.z
        levels = doc['scale']['levelM']
        self.assertEqual(len(levels), 71)
        self.assertIsNone(levels[0])
        self.assertEqual(levels, g.read(g.SURVEY/'B153-016-water.json')['scale']['levelM'])
        whole = np.array(doc['heightsM'])
        sample = z[tuple(np.array(doc['probes']['centres']).T)]
        self.assertEqual([s['offsetM'] for s in doc['sensitivity']], [-.5, .5])
        for record in [doc, *doc['sensitivity']]:
            offset = record['offsetM']
            full = record.get('curve', doc['scale']['strips'][JOB])
            for curve, values in ((full, whole), (record['probeCurve'], sample)):
                dry = [values.size]+[int((values+offset >= h).sum()) for h in levels[1:]]
                self.assertEqual(curve['dry'], dry)
                self.assertEqual(curve['dryFraction'], [round(n/values.size, 8) for n in dry])
            self.assertEqual((record['probeCurve']['allWetGELm'], full['allWetGELm']), (340, 380))
            self.assertEqual(record['largestFractionError'], dict(gelM=80, percentagePoints=3.819444))
            self.assertEqual(record['dry700'], [])
            self.assertAlmostEqual(record['highestGap700M'], 932+offset-levels[70], places=5)
            last = record['lastDry']
            self.assertEqual((last['fromGELm'], last['toGELm']), (370, 380))
            expected = [[961, 683], [961, 684]]
            if offset > 0:
                expected.insert(0, [961, 682])
            self.assertEqual([[p['row'], p['column']] for p in last['cells']], expected)
            for cell in last['cells']:
                c = cell['column']
                for dr, dc, key in ((-1, 0, 'N'), (-1, 1, 'NE'), (0, 1, 'E'), (1, 1, 'SE'),
                                    (1, 0, 'S'), (1, -1, 'SW'), (0, -1, 'W'), (-1, -1, 'NW')):
                    h = z[961+dr, c+dc]
                    self.assertEqual(cell['adjacentM'][key], h)
                    for state, level in [('before', levels[37]), ('after', levels[38])]:
                        self.assertEqual(key in cell[state]['dryOutside'], dr == 1 and h+offset >= level)
                        self.assertEqual(key in cell[state]['dryInside'], dr != 1 and h+offset >= level)
                self.assertIn('S', cell['after']['dryOutside'])

    def test_extra_row_is_separate(self):
        doc, z = self.doc, self.z
        rim = doc['southRim']
        self.assertTrue(rim['exploratory'])
        self.assertEqual(rim['rows'], [959, 960, 961, 962])
        self.assertEqual(rim['columns'], list(range(679, 689)))
        self.assertNotIn(rim['outsideRow'], doc['rows'])
        self.assertEqual(rim['heightsM'], z[959:963, 679:689].tolist())
        self.assertEqual(rim['latDeg'][:3], doc['latDeg'])
        self.assertEqual(rim['lonEastDeg'], doc['lonEastDeg'][168:178])
        self.assertEqual(rim['dryOutside'], [10]+[int((z[962, 679:689] >= h).sum())
                                                  for h in doc['scale']['levelM'][1:]])
        self.assertEqual(rim['dryOutside'][38], 6)
        self.assertEqual(doc['scale']['strips'][JOB]['dry'][38], 0)
        self.assertEqual((doc['summary']['cells'], rim['addedAreaKm2']), (768, 0))

    def test_equality_and_incomplete_neighbourhood(self):
        levels = {i: i for i in range(10, 701, 10)}
        peak = dict(row=1, column=1, heightM=700, outsideStrip=['S'], adjacentM={'N': None, 'S': 700})
        record = water['compare']([peak], [peak], levels, 0)
        self.assertEqual(record['dry700'], [dict(row=1, column=1, gapM=0)])
        self.assertIsNone(record['lastDry']['toGELm'])
        self.assertEqual(record['lastDry']['cells'][0]['before'],
                         dict(gapM=0, dryInside=[], dryOutside=['S'], missing=['N']))
