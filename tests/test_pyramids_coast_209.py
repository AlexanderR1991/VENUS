"""B209-104. A textured streak is not a gap, and a repeated crop is not a second look."""
import json
from pathlib import Path
import unittest

from tools import focus_overlap

ROOT = Path(__file__).resolve().parents[1]
JOB = 'B209-104'


def record(suffix):
    path = ROOT/'research/survey'/f'{JOB}-{suffix}.json'
    return json.loads(path.read_text(encoding='utf-8'))


class CoastStrip(unittest.TestCase):
    def test_marks_and_coverage(self):
        marks, stereo = record('marks'), record('coverage')
        self.assertEqual(marks['primary'], stereo['reading'])
        self.assertEqual(marks['source'], stereo['source'])
        self.assertEqual(marks['strongest']['window'], 'V209-106')
        self.assertEqual(marks['strongest']['refineBest']['score'], .6)
        self.assertEqual(len(marks['records']), 8)
        self.assertEqual(len(marks['summary']['missingMaximum']), 2)
        self.assertEqual(len(marks['summary']['missingOpposite']), 6)
        for row, check in zip(marks['records'], stereo['checks'], strict=True):
            self.assertEqual(row['code'], check['code'])
            self.assertEqual(row['look'], 'Left')
            self.assertTrue(row['mark']['centreValid'])
            self.assertEqual(row['refineBest'], check['pose'])
            self.assertEqual(len(row['controls']), 8)
            self.assertEqual(check['valid65'][0], 65**2)
            if check['valid65'][1] < 65**2:
                self.assertIsNone(check['comparison']['opposite'])
            if check['pose'] is None:
                self.assertIsNone(check['stereo'])
            else:
                self.assertIsNone(check['pose']['opposite'])

    def test_shared_field_not_shared_detail(self):
        focus_overlap.check(JOB)
        focus = record('focus')
        self.assertEqual((focus['summary']['boards'],focus['summary']['distinct']), (20,19))
        repeated, = (r for r in focus['records'] if len(r['fields'])>1)
        self.assertEqual(repeated['window'], 'V209-107')
        self.assertEqual({f[0] for f in repeated['fields']}, {'unusual','baseline'})
        transfers = record('cross')
        self.assertEqual(len(transfers['pairs']), 8)
        self.assertFalse(any(r['detailPixels'] for r in transfers['pairs']))
        pair, = (r for r in transfers['pairs'] if r['fieldPixels'])
        self.assertEqual(pair['window'], 'V209-111')
        self.assertEqual(pair['fieldPixels'], 384**2//2)
        self.assertEqual([pair[k]['both']['joint'] for k in ('aInB','bInA')], [0,4])
        self.assertFalse(pair['bInA']['both']['alternate'])
        for mode, best in [('anglesOnly',1),('distancesOnly',0),('both',4)]:
            actual = sorted(r[k][mode]['joint'] for r in transfers['pairs'] for k in ('aInB','bInA'))
            self.assertEqual(actual,[0]*15+[best])

    def test_streak_in_data(self):
        experiment = record('controls')
        self.assertEqual(len(experiment['rows']),12)
        streak, = (r for r in experiment['rows'] if r['window']=='V209-111' and r['field']==[384,192])
        self.assertEqual(streak['centre']['origin'],[696,432])
        self.assertEqual(streak['centre']['pixels'],2304)
        self.assertGreater(streak['centre']['min'],0)
        controls = [c for c in streak['controls'] if c]
        self.assertEqual(len(controls),5)
        self.assertEqual(streak['baseline'],{'joint':9,'full':True,'alternate':True})
        mark, = (r for r in record('coverage')['checks'] if r['code']=='8015a23c')
        self.assertEqual(mark['pixel'],[717,454])
        for x,y in [streak['centre']['origin']] + [c['origin'] for c in controls]:
            self.assertIn(x-717+150, (81,129))
            self.assertIn(y-454+150, (80,128,176))
        self.assertEqual(streak['centre']['filtered']['joint'],8)
        self.assertGreater(streak['centre']['meanJump'],max(c['meanJump'] for c in controls))
        self.assertEqual(sorted(c['filtered']['joint'] for c in controls),[8,8,9,9,9])
        all_controls = [c for row in experiment['rows'] for c in row['controls'] if c]
        self.assertEqual(len(all_controls),63)
        self.assertEqual(sum(c['filtered']['joint']<9 for c in all_controls),3)
