"""Check variable FMAP widths on synthetic data, without any cached strips."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import survey_directions as direction, survey_stereo as stereo
from tools.pyramid_strip import corrected_width
from tools.survey_grid import WIDTH, windows


class StereoWidth(unittest.TestCase):
    def test_strip_ends_at_last_source_column(self):
        tiles = windows('B078-240')
        extent = stereo.stereo_extent(tiles)
        self.assertEqual(extent, [489840, 50140, 17088, 768])
        self.assertEqual(extent[0]+extent[2], WIDTH)
        self.assertEqual([corrected_width(t['window']) for t in tiles], [1536]*7+[2108])
        columns = np.arange(extent[2], dtype='u1')
        raw = np.broadcast_to(columns, (extent[3], extent[2]))
        pieces = list(stereo.stereo_tiles(raw, tiles))
        self.assertEqual([a.shape[1] for a in pieces], [2041]*7+[2801])
        np.testing.assert_array_equal(np.concatenate([a[0] for a in pieces]), columns)
        with self.assertRaises(ValueError):
            list(stereo.stereo_tiles(raw[:, :-1], tiles))

    def test_gaps_overlaps_and_wrap_are_rejected(self):
        for field, delta in [(0, -1), (0, 1), (1, 1), (2, 1), (3, -1)]:
            tiles = windows('B078-240')
            tiles[-1]['window'][field] += delta
            with self.subTest(field=field, delta=delta), self.assertRaises(ValueError):
                stereo.stereo_extent(tiles)

    def test_last_partial_field_is_still_available_for_pyramid_checks(self):
        row = dict(windows('B078-240')[-1], shape=[768, 2108])
        raw = np.random.default_rng(247).integers(1, 256, (768, 2801), dtype='u1')
        # Column 2000 lies beyond the five complete 384-pixel fields.
        pose = dict(x=2000, y=250, side_px=25, deg=17)
        expected = stereo.check(stereo.square_pixels(raw, 2108), pose, 0)
        pose['score'] = expected['central']
        self.assertEqual(expected['tested'], 25)
        result = stereo.compare_tile(raw, raw, row, pose, [])
        self.assertEqual(result['valid'], 768*2108)
        self.assertEqual(result['left'], expected)
        self.assertEqual(result['stereo'], expected)
        missing = stereo.compare_tile(raw, np.zeros_like(raw), row, pose, [])
        self.assertEqual(missing['stereo']['scores'], [None]*25)
        with self.assertRaises(ValueError):
            stereo.compare_tile(raw, raw[:, :2041], row, pose, [])

    def test_fifth_field_is_not_rescaled_or_padded(self):
        raw = np.random.default_rng(134).integers(1, 256, (768, 2801), dtype='u1')
        expected = direction._resize(raw, 2108)[384:, 1536:1920]
        hit = dict(field='B5', angles=[120, 159], km=[5.7, 3.375])
        with patch.object(direction, 'fixed', wraps=direction.fixed) as measure:
            result, = stereo.fixed_directions(raw, [hit], width=2108)
        np.testing.assert_array_equal(measure.call_args.args[0], expected)
        self.assertEqual(result['stereo'], direction.fixed(expected, hit))
        with self.assertRaises(ValueError):
            stereo.fixed_directions(raw, [dict(hit, field='A6')], width=2108)

    def test_historical_rounding_applies_only_to_directions(self):
        raw = np.random.default_rng(18).integers(1, 256, (384, 2041), dtype='u1')
        hit = dict(field='A4', angles=[81, 168], km=[4.95, 4.8])
        for width in (1535, 1537):
            with patch.object(direction, '_resize', wraps=direction._resize) as resize:
                stereo.fixed_directions(raw, [hit], width)
            self.assertEqual(resize.call_args.args[1], 1536)
