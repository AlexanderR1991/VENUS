"""Known geometry, missing data and fixed-position forecasts in toy grids."""
import json
import unittest
from unittest.mock import patch

import numpy as np
from scipy.ndimage import gaussian_filter

from tools import lattice_predict as lattice, point_matrix


def scene(step=(6, 0), row=(0, 7), *, skip=None, offset=0, origin=(42, 38)):
    z = np.zeros((96, 96))
    for j in range(3):
        for i in range(3):
            if (i, j) == skip:
                continue
            x = origin[0] + i*step[0] + j*row[0] + (offset if j == 2 else 0)
            y = origin[1] + i*step[1] + j*row[1]
            z[y, x] = 100
    return 100 + gaussian_filter(z, .9)


class TestLatticePredict(unittest.TestCase):
    def test_integer_square_angles_and_old_comparator(self):
        old = recovered = 0
        for dx in range(1, 8):
            for dy in range(8):
                if not 25 <= dx*dx + dy*dy <= 49:
                    continue
                z = scene((dx, dy), (-dy, dx))
                old += bool(point_matrix.scan(z)['squares'])
                result = lattice.scan(z)
                self.assertEqual(result['patterns'], 226)
                best = result['bright']['examples'][0]
                self.assertEqual(best['step'], [dx, dy])
                self.assertEqual(best['row'], [-dy, dx])
                self.assertEqual(best['exact'], 9)
                recovered += 1
        self.assertEqual((old, recovered), (4, 20))

    def test_dark_rotated_and_one_missing_peak(self):
        for gap in ((0, 0), (1, 1), (2, 2)):
            z = 255 - scene((4, 3), (-3, 4), skip=gap)
            result = lattice.scan(z)
            self.assertFalse(result['bright']['examples'])
            self.assertGreater(result['dark']['eight'], 0)
            best = result['dark']['examples'][0]
            self.assertEqual((best['exact'], best['matches']), (8, 8))
            self.assertEqual(best['rows'][gap[1]], 2)

    def test_unequal_spacing_and_skew(self):
        for step, row in [((5, 0), (0, 8)), ((6, 0), (1, 7))]:
            best = lattice.scan(scene(step, row))['bright']['examples'][0]
            self.assertEqual(best['exact'], 9)
            # Either axis may lead when both lie in the first quadrant.
            self.assertEqual(abs(np.dot(best['row'], best['step'])), abs(np.dot(row, step)))

    @patch.object(lattice, 'BANK', {(6, 0): ((0, 7),)})
    def test_no_refit_of_the_third_row(self):
        # Crop so the next row pair lacks room for a forecast. The two
        # exact anchors of the observed pair should count only once.
        for shift in (-3, -1, 0, 1, 3):
            result = lattice.scan(scene(offset=shift)[:76])['bright']
            self.assertEqual(result['predictions'], 1)
            self.assertEqual(result['eight'], 0)
            self.assertEqual(result['complete'], int(abs(shift) <= 1))
            # The two controls overlap at two cells. Either half-step
            # displacement gives 9/9 on one side and 8/9 on the other.
            self.assertEqual(result['controls'], [int(abs(shift) == 3)]*2)

    @patch.object(lattice, 'BANK', {(6, 0): ((0, 7),)})
    def test_missing_control_blocks_comparison(self):
        z = scene()
        # Outside the target's support but inside the right control's.
        z[52, 77] = np.nan
        self.assertEqual(lattice.scan(z)['bright']['predictions'], 0)

    def test_empty_border_holes_and_invalid_data(self):
        for z in (np.full((96, 96), np.nan), np.full((96, 96), 3.),
                  scene(origin=(2, 38)), np.broadcast_to(np.arange(96.) % 6, (96, 96))):
            result = lattice.scan(z)
            for key in ('bright', 'dark'):
                self.assertFalse(result[key]['predictions'])
                self.assertFalse(result[key]['examples'])
        for z in ([0], [[]], [[np.inf]], [[-1]], [[256]]):
            with self.assertRaises(ValueError):
                lattice.scan(z)

    def test_repeatable_bounded_examples(self):
        z = np.random.default_rng(411).integers(0, 256, (256, 320), dtype=np.uint8)
        a = lattice.scan(z)
        self.assertEqual(a, json.loads(json.dumps(lattice.scan(z), allow_nan=False)))
        for key in ('bright', 'dark'):
            panel = a[key]
            self.assertLessEqual(len(panel['examples']), 3)
            self.assertLessEqual(panel['eight']+panel['complete'], panel['predictions'])
            self.assertLessEqual(max(panel['controls']), panel['predictions'])

    def test_reverse_preserves_location_and_reports_both_polarities(self):
        z = scene((4, 3), (-3, 4))
        for key, source in [('bright', z), ('dark', 255.-z)]:
            result = lattice.scan(source)
            same = lattice.recheck(source, result)[key][0]
            inverted = lattice.recheck(255.-source, result)[key][0]
            self.assertEqual(same, {'same': 9, 'inverted': 0})
            self.assertEqual(inverted, {'same': 0, 'inverted': 9})
            self.assertEqual(lattice.recheck(np.roll(source, 25, axis=1), result)[key][0],
                             {'same': 0, 'inverted': 0})

    def test_reverse_holes_and_absence_are_not_zeros(self):
        z = scene()
        result = lattice.scan(z)
        z[38, 42] = np.nan
        for other in (None, z):
            self.assertEqual(lattice.recheck(other, result), {'bright': [None], 'dark': []})
        with self.assertRaises(ValueError):
            lattice.recheck(z[:-1], result)
