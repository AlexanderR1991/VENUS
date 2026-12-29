"""Offline checks for primary-only replay, including the original FMAP manifest."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import replay_single as replay
from tools.benchmark_sidelook import render
from tools.module_rows import inject


class SingleReplayTest(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 320), 120, 'f')
        self.tile = dict(window=[0, 0, 320, 256], north=1., south=0., west=0., east=1.)

    def analyse(self, primary, other, group='atlas'):
        entry = dict(group=group, id='A', opposite_sha256='a'*64 if other is not None else None)
        return replay.analyse((entry, primary, self.tile, other))

    def test_reverse_is_fixed_only(self):
        planted = render(self.base, [(128, 128, 64, 18)], 65, 'A')
        with patch.object(replay.modules, 'scan') as scan:
            rec = self.analyse(self.base, planted)
            self.assertFalse(rec['refined']['reports'])
            same = self.analyse(planted, planted)
            self.assertEqual(replay.summary([same])['refined_passed'], 1)
            moved = self.analyse(planted, np.roll(planted, 35, axis=1))
            self.assertEqual(replay.summary([moved])['refined_passed'], 0)
            scan.assert_not_called()

    def test_best_is_not_counted_twice(self):
        hit = dict(x=90, y=85, side_px=30, deg=17, via='refine', score=.8)
        with patch.object(replay.refine, 'scan', return_value=([], [hit], dict(best=hit))):
            result = self.analyse(self.base, None)['refined']
        report, = result['reports']
        self.assertIsNone(report['joint'])
        self.assertEqual(report['lat'], result['best']['lat'])
        self.assertEqual(result['counts']['refined_reports'], 1)
        self.assertNotIn('lat', hit)

    def test_lada_module_reverse_only(self):
        row = inject(self.base, (88, 128), (48, 0))
        rec = self.analyse(self.base, row, 'lada')
        self.assertEqual(replay.summary([rec])['module_rows'], 0)
        rec = self.analyse(row, row, 'lada')
        self.assertEqual(replay.summary([rec])['module_both'], 1)
        with self.assertRaises(ValueError):
            replay.summary([rec, rec])
        with self.assertRaises(ValueError):
            replay.summary([dict(rec, group='atlas')])

    def test_changed_hash_stops_before_detection(self):
        first = replay.manifest()[0]
        bad = dict(first, sha256='0'*64)
        with patch.object(replay, 'manifest', return_value=[bad]), \
                patch.object(replay, 'analyse') as detect:
            with self.assertRaisesRegex(ValueError, 'Changed window'):
                replay.report()
            detect.assert_not_called()

    def test_alpha_coverage_and_original_pose(self):
        from tools import survey_alpha as alpha
        archive = replay.read_json(alpha.REPORT)
        # Both published crop hashes describe only DN=0. Reconstruct that
        # exact byte stream offline. --download --check verifies USGS itself.
        nodata = np.zeros((alpha.HEIGHT, alpha.WINDOW[2]), dtype=np.uint8)
        with patch.object(alpha, 'read_crop', return_value=nodata) as read:
            self.assertEqual(alpha.followup(), archive)
        self.assertEqual(read.call_count, 2)
        right, stereo = [call.args[2] for call in read.call_args_list]
        self.assertEqual(right[1]-stereo[1], 9764)
        self.assertEqual(archive['looks']['Left']['passed'], 1)
        for name in ('Right', 'Stereo'):
            self.assertIsNone(archive['looks'][name]['central'])
            self.assertEqual(archive['looks'][name]['tested'], 0)

    def test_archived_primary_views(self):
        archive = replay.read_json(replay.REPORT)
        rows = archive['records']
        self.assertEqual(replay.summary(rows), archive['summary'])
        self.assertEqual(archive['summary']['views'], 28)
        self.assertEqual(archive['summary']['module_views'], 8)
        self.assertEqual(archive['summary']['opposite_available'], 10)
        for ref, row in zip(replay.manifest(), rows, strict=True):
            for key in ('id', 'group', 'window', 'shape', 'sha256', 'opposite_sha256'):
                self.assertEqual(row[key], ref[key])
            self.assertEqual(row['valid_pixels'], ref['counts']['valid'])
            old = ref['counts']['pyramid']
            current = row['refined']['counts']
            self.assertEqual(current['proposals'], old['tested'])
            self.assertEqual(current['baseline_reports'], old['retained'])
            reports = row['refined']['reports']
            self.assertEqual(len(reports), current['refined_reports'])
            self.assertEqual(len(replay.confirmed(reports)), current['refined_passed'])
            if row['opposite_sha256'] is None:
                self.assertTrue(all(h['joint'] is None for h in reports))
            if row['modules'] is not None:
                self.assertEqual(row['group'], 'lada')
                stats = row['modules']
                self.assertLessEqual(stats['incomplete'], stats['triples'])
                self.assertLessEqual(stats['triples'], stats['similar_pairs'])
                self.assertLessEqual(stats['similar_pairs'], stats['pairs'])


if __name__ == '__main__':
    unittest.main()
