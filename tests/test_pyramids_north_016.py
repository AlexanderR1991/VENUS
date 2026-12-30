"""Cross-check the northern atlas examples against their sealed measurements."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "research/survey"


def evidence(name):
    return json.loads((SURVEY / f"B052-016-{name}.json").read_bytes())


class NorthernStrip(unittest.TestCase):
    def test_same_pixel_is_not_the_same_as_a_shared_image(self):
        readings = evidence("readings")
        rows = [r for r in readings["records"] if all(r["alarms"])]
        self.assertEqual(len(rows), 5)
        common = {r["window"]: r["shared"] for r in rows if r["shared"]}
        self.assertEqual(common, {"V052-020": 65**2, "V052-022": 3087})
        spot = next(r for r in rows if r["window"] == "V052-020")
        self.assertEqual(spot["pixels"], [[1415, 397]] * 2)
        self.assertEqual(spot["code"], evidence("dark")["code"])

    def test_measured_overlay(self):
        data = evidence("dark")
        script = (ROOT / "site/planet-research.js").read_text(encoding="utf-8")
        self.assertIn(data["overlay"]["points"], script)
        middle = data["trials"][4]
        self.assertEqual((middle["sigmaPx"], middle["fraction"]), (4, .5))
        self.assertIn(str(middle["centreXY"]), script)
        for key in ("square", "circle", "ellipse"):
            model = middle["models"][key]
            self.assertIn(f', {model["angleDeg"] or 0}, {model["missed"]}]', script)

    def test_grid_pixels_and_shift_counts(self):
        atlas = json.loads((ROOT / "site/media/radar/B052-016-grids.json").read_bytes())
        expected = {"V052-018": (5, [9, 7, 8]), "V052-023": (3, [9, 6, 7])}
        self.assertEqual(set(atlas["fields"]), set(expected))
        for window, (exact, counts) in expected.items():
            field, = atlas["fields"][window]
            trials = field["trials"]
            self.assertEqual([sum(p[2] > 0 for p in t) for t in trials], counts)
            self.assertEqual(sum(p[2] == 2 for p in trials[0]), exact)
            for shifted in trials[1:]:
                self.assertEqual(shifted[:6], trials[0][:6])
        results = evidence("controls")["summary"].values()
        for arm, hits in (("forecast", 43), ("minus", 50), ("plus", 51)):
            self.assertEqual(sum(r[arm]["complete"] for r in results), 2)
            self.assertEqual(sum(r[arm]["complete"] + r[arm]["eight"] for r in results), hits)

    def test_maximum_is_distinct_from_first_grid(self):
        data = evidence("refine")
        self.assertEqual(data["strongest"], ["V052-018", "Left"])
        row = next(r for r in data["records"] if r["window"] == "V052-018")
        peak = row["registered"]
        self.assertEqual((peak["x"], peak["y"], peak["score"]), (1197.3, 168.5, .58943))
        atlas = json.loads((ROOT / "site/media/radar/B052-016-grids.json").read_bytes())
        x, y = atlas["fields"][row["window"]][0]["origin"]
        self.assertFalse(x <= peak["x"] < x+32 and y <= peak["y"] < y+32)
