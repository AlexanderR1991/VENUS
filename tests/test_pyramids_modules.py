"""Small deterministic four-motif tests. No downloads or bulk runs."""
import json
from pathlib import Path
import unittest

import numpy as np

from tools import module_rows as rows


class ModuleRowTest(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 320), 100, 'f')
        self.start, self.step = (88, 128), (48, 0)
        self.grid = rows.inject(self.base, self.start, self.step)

    def evaluate(self, grid):
        return rows.assess(rows.prepare(grid), *self.start, *self.step)

    def test_row_and_reversed_endpoints(self):
        for start, step in [(self.start, self.step), ((128, 56), (0, 48)),
                            ((88, 72), (34, 34))]:
            with self.subTest(step=step):
                z = rows.inject(self.base, start, step)
                target = dict(x=start[0], y=start[1], dx=step[0], dy=step[1])
                reverse = dict(x=start[0]+3*step[0], y=start[1]+3*step[1],
                               dx=-step[0], dy=-step[1])
                self.assertTrue(rows.same_row(target, reverse))
                self.assertFalse(rows.same_row(target, dict(reverse, y=reverse['y']+19)))
                stats = rows.scan(z, z)
                self.assertEqual(len(stats['hits']), 1)
                hit = stats['hits'][0]
                self.assertTrue(rows.same_row(target, hit))
                self.assertTrue(hit['opposite']['passed'])
                for k in ('x', 'y', 'dx', 'dy'):
                    self.assertEqual(hit[k], hit['opposite'][k])
        np.testing.assert_array_equal(self.base, 100)

    def test_missing_and_displaced_fourth(self):
        for count, shifted in [(3, False), (4, True)]:
            z = rows.inject(self.base, self.start, self.step, count, shifted=shifted)
            result = self.evaluate(z)
            self.assertGreaterEqual(result['first_three'], rows.LIMIT)
            self.assertFalse(result['passed'])
            if shifted:
                self.assertGreaterEqual(result['control'], rows.LIMIT)
            stats = rows.scan(z)
            self.assertGreater(stats['triples'], 0)
            self.assertFalse(stats['hits'])

    def test_reversal_cannot_bypass_side_controls(self):
        for x in (88, 232):
            for y in (100, 156):
                with self.subTest(x=x, y=y):
                    z = rows.inject(self.grid, (x, y), self.step, 1)
                    f = self.evaluate(z)
                    b = rows.assess(rows.prepare(z), 232, 128, -48, 0)
                    self.assertGreaterEqual(f['fourth'], rows.LIMIT)
                    self.assertGreaterEqual(max(f['control'], f['start_control']), rows.LIMIT)
                    self.assertEqual(f['control'], b['start_control'])
                    self.assertEqual(f['start_control'], b['control'])
                    self.assertFalse(f['before_gap'] or b['before_gap'])
                    self.assertFalse(rows.scan(z)['hits'])

    def test_interleaved_controls(self):
        z = rows.inject(self.base, self.start, (24, 0), 7)
        result = self.evaluate(z)
        self.assertTrue(result['before_gap'])
        self.assertFalse(result['passed'])
        stats = rows.scan(z)
        self.assertFalse(stats['hits'])
        self.assertTrue(stats['rejected'])

    def test_mask_includes_blur_support_and_bounds(self):
        z = self.base.copy()
        z[100, 100] = np.nan
        data = rows.prepare(z)
        x = np.array([-1, 0, 12, 13, 86, 87, 100, 113, 114, 306, 307, 320])
        y = np.full_like(x, 100)
        np.testing.assert_array_equal(rows.available(data, x, y),
                                      [0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0])
        self.assertIsNone(rows.assess(data, 180, 90, 48, 0))
        self.assertIsNone(rows.assess(data, 90, 32, 48, 0))

    def test_all_eleven_supports_required(self):
        for x, y in ([(88+i*48, 128) for i in range(4)] +
                     [(88, 100), (88, 156), (232, 100), (232, 156)] +
                     [(112, 128), (160, 128), (208, 128)]):
            with self.subTest(x=x, y=y):
                z = self.grid.copy()
                z[y, x] = np.nan
                self.assertIsNone(self.evaluate(z))
        stats = rows.scan(z)
        self.assertGreater(stats['incomplete'], 0)
        self.assertFalse(stats['hits'])

    def test_missing_opposite_is_not_a_zero_score(self):
        blank = np.full_like(self.grid, np.nan)
        self.assertIsNone(rows.scan(self.grid, blank)['hits'][0]['opposite'])
        other = rows.scan(self.grid, self.base)['hits'][0]['opposite']
        self.assertFalse(other['passed'])
        self.assertEqual(other['fourth'], 0.)

    def test_no_texture_or_one_axis(self):
        stripe = np.tile(100+60*np.sin(np.arange(320)/4), (256, 1)).astype('f')
        result = rows.assess(rows.prepare(stripe), 88, 48, 0, 48)
        self.assertGreaterEqual(result['first_three'], rows.LIMIT)
        self.assertEqual(result['two_axis'], 0.)
        self.assertFalse(result['passed'])
        for z in [self.base, np.full_like(self.base, np.nan), stripe,
                  rows.inject(self.base, self.start, self.step, amplitude=2)]:
            self.assertFalse(rows.scan(z)['hits'])

    def test_invalid_inputs_and_missing_trial_area(self):
        for z in (np.zeros((2, 32, 32)), np.zeros((26, 32)),
                  self.base-101, self.base+156, np.full_like(self.base, np.inf)):
            with self.assertRaises(ValueError):
                rows.prepare(z)
        with self.assertRaises(ValueError):
            rows.assess(rows.prepare(self.grid), 88, 128, 0, 0)
        with self.assertRaises(ValueError):
            rows.scan(self.grid, self.grid[:-1])
        z = np.full((384, 512), 110, 'f')
        z[180, 220] = np.nan
        self.assertEqual(rows.trial(z, 0), [])

    def test_recorded_denominators(self):
        path = Path(__file__).resolve().parents[1]/'research/structure/modules.json'
        report = json.loads(path.read_text(encoding='utf-8'))
        windows, trials = report['windows'], report['trials']
        self.assertEqual(len({w['id'] for w in windows}), 20)
        counts = report['total']
        for k in ('pairs', 'similar_pairs', 'triples', 'incomplete', 'raw_passes'):
            self.assertEqual(counts[k], sum(w[k] for w in windows))
        self.assertEqual(counts['rows'], sum(len(w['hits']) for w in windows))
        self.assertEqual(counts['rejected'], sum(len(w['rejected']) for w in windows))
        self.assertLessEqual(counts['incomplete'], counts['triples'])
        self.assertEqual(len({t['id'] for t in trials}), 19)
        self.assertEqual(len(trials), 57)
        self.assertEqual(report['controls']['n'], len(trials))
        for k in ('four', 'three', 'offset'):
            self.assertEqual(report['controls'][k], dict(
                matched=sum(t[k]['found'] for t in trials),
                reports=sum(t[k]['reports'] for t in trials)))


if __name__ == '__main__':
    unittest.main()
