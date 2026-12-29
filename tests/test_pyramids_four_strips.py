"""Verify the additional four strips and keep offset controls out of the survey totals."""
import unittest
from unittest.mock import patch

import numpy as np

from tools.edge_trial import read_json
from tools.pyramid_n20 import ETAG, URL, stereo_bytes
from tools.pyramid_transects import FOLLOWUP, FOLDER, LOOKS, offset_scores, strongest

REPORTS = FOLDER / 'four-strips'


class FourStrips(unittest.TestCase):
    def test_all_targets_both_looks(self):
        for group in FOLLOWUP:
            rows = read_json(FOLDER / (group+'-run.json'))['records']
            targets = read_json(REPORTS / (group+'-offsets.json'))
            peak = strongest(rows)
            expected = [('pair', *peak)] if peak else []
            expected.extend(('single', r['id'], k, p) for r in rows for k in LOOKS
                            for p in r[k]['hits'] if p['kind'] == 'pyramid')
            self.assertEqual([(t['selection'], t['id'], t['look'], t['pose']) for t in targets],
                             expected)
            for t in targets:
                self.assertEqual([(p['dx'], p['dy']) for p in t['local']],
                                 [(x, y) for y in range(-2, 3) for x in range(-2, 3)])
                self.assertEqual(len(t['surroundings']), 16)
                self.assertEqual({(p['dx'], p['dy']) for p in t['surroundings']},
                                 {(a*d, b*d) for d in (80, 160) for a in range(-1, 2)
                                  for b in range(-1, 2) if a or b})
                for p in t['local'] + t['surroundings']:
                    values = (p['left'], p['right'])
                    self.assertEqual(p['score'], None if None in values else min(values))

    def test_n20_unconfirmed_and_s45_pair(self):
        record, = read_json(REPORTS / 'north20-offsets.json')
        self.assertEqual((record['id'], record['selection']), ('N20-03', 'single'))
        self.assertEqual(record['pose']['score'], .68966)
        self.assertIsNone(record['pose']['opposite_score'])
        self.assertEqual(sum(r['left'] >= .65 for r in record['local']), 1)
        self.assertTrue(all(r['right'] is None for r in record['local']))
        stereo = read_json(REPORTS / 'N20-03-stereo.json')
        self.assertEqual(stereo['hit'], record['pose'])
        self.assertEqual(stereo['window'], [466138, 80368, 1635, 160])
        self.assertGreater(stereo['valid'], 0)
        self.assertIsNone(stereo['central'])
        self.assertEqual(len(stereo['shifts']), 25)
        self.assertTrue(all(p['score'] is None for p in stereo['shifts']))
        self.assertEqual(stereo['tested'], 0)
        pair, = read_json(REPORTS / 'south45-offsets.json')
        self.assertEqual((pair['id'], pair['selection']), ('S45-09', 'pair'))
        self.assertEqual(max(r['score'] for r in pair['local']), .4)
        self.assertEqual(max(r['score'] for r in pair['surroundings']), .1)

    def test_stereo_extent_and_origin(self):
        with patch('tools.pyramid_n20.read_crop') as fetch:
            with self.assertRaises(ValueError):
                stereo_bytes([506925, 0, 4, 2])
            fetch.assert_not_called()
            fetch.return_value = np.array([[28, 12]], dtype=np.uint8)
            window = [466138, 80368, 2, 1]
            self.assertEqual(stereo_bytes(window), bytes([28, 12]))
            fetch.assert_called_once_with(URL, ETAG, window, 173307, 8138891.6025)

    def test_mask_is_not_zero(self):
        left = np.full((256, 256), 100, dtype='f')
        right = left.copy()
        right[128, 128] = np.nan
        result = offset_scores([left, right], dict(x=128, y=128, side_px=20, deg=17))
        centre = result['local'][12]
        self.assertEqual(centre['left'], 0)
        self.assertIsNone(centre['right'])
        self.assertIsNone(centre['score'])
        self.assertEqual(sum(p['score'] == 0 for p in result['surroundings']), 8)
