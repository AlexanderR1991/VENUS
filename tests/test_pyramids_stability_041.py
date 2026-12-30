"""Registered B137-040 observations. No network or local FMAP cache required."""
import base64
import hashlib
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
JOB = 'B137-040'


def result(kind):
    return json.loads((ROOT / f'research/survey/{JOB}-{kind}.json').read_bytes())


class Test137040(unittest.TestCase):
    def test_isolated_variant(self):
        scale = result('scale')
        rows = scale['trials']
        self.assertEqual(len(rows), 81)
        self.assertEqual(scale['required'], [3, 2])
        self.assertEqual(scale['threshold'], .65)
        high, = [r for r in rows if r[4] >= scale['threshold']]
        self.assertEqual(high, result('refine')['strongest']['selected'])
        self.assertEqual(round(high[4], 5), .65344)
        north, = [r for r in rows if r[0] == high[0] and r[1] == 390.5 and r[2:4] == high[2:4]]
        self.assertAlmostEqual((high[1]-north[1])*75, 69)
        self.assertAlmostEqual(north[4], .60)
        self.assertEqual(sum(r['stable'] for r in scale['checks']), 0)
        self.assertTrue(all(r['valid'] == 0 for r in result('stereo')['records']))
        svg = ElementTree.parse(ROOT / 'site/media/radar/B137-040-041.svg')
        img, = svg.findall('.//{http://www.w3.org/2000/svg}image')
        data = img.attrib['{http://www.w3.org/1999/xlink}href'].split(',')[1]
        self.assertEqual(hashlib.sha256(base64.b64decode(data)).hexdigest(),
                         '991aa3d612eb3b371ab73fb2cbc7a66edd4cc8d48fd29188240058addacd960d')

    def test_matrix_controls(self):
        matrix = json.loads((ROOT / f'research/review/runs/matrix/{JOB}.json').read_bytes())
        self.assertEqual(len(matrix['views']), 8)
        self.assertFalse(any(v['squares'] for v in matrix['views']))
        rows = [(v['window'], a['start'], a['step']) for v in matrix['views'] for a in v['anchors']
                if a['near']['raw'] == a['near']['gauss'] == 4 and
                any(s is not None and min(s) >= 2 for s in a['sides'])]
        trials = result('parallel')['tests']
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows, [(t['window'], t['start'], t['step']) for t in trials])
        for t in trials:
            self.assertIsNone(t['checks']['Right'])
            mid = t['checks']['Left'][2]
            self.assertTrue(all(mid[k][1:5] == '1111' for k in ('raw', 'mean3', 'gauss')))
        below = trials[0]['checks']['Left'][3]
        self.assertEqual(below['mean3'][1:5], '1111')
        self.assertEqual(below['raw'][1:5].count('1'), 2)

    def test_overlapping_fields_and_separate_marks(self):
        cross = result('cross')['pairs']
        self.assertEqual(len(cross), 11)
        pair, = [p for p in cross if p['aInB']['both']['joint'] == 9]
        self.assertEqual((pair['window'], pair['fieldFraction'], pair['detailPixels']),
                         ('V137-042', .5, 0))
        self.assertEqual(pair['bInA']['both']['joint'], 5)
        self.assertEqual(result('focus')['summary']['distinct'], 15)
        marks = result('readings')['records']
        self.assertEqual(len(marks), 8)
        self.assertFalse(any(r['overlap65']['validPx'] for r in marks.values()))
        self.assertTrue(all(not m['valid'] for m in marks['69d33685']['marks'].values()))
