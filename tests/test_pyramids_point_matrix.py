"""Image-level priority and an exploratory point search are separate decisions."""
from copy import deepcopy
import unittest

import numpy as np
from scipy.ndimage import gaussian_filter

from tools import atlas_priority as priority
from tools.point_matrix import scan, starts
from tools.survey_grid import ROOT, digest, read


def scene(template):
    z = np.zeros((96, 96))
    for x, y in template:
        z[y, x] = 100
    return 100 + gaussian_filter(z, .9)


class TestPointMatrix(unittest.TestCase):
    def test_square_with_no_fourth_row_and_diagonal_rotation(self):
        for dx, dy in [(6, 0), (4, 4)]:
            p = [(44+i*dx-j*dy, 40+i*dy+j*dx) for i in range(3) for j in range(3)]
            result = scan(scene(p))
            self.assertIn(dict(start=[44, 40], step=[dx, dy]), result['squares'])
            self.assertFalse(scan(scene(p[:-1]))['squares'])

    def test_column_is_not_a_square_and_gap_excludes_support(self):
        z = scene([(39, 38+i*6) for i in range(4)])
        r = scan(z)
        self.assertFalse(r['squares'])
        self.assertTrue(any(x['start']==[39,38] and x['step']==[0,6] for x in r['anchors']))
        z[49,39] = np.nan
        self.assertFalse(scan(z)['anchors'])
        self.assertEqual(scan(np.full_like(z, np.nan))['eligibleCentres'], 0)
        self.assertFalse(scan(np.broadcast_to(np.arange(96.)%6, z.shape))['anchors'])

    def test_no_wrap(self):
        mask = np.zeros((8, 20), bool)
        mask[0, [0,5,10,19]] = True
        self.assertFalse(starts(mask, 5, 0, 4).size)
        self.assertFalse(starts(mask, -5, 0, 4).size)

    def test_dedicated_review_keeps_the_negative_result(self):
        key = 'visual:27d6549e'
        p = read(priority.OUTPUT)['records'][key]
        self.assertEqual(p['grade'], 'blue')
        self.assertEqual(p['automaticGrade'], 'green')
        self.assertEqual(priority.grade(p['evidence'], **p['rules']), 'green')
        self.assertEqual(p['evidence']['reverse'], 'missing')
        self.assertEqual(p['evidence']['geology'], 'against')
        self.assertEqual(len(p['targeted']['points']), 9)
        self.assertTrue((ROOT/p['targeted']['source']).is_file())
        images = read(priority.ATLAS/'gallery.json')['rows']
        item, = [r for r in images if r['id']==p['targeted']['sha256'][:16]]
        self.assertEqual((item['grade'], item['atlas']), ('blue', key))
        case = read(priority.REVIEW/'targeted.json')[key]
        view = {case['window']: {'views': {case['look']: {'sha256':case['sha256']}}}}
        records = {key:dict(deepcopy(p), grade=p['automaticGrade'])}
        for change in (dict(look='Right'), dict(sha256='0'*64), dict(input='0'*64),
                       dict(grade='violet'), dict(automaticGrade='white')):
            with self.assertRaises(ValueError):
                priority.targeted_review(records, {key:dict(case, **change)}, view)

    def test_matrix_controls_use_the_same_method_without_new_area(self):
        method = digest((ROOT/'tools/point_matrix.py').read_bytes().replace(b'\r\n', b'\n'))
        for job, total, repeated, partial in [('B194-104', 60, 14, 3), ('B195-104', 65, 12, 0),
                                              ('B180-048', 36, 8, 1)]:
            with self.subTest(job=job):
                record = read(priority.REVIEW/'runs/matrix'/f'{job}.json')
                source = read(priority.REVIEW/'runs'/f'{job}-3361b4008074b2fa.json')
                self.assertEqual(record['source'], source['payload_sha256'])
                self.assertEqual(record['method'], method)
                self.assertEqual(record['addedAreaKm2'], 0)
                self.assertEqual(len(record['views']), 8)
                self.assertFalse(any(v['squares'] for v in record['views']))
                anchors = [a for v in record['views'] for a in v['anchors']]
                near = [a for a in anchors if a['near']['raw'] == a['near']['gauss'] == 4]
                pairs = [a for a in near if any(s and min(s) >= 2 for s in a['sides'])]
                self.assertEqual((len(anchors), len(near), len(pairs)), (total, repeated, partial))

    def test_reference_is_a_partial_array(self):
        record = read(priority.REVIEW/'runs/matrix/B194-104.json')
        self.assertEqual(record['method'], digest((ROOT/'tools/point_matrix.py').read_bytes().replace(b'\r\n', b'\n')))
        ref, = [v for v in record['views'] if v['window']=='V194-106']
        target, = [z for z in ref['anchors'] if z['start']==[657,581] and z['step']==[0,6]]
        self.assertEqual(target['near'], dict(raw=4, mean3=4, gauss=4))
        self.assertEqual(target['sides'][1], [2,2])
        self.assertFalse(ref['squares'])
        self.assertEqual(record['addedAreaKm2'], 0)
