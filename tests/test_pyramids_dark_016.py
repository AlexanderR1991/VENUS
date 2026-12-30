"""Equal-area templates, omissions and recorded FMAP checks without downloading any image."""
import math
import runpy
import unittest

import numpy as np

from tools import survey_grid as g

dark = runpy.run_path(str(g.SURVEY/'B052-016-dark.py'))


class Dark016Test(unittest.TestCase):
    def test_equal_areas_and_tie_order(self):
        y, x = np.ogrid[-4:5, -4:5]
        d = x*x+y*y
        for n in range(1, 21):
            self.assertEqual(int(dark['memberships'](d, n).sum()), n)
        self.assertEqual(np.argwhere(dark['memberships'](d, 2)).tolist(), [[3, 4], [4, 4]])
        with self.assertRaises(ValueError):
            dark['memberships'](d, 70)

    def test_rotation_and_shape_controls(self):
        y, x = np.ogrid[-50:51, -50:51]
        c, s = math.cos(math.radians(28)), math.sin(math.radians(28))
        u, v = x*c+y*s, y*c-x*s
        cases = dict(circle=x*x+y*y, ellipse=u*u/1.6**2+v*v,
                     square=np.maximum(u*u, v*v), roundedSquare=np.sqrt(u**4+v**4))
        for name, distance in cases.items():
            models = dark['silhouettes'](distance <= 225)['models']
            fit = models[name]
            self.assertEqual(fit['missed'], 0)
            self.assertEqual(fit['iou'], 1)
            if name != 'circle':
                self.assertLessEqual(abs(fit['angleDeg']-28), 1)
                self.assertGreater(models['circle']['missed'], 0)
            if name != 'square':
                self.assertGreater(models['square']['missed'], 0)

    def test_holes_invalid_support_and_threshold_equality(self):
        crop = np.full((300, 300), 110, 'f')
        crop[100:200, 125:225] = 90
        crop[151, 175] = 100
        self.assertEqual(dark['levels'](crop), (90, 110))
        mask, target, others = dark['region'](crop, 100)
        self.assertFalse(mask[151, 175])
        self.assertEqual(target['pixels'], 9999)
        self.assertEqual(others, [])
        self.assertIsNone(dark['region'](crop, 90)[0])
        crop[100, 124] = np.nan
        with self.assertRaises(ValueError):
            dark['levels'](crop)
        with self.assertRaises(ValueError):
            dark['region'](crop, 100)
        crop[100, :125] = 90
        with self.assertRaises(ValueError):
            dark['region'](crop, 100)

    def test_registered_comparison(self):
        doc = g.read(dark['TARGET'])
        evidence = g.read(g.ROOT/doc['source'])
        self.assertEqual(g.identity(evidence['records']), doc['digest'])
        view, = [v for v in evidence['records'] if v['id'] == 'V052-020']
        self.assertEqual(doc['sha256'], view['sha256'])
        self.assertTrue(doc['sha256']['Left'].startswith(doc['code']))
        self.assertEqual(doc['validCrop'], 90000)
        self.assertEqual(doc['validRight'], 0)
        self.assertEqual(doc['addedAreaKm2'], 0)
        self.assertTrue(doc['exploratory'])
        self.assertEqual(len(doc['missingLeftYX']), 4)
        self.assertEqual(doc['cropOriginXY'], [1236, 247])
        for y, x in doc['missingLeftYX']:
            self.assertFalse(247 <= y < 547 and 1236 <= x < 1536)
        self.assertEqual([(t['sigmaPx'], t['fraction']) for t in doc['trials']],
                         [(s, f) for s in (2, 4, 6) for f in (.35, .50, .65)])
        for trial in doc['trials']:
            models = trial['models']
            self.assertEqual(len(models), 6)
            self.assertEqual(min(models, key=lambda k: models[k]['missed']), 'ellipse')
            for k in ('square', 'roundedSquare', 'rectangle', 'roundedRectangle'):
                self.assertGreater(models[k]['missed'], models['circle']['missed'])
            n = trial['pixels']
            for m in models.values():
                loss = m['missed']
                self.assertAlmostEqual(m['errorFraction'], loss/n, places=5)
                self.assertAlmostEqual(m['iou'], (n-loss)/(n+loss), places=5)
            self.assertAlmostEqual(trial['areaKm2'], n*.075**2, places=5)
            a, b = trial['equivalentEllipseAxesKm']
            self.assertLess(abs(math.pi*a*b/4-trial['areaKm2']), .001)
        mid = doc['trials'][4]
        self.assertEqual(mid['pixels'], 9746)
        self.assertEqual(mid['models']['ellipse']['missed'], 526)
        self.assertEqual(mid['models']['square']['missed'], 926)
        self.assertEqual([p['component']['pixels'] for p in mid['peers']], [3799, 3976])
        self.assertEqual(sum(p['component'] is None for t in doc['trials'] for p in t['peers']), 5)
        overlay = doc['overlay']
        self.assertEqual((overlay['sigmaPx'], overlay['fraction']), (4, .5))
        xy = np.array([list(map(float, s.split(','))) for s in overlay['points'].split()])
        self.assertTrue(np.all((xy > 0) & (xy < 300)))
        self.assertEqual(overlay['viewBox'], [0, 0, 600, 300])
