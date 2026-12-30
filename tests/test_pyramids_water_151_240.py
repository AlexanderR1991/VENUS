"""Reconstruct the dry highland and the two outside GTDR rows independently."""
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g, visual_features

water = runpy.run_path(str(g.SURVEY/'B151-240-water.py'))
JOB = water['JOB']


class Water151240Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = water['run']()
        cls.z = visual_features.terrain()

    def test_registered_points(self):
        d = self.doc
        self.assertEqual(d, g.read(water['OUTPUT']))
        choice = g.read(g.SURVEY/(JOB+'-selection.json'))['picks'][6]
        self.assertEqual((choice['job'], choice['group']), (JOB, 'dry'))
        self.assertEqual(d['group'], choice['group'])
        for key, value in d['probes']['indicators'].items():
            self.assertEqual(choice[key], value)
        self.assertEqual(d['rows'], [503, 504, 505])
        self.assertEqual(d['columns'], list(range(1489, 1539)))
        self.assertEqual(d['heightsM'], self.z[503:506, 1489:1539].tolist())
        self.assertEqual(d['missingCells'], [])
        self.assertEqual(d['addedAreaKm2'], 0)
        cols = [1490, 1492, 1494, 1496, 1498, 1500, 1502, 1504, 1506, 1508, 1511, 1513,
                1515, 1517, 1519, 1521, 1523, 1525, 1527, 1529, 1531, 1533, 1535, 1537]
        self.assertEqual(d['probes']['centres'], [[r, c] for start in range(0, 24, 3)
                                                 for r in d['rows'] for c in cols[start:start+3]])
        self.assertEqual(d['probes']['unique'], 72)
        self.assertEqual([len(w['columns']) for w in d['windows'].values()], [7, 6, 6, 6, 6, 7, 6, 6])

    def test_all_steps_and_extremes(self):
        d = self.doc
        full = self.z[503:506, 1489:1539]
        probes = self.z[tuple(np.array(d['probes']['centres']).T)]
        self.assertEqual(d['scale']['levelM'], g.read(g.SURVEY/'B298-016-water.json')['scale']['levelM'])
        self.assertEqual(d['checkedPositions'], 71)
        levels = d['scale']['levelM'][1:]
        self.assertEqual([s['offsetM'] for s in d['sensitivity']], [-.5, .5])
        for record in [d, *d['sensitivity']]:
            offset = record['offsetM']
            for values, curve in [(full, record.get('curve', d['scale']['strips'][JOB])),
                                  (probes, record['probeCurve'])]:
                dry = [values.size]+[int((values+offset >= h).sum()) for h in levels]
                self.assertEqual(dry, curve['dry'])
                self.assertTrue(all(n == values.size for n in dry))
            self.assertEqual((record['dry700'], record['wet700']), (150, []))
            self.assertAlmostEqual(record['lowest']['gap700M'], 2217 + offset - levels[-1], places=5)
            self.assertAlmostEqual(record['outerMinimumGap700M'], 2159 + offset - levels[-1], places=5)
        for key, fn in [('minimum', np.min), ('maximum', np.max)]:
            ext = d['extremes'][key]
            self.assertEqual(ext['errorM'], fn(probes)-fn(full))
            self.assertEqual(ext['probeHeightM'], fn(probes))
            self.assertEqual(ext['heightM'], fn(full))
        self.assertEqual(d['extremes']['minimum']['cells'][0]['distanceKm'], 0)
        peak, = d['extremes']['maximum']['cells']
        self.assertEqual((peak['cell'], peak['nearestProbe']), ([504, 1536], [504, 1535]))
        self.assertEqual(peak['nearestHeightM'], 3658)
        latitude = math.radians(1.318359375)
        distance = 6051*math.acos(math.sin(latitude)**2 + math.cos(latitude)**2*math.cos(math.pi/1024))
        self.assertAlmostEqual(peak['distanceKm'], distance, places=5)

    def test_extended_columns(self):
        d = self.doc
        ext = d['extended']
        self.assertEqual(ext['heightsM'], self.z[502:507, 1489:1539].tolist())
        self.assertEqual(ext['rows'], [502, 503, 504, 505, 506])
        self.assertEqual(ext['outsideRows'], [502, 506])
        self.assertEqual(ext['incomplete'], [])
        self.assertEqual((ext['validOutside'], ext['dryOutside700']), (100, 100))
        self.assertEqual((len(ext['lower']), len(ext['higher'])), (26, 33))
        for c in d['columns']:
            values = self.z[502:507, c]
            self.assertEqual(c in ext['lower'], min(values) < min(values[1:-1]))
            self.assertEqual(c in ext['higher'], max(values) > max(values[1:-1]))
        self.assertEqual([p['cell'] for p in ext['profiles']], [[504, 1515], [505, 1523], [504, 1536]])
        for p in ext['profiles']:
            r, c = p['cell']
            for row, step in zip(ext['rows'], p['steps'], strict=True):
                self.assertEqual(step['outside'], row in (502, 506))
                self.assertEqual(step['differenceM'], self.z[row, c]-self.z[r, c])
                self.assertAlmostEqual(step['gap700M'], self.z[row, c]-d['levelsM']['700'], places=5)
                self.assertAlmostEqual(step['distanceKm'], abs(row-r)*6051*math.pi/1024, places=5)

    def test_missing_exterior_keeps_column_unknown(self):
        z = self.z.copy()
        z[502, 1515] = water['MISSING']
        ext = water['outside'](self.doc, z)
        self.assertEqual(ext['incomplete'], [1515])
        self.assertNotIn(1515, ext['lower']+ext['higher'])
        self.assertEqual(ext['validOutside'], 99)
        north = ext['profiles'][0]['steps'][0]
        self.assertIsNone(north['heightM'])
        self.assertIsNone(north['gap700M'])
