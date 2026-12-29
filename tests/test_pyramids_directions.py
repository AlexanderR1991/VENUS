"""Offline agreement with the first 56 FMAP fields. No external raster cache needed."""
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from tools import survey_directions as directions
from tools.correlate import coeff

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf8'))


def raw_tile(tile):
    with Image.open(ROOT/'atlas/tiles'/(tile['stem']+'.png')) as im:
        raw = np.array(im)
    if hashlib.sha256(raw.tobytes()).hexdigest() != tile['sha256']:
        raise ValueError('Changed original pixels')
    return raw


class DirectionTests(unittest.TestCase):
    def test_historical_pair_ranking(self):
        found = []
        for site in read('atlas/registered.json'):
            grid = directions._resize(raw_tile(site['tile']), 1536)
            for i, letter in enumerate('AB'):
                for j in range(4):
                    field = grid[i*384:(i+1)*384, j*384:(j+1)*384]
                    self.assertTrue(directions._valid(field))
                    pair = directions.pair(field)
                    if pair:
                        found.append(dict(id=site['id']+'-'+letter+str(j+1),
                                          joint=pair['joint'], score=pair['score']))
        found.sort(key=lambda t: (t['joint'], t['score']), reverse=True)
        self.assertEqual(len(found), 22)
        self.assertEqual(found, read('research/pairs.json'))

    def test_maxwell_and_fixed_opposite(self):
        raw = raw_tile(read('atlas/registered.json')[0]['tile'])
        result = directions.scan(raw, np.zeros_like(raw), (768, 1536))
        self.assertEqual((result['fields'], result['valid'], result['eligible']), (8, 8, 4))
        hit, = result['hits']
        self.assertEqual(hit, dict(field='A3', x=959.5, y=191.5, angles=[81, 168], km=[4.95, 4.8],
                                   score=.0588, joint=9, opposite=None))
        json.dumps(result, allow_nan=False)
        # Reusing a field here checks the arithmetic, not independent evidence.
        field = directions._resize(raw, 1536)[:384, 768:1152]
        self.assertEqual(directions.fixed(field, hit), dict(full=True, alternate=True, joint=9))
        # A4 has its own eligible pair. The fixed A3 pair must not be refitted.
        other = directions._resize(raw, 1536)[:384, 1152:]
        self.assertIsNotNone(directions.pair(other))
        measured = directions.fixed(other, hit)
        self.assertFalse(measured['full'])
        self.assertLess(measured['joint'], 9)

    def test_discrete_filter_and_overlap_normalization(self):
        rng = np.random.default_rng(26)
        for n in (320, 384):
            z = rng.normal(100, 8, size=(n, n))
            z[:12, :34] += 60
            for alt in (True, False):
                expected = coeff(z, 168, 4.8, 'alt' if alt else 'standard')
                values = directions._coeff(z, directions.OFFSETS[:, :, 56, 44], alt)
                np.testing.assert_allclose(values, expected, rtol=0, atol=1e-10)
            search = directions._coeff(z, directions.OFFSETS)
            for angle, step in [(0, 80), (90, 80), (177, 20), (81, 66)]:
                expected = coeff(z, angle, step*.075)
                np.testing.assert_allclose(search[:, angle//3, step-20], expected, atol=1e-10)

    def test_empty_incomplete_and_low_contrast_fields(self):
        empty = dict(fields=0, valid=0, eligible=0, hits=[])
        for shape in ((0, 0), (200, 768), (768, 383)):
            self.assertEqual(directions.scan(np.zeros(shape, 'u1'), None, shape), empty)
        for raw in (np.zeros((384, 384), 'u1'), np.full((384, 384), 127, 'u1')):
            self.assertEqual(directions.scan(raw, None, raw.shape), dict(empty, fields=1))
        damaged = np.indices((384, 768))[1].astype('u1')
        damaged[:, ::2] = 0
        self.assertEqual(directions.scan(damaged, None, damaged.shape), dict(empty, fields=2))

    def test_invalid_rasters(self):
        raw = np.ones((384, 384), 'u1')
        for args in [(raw.astype('f'), None, raw.shape), (raw, raw[:, :-1], raw.shape),
                     (raw, raw.astype('i2'), raw.shape), (raw, None, [380, 384]),
                     (raw, None, [384, -1]), (raw, None, [384, 600])]:
            with self.assertRaises(ValueError):
                directions.scan(*args)


if __name__ == '__main__':
    unittest.main()
