"""Statistic changes on identical supports, without a network or cached strips."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


class FixedRims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probe = runpy.run_path(str(g.SURVEY/'B079-008-rims.py'))
        cls.rule = g.read(cls.probe['RULE'])
        cls.original = staticmethod(runpy.run_path(str(g.SURVEY/'B079-000-offsets.py'))['compare'])

    def setUp(self):
        self.img = np.full((161, 161), 100.0)
        dy, dx = np.mgrid[-80:81, -80:81]
        self.d2 = dx*dx + dy*dy
        self.rim = (49 <= self.d2) & (self.d2 <= 144)

    def compare(self, reducer=np.median):
        return self.probe['compare'](self.img, 80, 80, self.rule, reducer)

    def test_exact_mean_replay(self):
        self.img[:] = np.random.default_rng(42).integers(1, 255, self.img.shape)
        self.assertEqual(self.original(self.img, 80, 80, self.rule), self.compare(np.mean))

    def test_isolated_bright_pixels_in_every_sector(self):
        for i in range(12):
            angle = np.deg2rad(22.5 + 30*i)
            self.img[80+round(10*np.sin(angle)), 80+round(10*np.cos(angle))] = 220
        self.assertEqual(self.compare(np.mean)['centre']['minimum'], 12)
        self.assertEqual(self.compare()['centre']['minimum'], 0)
        self.assertEqual(self.compare()['outcome'], 'fail')

    def test_core_and_outer_medians_are_both_required(self):
        self.img[self.rim] = 101
        self.img[80, 80] = 240
        self.assertEqual(self.compare(np.mean)['outcome'], 'fail')
        self.assertEqual(self.compare()['outcome'], 'pass')
        self.img[self.d2 <= 16] = 101
        self.assertEqual(self.compare()['outcome'], 'fail')
        self.img[self.d2 <= 16] = 100
        self.img[(225 <= self.d2) & (self.d2 <= 441)] = 101
        self.assertEqual(self.compare()['outcome'], 'fail')

    def test_control_tie_and_incomplete_support(self):
        self.img[self.rim | np.roll(self.rim, 48, axis=0)] = 120
        self.assertEqual(self.compare()['outcome'], 'fail')
        self.img[128, 80] = np.nan
        self.assertEqual(self.compare()['outcome'], 'missing')
        self.assertIsNone(self.probe['sample'](self.img, 80, 20, self.rule, np.median))

    def test_receipts_and_images_match_mark_list(self):
        results = g.read(self.probe['OUTPUT'])
        baseline = g.read(self.probe['BASELINE'])
        marks = g.read(self.probe['MARKS'])
        self.assertEqual(results['baseline'], g.digest(self.probe['BASELINE'].read_bytes()))
        self.assertEqual(results['marks'], g.identity(marks))
        self.assertEqual(results['plan'], g.digest(self.probe['PLAN'].read_bytes()))
        self.assertEqual(results['rule'], g.identity(self.rule))
        self.assertEqual(results['addedAreaKm2'], 0)
        records = results['records']
        self.assertEqual(records.keys(), self.rule['marks'].keys() | marks['marks'].keys())
        for code in self.rule['marks']:
            self.assertEqual(records[code]['mean'], baseline['records'][code]['ring']['left'])
        for code, mark in marks['marks'].items():
            entry = records[code]
            for key in ('centre', 'window', 'look', 'kind'):
                self.assertEqual(entry[key], mark[key])
            self.assertTrue((g.ROOT/'site'/entry['image']).is_file())
        for entry in records.values():
            for kind in ('mean', 'median'):
                record = entry[kind]
                self.assertEqual(len(record['controls']), 8)
                if record['centre']:
                    self.assertEqual([record['centre'][k] for k in ('x', 'y')], entry['centre'])
                if record['centre'] is None or None in record['controls']:
                    self.assertEqual(record['outcome'], 'missing')
                    continue
                target = record['centre']['minimum']
                best = max(c['minimum'] for c in record['controls'])
                expected = 'pass' if target >= self.rule['required'] and target > best else 'fail'
                self.assertEqual(record['outcome'], expected)
