"""Fixed stereo comparisons may recover a unique pre-rounding left pose only."""
import runpy
import unittest
from unittest.mock import patch

import numpy as np

from tools import pyramid_layers, survey_stereo as stereo
from tools import survey_controls as controls, survey_grid as grid
from tools.survey_grid import read, SURVEY


class StereoPrecision(unittest.TestCase):
    def setUp(self):
        # Use the V078-235 angle on synthetic intensities, without a raster cache.
        angle = 78.76275634765625
        self.pose = (64.5, 64.5, 29, angle, 'interior')
        x, y = np.meshgrid(np.arange(128)-64.5, np.arange(128)-64.5)
        t = np.deg2rad(angle)
        u, v = abs(x*np.cos(t)+y*np.sin(t)), abs(y*np.cos(t)-x*np.sin(t))
        noise = np.random.default_rng(0).integers(-100, 101, x.shape)
        self.left = (120 + 20*np.sign(u-v)*(np.maximum(u, v) <= 14.5) + noise).astype('f')
        # Supply only the candidate. Keep the actual sampler, metrics and serialization.
        with patch.object(pyramid_layers, 'proposals', return_value=iter([self.pose])):
            self.best = pyramid_layers.pyramid_scan(self.left)[1]['best']
        self.assertNotEqual(stereo.check(self.left, self.best, 0)['central'], self.best['score'])

    def test_exact_pose_for_both_looks_without_changing_the_archive(self):
        stored = self.best.copy()
        precise = dict(stored, deg=self.pose[3])
        with patch.object(pyramid_layers, 'proposals', return_value=iter([self.pose])) as source:
            result = stereo.fixed_pair(self.left, self.left.copy(), self.best)
        source.assert_called_once()
        self.assertEqual(self.best, stored)
        self.assertEqual(result['pose'], stored)
        self.assertEqual(result['evaluatedPose']['deg'], self.pose[3])
        self.assertEqual(result['left'], stereo.check(self.left, precise, 0))
        self.assertEqual(result['stereo'], result['left'])
        self.assertEqual(result['left']['central'], stored['score'])

    def test_no_recovery_when_published_pose_reproduces(self):
        best = dict(self.best, deg=self.pose[3])
        masked = np.full_like(self.left, np.nan)
        with patch.object(stereo, 'pyramid_scan') as scan:
            result = stereo.fixed_pair(self.left, masked, best)
        scan.assert_not_called()
        self.assertEqual(list(result), ['pose', 'left', 'stereo'])
        self.assertIsNone(result['stereo']['central'])

    def test_reject_ambiguous_or_different_proposals(self):
        for poses in ([], [self.pose, self.pose], [(*self.pose[:-1], 'outline')]):
            with self.subTest(poses=poses), patch.object(pyramid_layers, 'proposals', return_value=iter(poses)):
                with self.assertRaisesRegex(ValueError, 'unique'):
                    stereo.fixed_pair(self.left, self.left, self.best)

    def test_all_five_metrics_are_required(self):
        for key in ('score', 'explained', 'edge_min', 'diagonal_min', 'adjacent_dn'):
            changed = dict(self.best, **{key: self.best[key] - .00001})
            with self.subTest(key=key), patch.object(pyramid_layers, 'proposals', return_value=iter([self.pose])):
                with self.assertRaisesRegex(ValueError, 'unique'):
                    stereo.fixed_pair(self.left, self.left, changed)

    def test_failed_second_check_aborts_before_stereo(self):
        with patch.object(stereo, 'recover_pose', return_value=self.best.copy()), \
                patch.object(stereo, 'check', return_value={'central': None}) as check:
            with self.assertRaisesRegex(ValueError, 'no longer reproduces'):
                stereo.fixed_pair(self.left, self.left, self.best)
        self.assertEqual(check.call_count, 2)

    def test_receipt_keeps_original_pose_and_records_exception(self):
        data = read(SURVEY/'B078-232-stereo.json')
        source = read(SURVEY/'runs/B078-232-8ebeed49bc341d49.json')
        self.assertEqual(data['survey'], source['payload_sha256'])
        for row, base in zip(data['records'], source['records'], strict=True):
            self.assertEqual(row['pose'], base['standard']['Left']['counts']['pyramid']['best'])
            self.assertEqual(row['left']['central'], row['pose']['score'])
        changed, = [r for r in data['records'] if 'evaluatedPose' in r]
        self.assertEqual(changed['id'], 'V078-235')
        self.assertEqual(changed['pose']['deg'], 78.763)
        self.assertEqual(changed['evaluatedPose']['deg'], self.pose[3])
        self.assertEqual(changed['stereo']['central'], .06897)
        self.assertEqual(max(changed['stereo']['scores']), .19411)


class SecondReview(unittest.TestCase):
    def test_rounding_and_offsets(self):
        proof = grid.read(grid.SURVEY/'B078-232-stereo.json')
        record, = [r for r in proof['records'] if r['id'] == 'V078-235']
        replay = grid.read(grid.SURVEY/'B078-232-rounding.json')
        self.assertTrue(replay['exactPose'].items() <= record['evaluatedPose'].items())
        self.assertNotEqual(replay['roundedLeft']['central'], record['left']['central'])
        self.assertEqual(replay['roundedStereo']['central'], record['stereo']['central'])
        scores = zip(replay['roundedStereo']['scores'], record['stereo']['scores'], strict=True)
        self.assertEqual(sum(a != b for a,b in scores), 7)
        context = grid.read(grid.SURVEY/'B078-232-context.json')
        first = grid.read(grid.SURVEY/'B078-232-offsets.json')
        notes = grid.read(grid.SURVEY/'B078-232-second.json')
        self.assertEqual(context['visual'], grid.identity(notes['records']))
        self.assertEqual(context['stereo'], first['stereo'])
        self.assertEqual(context['records'].keys(), first['records'].keys())
        for code,r in context['records'].items():
            earlier = first['records'][code]
            self.assertEqual(earlier['window'], r['window'])
            self.assertNotEqual((earlier['x'], earlier['y']), (r['x'], r['y']))
            if r['prediction']:
                for k in ('dx','dy','nearby'):
                    self.assertEqual(earlier['prediction'][k], r['prediction'][k])
            else:
                self.assertIsNone(earlier['prediction'])

    def test_frozen_transfer_and_rotation_controls(self):
        proof = grid.read(grid.SURVEY/'B078-232-stereo-transfer.json')
        self.assertEqual(proof['pair'], dict(angles=[120, 159], km=[5.7, 3.375]))
        self.assertEqual(len(proof['records']), 64)
        self.assertEqual(controls.summarise(proof['records'], proof['template']), proof['regular'])
        summary = runpy.run_path(str(grid.SURVEY/'B078-232-stereo-transfer.py'))['distribution']
        self.assertEqual(proof['byLook']['StereoLook'], summary([r['stereo'] for r in proof['records']]))
        turns = grid.read(grid.SURVEY/'B078-232-rotation.json')
        self.assertTrue(turns['exploratory'])
        self.assertEqual(proof['review'], turns['review'])
        self.assertEqual(set(turns['records']), {'A3','A4'})
        for row in turns['records'].values():
            self.assertEqual([v['delta'] for v in row['rotations']], list(range(0, 180, 3)))
            self.assertEqual(row['rotations'][0]['joint'], 0)
            self.assertEqual(row['swapped']['km'], row['km'][::-1])
            self.assertEqual(row['swapped']['angles'], row['angles'])
            self.assertEqual(row['swapped']['joint'], 0)
            self.assertEqual([v['delta'] for v in row['rotations'] if controls.repeat(v)], row['strict'])
