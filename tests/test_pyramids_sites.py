"""Offline geometry, cache and end-to-end template checks for both Skadi sites."""
import gzip
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import earth_sites as sites


class SiteTests(unittest.TestCase):
    def test_signed_hgt_cache_pin_and_opt_in(self):
        tile = "N17W092"
        grid = np.zeros((3601, 3601), dtype=">i2")
        grid[22, 17] = -52
        packed = gzip.compress(grid.tobytes(), compresslevel=1)
        digest = hashlib.sha256(grid.tobytes()).hexdigest()
        with tempfile.TemporaryDirectory() as path, mock.patch.object(sites, "urlopen") as fetch:
            cache = Path(path)
            with self.assertRaises(FileNotFoundError):
                sites.read_tile(tile, cache)
            fetch.assert_not_called()
            fetch.return_value = io.BytesIO(packed)
            with mock.patch.dict(sites.DIGESTS, {tile: digest}):
                restored, _ = sites.read_tile(tile, cache, download=True)
                self.assertEqual(restored[22, 17], -52)
                self.assertEqual(sites.read_tile(tile, cache, download=True)[1], digest)
                fetch.assert_called_once_with(sites.source(tile), timeout=90)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                sites.read_tile(tile, cache)
        with self.assertRaisesRegex(ValueError, "3601"):
            sites.decode(gzip.compress(b"tiny"), digest)

    def test_sites_on_artificial_tiles(self):
        for key, cfg in sites.SITES.items():
            with self.subTest(key=key):
                tile = np.zeros((3601, 3601), dtype=">i2")
                z, north, west = sites.window(tile, cfg, 0)
                expected = (29.825, 31.185) if key == "dahshur" else (17.835, -91.165)
                self.assertAlmostEqual(north, expected[0])
                self.assertAlmostEqual(west, expected[1])
                y, x = np.indices(z.shape)
                dx, dy = sites.spacing(cfg["center"][0])
                half = 100 if key == "dahshur" else 700
                for lat, lon in cfg["markers"].values():
                    u = abs(x - round((lon-west)*3600))*dx*cfg["ratio"]
                    v = abs(y - round((north-lat)*3600))*dy
                    z += np.rint(20*np.clip(2*(1 - np.maximum(u, v)/half), 0, 1)).astype(">i2")
                result = sites.evaluate(tile, cfg, 0)
                self.assertEqual(result["marks"], len(cfg["markers"]))
                for point in result["locations"].values():
                    self.assertTrue(point["within_radius"])
                    self.assertEqual(point["nearest"]["length_m"], 2*half)
                for shift in (-216, 216):
                    control, _, lon = sites.window(tile, cfg, shift)
                    self.assertAlmostEqual(lon-west, shift/3600)
                    self.assertFalse(control.any())
                z[0, 0] = -32768
                with self.assertRaisesRegex(ValueError, "Void"):
                    sites.window(tile, cfg, 0)
