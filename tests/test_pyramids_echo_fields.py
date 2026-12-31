"""Independent, post-review screen. No new scores enter the survey evidence."""
from collections import Counter
import unittest

import numpy as np

from tools import echo_fields as ef
from tools.virtual_magellan import project


class ContrastFields(unittest.TestCase):
    @staticmethod
    def surface(seed):
        rng = np.random.default_rng(seed)
        y, x = np.indices((160, 160))
        return (125 + 20*np.sin(.22*x+.13*y) + rng.normal(0, 29, x.shape)).astype('f')

    @staticmethod
    def describe(a):
        return ef.describe(a, (480, 480))

    def test_locked_grid_both_polarities_and_edges(self):
        a = self.surface(101)
        f = self.describe(a)
        for b, flag in [(a*.7+33, '+'), (255-a, '-')]:
            g = self.describe(b)
            codes, _, _, n = ef.score(f, g)
            self.assertTrue((codes[1:-1, 1:-1] == flag).all())
            self.assertTrue((codes[0] == ':').all())
            self.assertEqual(n[0, 0], 3)
            np.testing.assert_array_equal(ef.score(g, f)[0], codes)

    def test_identical_repeating_cells_are_not_unique(self):
        a = np.tile(self.surface(3)[:32, :32], (7, 7))
        f = ef.describe(a, (672, 672))
        flags, *_ = ef.score(f, f)
        self.assertEqual(flags[3, 3], '.')

    def test_gaps_flat_and_displaced(self):
        a = self.surface(5)
        b = a.copy()
        b[80, 80] = np.nan
        f, g = self.describe(a), self.describe(b)
        codes, _, _, n = ef.score(f, g)
        self.assertEqual(codes[2, 2], '?')
        self.assertEqual(n[2, 1], 7)
        self.assertTrue((ef.score(f, self.describe(np.zeros_like(a)))[0] == ':').all())
        shifted = self.describe(np.roll(a, 32, axis=1))
        self.assertEqual(ef.score(f, shifted)[0][2, 2], '.')

    def test_small_relief_synthetic_forward_model(self):
        # A low, broad undulation viewed from opposite sides, without speckle.
        y, x = np.indices((480, 480))
        z = 45*np.sin(2*np.pi*x/96)*np.cos(2*np.pi*y/360)
        l, r = [project(z, side, 32)[0] for side in ('Left', 'Right')]
        self.assertLess(float(np.corrcoef(l.ravel(), r.ravel())[0, 1]), -.75)
        # Repetition alone does not establish a unique site or a height.
        self.assertEqual(ef.pairing({'Left', 'Right'}, None), 'noJointFootprint')
        self.assertEqual(ef.pairing({'Right'}, 0), 'single')

    def test_native_anchors_require_all_controls(self):
        point = dict(centreValid=True, opposite=-.62, controls=[.1]*8, offsetOpposite=[-.5]*8)
        self.assertEqual(ef.native(point)[0], '-')
        point['controls'][2] = .62
        self.assertEqual(ef.native(point)[0], '.')
        point['controls'][2] = None
        self.assertEqual(ef.native(point)[0], ':')

    def test_complete_replay(self):
        doc = ef.build(decoys=True)
        s = doc['summary']
        print('ECHO_SUMMARY', ef.encode(s).strip(), flush=True)
        self.assertEqual(s['views'], sum(s['anchors'].values()))
        self.assertEqual(s['windows'], sum(s['coverage'].values()))
        self.assertEqual(len(doc['windows']), s['windows'])
        hits = Counter()
        for key, w in doc['windows'].items():
            self.assertEqual('transfer' in w, w['kind'] == 'joint')
            if 'transfer' in w:
                line = ''.join(w['transfer'])
                for sign in '+-':
                    hits[sign] += int(sign in line)
                hits['both'] += int('+' in line and '-' in line)
        print('ECHO_WINDOWS', dict(hits))
        frozen = ef.read(ef.ROOT/'research/review/runs/echo/fields-1-B062-016.json')
        self.assertEqual(frozen['schema'], doc['schema'])
        for key, w in frozen['windows'].items():
            self.assertEqual(doc['windows'][key], w, key)
        if len(frozen['windows']) == s['windows']:
            self.assertEqual(frozen['summary'], s)
        overlays = ef.read(ef.RADAR/'echo-fields.json')
        current = ef.overlay(doc)
        for key, layer in overlays.items():
            self.assertEqual(layer, current[key], key)
        self.assertTrue(ef.overlay(frozen).keys() <= overlays.keys())
