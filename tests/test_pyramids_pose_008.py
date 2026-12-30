"""Refinement selection and the 65-pixel StereoLook test are separate."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as g


class FixedPose(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refine = runpy.run_path(str(g.SURVEY/'B079-000-refine.py'))
        cls.offsets = runpy.run_path(str(g.SURVEY/'B079-008-offsets.py'))

    def test_select_ties_by_window_then_look(self):
        def view(value):
            return dict(shapes=dict(refineBest=dict(score=value) if value else None))

        select = self.refine['select']
        missing = dict(views=dict(Left=view(None), Right=None))
        paired = dict(views=dict(Left=view(.5), Right=view(.5)))
        reverse = dict(views=dict(Left=view(.4), Right=view(.5)))
        self.assertEqual(select([missing, reverse, paired])[:2], (1, 'Right'))
        self.assertEqual(select([paired, reverse])[:2], (0, 'Left'))
        with self.assertRaises(ValueError):
            select([missing])

    def test_missing_fixed_sample_keeps_its_own_controls(self):
        left = np.random.default_rng(8).standard_normal((300, 300)).astype('f')
        other = left.copy()
        other[118, 182] = np.nan
        probe = self.offsets['registration']['diagnostic'](left, other, 150, 150)
        fixed = probe['fixed']
        self.assertIsNone(fixed['opposite'])
        self.assertEqual(fixed['controls'], fixed['offsetOpposite'])
        self.assertEqual(len(fixed['controls']), 8)
        self.assertNotIn(None, fixed['controls'])
        self.assertIsNone(probe['prediction'])

    def test_registered_refinement_and_stereo_marks(self):
        job = 'B079-008'
        plan = g.digest((g.SURVEY/f'{job}-plan.md').read_bytes())
        pose = g.read(g.SURVEY/f'{job}-refine.json')
        stereo = g.read(g.SURVEY/f'{job}-stereo.json')
        offsets = g.read(g.SURVEY/f'{job}-offsets.json')
        for proof in (pose, offsets):
            self.assertEqual((proof['job'], proof['plan'], proof['addedAreaKm2']), (job, plan, 0))
        data = g.read(g.ROOT/pose['source'])
        i, look, best = self.refine['select'](data['records'])
        self.assertEqual((data['records'][i]['id'], look), (pose['id'], pose['look']))
        self.assertEqual(pose['controlSha256'], stereo['records'][i]['sha256'])
        self.assertEqual(len(pose['trials']), 81)
        self.assertEqual(len({(r['x'], r['y'], r['side_px'], r['deg']) for r in pose['trials']}), 81)
        self.assertEqual(pose['trials'][pose['bestIndex']]['score'], best['score'])
        self.assertEqual(sum(r['passed'] for r in pose['trials']), pose['best']['passed'])
        self.assertEqual(offsets['stereo'], stereo['sha256'])
        index = g.read(g.ROOT/'research/review/visual.json')
        marks = {r['id']: r for r in index['alerts'] if f'/{job}-' in r['source']}
        self.assertEqual(set(marks), set(offsets['records']))
        for key, row in offsets['records'].items():
            for field in ('window', 'look', 'x', 'y', 'lat', 'lon'):
                self.assertEqual(row[field], marks[key][field])
            self.assertEqual(len(row['fixed']['offsetOpposite']), 8)
            coverage = row['stereo65']
            self.assertEqual(coverage['valid'] + coverage['missing'], 65 * 65)
            if coverage['missing']:
                self.assertIsNone(row['fixed']['opposite'])
