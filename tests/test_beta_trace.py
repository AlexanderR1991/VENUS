"""Controls on straight, deflected, dark and missing radar strips."""
import json
import unittest

import numpy as np

from tools.beta_trace import (BASE, W, H, STEP, SHIFTS, prediction, fixed,
                              exploratory, run, seam_peak)


class TestBetaTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.u = prediction()
        y, x = np.indices((H, W))
        cls.delta = ((x+.5+1j*(y+.5)-cls.a)/cls.u).imag

    def ridge(self, offset=0, amplitude=80):
        return 100 + amplitude*np.exp(-.5*((self.delta-offset)/2)**2)

    def test_fixed_line_and_control(self):
        own = fixed(self.ridge(), self.a, self.u)
        self.assertTrue(own['passed'])
        self.assertEqual(own['bright'], own['n'])
        self.assertEqual(own['controls'], [0]*6)
        for i, shift in enumerate(SHIFTS[1:]):
            moved = fixed(self.ridge(shift), self.a, self.u)
            self.assertFalse(moved['passed'])
            self.assertEqual(moved['controls'][i], moved['n'])
            self.assertEqual(moved['bright'], 0)

    def test_dark_and_missing(self):
        self.assertFalse(fixed(self.ridge(amplitude=-80), self.a, self.u)['passed'])
        missing = np.full((H, W), np.nan)
        result = fixed(missing, self.a, self.u)
        self.assertIsNone(result['passed'])
        self.assertGreater(result['missing'], 0)
        self.assertIsNone(seam_peak(missing, 'seed', self.a, self.u, 3))
        self.assertFalse(exploratory(missing, self.a, self.u))

    def test_separate_adaptation(self):
        moved = self.ridge(24)
        self.assertFalse(fixed(moved, self.a, self.u)['passed'])
        free = exploratory(moved, self.a, self.u)
        self.assertGreaterEqual(len(free), 2)
        for s in free:
            self.assertAlmostEqual(s['offset_km'], 24*STEP, delta=STEP)
        self.assertFalse(exploratory(self.ridge(amplitude=0), self.a, self.u))

    def test_actual_windows(self):
        report = run()
        self.assertEqual(report, json.loads((BASE/'results.json').read_text(encoding='utf8')))
        windows = report['windows']
        north, seed, east, far = [windows[k] for k in ('north', 'seed', 'east', 'far')]
        n, s, e, f = [w['projection'][0] for w in (north, seed, east, far)]
        self.assertEqual(n['x2'], s['x1'])
        self.assertEqual(s['y2'], e['y1'])
        self.assertAlmostEqual(e['y2'], f['y1']+384/H)
        self.assertTrue(seed['fixed']['passed'])
        self.assertEqual(sum(r['fixed']['n'] for r in (north, east, far)), 43)
        self.assertFalse(any(r['fixed']['bright'] for r in (north, east, far)))
        self.assertEqual(len(north['observed']), 10)
        for window in windows.values():
            for line in window['observed']:
                self.assertTrue(all(0 <= line[k] <= 1 for k in ('x1','y1','x2','y2')))
                length = np.hypot((line['x2']-line['x1'])*W, (line['y2']-line['y1'])*H)
                self.assertAlmostEqual(length*STEP, line['km'], delta=.001)


if __name__ == '__main__':
    unittest.main()
