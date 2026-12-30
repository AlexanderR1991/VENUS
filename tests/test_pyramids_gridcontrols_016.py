"""Lesson 109. The shifted last rows get their own ranking and fixed opposite check."""
import runpy
import unittest
from unittest.mock import patch

import numpy as np
from scipy.ndimage import gaussian_filter

from tools import lattice_predict as lattice, predict as p, survey_grid as g

probe = runpy.run_path(str(g.SURVEY/'B052-016-controls.py'))


def synthetic(shifts):
    data = np.zeros((76, 80*len(shifts)+16))
    for k, shift in enumerate(shifts):
        for j in range(3):
            for i in range(3):
                data[38+j*7, 42+k*80+i*6+(shift if j == 2 else 0)] = 100
    return 100 + gaussian_filter(data, .9)


def check(z, other, polarity):
    masks = probe['masks_for'](z)[polarity]
    other_masks = probe['masks_for'](other) if other is not None else None
    panel = probe['measure'](masks, other_masks, polarity)
    reference = lattice.scan(z)
    opposite = lattice.recheck(other, reference)
    probe['verify'](panel, reference[polarity], opposite[polarity])
    return panel


class GridControls(unittest.TestCase):
    @patch.object(lattice, 'BANK', {(6, 0): ((0, 7),)})
    def test_select_independent_of_unshifted_success(self):
        for sign, winner, runner_up in [(-1, 'minus', 'plus'), (1, 'plus', 'minus')]:
            z = synthetic([3*sign])
            panel = check(z, z, 'bright')
            self.assertEqual(panel['predictions'], 1)
            self.assertEqual(panel['forecast']['examples'], [])
            # Two points are shared by the controls when the step is even.
            for arm, expected in ((winner, 9), (runner_up, 8)):
                item, = panel[arm]['examples']
                self.assertEqual(item['start'], [42, 38])
                self.assertEqual(item['rows'], [3, 3, expected-6])
                self.assertEqual(item['matches'], expected)
                self.assertEqual(item['exact'], expected)
                self.assertEqual(panel[arm]['opposite'], [dict(same=expected, inverted=0)])
            dark = check(255.-z, z, 'dark')
            self.assertEqual(dark[winner]['opposite'], [dict(same=0, inverted=9)])

    @patch.object(lattice, 'BANK', {(6, 0): ((0, 7),)})
    def test_stable_ranking_exact_then_order(self):
        # The first candidate has all three last-row hits one pixel off.
        for shift, arm in [(0, 'forecast'), (-3, 'minus'), (3, 'plus')]:
            z = synthetic([shift+1, shift, shift, shift, shift])
            panel = check(z, None, 'bright')
            self.assertEqual(panel['predictions'], 5)
            self.assertEqual(panel[arm]['complete'], 5)
            self.assertEqual([e['start'][0] for e in panel[arm]['examples']], [122, 202, 282])
            self.assertEqual(panel[arm]['opposite'], [None]*3)

    @patch.object(lattice, 'BANK', {(6, 0): ((0, 7),)})
    def test_opposite_uses_shifted_coordinates_and_keeps_gaps(self):
        source = synthetic([3])
        hole = source.copy()
        hole[52, 77] = np.nan  # Outside the forecast and minus support.
        self.assertEqual(check(hole, source, 'bright')['predictions'], 0)
        panel = check(source, hole, 'bright')
        self.assertEqual(panel['minus']['opposite'], [dict(same=8, inverted=0)])
        self.assertEqual(panel['plus']['opposite'], [None])
        empty = check(source, np.zeros_like(source), 'bright')
        self.assertEqual(empty['plus']['opposite'], [dict(same=0, inverted=0)])
        summary = probe['summary']([{'bright': panel}, {'bright': empty}], 'bright')
        self.assertEqual(summary['plus']['missing'], 1)
        self.assertEqual(summary['minus']['sameEight'], 1)

    def test_bank_agrees_and_rejects_different_baseline(self):
        z = np.random.default_rng(16).integers(0, 256, (190, 256)).astype(float)
        z[100:120, 35:75] = np.nan
        for key in p.POLARITIES:
            panel = check(z, 255.-z, key)
            panel['predictions'] += 1
            model = lattice.scan(z)
            with self.assertRaises(ValueError):
                probe['verify'](panel, model[key], lattice.recheck(255.-z, model)[key])

    def test_rotated_half_step_and_neighbour_suppression(self):
        for sign, winner in [(-1, 'minus'), (1, 'plus')]:
            data = np.zeros((80, 91))
            for j in range(3):
                for i in range(3):
                    x = 45 + 5*i - 3*j + (3*sign if j == 2 else 0)
                    y = 39 + 3*i + 5*j + (2*sign if j == 2 else 0)
                    data[y, x] = 127
            z = 100 + gaussian_filter(data, .9)
            panel = check(z, z, 'bright')[winner]
            self.assertGreater(panel['complete'], 1)
            item, = panel['examples']
            self.assertEqual((item['step'], item['row'], item['shift']), ([5, 3], [-3, 5], [3, 2]))
            self.assertEqual(item['exact'], 9)
            self.assertEqual(panel['opposite'], [dict(same=9, inverted=0)])

    def test_registered_counts_and_exemplars(self):
        data = g.read(probe['TARGET'])
        source = g.read(p.path(data['job'], p.method()))
        self.assertEqual(data['forecast'], g.identity(source['views']))
        self.assertEqual(data['source'], source['source'])
        self.assertEqual(data['addedAreaKm2'], 0)
        self.assertEqual(data['rowThreeShift'], probe['ARMS'])
        for key in p.POLARITIES:
            self.assertEqual(data['summary'][key], probe['summary'](data['views'], key))
            for v, run in zip(data['views'], source['views'], strict=True):
                self.assertEqual((v['id'], v['look']), (run['id'], run['look']))
                probe['verify'](v[key], run['lattice'][key], run['opposite'][key])
                for arm in probe['ARMS']:
                    group = v[key][arm]
                    self.assertLessEqual(len(group['examples']), min(3, group['eight']+group['complete']))
                    self.assertEqual(group['opposite'], [None]*len(group['examples']))
                    for item in group['examples']:
                        self.assertEqual(item['matches'], sum(item['rows']))
                        self.assertLessEqual(item['exact'], item['matches'])
                        if arm != 'forecast':
                            self.assertEqual(item['rows'][2], item['controls'][int(arm == 'plus')])
