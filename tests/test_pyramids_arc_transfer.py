"""Offline checks for the preselected B078-232 controls."""
from collections import Counter
import runpy
import unittest

import numpy as np

from tools import survey_grid as grid


class ArcTransfer(unittest.TestCase):
    def test_require_all_controls_and_a_strict_win(self):
        compare = runpy.run_path(str(grid.SURVEY/'B078-232-offsets.py'))['compare']
        mark = dict(points=[[48, 48], [48, 70], [70, 48], [70, 70]], open='right')
        prediction = dict(dx=0, dy=0, coherent=True,
                          controls=[dict(dx=i, dy=j) for i in (-32, 0, 32)
                                    for j in (-32, 0, 32) if i or j])
        left = np.zeros((128, 128))
        for x, y in mark['points'][:3]:
            left[y-3:y+4, x-3:x+4] = 4
        other = left.copy()

        def verdict():
            return compare(left, other, (0, 0), mark, prediction)['outcome']

        self.assertEqual(verdict(), 'pass')
        prediction['coherent'] = False
        self.assertEqual(verdict(), 'fail')
        prediction['coherent'] = True
        other += np.roll(left, (32, 32), axis=(0, 1))
        self.assertEqual(verdict(), 'fail')
        other[80, 80] = np.nan
        self.assertEqual(verdict(), 'missing')

    def test_marks_images_and_contrast(self):
        plan = grid.read(grid.SURVEY/'B078-232-arcs.json')
        proof = grid.read(grid.SURVEY/'B078-232-offsets.json')
        self.assertEqual(proof['plan'], grid.identity(plan))
        self.assertEqual(proof['addedAreaKm2'], 0)
        self.assertEqual(proof['stereo'], grid.read(grid.SURVEY/'B078-232-stereo.json')['sha256'])
        records = proof['records']
        self.assertEqual(records.keys(), plan['marks'].keys() | plan['excluded'].keys())
        outcomes = {}
        for code, r in records.items():
            self.assertTrue((grid.ROOT/'site'/r['image']).is_file())
            if code in plan['excluded']:
                self.assertNotIn('arc', r)
                continue
            arc = r['arc']
            outcomes[r['window']] = arc['outcome']
            for patch in [arc['left'], arc['fixed'], arc['predicted'], *arc['controls']]:
                if patch:
                    means = patch['means']
                    self.assertEqual(patch['minimum'], round(min(means[:3])-means[3], 4))
            if r['prediction']:
                self.assertEqual(len(arc['controls']), 8)
                win = (r['prediction']['coherent'] and arc['left']['minimum'] > 0 and
                       arc['predicted']['minimum'] > max([0]+[v['minimum'] for v in arc['controls']]))
                self.assertEqual(arc['outcome'], 'pass' if win else 'fail')
            else:
                self.assertEqual(arc['outcome'], 'missing')
        self.assertEqual(outcomes, {'V078-232':'missing', 'V078-234':'pass',
                                    'V078-238':'fail', 'V078-239':'missing'})

    def test_frozen_and_local_are_separate(self):
        proof = grid.read(grid.SURVEY/'B078-232-transfer.json')
        fixed = proof['frozen']
        values = [r['views']['Left'][fixed['template']['id']]['joint'] for r in fixed['records']]
        self.assertEqual(Counter(values), {0:60, 1:3, 2:1})
        self.assertTrue(all(r['views']['Right'] is None for r in fixed['records']))
        self.assertEqual(proof['stable'], 0)
        self.assertEqual([r['field'] for r in proof['pairs']], ['A3', 'A4'])
        for pair in proof['pairs']:
            ref, minus, plus = pair['trials']
            self.assertEqual(ref['joint'], 9)
            self.assertFalse(pair['stable'])
            for t, delta in [(minus, -3), (plus, 3)]:
                self.assertEqual(t['km'], ref['km'])
                self.assertEqual(t['angles'], [ref['angles'][0], (ref['angles'][1]+delta) % 180])
                self.assertLess(t['joint'], 9)
