"""B078-232. Check rounded stereo replay and the transfer independently of a download."""
import runpy
import unittest
from unittest.mock import patch

import numpy as np

from tools import pyramid_layers as layers, survey_stereo as stereo
from tools import survey_controls as controls, survey_grid as grid


class PosePrecision(unittest.TestCase):
    def setUp(self):
        self.left = np.random.default_rng(232).uniform(10, 160, (128, 128)).astype('f')
        self.p = (63.5, 65.5, 26, 57.25419, 'interior')
        with patch.object(layers, 'proposals', return_value=iter([self.p])):
            self.best = layers.pyramid_scan(self.left)[1]['best']

    def test_exact_geometry_requires_a_unique_original(self):
        self.assertEqual(self.best['deg'], 57.254)
        with patch.object(layers, 'proposals', return_value=iter([self.p])):
            exact = stereo.exact_pose(self.left, self.best)
        self.assertEqual(exact, dict(x=63.5, y=65.5, side_px=26, deg=self.p[3]))
        duplicate = (*self.p[:3], self.p[3]+1e-10, self.p[4])
        for choices in ([], [self.p, duplicate]):
            with patch.object(layers, 'proposals', return_value=iter(choices)):
                with self.assertRaises(ValueError):
                    stereo.exact_pose(self.left, self.best)

    def test_unchanged_scores_do_not_trigger_a_search(self):
        other = self.left[::-1].copy()
        pose = dict(self.best, deg=self.p[3])
        with patch.object(stereo, 'exact_pose', side_effect=AssertionError):
            pair = stereo.fixed_pose(self.left, other, pose)
        self.assertEqual(pair, dict(left=stereo.check(self.left, pose, 0),
                                    stereo=stereo.check(other, pose, 0)))

    def test_no_tolerance_for_changed_scores(self):
        changed = dict(self.best, score=self.best['score']+.01)
        with patch.object(layers, 'proposals', return_value=iter([self.p])):
            with self.assertRaises(ValueError):
                stereo.fixed_pose(self.left, self.left, changed)


class BatchEvidence(unittest.TestCase):
    def test_stereo_reproduces_left_before_comparing(self):
        survey = grid.read(grid.SURVEY/'runs/B078-232-8ebeed49bc341d49.json')
        proof = grid.read(grid.SURVEY/'B078-232-stereo.json')
        self.assertEqual(proof['survey'], survey['payload_sha256'])
        for record, item in zip(survey['records'], proof['records'], strict=True):
            best = record['standard']['Left']['counts']['pyramid']['best']
            self.assertEqual(item['pose'], best)
            self.assertEqual(item['left']['central'], best['score'])
            if 'replay' in item:
                replay = item['replay']
                self.assertNotEqual(replay['roundedLeft']['central'], best['score'])
                for k, v in replay['exactPose'].items():
                    self.assertEqual(round(v, 3) % 90 if k == 'deg' else round(v, 3), best[k])
        self.assertTrue(any('replay' in item for item in proof['records']))

    def test_frozen_transfer_and_rotation_controls(self):
        proof = grid.read(grid.SURVEY/'B078-232-transfer.json')
        self.assertEqual(proof['pair'], dict(angles=[120, 159], km=[5.7, 3.375]))
        self.assertEqual(len(proof['records']), 64)
        self.assertEqual(controls.summarise(proof['records'], proof['template']), proof['regular'])
        summary = runpy.run_path(str(grid.SURVEY/'B078-232-check.py'))['distribution']
        self.assertEqual(proof['byLook']['StereoLook'], summary([r['stereo'] for r in proof['records']]))
        turns = grid.read(grid.SURVEY/'B078-232-rotation.json')
        self.assertTrue(turns['exploratory'])
        self.assertEqual(proof['review'], turns['review'])
        self.assertEqual(set(turns['records']), {'A3','A4'})
        for row in turns['records'].values():
            self.assertEqual([v['delta'] for v in row['rotations']], list(range(0, 180, 3)))
            self.assertEqual(row['rotations'][0]['joint'], 0)
            self.assertEqual([v['delta'] for v in row['rotations'] if controls.repeat(v)], row['strict'])
