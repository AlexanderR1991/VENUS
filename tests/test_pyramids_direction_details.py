"""Numerical and display checks for the automatic second look."""
import json
import unittest

import numpy as np

from tools.direction_details import board, detail


class DirectionDetails(unittest.TestCase):
    def setUp(self):
        self.base = np.full((384, 384), 100.)
        self.focus = self.base.copy()
        self.focus[96:144, 120:168] = 170

    def test_texture_at_same_brightness(self):
        noise = self.base.copy()
        noise[96:144, 120:168] += np.tile([[-30, 30], [30, -30]], (24, 24))
        result = detail(noise)
        self.assertEqual((result['x'], result['y']), (120, 96))
        self.assertGreater(result['score'], 0)
        self.assertEqual(result['controls'], [0.]*8)
        self.assertIsNone(result['opposite'])
        self.assertEqual(result['offsetOpposite'], [None]*8)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), detail(noise))

    def test_fixed_opposite_and_controls(self):
        # A stronger target one window to the east cannot replace the original.
        other = self.base.copy()
        other[96:144, 168:216] = 210
        result = detail(self.focus, other)
        self.assertEqual((result['x'], result['y'], result['size']), (120, 96, 48))
        self.assertEqual(result['score'], 70.)
        self.assertEqual(result['opposite'], 0.)
        self.assertEqual(result['offsetOpposite'], [0., 0., 0., 0., 110., 0., 0., 0.])
        self.assertEqual(detail(self.focus, self.focus)['opposite'], 70.)

    def test_borders_no_wrap_and_flat_tie(self):
        flat = detail(self.base)
        self.assertEqual((flat['x'], flat['y'], flat['score']), (0, 0, 0.))
        delta = self.base.copy()
        delta[-48:, -48:] = 180
        result = detail(delta)
        self.assertEqual((result['x'], result['y']), (336, 336))
        self.assertEqual(result['controls'], [0., 0., None, 0., None, None, None, None])

    def test_board_keeps_first_panel_intact_and_same_box(self):
        pair = board(self.focus, self.base, detail(self.focus, self.base))
        self.assertEqual(pair.size, (1152, 384))
        np.testing.assert_array_equal(np.asarray(pair)[:, :384, 0], self.focus)
        for offset in (384, 768):
            self.assertEqual(pair.getpixel((offset+120, 96)), (255, 205, 81))
        self.assertEqual(board(self.focus, None, detail(self.focus)).size, (768, 384))
        with self.assertRaises(ValueError):
            board(self.focus, None, detail(self.focus, self.base))

    def test_incomplete_or_invalid_fields(self):
        with self.assertRaises(ValueError):
            detail(self.base[:-1])
        for bad in [0., 256., np.nan, np.inf]:
            a = self.base.copy()
            a[0, 0] = bad
            with self.assertRaises(ValueError):
                detail(a)
            with self.assertRaises(ValueError):
                detail(self.base, a)
