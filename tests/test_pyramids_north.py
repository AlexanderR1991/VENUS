import unittest

import numpy as np

from tools.pyramid_north import FOLDER, GROUPS, N, W, H, X, Y, fields, mask_seams, read_json


class TestNorth(unittest.TestCase):
    def test_registered_fields(self):
        rectangles = [r['window'] for r in read_json(FOLDER.parent/'run.json')['scenes'] if r['window']]
        self.assertEqual(len(rectangles), 28)
        self.assertEqual((N, W, H, X, Y), (16, 2403, 768, 263658, 188689))
        for index, (key, group, window) in enumerate(fields()):
            self.assertEqual(key, f'LN{index+1:02d}')
            self.assertEqual(group, GROUPS[index % 2])
            x, y, w, h = window
            self.assertEqual([x, y, w, h], [X+index*W, Y, W, H])
            for i, j, a, b in rectangles:
                self.assertTrue(x+w <= i or i+a <= x or y+h <= j or j+b <= y)
            rectangles.append(window)

    def test_signed_step_and_gap(self):
        raw = np.full((576, 128), 70., 'f')
        raw[:384, 55:] += 12
        raw[:2, :3] = np.nan
        out, meta = mask_seams(raw)
        self.assertIn(55, meta['cols'])
        self.assertTrue(np.isnan(out[:, 51:59]).all())
        self.assertEqual(meta['void'], 6)
        self.assertTrue(np.isfinite(raw[:, 51:59]).all())
        self.assertEqual(mask_seams(raw.T)[1]['rows'], meta['cols'])
        raw[320:384, 55:] -= 24
        self.assertFalse(mask_seams(raw)[1]['cols'])

    def test_missing_data_does_not_vote(self):
        image = np.full((768, 100), np.nan, 'f')
        image[:320] = 60
        image[:320, 40:] = 110
        self.assertEqual(mask_seams(image)[1]['cols'], [])
