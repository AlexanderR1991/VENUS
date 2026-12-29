"""Verify the separate B078-224 checks without a Magellan download."""
import runpy
import unittest
from statistics import median

import numpy as np

from tools import survey_grid as grid


class StereoOffsets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(grid.SURVEY/'B078-224-offsets.py'))
        cls.proof = grid.read(cls.code['OUTPUT'])

    def test_registration_excludes_the_entire_chip(self):
        random = np.random.default_rng(349)
        left = random.standard_normal((768, 1536)).astype('f')
        other = np.roll(left, (12, -38), (0, 1))
        x, y = 1273, 71
        u, v = self.code['region'](x, y)
        before = self.code['outside'](left, other, x, y)
        self.assertGreaterEqual(len(before), 6)
        self.assertEqual({(b['dx'], b['dy']) for b in before}, {(-38, 12)})
        for img in (left, other):
            img[v:v+300, u:u+300] = np.nan
        self.assertEqual(before, self.code['outside'](left, other, x, y))
        self.assertIsNone(self.code['diagnostic'](left, other, x, y)['prediction']['score'])

    def test_gaps_and_reference_points(self):
        self.assertEqual(self.proof['addedAreaKm2'], 0)
        source = grid.read(grid.SURVEY/'B078-224-stereo.json')
        self.assertEqual(self.proof['stereo'], source['sha256'])
        self.assertEqual(self.proof['review'], source['review'])
        old = {r['id']: r for r in grid.read(grid.SURVEY/'B078-224-context.json')['alerts']}
        for key, batch in self.proof['reviews'].items():
            doc = grid.read(grid.ROOT/batch['source'])
            self.assertEqual(doc['digest'], batch['digest'])
            self.assertEqual(doc['digest'], grid.identity(doc['records']))
            self.assertEqual(doc['surveyDigest'], self.proof['review'])
            self.assertEqual(len(batch['records']), 4 if key == 'registered' else 5)
            if key == 'registered':
                self.assertEqual(set(old), set(batch['records']))
            for code, result in batch['records'].items():
                if key == 'registered':
                    self.assertEqual([result['x'], result['y']], old[code]['xy'])
                    self.assertEqual(result['fixed']['opposite'], old[code]['fixedStereo'])
                values, p = result['blocks'], result['prediction']
                if len(values) < 6:
                    self.assertIsNone(p)
                    continue
                dx, dy = [round(median(r[k] for r in values)) for k in ('dx', 'dy')]
                self.assertEqual((dx, dy), (p['dx'], p['dy']))
                n = sum(max(abs(b['dx']-dx), abs(b['dy']-dy)) <= 8 for b in values)
                self.assertEqual((n, 3*n >= 2*len(values)), (p['nearby'], p['coherent']))
                self.assertEqual({(c['dx']-dx, c['dy']-dy) for c in p['controls']},
                                 {(i, j) for i in (-32, 0, 32) for j in (-32, 0, 32) if i or j})

    def test_crescent_and_controls(self):
        for batch in self.proof['reviews'].values():
            r = batch['records']['1af7378d']
            p, marks = r['prediction'], r['landmarks']
            self.assertEqual(marks['leaveOneOut'], [[p['dx'], p['dy']]]*len(r['blocks']))
            self.assertEqual(len(marks['controls']), 8)
            for s in [marks['left'], marks['fixed'], marks['predicted'], *marks['controls']]:
                dn = s['mean']
                self.assertEqual(s['minimum'], min(round(dn[k]-dn['notch'], 4)
                                                    for k in ('upper', 'lower', 'rim')))
