"""Integration, sealed report receipts and advisory scheduling."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

from tools import predict as p, predict_plan as plan, survey, visual_priority as priority


class PredictTest(unittest.TestCase):
    def test_schedule(self):
        rows = [dict(job=str(i), sector=i%4, samples=72, coast=.4, dry=.3,
                     centreDeg=[0., i/10.], legacyOverlap=False) for i in range(40)]
        capacity = dict.fromkeys(range(4), 10)
        def run(items, n, points, offset=0):
            return priority.planet_rank(items, capacity, {}, n, offset, points)
        ref = {'known': [0, 0]}
        for offset in range(10):
            picks = run(rows, 10, ref, offset)
            self.assertEqual(Counter(item['group'] for item in picks), Counter(plan.CYCLE))
            self.assertEqual(picks[:3], run(rows[::-1], 3, ref, offset))
        self.assertEqual(len({r['job'] for r in run(rows, 40, ref)}), 40)
        empty = [dict(r, coast=0., dry=0., legacyOverlap=True) for r in rows]
        self.assertEqual({r['group'] for r in run(empty, 40, {})}, {'world'})
        self.assertEqual(run(rows, 1, ref, 3)[0]['reference'], 'known')
        self.assertAlmostEqual(plan.distance((0,179), (0,-179)), 211.22, delta=.1)
        self.assertEqual(run(rows, 1, {'far': [45, 70]}, 3)[0]['group'], 'world')

    def test_exclusion_and_handoff(self):
        done = survey.batches(survey.products()[0])
        keys = list(survey.next_jobs(done, 2, 5))
        with patch.object(priority, 'leases', return_value={keys[0]}), patch.object(
                survey, 'reserve', side_effect=AssertionError):
            data = priority.recommend(10, 2, 5, [keys[1]], predict=True)
            if data['action'] == 'recommend':
                self.assertTrue(all(r['job'] in keys[2:] for r in data['picks']))
                self.assertIn('--slot 2 --workers 5', data['run'])
                self.assertFalse(data['reserved'])
            with patch.object(survey, 'queue', return_value=iter(['legacy'])):
                self.assertEqual(priority.recommend(predict=True)['action'], 'resume')

    def test_seal_before_standalone_prediction(self):
        with patch.object(p.visual, 'validate', side_effect=ValueError('missing seal')), \
                patch.object(p, 'report', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'missing seal'):
                p.run('legacy', pilot=True)

    def test_immutable_records(self):
        for job in (p.PILOT, 'B161-232'):
            doc = p.read(p.path(job, p.method()))
            self.assertEqual(doc['method'], p.method())
            self.assertEqual(doc['addedAreaKm2'], 0)
            self.assertEqual(p.identity(doc['views']), doc['digest'])
            self.assertEqual(doc['summary'], p.summary(doc['views']))
            source = 'legacy' if job == p.PILOT else job
            records = p.read(p.review.path_for(source, p.review.method()))
            self.assertEqual(doc['source'], records['payload_sha256'])
            tiles = {r['id']:r for r in records['records']}
            for v in doc['views']:
                r = tiles[v['id']]
                self.assertEqual(v['sha256'], r['sha256'][v['look']])
                self.assertNotIn(v['id'], v['comparison']['panel'])
                for pol in p.POLARITIES:
                    self.assertEqual(len(v['lattice'][pol]['examples']),len(v['opposite'][pol]))
                    for example in v['lattice'][pol]['examples']:
                        self.assertEqual(example['matches'], sum(example['rows']))
        self.assertEqual(json.loads(json.dumps(doc)), doc)

    def test_no_shared_controls(self):
        def tile(name, x, look='Left'):
            return dict(id=name, window=[x,0,100,100], look=look,
                        terrain=dict(schema=p.terrain.SCHEMA, digest=name, background=None, metrics={}))
        cases = [tile('A',0), tile('B',90), tile('C',100), tile('D',110), tile('E',200,'Right')]
        p.controls(cases)
        self.assertEqual(cases[0]['comparison']['panel'], ['C'])
        self.assertFalse(cases[4]['comparison']['panel'])
