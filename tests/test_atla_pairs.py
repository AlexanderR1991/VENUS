import json
import unittest

import numpy as np

from tools.atla_pairs import (
    ANCHOR, BORDER, LIMIT, LONG, MAP, MID, MIRROR, PHASE, REPORT, SHIFTS, SHORT, SOURCE,
    colour, direct, eligible, reflect, response, search, stencil, summarize,
)
from tools.crossings import MEDIA, ROOT


def fixture(bars, amplitude=54, size=219):
    y, x = np.indices((size, size))
    position = (size//2)*(1+1j)
    grid = np.full((size, size), 120.)
    for a, b in bars:
        local = (x+1j*y-position-(a+b)/2) * abs(b-a)/(b-a)
        grid += amplitude*np.exp(-.5*(local.imag/1.1)**2)*(abs(local.real) <= abs(b-a)/2)
    return grid, position


class AtlaPairTest(unittest.TestCase):
    def test_mask_and_positions(self):
        self.assertAlmostEqual(MID.real, 513.8033419023136)
        self.assertEqual(MID.imag, 223)
        self.assertEqual(PHASE+ANCHOR, MID)
        self.assertEqual(len(set(SHIFTS)), 24)
        self.assertNotIn((0, 0), SHIFTS)
        for a, b in zip(MIRROR, SHORT):
            self.assertLess(abs(reflect(a)-b), 1e-10)
        for bar in (LONG, SHORT, MIRROR):
            for side in (-5, 0, 5):
                weights = stencil(bar, side)
                self.assertAlmostEqual(sum(weights.values()), 1)
                for x, y in ([(0, 0)] + SHIFTS if bar == SHORT else [(0, 0)]):
                    self.assertLessEqual(max(max(abs(u+x), abs(v+y)) for v, u in weights), BORDER)
        grid, p = fixture([LONG, SHORT])
        grid[int(p.imag), int(p.real)+BORDER] = np.nan
        self.assertIsNone(direct(grid, p))
        self.assertFalse(eligible(grid)[int(p.imag)-BORDER, int(p.real)-BORDER])
        with self.assertRaises(ValueError):
            search(np.zeros_like(grid))

    def test_bright_pair_single_dark_mirror_and_edge(self):
        grid, pos = fixture([LONG, SHORT])
        location, result = search(grid)
        self.assertLessEqual(abs(pos-location), 3)
        self.assertGreater(result['score'], LIMIT)
        # At a fixed anchor, reflection moves the second bar onto empty ground.
        self.assertEqual(direct(grid, pos, MIRROR), 0)
        self.assertGreater(result['score'], result['mirror'])
        # After re-optimising the position, the long 60% core can sit on
        # the short bar. The mirror is a rival, not a pure negative sample.
        self.assertGreater(result['mirror'], LIMIT)
        self.assertGreater(abs(complex(*result['mirrorAnchor'])-pos), 10)
        self.assertEqual(colour(result), 'blue')
        mirrored, _ = fixture([LONG, MIRROR])
        other = search(mirrored)[1]
        self.assertGreater(other['mirror'], LIMIT)
        self.assertEqual(direct(mirrored, pos), 0)
        self.assertGreater(other['mirror'], other['score'])
        self.assertNotEqual(colour(other), 'blue')
        for data in (fixture([LONG])[0], fixture([SHORT])[0], fixture([LONG, SHORT], -54)[0],
                     np.roll(grid, 105, axis=1), np.full_like(grid, 120)):
            self.assertLess(search(data)[1]['score'], LIMIT)

    def test_all_control_maxima_against_direct_sampling(self):
        # Five by six eligible anchors, including the extreme offsets. No wrap.
        rng = np.random.default_rng(20261229)
        grid = rng.integers(30, 180, size=(2*BORDER+5, 2*BORDER+6)).astype(np.float32)
        _, row = search(grid)
        self.assertEqual(row, search(grid.astype(np.float64))[1])
        candidates = [SHORT, MIRROR]+[tuple(p+complex(x, y) for p in SHORT) for x, y in SHIFTS]
        anchors = [complex(BORDER+x, BORDER+y) for x in range(6) for y in range(5)]
        expected = [max(direct(grid, p, second) for p in anchors) for second in candidates]
        self.assertEqual([row['score'], row['mirror'], *row['shifts']], expected)

    def test_profile_sums_against_explicit_bilinear_interpolation(self):
        rng = np.random.default_rng(808)
        grid = rng.integers(1, 200, size=(183, 197))
        for bar in (SHORT, LONG, MIRROR):
            values = response(np.fft.rfft2(grid), grid.shape, bar)
            a, b = bar
            n = 1j*(b-a)/abs(b-a)
            for x, y in ((81, 79), (111, 92), (72, 81), (104, 100)):
                def profile(d):
                    samples = []
                    for i in range(19):
                        for k in (-1, 0, 1):
                            z = x+1j*y + a+(b-a)*(.2+i/30) + (k+d)*n
                            j, l = int(z.imag), int(z.real)
                            u, v = z.real-l, z.imag-j
                            samples.append((1-v)*((1-u)*grid[j, l]+u*grid[j, l+1])+
                                           v*((1-u)*grid[j+1, l]+u*grid[j+1, l+1]))
                    return np.mean(samples)
                expected = max(0, round(1000*(profile(0)-max(profile(-5), profile(5)))))
                self.assertEqual(values[y, x], expected)

    def test_transfer_and_coordinates(self):
        data = json.loads(MAP.read_text(encoding='utf8'))
        report = json.loads(REPORT.read_text(encoding='utf8'))
        originals = json.loads((MEDIA/'crossings.json').read_text(encoding='utf8'))['sites']
        expected = {r['id'] for r in originals} - {SOURCE}
        self.assertEqual(len(data['sites']), 19)
        self.assertEqual({r['id'] for r in data['sites']}, {'PAIR-'+s for s in expected})
        self.assertEqual(set(report['windows']), expected)
        self.assertEqual(report['summary'], summarize(report['windows']))
        self.assertEqual(report['reference']['fixed'], 13.343)
        self.assertEqual(report['summary']['anchors'], 11281119)
        self.assertEqual((report['summary']['original'], report['summary']['mirror']), (5, 5))
        self.assertEqual([r['id'] for r in data['sites'] if r['grade']=='blue'], ['PAIR-PIA00249'])
        src = json.loads((ROOT/'atlas/sources.json').read_text(encoding='utf8'))
        dx, _, x0, _, dy, y0 = src['Left']['transform'][:6]
        d = 6051000*np.pi/180
        for r in data['sites']:
            key = r['id'].removeprefix('PAIR-')
            record = report['windows'][key]
            self.assertEqual(r['grade'], colour(record))
            self.assertEqual(r['passed'], r['score'] >= LIMIT)
            self.assertEqual(r['exceed'], sum(v >= r['score'] for v in record['shifts']))
            self.assertEqual(len(record['shifts']), len(SHIFTS))
            self.assertEqual('rightScore' in r, key in ('PIA00083', 'PIA00106'))
            self.assertEqual(r['fullSpan'], record['sensitivity']['fullSpan'])
            self.assertEqual(r['onePixel'], record['sensitivity']['onePixel'])
            self.assertTrue((ROOT/'site'/r['image']).is_file())
            j, i, w, h = record['window']
            self.assertAlmostEqual(r['lat'], (y0 + (i+h*r['y'])*dy)/d, places=5)
            self.assertAlmostEqual(r['lon'], ((x0 + (j+w*r['x'])*dx)/d) % 360, places=5)
            for axis in ('x', 'y'):
                self.assertAlmostEqual(r[axis], sum(b[axis+'1']+b[axis+'2'] for b in r['bars'])/4)

    def test_ties_favour_control(self):
        for value, mirror, count, label in ((12, 12, 0, 'green'), (12, 11, 0, 'blue'),
                                            (11, 10, 0, 'white'), (11, 10, 1, 'gray')):
            self.assertEqual(colour(dict(score=value, mirror=mirror, exceed=count)), label)


if __name__ == '__main__':
    unittest.main()
