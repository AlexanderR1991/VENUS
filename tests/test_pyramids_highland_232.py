"""Reconcile the archived B161-232 checks without downloading FMAP strips."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JOB = 'B161-232'


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def evidence(key):
    return read(f'research/survey/{JOB}-{key}.json')


class HighlandTests(unittest.TestCase):
    def test_distinct_looks_and_missing_areas(self):
        rows = read(f'research/review/runs/{JOB}-3361b4008074b2fa.json')['records']
        self.assertEqual(len(rows),8)
        self.assertEqual(len({h for r in rows for h in r['sha256'].values()}),16)
        self.assertEqual(sum(r['views']['Right']['valid'] for r in rows),9437184)
        self.assertEqual(sum(r['views']['Left']['valid'] for r in rows),8609456)
        trials = [v['shapes'] for r in rows for v in r['views'].values()]
        self.assertEqual(sum(s['pairedTests'] for s in trials),89211)
        self.assertEqual(max(s['bestPair']['score'] for s in trials),.49124)
        self.assertEqual(sum(s['pairPass'] for s in trials),0)
        self.assertEqual(sum(s['standardHits'] for s in trials),1)
        self.assertEqual(sum(s['refineHits'] for s in trials),3)

    def test_different_fields_same_detail(self):
        cross = evidence('cross')
        self.assertEqual(len(cross['pairs']),8)
        pair, = [p for p in cross['pairs'] if p['detailPixels']]
        self.assertEqual(pair['a']['patch'],pair['b']['patch'])
        self.assertEqual(pair['fieldPixels'],384**2//2)
        forward = pair['bInA']
        self.assertEqual(forward['deltaPx'],[5,8])
        for key in ('anglesOnly','distancesOnly','mirror'):
            self.assertEqual(forward[key],dict(joint=9,full=True,alternate=True))
        self.assertEqual(forward['both']['joint'],0)
        self.assertIsNone(pair['aInB']['mirror'])
        self.assertEqual(pair['aInB']['mirrorPx'],[73,87])

    def test_unrounded_maxima(self):
        data = evidence('refine')['records']
        self.assertEqual(sum(r['tested'] for r in data),196101)
        self.assertEqual(sum(r['exact']['count']>1 for r in data),5)
        for row in data:
            self.assertTrue(row['selectedIsExact'])
            self.assertEqual(row['exact'],row['rounded'])

    def test_crop_sensitivity(self):
        data = evidence('transfer')
        self.assertEqual(len(data['records']),81)
        self.assertEqual({(r['rightPx'],r['upPx']) for r in data['records']},
                         {(x,y) for x in range(0,193,24) for y in range(0,193,24)})
        self.assertEqual([(r['rightPx'],r['upPx']) for r in data['records'] if r['both']],[(0,0)])
        self.assertEqual(data['addedAreaKm2'],0)

    def test_two_readings_same_terrain(self):
        reading = evidence('readings')
        self.assertEqual(len(reading['records']),16)
        self.assertEqual(reading['summary']['all']['original']['within1km'],0)
        self.assertEqual(reading['summary']['all']['controls']['measured'],256)
        row = reading['records']['45b4e4e4']
        a, b = [row['marks'][k] for k in ('first','second')]
        self.assertNotEqual(a['status'],b['status'])
        self.assertEqual(row['overlap65']['validPx'],3717)
        for rec in reading['records'].values():
            a,b = [rec['marks'][k] for k in ('first','second')]
            shared = max(0,65-abs(a['x']-b['x']))*max(0,65-abs(a['y']-b['y']))
            self.assertEqual(shared,rec['overlap65']['geometricPx'])
            self.assertLessEqual(rec['overlap65']['validPx'],shared)

    def test_same_stereo_poses(self):
        data = read(f'research/survey/{JOB}/fixed-stereo.json')
        positions = evidence('controls')['records']
        self.assertEqual(set(positions),set(data['results']))
        self.assertEqual(data['sha256'],evidence('stereo-fields')['sha256'])
        for key,row in data['results'].items():
            self.assertEqual(row['pose'],positions[key]['pose'])
            self.assertEqual(row['origin'],positions[key]['origin'])
            self.assertEqual(row['stereo']['passed'],0)
            self.assertIsNotNone(row['stereo']['central'])
        self.assertIsNone(data['fields'][0]['stereo'])
        self.assertEqual(data['fields'][1]['stereo']['joint'],0)
