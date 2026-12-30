"""B205-232: keep absent looks, identical patches and failed transfers distinct."""
import base64
import hashlib
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from tools import focus_overlap

ROOT = Path(__file__).resolve().parents[1]
JOB = 'B205-232'


def record(suffix):
    return json.loads((ROOT / 'research/survey' / (JOB + '-' + suffix + '.json')).read_text(encoding='utf-8'))


class ControlArea(unittest.TestCase):
    def test_primary_marks(self):
        comparison = record('marks')
        rows = comparison['records']
        self.assertEqual(len(rows),16)
        self.assertEqual(len({r['code'] for r in rows}),16)
        self.assertEqual(comparison['strongest']['refineBest']['opposite'],0)
        self.assertEqual(comparison['strongest']['window'],'V205-232')
        for row in rows:
            expected = {(x,y) for x in (-2,0,2) for y in (-2,0,2) if x or y}
            self.assertEqual({tuple(t['offsetKm']) for t in row['controls']},expected)
            for test in [row['mark'], *row['controls']]:
                self.assertIs(test['centreValid'],True)
                if row['refineBest'] is None:
                    self.assertEqual((row['window'],row['look']),('V205-235','Right'))
                    self.assertIsNone(test['within1km'])
                else:
                    self.assertGreater(test['distanceKm'],1)
                    self.assertIs(test['within1km'],False)

    def test_missing_stereo(self):
        stereo = record('coverage')
        self.assertEqual(stereo['mesh']['rightStereoLeftValid300'],[90000,25218,0])
        self.assertIsNone(stereo['mesh']['fixed']['opposite'])
        self.assertEqual(len(stereo['checks']),4)
        self.assertTrue(all(c['pose']['opposite'] is None and c['stereo']['central'] is None
                            for c in stereo['checks']))

    def test_context_transfer(self):
        focus_overlap.check(JOB)
        cross = record('cross')
        self.assertEqual(len(cross['pairs']),14)
        self.assertEqual(sum(r['hits'] for r in cross['coverage']),18)
        repeated, = [r for r in cross['pairs'] if r['detailPixels']==48**2]
        self.assertEqual(repeated['fieldPixels'],384**2//4)
        self.assertEqual(repeated['a']['patch'],repeated['b']['patch'])
        self.assertEqual(repeated['a']['patch'],[432,336])
        self.assertEqual([repeated[k]['joint'] for k in ('aInB','bInA')],[0,0])
        self.assertEqual(sorted(r[k]['joint'] for r in cross['pairs'] for k in ('aInB','bInA')),
                         [0]*27+[1])
        tree = ET.parse(ROOT / 'site/media/radar/B205-232-fields.svg')
        boards = tree.findall('.//{http://www.w3.org/2000/svg}image')
        self.assertEqual(len(boards),2)
        for img in boards:
            raw = base64.b64decode(img.attrib['href'].split(',')[1],validate=True)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),img.attrib['data-sha256'])
            self.assertEqual(int.from_bytes(raw[16:20],'big'),768)
            self.assertEqual(int.from_bytes(raw[20:24],'big'),384)
