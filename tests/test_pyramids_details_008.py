"""One reading per distinct square, even if a different field selected it."""
import json
from collections import Counter
from pathlib import Path
import unittest


class DetailReadingTest(unittest.TestCase):
    def test_exact_crops_and_provenance(self):
        notes = json.loads(Path("research/review/runs/details/B079-008.json").read_bytes())
        proof = json.loads(Path(notes["source"]).read_bytes())
        self.assertEqual((notes["job"], notes["digest"]), (proof["job"], proof["digest"]))
        self.assertEqual(notes["addedAreaKm2"], 0)
        expected = Counter()
        for row in proof["records"]:
            for look, view in row["views"].items():
                for field in view["items"]:
                    d = field["detail"]
                    self.assertEqual(d["size"], 48)
                    self.assertIsNone(d["opposite"])
                    x, y = field["x"], field["y"]
                    expected[row["id"], look, x+d["x"]+24, y+d["y"]+24, field["kind"], x, y] += 1
        actual = Counter()
        keys = set()
        for note in notes["records"]:
            key = note["window"], note["look"], *note["focus"]
            self.assertNotIn(key, keys)
            keys.add(key)
            self.assertTrue(note["note"].strip() and note["fields"])
            for field in note["fields"]:
                actual[key + tuple(field)] += 1
        self.assertEqual(actual, expected)
        self.assertEqual((actual.total(), len(keys)), (24, 20))
