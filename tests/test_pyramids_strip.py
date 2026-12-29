"""Known synthetic signals at boundaries of two contiguous radar windows."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import cv2 as cv
import numpy as np
from PIL import Image

from tools.pyramid_layers import pyramid_scan
from tools.pyramid_strip import HALO, check_layout, run, seam


def synthetic(offset=0):
    y, x = np.mgrid[-192:192, -HALO:HALO]
    x -= offset
    face = np.select([x > abs(y), y >= abs(x), -x > abs(y)], [1., -.66, .73], default=-1.)
    return (128+80*face*(np.maximum(abs(x), abs(y)) <= 32)).astype("f")


class StripTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cv.setNumThreads(1)

    def test_one_hit_instead_of_two_missed_halves(self):
        z = synthetic()
        for half in np.hsplit(z, 2):
            self.assertFalse(pyramid_scan(half)[0])
        x = seam(z, z)
        self.assertEqual(len(x["hits"]), 1)
        self.assertAlmostEqual(x["best"]["x"], HALO, delta=3)
        self.assertGreaterEqual(x["best"]["score"], .65)
        self.assertGreater(x["before_nms"], 1)

    def test_gap_is_missing_not_zero(self):
        z = synthetic()
        gap = np.full_like(z, np.nan)
        x = seam(z, gap)
        self.assertEqual(x["tested"], 0)
        self.assertGreater(x["missing"], 0)
        self.assertIsNone(x["best"])
        self.assertFalse(x["hits"])
        flat = seam(np.full_like(z, 128), z)
        self.assertGreater(flat["tested"], 0)
        self.assertFalse(flat["hits"])
        self.assertEqual(flat["best"]["left"], 0)

    def test_interior_does_not_count_twice(self):
        z = synthetic(110)
        self.assertTrue(pyramid_scan(z[:, HALO:])[0])
        self.assertFalse(seam(z, z)["hits"])

    def test_layout_and_coordinates_with_verified_cache(self):
        # At the equator, corrected widths equal the synthetic source widths.
        tiles = [dict(id="X"+str(i), window=[252000+i*HALO, 118091, HALO, 384])
                 for i in range(2)]
        with self.assertRaises(ValueError):
            check_layout(tiles[::-1])
        with self.assertRaises(ValueError):
            check_layout([tiles[0], dict(tiles[1], window=[252400, 118091, HALO, 384])])
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            for tile, half in zip(tiles, np.hsplit(synthetic(6).astype("uint8"), 2)):
                for look in ("Left", "Right"):
                    tile[look] = hashlib.sha256(half.tobytes()).hexdigest()
                    Image.fromarray(half).save(cache / (tile["id"]+"-"+look+".png"))
            records = run(tiles, cache)["records"]
            self.assertEqual(len(records), 1)
            self.assertEqual(len(records[0]["hits"]), 1)
            hit = records[0]["hits"][0]
            self.assertEqual(hit["owner"], "X1")
            self.assertTrue(abs(hit["lat"]) < .005)
            self.assertTrue(359 < hit["lon_e"] < 360)
            tiles[1]["Left"] = "invalid"
            with self.assertRaises(ValueError):
                run(tiles, cache)
