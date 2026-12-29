"""Regression cases for priority, interior proposals and the real-data survey."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import rasterio
from rasterio.transform import from_origin

from tools.pyramid_layers import LIMIT, measure, pyramid_scan, ranked, search, verify
from tools.pyramid_scan import measure as scan_file
from tools.pyramid_survey import FOLDER, SOURCES, check, photo, scenes, metric
from tools.pyramid_injection import inject
from tools.pyramid_recovery import matches
from tools.pyramids import prepare


def planted(angle, side=64):
    y, x = np.mgrid[-128:128, -128:128].astype('f')
    t = np.deg2rad(angle)
    u, v = x*np.cos(t)+y*np.sin(t), y*np.cos(t)-x*np.sin(t)
    z = np.random.default_rng(42).normal(124, 9, x.shape)
    z += 45*np.sign(abs(u)-abs(v))*(np.maximum(abs(u), abs(v)) <= side/2)
    return z.astype('f')


class LayersTest(unittest.TestCase):
    def test_interior_without_outline(self):
        with patch('tools.pyramid_layers.outlines', return_value=()):
            for angle, side in [(0, 40), (17, 64), (44, 90), (78, 115)]:
                with self.subTest(angle=angle, side=side):
                    grid = planted(angle, side)
                    rows, counts = pyramid_scan(grid)
                    self.assertEqual(len(rows), 1, counts)
                    p = rows[0]
                    self.assertEqual(p['via'], 'interior')
                    self.assertLess(np.hypot(p['x']-128, p['y']-128), .15*side)
                    self.assertLess(abs(p['side_px']/side-1), .2)
                    self.assertLess(abs((p['deg']-angle+45)%90-45), 10)
                    self.assertGreaterEqual(p['score'], LIMIT)
                    self.assertGreaterEqual(p['diagonal_min'], LIMIT)
                    self.assertGreaterEqual(p['edge_min'], LIMIT)

    def test_batch_isolation_and_opposite(self):
        grid = planted(26)
        a = (128, 128, 64, 26)
        b = (55, 96, 38, 17)
        np.testing.assert_allclose(measure(grid, [a])[0], measure(grid, [b, a, b])[1], atol=1e-5)
        self.assertGreaterEqual(verify(*prepare(255-grid), *a)['score'], LIMIT)
        self.assertLess(verify(*prepare(np.roll(grid, 25, axis=1)), *a)['score'], LIMIT)
        grid[125, 125] = np.nan
        self.assertIsNone(verify(*prepare(grid), *a))
        self.assertFalse(pyramid_scan(grid)[0])

    def test_negatives(self):
        y, x = np.mgrid[-128:128, -128:128].astype('f')
        for z in [np.clip(128+x-y, 0, 255), np.hypot(x, y), 200*np.exp(-.002*(x*x+y*y)),
                  180*(np.maximum(abs(x), abs(y)) <= 32), 200*(abs(x) == abs(y)),
                  150*(np.hypot(x, y) <= 32), np.full_like(x, np.nan),
                  np.random.default_rng(2026).normal(110, 20, x.shape)]:
            self.assertFalse(pyramid_scan(z.astype('f'))[0])
        for bad in [np.zeros((2, 2, 2)), np.full((16, 16), 300.), np.empty((0, 0))]:
            with self.assertRaises(ValueError):
                search(bad)

    def test_priority_and_projected_scene(self):
        a = dict(score=.66, x=20, y=30)
        b = dict(score=.99, x=18, y=25)
        self.assertEqual([p['tier'] for p in ranked([a], [b])], [1, 2])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.tif'
            with rasterio.open(path, 'w', driver='GTiff', width=256, height=256,
                               count=1, dtype='uint8', crs='EPSG:32633',
                               transform=from_origin(500000, 6000000, 25, 25)) as dst:
                dst.write(planted(17).astype('uint8'), 1)
            rec = scan_file(path, 'layered')
            self.assertEqual(rec['hits'][0]['kind'], 'pyramid')
            self.assertAlmostEqual(rec['hits'][0]['easting_m'], 503212.5, delta=120)
            json.dumps(rec, allow_nan=False)
            with self.assertRaises(ValueError):
                scan_file(path, 'layered', tile=128)

    def test_terrain_control(self):
        _, tile, raw, _, _ = next(scenes('atlas'))
        grid = metric(raw, tile)
        self.assertFalse(search(grid)[0])
        truth = inject(grid, np.random.default_rng(749021), 40)
        rows, _ = pyramid_scan(grid)
        self.assertGreaterEqual(len(matches(truth, rows)), 9)
        self.assertLessEqual(len(rows)-len(matches(truth, rows)), 1)

    def test_provenance(self):
        report = json.loads((FOLDER/'run.json').read_text())
        by_id = {s['id']: s for s in report['scenes']}
        self.assertEqual(len(by_id), len(report['scenes']))
        for key, tile, raw, _, _ in scenes('atlas'):
            self.assertEqual(by_id[key]['sha256'], tile['sha256'])
            self.assertEqual(by_id[key]['window'], tile['window'])
        for t in SOURCES['nasa']:
            self.assertEqual(t['sha256'], by_id[t['id']]['sha256'])
            self.assertIsNone(by_id[t['id']]['window'])
        for t in SOURCES['lada']:
            r = by_id[t['id']]
            self.assertEqual((r['sha256'], r['opposite_sha256']), (t['Left'], t['Right']))
            self.assertEqual(r['window'], t['window'])
        for kind in ('pyramid', 'grid'):
            self.assertEqual(sum(r['counts'][kind]['retained'] for r in by_id.values()),
                             sum(h['kind'] == kind for h in report['hits']))
        with tempfile.TemporaryDirectory() as tmp, patch('tools.pyramid_survey.CACHE', Path(tmp)):
            t = SOURCES['nasa'][0]
            (Path(tmp)/(t['id']+'.jpg')).write_bytes(b'damaged')
            with self.assertRaises(ValueError):
                photo(t, False)
        with self.assertRaises(ValueError):
            check({}, 'grid', {}, (64, 64), np.zeros((128, 128)))


if __name__ == '__main__':
    unittest.main()
