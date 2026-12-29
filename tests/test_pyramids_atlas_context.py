"""Regression tests for the map exported from registered FMAP measurements."""
import json
import math
import re
import unittest

from tools import planet_context as atlas
from tools import scan_footprints as coverage
from tools.scan_progress import read, summary, ROOT, STEP_KM


class AtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.points = {r["id"]: r for r in json.loads(atlas.build())["pyramid"]}
        cls.areas = coverage.build()

    def test_published_data(self):
        self.assertEqual(read(atlas.OUTPUT), json.loads(atlas.build()))
        self.assertEqual(read(coverage.OUTPUT), self.areas)
        self.assertEqual(self.areas["areaKm2"], summary()["areaKm2"])

    def test_distinct_poses_in_A10(self):
        one = self.points["A10"]
        self.assertEqual((one["score"], one["opposite"]), (.55247, 0))
        pair = one["pair"]
        self.assertEqual((pair["left"], pair["right"], pair["score"]),
                         (.48276, .44828, .44828))
        self.assertEqual((pair["lat"], pair["lon"]), (-34.754879, 136.825716))
        self.assertNotEqual(pair["lat"], one["lat"])
        self.assertIsNone(self.points["LADA-1"]["pair"])

    def points_in(self, scene):
        suffix = re.compile(re.escape(scene) + r"(?:-[LR]\d*)?")
        return [v for k, v in self.points.items() if suffix.fullmatch(k)]

    def test_bidirectional_maximum(self):
        for group in ("artemis", "tellus", "north10", "equator",
                      "north20", "south25", "north50", "south45"):
            for row in read(ROOT / f"research/paired/{group}-run.json")["records"]:
                points = self.points_in(row["id"])
                count = sum(h["kind"] == "pyramid" for look in ("Left", "Right")
                            for h in row[look]["hits"])
                measured = any(row[look]["counts"]["pyramid"]["best"] for look in ("Left", "Right"))
                self.assertEqual(len(points), count or int(measured))
                choices = [row[look]["counts"]["paired"]["best"]
                           for look in ("Left", "Right")]
                winner = max((x for x in choices if x), key=lambda x: x["score"], default=None)
                if not winner:
                    self.assertTrue(all(p["pair"] is None for p in points))
                    continue
                self.assertTrue(points)
                pair = points[0]["pair"]
                self.assertTrue(all(p["pair"] == pair for p in points))
                self.assertEqual(pair["score"], winner["score"])
                self.assertEqual(pair["score"], min(pair["left"], pair["right"]))
                self.assertEqual(pair["deg"], winner["deg"])
                self.assertEqual(pair["side"], winner["side_km"])
                self.assertEqual(pair[pair["look"].lower()], winner["primary"]["score"])
                self.assertEqual(pair["id"], row["id"])

    def test_missing_and_invalid_pair(self):
        self.assertIsNone(atlas.best_pair("X", {"Left": {"counts": {}}}))
        inconsistent = {"primary": {"score": .5}, "opposite": {"score": 0}, "score": .5}
        with self.assertRaises(ValueError):
            atlas.best_pair("X", {"Right": {"counts": {"paired": {"best": inconsistent}}}})

    def test_positions_and_width_after_latitude_correction(self):
        windows = self.areas["windows"]
        self.assertEqual(len(windows), summary()["windows"])
        self.assertEqual(sum(r["validPixels"] for r in windows), summary()["validPixels"])
        for row in windows:
            self.assertGreaterEqual(row["width"] * row["height"], row["validPixels"])
            east_km = math.radians(row["east"] - row["west"]) * coverage.RADIUS_KM
            north_km = math.radians(row["north"] - row["south"]) * coverage.RADIUS_KM
            latitude = math.radians((row["north"] + row["south"]) / 2)
            self.assertEqual(round(east_km * math.cos(latitude) / STEP_KM), row["width"])
            self.assertEqual(round(north_km / STEP_KM), row["height"])
            for one in self.points_in(row["id"]):
                for p in (one, one["pair"]):
                    if p is None:
                        continue
                    self.assertLess((p["lon"] - row["west"]) % 360, row["east"] - row["west"])
                    self.assertTrue(row["south"] < p["lat"] < row["north"])

    def test_geometric_limits(self):
        sizes = self.areas["sizes"]
        self.assertEqual([s["border"] for s in sizes], [21, 40, 77, 151])
        for key in ("areaKm2", "pairedAreaKm2"):
            values = [self.areas[key]] + [x[key] for x in sizes]
            self.assertTrue(all(b <= a for a, b in zip(values, values[1:])))
        self.assertTrue(all(s["pairedAreaKm2"] <= s["areaKm2"] for s in sizes))
        full = dict(width=1536, height=768, paired=True,
                    validPixels=1536*768, sharedPixels=10000)
        bounds = coverage.size_limit([full], 160)
        self.assertEqual(bounds["areaKm2"], round(1234*466*STEP_KM**2))
        self.assertEqual(bounds["pairedAreaKm2"], round(10000*STEP_KM**2))
        self.assertEqual(coverage.size_limit([dict(full, height=100)], 160)["areaKm2"], 0)

    def test_zero_meridian(self):
        box = coverage.extent((0, 0, 2, 1), [75, 0, -75, 0, -75, 0])
        self.assertTrue(box["west"] < 360 < box["east"])
        with self.assertRaises(ValueError):
            coverage.extent((0, 0, 2, 1), [75, 1, -75, 0, -75, 0])
