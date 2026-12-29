"""Historical reports are evidence, never extra surface area."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HISTORY = json.loads((ROOT / "research/survey/history.json").read_bytes())


class HistoryTests(unittest.TestCase):
    def test_evidence_and_native_versions(self):
        self.assertIs(HISTORY["countsTowardArea"], False)
        self.assertTrue((ROOT / HISTORY["areaReport"]).is_file())
        seen, sections = set(), set()
        for row in HISTORY["entries"]:
            with self.subTest(key=row["id"]):
                self.assertNotIn(row["id"], seen)
                seen.add(row["id"])
                ref = (row["report"], row.get("section"))
                self.assertNotIn(ref, sections)
                sections.add(ref)
                path = ROOT / row["report"]
                raw = path.read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                obj = json.loads(raw) if path.suffix == ".json" else {}
                native = next((obj[k] for k in ("method", "model", "version")
                               if isinstance(obj, dict) and k in obj), None)
                self.assertEqual(row["version"], native)
                if "section" in row:
                    self.assertIn(row["section"], obj)
                if "code" in row:
                    self.assertTrue((ROOT / row["code"]).is_file())
                self.assertTrue(row["count"] > 0 and row["unit"] and row["source"] and row["limit"])

    def test_shared_inputs_counted_in_their_own_units(self):
        records = {e["id"]: e for e in HISTORY["entries"]}

        def read(key):
            return json.loads((ROOT / records[key]["report"]).read_bytes())

        pilot = read("radar-pilot")
        self.assertEqual(records["radar-pilot"]["count"], len(pilot["atlas"]["sites"]))
        self.assertEqual(records["niobe"]["count"], len(pilot["niobe"]))
        self.assertEqual(len({tuple(x["window"]) for x in pilot["niobe"]}), 1)
        self.assertEqual(records["gtdr"]["count"], pilot["global"]["source_valid"])
        self.assertEqual({r["trials"] for r in pilot["injections"]}, {records["pilot-injection"]["count"]})
        self.assertEqual(records["jpeg-initial"]["count"],
                         sum(s.get("window") is None for s in read("jpeg-initial")["scenes"]))
        self.assertEqual(records["angles"]["count"], len(read("angles")))
        self.assertEqual(records["east-west"]["count"], read("east-west")["tested"])
        self.assertEqual(records["coast"]["count"], len(read("coast")["rows"]))
        self.assertEqual(records["water"]["count"], read("water")["cells"])
        self.assertEqual(records["motif-extra"]["count"],
                         sum(s["valid"] > 0 for s in read("motif-extra")["strips"]))
