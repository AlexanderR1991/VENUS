"""Small tests of the transfer protocol; no downloads or cached data required."""
import unittest

import numpy as np

from tools import pyramid_refine_pairs as pair
from tools.benchmark_sidelook import render


class TransferTest(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 256), 120, 'f')
        self.pose = (128, 128, 64, 18)
        self.tile = dict(north=1, south=0, west=0, east=1)
        self.hit = dict(x=128, y=128, side_px=64, deg=18, via='refine', score=.99)
        self.first = render(self.base, [self.pose], 70, 'A')

    def test_select_by_mask_only(self):
        a = pair.target(self.base, self.first, 37)
        b = pair.target(self.first, self.base, 37)
        self.assertEqual(a, b)
        self.assertIsNotNone(a)
        self.assertIsNone(pair.target(self.base, np.full_like(self.base, np.nan), 37))
        self.assertIsNone(pair.target(self.base[:200], self.base[:200], 37))
        with self.assertRaises(ValueError):
            pair.target(self.base, self.base[:200], 37)

    def test_reread_at_fixed_pose_without_refitting(self):
        shifted = render(self.base, [(173, 128, 64, 18)], 70, 'A')
        original = pair.fixed([self.hit], self.first, self.first, self.tile)
        offset = pair.fixed([self.hit], self.first, shifted, self.tile)
        self.assertEqual(len(pair.confirmed(original)), 1)
        self.assertEqual(len(pair.confirmed(offset)), 0)
        self.assertEqual(offset[0]['x'], 128)
        self.assertEqual(offset[0]['primary'], original[0]['primary'])

    def test_lack_of_data_is_distinct_from_zero(self):
        a = pair.fixed([self.hit], self.first, self.base, self.tile)[0]
        self.assertEqual(a['joint'], 0)
        self.base[128, 128] = np.nan
        b = pair.fixed([self.hit], self.first, self.base, self.tile)[0]
        self.assertIsNone(b['joint'])
        self.assertIsNone(b['opposite'])
        self.assertFalse(pair.confirmed([b]))

    def test_one_target_two_reports(self):
        result = pair.compare([self.base, self.base], self.tile, self.pose)
        c = result['counts']
        self.assertEqual(c['refined_looks'], 2)
        self.assertEqual(c['refined_fixed'], 1)
        self.assertEqual(c['refined_both_detected'], 1)
        self.assertEqual(c['refined_unmatched'], 0)

    def test_skip_target_retain_original(self):
        report = pair.compare([self.first, self.base], self.tile)
        c = pair.totals([dict(original=report, injected=None)])
        self.assertEqual(c['original']['windows'], 1)
        self.assertEqual(c['injected']['windows'], 0)
        self.assertEqual(c['original']['refined_reports'], 1)
        self.assertEqual(c['original']['refined_fixed'], 0)


if __name__ == '__main__':
    unittest.main()
