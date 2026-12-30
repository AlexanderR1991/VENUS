"""One reading per distinct square, even if a different field selected it."""
import json
import runpy
import numpy as np
from collections import Counter
from pathlib import Path
import unittest


class Details016Test(unittest.TestCase):
    def test_exact_crops_and_provenance(self):
        notes = json.loads(Path("research/review/runs/details/B079-016.json").read_bytes())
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
        self.assertEqual((actual.total(), len(keys)), (17, 16))

    def test_fixed_steps_and_no_inflation(self):
        module = runpy.run_path('research/survey/B079-016-neighbours.py')
        results = json.loads(Path('research/survey/B079-016-neighbours.json').read_bytes())
        templates, groups = module['design']()
        self.assertEqual(len(templates), 16)
        self.assertEqual(len(groups), 4)
        self.assertEqual(templates, results['templates'])
        self.assertEqual(groups, results['neighbours'])
        for key, neighbours in groups.items():
            a,b = map(int,key.split('-'))
            self.assertEqual(set(neighbours), {f'{a+1}-{b}', f'{a-1}-{b}', f'{a}-{b+1}', f'{a}-{b-1}'})
        self.assertEqual(results['addedAreaKm2'], 0)
        self.assertEqual(len(results['fields']), 64)
        self.assertEqual(results['contrasts'],module['contrasts'](results['fields'], groups))
        for key, stats in results['summary'].items():
            self.assertEqual(stats, module['sc'].summarise(results['fields'], key))
            self.assertEqual((stats['validViews'],stats['missingViews']), (64,64))
        self.assertEqual(results['references'], module['references']())
        self.assertEqual(results['plan'], module['g'].digest(module['PLAN'].read_bytes()))

    def test_partial_overlaps_and_touching_edges(self):
        coverage = runpy.run_path('research/survey/B079-016-neighbours.py')['coverage']
        entries = [dict(x=0,y=0,kind='offset',detail=dict(x=x,y=0,size=48)) for x in (0,0,24,48)]
        report = coverage(entries)
        self.assertEqual((report['boards'],report['unique']), (4,3))
        self.assertEqual(report['unionPixels'], 96*48)
        self.assertEqual([o['pixels'] for o in report['overlaps']], [24*48,24*48])

    def test_east_west_comparisons_and_missing_support(self):
        orientation = runpy.run_path('research/survey/B079-016-strip.py')['orientation']
        y,x = np.ogrid[-200:200, -1500:1500]
        stripes = np.repeat(np.cos(x/4), 400, axis=0)
        rings = np.cos(np.hypot(x+.5,y+.5)/4)
        for rec in orientation(stripes, (1500,200)):
            self.assertEqual(rec['horizontal'], 1)
            self.assertLess(rec['radial'], 1)
        for rec in orientation(rings, (1500,200)):
            self.assertGreater(rec['radial'], .999)
            self.assertLess(rec['horizontal'], rec['radial'])
        rings[100,200] = np.nan
        with self.assertRaises(ValueError):
            orientation(rings, (1500,200))

    def test_source_geometry(self):
        mod = runpy.run_path('research/survey/B079-016-strip.py')
        evidence = json.loads(Path('research/survey/B079-016-strip.json').read_bytes())
        self.assertEqual(evidence['addedAreaKm2'], 0)
        self.assertTrue(evidence['exploratory'])
        self.assertEqual(evidence['seams'], [768,2304])
        rows = [json.loads(x) for x in Path('research/survey/windows.jsonl').read_text().splitlines()]
        row, = (r for r in rows if r['id']=='V079-022')
        x, y = mod['projected'](row['boundsDeg'])
        cx, cy = evidence['reference']['xy']
        self.assertAlmostEqual(cx, x+768, places=4)
        self.assertAlmostEqual(cy, y, places=4)
        ax, ay = evidence['sight']['xy']
        self.assertAlmostEqual(np.hypot(ax-cx, ay-cy)*.075, evidence['sight']['distanceKm'], places=4)
        other = evidence['tiedRefinement']
        standard = json.loads(Path('research/survey/B079-016-refine.json').read_bytes())
        self.assertEqual((standard['id'], other['id']), ('V079-016','V079-022'))
        self.assertEqual(other['best']['score'], standard['best']['score'])
        self.assertEqual([s['step'] for s in evidence['streak020']], list(range(-3,4)))

    def test_exact_repeat_delta(self):
        verify = runpy.run_path("research/survey/B079-016-strip.py")["verify"]
        original = json.loads(Path("research/survey/B079-016-strip.json").read_bytes())
        repeat = json.loads(Path("research/survey/B079-016/strip-repeat.json").read_bytes())
        verify(original,repeat)
        repeat["tiedRefinement"]["trials"][0]["score"] += 1e-6
        with self.assertRaises(ValueError):
            verify(original,repeat)

    def test_comparison_uses_three_readings_of_the_same_images(self):
        import math
        from tools import survey_grid as g, visual_review as vr
        comparison = g.read(g.SURVEY/'B079-016-readings.json')
        self.assertEqual((comparison['addedAreaKm2'],comparison['stepKm']), (0,.075))
        readings = []
        for source in comparison['sources']:
            doc = g.read(g.ROOT/source['source'])
            self.assertEqual(source['digest'], g.identity(doc['records']))
            self.assertEqual(doc['job'], comparison['job'])
            readings.append({rec['id']:rec['views']['Left'] for rec in doc['records']})
        self.assertEqual(len(readings), 3)
        rows = {r['id']:r for r in map(json.loads,(g.SURVEY/'windows.jsonl').read_text().splitlines())}
        self.assertEqual([r['id'] for r in comparison['records']],list(readings[0]))
        for record in comparison['records']:
            key = record['id']
            views = [doc[key] for doc in readings]
            self.assertEqual(len({v['sha256'] for v in views}), 1)
            picks = [list(vr.coordinates(rows[key], v['observation'])[:2])
                     if v['observation']['status']=='alarm' else None for v in views]
            self.assertEqual(record['picks'],picks)
            distances = [round(math.dist(p,picks[2])*.075,5) if p and picks[2] else None for p in picks[:2]]
            self.assertEqual(record['distanceKmToThird'],distances)
