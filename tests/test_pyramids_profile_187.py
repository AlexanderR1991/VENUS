"""Cross-profile reprojection without raw radar downloads."""
import runpy
import unittest

from tools import survey_grid as g, visual_priority
from tools.scan_footprints import extent

JOB = "B187-296"


class Profile187Test(unittest.TestCase):
    def test_exact_cross_profile(self):
        module = runpy.run_path(str(g.SURVEY/f"{JOB}-profile.py"))
        water = g.read(module["SOURCE"])
        z, levels = visual_priority.load_terrain()
        result = module["compare"](water, z)
        self.assertEqual(result, g.read(module["TARGET"]))
        self.assertEqual(result["heightsRangeM"], 6094)
        self.assertEqual(result["wetCellsByRow"], [11,17,17])
        self.assertEqual(sum(result["columnsByWetCount"]), 52)
        self.assertEqual(sum(i*n for i,n in enumerate(result["columnsByWetCount"])), 45)
        self.assertEqual(result["maxSpreadColumn"], 1939)
        self.assertEqual(result["columns"][5]["heightsM"], [3489,126,-1106])
        transform = g.read(g.ROOT/"atlas/sources.json")["Left"]["transform"]
        bounds = {r["id"]:extent(r["window"],transform) for r in g.windows(JOB)}
        for point in result["columns"]:
            box = bounds[point["window"]]
            self.assertTrue(box["west"] <= point["eastDeg"] < box["east"])
            self.assertEqual(point["below310"], [v < levels[310] for v in point["heightsM"]])
        bad = z.copy()
        bad[614,1939] = -32768
        with self.assertRaises(ValueError):
            module["compare"](water, bad)

    def test_three_readings_and_both_texture_receipts(self):
        from tools import survey, survey_review as review
        module = runpy.run_path(str(g.SURVEY/f"{JOB}-readings.py"))
        numeric = g.read(review.path_for(JOB,review.method()))
        result = module["compare"](survey.batches(survey.products()[0])[JOB],numeric)
        self.assertEqual(result,g.read(module["TARGET"]))
        self.assertEqual(result["addedAreaKm2"],0)
        self.assertEqual(result["detailComparison"]["values"],[3.70854,3.70855])
        self.assertNotEqual(result["detailComparison"]["archive"],result["detailComparison"]["local"])
        records = result["records"]
        self.assertEqual(len(records),16)
        self.assertEqual({code for code,r in records.items() if max(r["separationsKm"].values()) <= 1},
                         {"562f3ab3","9f364d0c"})
        self.assertEqual({code for code,r in records.items() if r["marks"]["second"]["within1km"]
                          and r["marks"]["third"]["within1km"]},{"791b908e"})
        self.assertIsNone(records["bf952718"]["marks"]["second"]["distanceKm"])
        self.assertTrue(records["bf952718"]["marks"]["first"]["valid"])
        stereo = g.read(g.SURVEY/f"{JOB}-second-stereo.json")
        self.assertEqual(set(stereo["fixed"]), {code for code,r in records.items()
                         if r["marks"]["second"]["valid"] and r["marks"]["second"]["status"]=="alarm"})
        self.assertEqual({code:v["opposite"] for code,v in stereo["fixed"].items()
                          if v["opposite"] is not None},{"791b908e":0.03065})
