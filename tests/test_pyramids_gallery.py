"""One catalogue entry per reviewed radar look, independent of atlas priority."""
from collections import Counter
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from tools import image_catalogue as gallery
from tools.atlas_priority import ATLAS, REVIEW, ROOT, fingerprint, read


class GalleryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = read(ATLAS/'context.json')
        cls.priorities = read(ATLAS/'priorities.json')
        cls.visual = read(REVIEW/'visual.json')
        cls.manifest = read(gallery.OUTPUT)
        cls.receipt = read(gallery.INDEX)
        cls.rows = cls.manifest['rows']

    def test_returning_lower_job_is_newest_and_replays_keep_their_place(self):
        lower, middle, higher = [f'job-{n:03}' for n in (1, 2, 3)]
        old = gallery.chronology({}, [middle, higher])
        arrived = gallery.chronology(dict(oldestFirst=old), [lower, middle, higher])
        self.assertEqual(arrived, [middle, higher, lower])
        self.assertEqual(gallery.chronology(dict(oldestFirst=arrived), [higher, lower, middle]), arrived)
        for past, current in ((old, [lower, lower]), ([middle, middle], [lower])):
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                gallery.chronology(dict(oldestFirst=past), current)

    def test_signed_batches_newest_first_and_quiet_views_included(self):
        sources = {r['job']: r['source'] for r in self.visual['runs']}
        order = [j for j in reversed(self.receipt['oldestFirst']) if j in sources]
        self.assertCountEqual(order, sources.keys())
        self.assertEqual([b['job'] for b in self.manifest['batches']], order)
        self.assertEqual([r['job'] for r in self.rows],
                         [b['job'] for b in self.manifest['batches'] for _ in range(b['views'])])
        expected = {}
        for batch in self.manifest['batches']:
            job = batch['job']
            self.assertEqual(batch['source'], sources[job])
            records = read(ROOT/sources[job])['records']
            views = [(r['id'], side, v) for r in records for side, v in r['views'].items()]
            self.assertEqual(batch['windows'], len(records))
            self.assertEqual(batch['views'], len(views))
            self.assertEqual(batch['alerts'], sum('followUp' in v and v['check']['centreValid']
                                                  for _, _, v in views))
            for win, side, v in views:
                expected[job, win, side] = v

        self.assertCountEqual(((r['job'], r['window'], r['side']) for r in self.rows), expected.keys())
        self.assertEqual(len(self.rows), self.visual['summary']['views'])
        self.assertEqual(len({r['id'] for r in self.rows}), len(self.rows))
        alerts = {p['id']: p for p in self.visual['alerts']}
        self.assertCountEqual([r['id'][:8] for r in self.rows if 'detail' in r], alerts.keys())
        hashes = {}
        for r in self.rows:
            v = expected[r['job'], r['window'], r['side']]
            sha, note = v['sha256'], v['observation']
            self.assertEqual(r['id'], sha[:16])
            self.assertEqual(r['image'], f'media/radar/views/{sha[:16]}.svg')
            hashes[sha] = sha256((ROOT/'site'/r['image']).read_bytes()).hexdigest()
            self.assertEqual(r['note'], note['note'])
            if note['status'] == 'alarm' and v['check']['centreValid']:
                alert = alerts[sha[:8]]
                self.assertEqual((r['window'], r['side']), (alert['window'], alert['look']))
                self.assertIn('visual:'+alert['id'], r['keys'])
                self.assertEqual(r['point'], [note['x'], note['y']])
                self.assertEqual(r['detail'], alert['image'])
                self.assertTrue((ROOT/'site'/r['detail']).is_file())
            else:
                self.assertNotIn('detail', r)
                self.assertNotIn('point', r)
        self.assertEqual(self.receipt['previewHashes'], fingerprint(hashes))

    def test_priority_uses_only_same_side_even_with_a_window_link(self):
        records = self.priorities['records']
        self.assertEqual(self.manifest['scale'], self.priorities['scale'])
        scale = [item['key'] for item in self.priorities['scale']]
        sides = {kind+':'+p['id']: p['look'] for kind in ('pyramid', 'visual', 'finding')
                 for p in self.context[kind]}
        self.assertCountEqual([k for r in self.rows for k in r['keys']], records.keys())
        for row in self.rows:
            keys = row['keys']
            for k in keys:
                self.assertEqual(records[k]['window'], row['window'])
                self.assertEqual(sides.get(k, 'Left'), row['side'])
            if keys:
                best = min((records[k]['grade'] for k in keys), key=scale.index)
                self.assertEqual(row['grade'], best)
                self.assertEqual(row['atlas'], keys[0])
                self.assertEqual(records[row['atlas']]['grade'], best)
            else:
                self.assertIsNone(row['grade'])
                if row['atlas'] is not None:
                    self.assertEqual(records[row['atlas']]['window'], row['window'])
                    self.assertNotEqual(sides.get(row['atlas'], 'Left'), row['side'])
        self.assertEqual(self.manifest['counts'], Counter(r['grade'] or 'unrated' for r in self.rows))

    def test_current_catalogue_is_reproducible_without_new_area(self):
        output = gallery.files(self.context, self.priorities, write=False)
        for path in (gallery.OUTPUT, gallery.INDEX):
            self.assertEqual(json.loads(output[path]), read(path))
        self.assertEqual(self.receipt['views'], len(self.rows))
        self.assertEqual(self.receipt['addedAreaKm2'], 0)
        self.assertEqual(self.receipt['gallery'], fingerprint(self.manifest))
        self.assertEqual(self.receipt['priorities'], fingerprint(self.priorities))

    def test_second_reading_is_bound_to_the_same_pixels(self):
        batch = self.manifest['batches'][0]
        job = batch['job']
        evidence = read(ROOT/batch['source'])
        numeric = next(r for r in read(REVIEW/'status.json')['runs'] if r['job']==job)
        measurements = read(ROOT/numeric['source'])
        cells = {c['id']:c for c in map(json.loads,(ROOT/'research/survey/windows.jsonl').read_text().splitlines())}
        with patch.object(gallery, 'read', return_value=evidence), \
                patch('pathlib.Path.is_file',return_value=True):
            extra = gallery.second_reading(measurements, cells, evidence['method'])
            self.assertEqual(len(extra), batch['views'])
            self.assertEqual(sum('point' in v for v in extra.values()), batch['alerts'])
            for rec in evidence['records']:
                for v in rec['views'].values():
                    self.assertEqual(extra[v['sha256']]['note'], v['observation']['note'])
                    self.assertNotIn('grade', extra[v['sha256']])
                    self.assertEqual('point' in extra[v['sha256']],
                                     v['observation']['status'] == 'alarm' and v['check']['centreValid'])
            evidence['surveyDigest'] = 'mismatched'
            with self.assertRaisesRegex(ValueError, 'provenance'):
                gallery.second_reading(measurements, cells, evidence['method'])

    def test_stale_review_and_swapped_look_are_rejected(self):
        source = next(ROOT/b['source'] for b in self.manifest['batches'] if b['views'])
        for issue in ('stale', 'swapped'):
            doc = read(source)
            if issue == 'stale':
                doc['surveyDigest'] = 'outdated'
            else:
                view = next(v for r in doc['records'] for v in r['views'].values())
                view['sha256'] = 'f'*64
            with patch.object(gallery, 'read', side_effect=lambda p: doc if p == source else read(p)):
                with self.assertRaisesRegex(ValueError, 'Stale gallery inputs|Mismatched look'):
                    gallery.files(self.context, self.priorities)
