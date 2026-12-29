import json
import unittest

import numpy as np

from tools.crossings import (AXES, BORDER, LIMIT, MEDIA, OFFSETS, PAIRS, REPORT, ROOT, STEP,
                             grade, opposite, prepare, response, search)


class CrossingsTest(unittest.TestCase):
    def test_strong_arms_and_negative_controls(self):
        y, x = np.indices((201, 201)) - 99
        arm = 68*np.exp(-.5*(x/1.5)**2)
        for other in (arm.T, -arm.T):
            grid = 110 + arm + other
            point, found = search(grid)
            self.assertLessEqual(abs(point - (99+99j)), 3)
            self.assertEqual(found['axes'], [0, 90])
            self.assertGreater(found['score'], LIMIT)
            self.assertEqual(opposite(grid, point, found['axes']), found['score'])
        for grid in (110+arm, 110+arm+arm.T*(x > 0), 110+68*(x > 0), np.full(x.shape, 110)):
            self.assertLess(search(grid)[1]['score'], LIMIT)

    def test_missing_data_veto_including_unsampled_centre(self):
        a = np.ones((201, 201))
        a[99, 99] = np.nan
        self.assertIsNone(opposite(a, 99+99j, [0, 90]))
        self.assertFalse(prepare(a)[1][22, 22])
        with self.assertRaises(ValueError):
            search(np.full((201, 201), np.nan))

    def test_accelerated_maxima_match_direct_pair_search(self):
        rng = np.random.default_rng(42)
        grid = rng.integers(10, 201, size=(117, 129)).astype(float)
        grid[3, 5] = np.nan
        _, found = search(grid)
        a, ok = prepare(grid)
        scores = {u: np.where(ok, abs(response(a, u)), -1) for u in AXES}
        direct = []
        for offset in [(0, 0), *OFFSETS]:
            moved = {u: np.roll(s, tuple(-k for k in offset), axis=(0, 1)) for u, s in scores.items()}
            direct.append(max(np.minimum(scores[i], moved[j]).max() for i, j in PAIRS)/4)
        self.assertEqual([found['score'], *found['shifts']], direct)

    def test_grades_are_test_specific(self):
        self.assertEqual([grade(12, 0), grade(12, 1), grade(11.75, 0), grade(11.75, 1)],
                         ['blue', 'green', 'white', 'gray'])

    def test_geography_and_data_contract(self):
        data = json.loads((MEDIA/'crossings.json').read_text(encoding='utf8'))
        report = json.loads(REPORT.read_text(encoding='utf8'))
        windows = report['windows']
        self.assertEqual(len(windows), 20)
        self.assertEqual(set(windows), {r['id'] for r in data['sites']})
        self.assertEqual(len(data['sites']), len(windows))
        self.assertEqual(sum(r['centres'] for r in windows.values()), 1570529)
        self.assertEqual([data['controls'], data['threshold']], [len(OFFSETS), LIMIT])
        src = json.loads((ROOT/'atlas/sources.json').read_text(encoding='utf8'))
        self.assertEqual(src['Left']['transform'], src['Right']['transform'])
        dx, _, lon, _, dy, lat = src['Left']['transform'][:6]
        d = 6051000*np.pi/180
        for item in data['sites']:
            row = windows[item['id']]
            x, y = row['centre']
            self.assertEqual((x % STEP, y % STEP), (BORDER % STEP, BORDER % STEP))
            self.assertAlmostEqual((x+.5)/item['width'], item['x'], places=8)
            self.assertAlmostEqual((y+.5)/item['height'], item['y'], places=8)
            j, i, w, h = row['window']
            self.assertAlmostEqual(item['lon'], ((lon + (j+w*item['x'])*dx)/d) % 360, places=5)
            self.assertAlmostEqual(item['lat'], (lat + (i+h*item['y'])*dy)/d, places=5)
            self.assertEqual(item['exceed'], sum(v >= item['score'] for v in row['shifts']))
            self.assertEqual(item['score'], min(map(abs, row['contrasts'])))
            self.assertEqual(item['grade'], grade(item['score'], item['exceed']))
            self.assertTrue(78 <= item['angle'] <= 90)
            self.assertEqual('rightScore' in item, item['id'] in ('PIA00083', 'PIA00106'))
            self.assertEqual((ROOT/'site'/item['image']).read_bytes(), (ROOT/row['source']).read_bytes())
        example = data['example']
        self.assertNotIn(example['id'], windows)
        self.assertEqual(example['grade'], 'green')
        self.assertEqual(example['bars'], report['manual']['bars'])
        self.assertEqual(len(example['bars']), 2)
        for b in example['bars']:
            self.assertTrue(1 < b['km'] < 4.5 and 81 < b['deg'] < 83)
            self.assertTrue(min(b['shifted']) < 0 < b['contrast'])


if __name__ == '__main__':
    unittest.main()
