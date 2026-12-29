"""Small deterministic tests. Run the seven-tile trial separately with --check."""
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from tools import pyramid_refine as ref
from tools.benchmark_sidelook import render
from tools.pyramid_layers import pyramid_scan
from tools.pyramids import complete, prepare


class TestRefine(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 256), 120, dtype='f')

    def test_bounds_and_gaps(self):
        _, mask = prepare(self.base)
        poses = list(ref.nearby(128, 128, 64, 0, mask))
        self.assertEqual(len(set(poses)), 81)
        self.assertEqual(poses[0], (128, 128, 64, 0))
        self.assertTrue(all(20 <= p[2] <= 160 for p in ref.nearby(128, 128, 20, 0, mask)))
        _, big = prepare(np.zeros((400, 400), 'f'))
        self.assertEqual(max(p[2] for p in ref.nearby(200, 200, 160, 0, big)), 160)
        self.assertFalse(list(ref.nearby(10, 10, 64, 0, mask)))
        self.base[128, 68] = np.nan
        _, mask = prepare(self.base)
        valid = list(ref.nearby(128, 128, 64, 0, mask))
        self.assertTrue(0 < len(valid) < 81)
        for x, y, d, _ in valid:
            self.assertTrue(complete(mask, x, y, .93*d+2))

    def test_multiple_centres_required(self):
        seed = dict(pose=(128, 128, 64, 0), score=.5)
        for passed, stable in [([1], False), ([1, 10], False),
                               ([1, 2, 3], False), ([1, 2, 10], True)]:
            with self.subTest(passed=passed):
                scores = np.zeros((81, 5))
                scores[passed, 0] = ref.LIMIT
                with patch.object(ref, 'measure', return_value=scores):
                    row = ref.refine_seed(seed, *prepare(self.base))
                self.assertEqual(row['stable'], stable)

    def test_real_verifier_recovers_offset(self):
        grid = render(self.base, [(128, 128, 64, 18)], 65, 'A')
        data, mask = prepare(grid)
        pose = (122.75, 128., 61., 14.)
        score = ref.measure(data, [pose])[0, 0]
        self.assertTrue(ref.SEED_MIN <= score < ref.LIMIT)
        row = ref.refine_seed(dict(pose=pose, score=score), data, mask)
        self.assertTrue(row['stable'])
        self.assertGreaterEqual(row['score'], ref.LIMIT)

    def test_end_to_end_and_no_mutation(self):
        noisy = self.base + np.random.default_rng(42).normal(
            0, 24, self.base.shape).astype('f')
        truth = [(128, 128, 45, 38)]
        grid = render(noisy, truth, 20, 'A')
        snapshot = grid.copy()
        old, extra, info = ref.scan(grid)
        self.assertEqual(old, [])
        self.assertEqual(ref.matches(truth, extra), set(truth))
        self.assertGreater(info['neighbourhoods'], 0)
        np.testing.assert_array_equal(grid, snapshot)

    def test_baseline_kept_once(self):
        grid = render(self.base, [(128, 128, 64, 18)], 65, 'A')
        old, extra, _ = ref.scan(grid)
        self.assertTrue(old)
        self.assertEqual(old, pyramid_scan(grid)[0])
        self.assertEqual(extra, [])

    def test_controls(self):
        for kind in ('two_tone', 'flat', 'split_disk'):
            with self.subTest(kind=kind):
                grid = render(self.base, [(128, 128, 64, 18)], 40, kind)
                self.assertEqual(ref.scan(grid)[:2], ([], []))
        for fill in (0, np.nan, 120):
            self.assertEqual(ref.scan(np.full_like(self.base, fill))[:2], ([], []))

    def test_invalid_inputs(self):
        for grid in ([], [1, 2], [[-1]], [[256]], [[np.inf]], [[[1]]]):
            with self.assertRaises(ValueError):
                ref.scan(grid)


if __name__ == '__main__':
    cv.setNumThreads(1)
    unittest.main()
