"""Small integration cases for the bidirectional replay. No external cache needed."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import replay_modules as replay
from tools.module_rows import inject


class ModuleReplayTest(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 320), 100, 'f')
        self.row = inject(self.base, (88, 128), (48, 0))
        self.tile = dict(id='X01', window=[10, 10, 320, 256], Left='a'*64, Right='b'*64)

    def evaluate(self, left, right):
        with patch.object(replay, 'read_cached', side_effect=[left, right]) as read:
            record = replay.analyse(('test', self.tile))
        for call, side in zip(read.call_args_list, replay.LOOKS, strict=True):
            metadata = call.args[0]
            self.assertEqual(metadata['stem'], 'X01-'+side)
            self.assertEqual(metadata['sha256'], self.tile[side])
            self.assertEqual(metadata['window'], self.tile['window'])
        return record

    def test_reverse_search_finds_right_only(self):
        r = self.evaluate(self.base, self.row)
        self.assertFalse(r['Left']['hits'])
        hit, = r['Right']['hits']
        self.assertFalse(hit['opposite']['passed'])
        for key in ('x', 'y', 'dx', 'dy'):
            self.assertEqual(hit[key], hit['opposite'][key])
        result = replay.summary([r])
        self.assertEqual(result['views'], 2)
        self.assertEqual(result['module_rows'], 1)
        self.assertEqual(result['missing_opposite'], 0)
        self.assertEqual(result['module_both'], 0)

    def test_one_geometry_can_give_two_directional_reports(self):
        r = self.evaluate(self.row, self.row)
        s = replay.summary([r])
        self.assertEqual((s['windows'], s['module_rows'], s['module_both']), (1, 2, 2))
        with self.assertRaises(ValueError):
            replay.summary([r, r])

    def test_empty_view_and_missing_opposite(self):
        missing = np.full_like(self.row, np.nan)
        r = self.evaluate(self.row, missing)
        self.assertEqual(r['valid_pixels']['Right'], 0)
        self.assertIsNone(r['Left']['hits'][0]['opposite'])
        self.assertEqual(replay.summary([r])['missing_opposite'], 1)
        r = self.evaluate(self.base, missing)
        self.assertEqual(r['valid_pixels']['Left'], self.base.size)
        s = replay.summary([r])
        self.assertEqual((s['views'], s['module_rows'], s['complete']), (2, 0, 0))
        with self.assertRaises(ValueError):
            self.evaluate(self.row, self.row[:-1])

    def test_bad_checksum_rejected_before_detection(self):
        tile = replay.read_json(replay.ROOT/'atlas/registered.json')[0]['tile']
        wrong = dict(id=tile['stem'].removesuffix('-Left'), window=tile['window'],
                     Left='0'*64, Right='0'*64)
        with patch('tools.pyramid_survey.CACHE', replay.ROOT/'atlas/tiles'):
            with self.assertRaisesRegex(ValueError, 'checksum'):
                replay.analyse(('test', wrong))

    def test_catalogue_rejects_missing_window(self):
        strip = replay.read_json(replay.ROOT/replay.SOURCES[0])
        with patch.object(replay, 'read_json', return_value=strip[:-1]):
            with self.assertRaises(ValueError):
                replay.catalogue()

    def test_every_registered_view_has_a_result(self):
        report = replay.read_json(replay.REPORT)
        records = report['records']
        self.assertEqual(len(records), 64)
        self.assertEqual(report['sources'], replay.SOURCES)
        self.assertEqual(report['summary'], replay.summary(records))
        for row, (group, tile) in zip(records, replay.catalogue(), strict=True):
            self.assertEqual((row['group'], row['id'], row['window']),
                             (group, tile['id'], tile['window']))
            for view in replay.LOOKS:
                self.assertEqual(row['sha256'][view], tile[view])
                result = row[view]
                self.assertLessEqual(result['incomplete'], result['triples'])
                self.assertLessEqual(result['triples'], result['similar_pairs'])
                self.assertLessEqual(result['similar_pairs'], result['pairs'])
                self.assertLessEqual(len(result['hits']), result['raw_passes'])
                self.assertEqual(result['best_triple'] is None,
                                 result['incomplete'] == result['triples'])
                for hit in result['hits']:
                    self.assertTrue(hit['passed'])
                    self.assertIn('opposite', hit)
        counts = report['summary']
        self.assertEqual(counts['views'], 128)
        self.assertEqual(counts['triples'], counts['incomplete']+counts['complete'])
        self.assertEqual(counts['module_rows'], 1)
        self.assertEqual(counts['module_both'], 0)


if __name__ == '__main__':
    unittest.main()
