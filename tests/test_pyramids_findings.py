"""Regression cases for evidence on the live atlas."""
import json
import unittest

from tools import atlas_findings as atlas


class FindingsTest(unittest.TestCase):
    def test_registered_source_and_position(self):
        points = {p["id"]: p for p in atlas.build()}
        extra = [p for p in points.values() if p["source"].startswith("research/review/")]
        self.assertLessEqual(len(points)-len(extra), atlas.LIMIT)
        self.assertLessEqual(len(extra), 7)
        for p in points.values():
            self.assertTrue((atlas.ROOT/p["source"]).is_file())
            if p["followUp"]:
                self.assertTrue((atlas.ROOT/p["followUp"]["evidence"]).is_file())
        # Exercise archived controls independently of which future jobs enter the top 12.
        with (atlas.SURVEY/"windows.jsonl").open(encoding="utf-8") as lines:
            windows = {w["id"]: w for w in map(json.loads, lines)}
        def source(path):
            return {r["id"]: r for r in atlas.read(atlas.ROOT/path)["records"]}
        limits = atlas.read(atlas.SURVEY/"status.json")["limits"]
        def one(key):
            row, = atlas.detections(windows[key], source, limits)
            return row
        alpha = one("PIA00147-B3-external")
        self.assertTrue(alpha["refined"])
        self.assertEqual((alpha["lat"], alpha["lon"]), (-25.3978, 3.962338))
        self.assertEqual((alpha["opposite"], alpha["status"]), (None, "missing"))
        a04 = one("A04")
        self.assertEqual((a04["opposite"], a04["status"]), (0, "opposite_failed"))
        t13 = one("T13")
        self.assertFalse(t13["refined"])
        self.assertEqual((t13["look"], t13["opposite"]), ("Right", .05555))
        a19 = one("A19")
        self.assertEqual((a19["lat"], a19["lon"]), (-35.024385, 149.867727))
        self.assertEqual((a19["family"], a19["opposite"]), ("row", -.49311))
        # A10 is a subthreshold maximum, never a detection.
        self.assertFalse(list(atlas.detections(windows["A10"], source, limits)))

    def test_new_packet_without_editorial_changes(self):
        window = dict(id="V080-001", evidence={"pyramid-grid-v1": "receipt",
                      "refine-v1-paired": "receipt"}, views={"Right": dict(
                          refineHits=1, gridHits=1, pairPass=1)}, followUp=None,
                      boundsDeg=dict(south=-1, north=1, west=359, east=361))
        pose = dict(lat=.5, lon_e=.1, side_km=3, score=.80)
        view = dict(hits=[dict(pose, kind="grid", opposite_score=None)],
                    counts=dict(paired=dict(best=dict(pose, primary={"score": .81},
                                                     opposite={"score": .80}))))
        real = dict(pose, via="refine", joint=0, opposite=0)
        record = dict(standard={"Right":view}, refined=dict(reports={"Right":[real]}))
        def get():
            return atlas.select(atlas.detections(window, lambda _: {window["id"]:record},
                                                 {"pyramid": .65, "grid": .65}))
        result = get()
        self.assertEqual([(r["family"], r["status"]) for r in result],
                         [("pyramid", "both"), ("grid", "missing")])
        self.assertEqual(result[0]["strength"], .8)
        real["lon_e"] = 200
        with self.assertRaises(ValueError):
            get()

    def test_bounded_stable_selection(self):
        self.assertEqual(atlas.select([]), [])
        many = [dict(id=str(n), family="pyramid", status="opposite_failed",
                     strength=.99, look="Left") for n in range(50)]
        best = dict(many[1], status="both", strength=.7, look="Right")
        self.assertEqual(atlas.select(many+[best]), atlas.select([best]+many[::-1]))
        self.assertEqual(atlas.select(many+[best])[0], best)
        self.assertEqual(len({p["id"] for p in atlas.select(many+[best])}), atlas.LIMIT)
