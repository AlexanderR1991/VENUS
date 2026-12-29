"""Offline checks for the six LN04 crops and the paired report."""
import unittest

import numpy as np

from tools.pyramid_north import FOLDER, LOOKS, N, read_json
from tools.pyramid_north_detail import archived, diagnose, find_hit
from tools.pyramid_layers import LIMIT


class TestNorthSources(unittest.TestCase):
    def test_ln04(self):
        data = read_json(FOLDER/'ln04.json')
        self.assertEqual([d['target'] for d in data], ['L', 'R1', 'R2'])
        for record in data:
            label = record['target']
            with self.subTest(target=label):
                field, hit = find_hit(label)
                self.assertEqual(field['group'], 'control')
                self.assertEqual(hit['kind'], 'pyramid')
                self.assertEqual(hit['scene'], 'LN04')
                dn = read_json(FOLDER/f'ln04-{label}-dn.json')
                for look in LOOKS:
                    raw = np.asarray(dn[look])
                    self.assertEqual(raw.shape, (112, 192))
                    self.assertLessEqual(raw.max(), 255)
                    self.assertGreaterEqual(raw.min(), 0)
                self.assertEqual(diagnose(archived(label), label), record)
                order = LOOKS if label == 'L' else LOOKS[::-1]
                for look, expected in zip(order, (hit['score'], hit['opposite_score'])):
                    view = record['views'][look]
                    self.assertAlmostEqual(view['locked']['score'], expected, delta=.0001)
                    self.assertEqual(view['scores'][2][2], view['locked']['score'])
                    self.assertEqual(np.shape(view['scores']), (5, 5))
                self.assertGreaterEqual(hit['score'], LIMIT)
                self.assertIsNotNone(hit['opposite_score'])
                self.assertLess(hit['opposite_score'], LIMIT)

    def test_before_suppression(self):
        original = read_json(FOLDER/'run.json')['scenes'][2:]
        from tools.pyramid_north_pairs import PAIRED, catalogue
        report = read_json(PAIRED/'lada-north-run.json')
        self.assertEqual(report['thresholds'], read_json(FOLDER/'run.json')['thresholds'])
        self.assertEqual(read_json(PAIRED/'lada-north.json'), catalogue(original))
        pairs = report['records']
        covered = 0
        self.assertEqual(len(pairs), N)
        for r, p in zip(original, pairs):
            self.assertEqual((r['id'], r['group']), (p['id'], p['group']))
            self.assertLessEqual(p['shared_pixels'], min(r['counts']['valid'], r['opposite_valid']))
            self.assertEqual(p['shape'], r['shape'])
            left = p['Left']['counts'].copy()
            left_pairs = left.pop('paired')
            self.assertEqual(left, r['counts'])
            self.assertEqual(p['Left']['hits'], r['hits'])
            right = p['Right']['counts']
            union = left['valid'] + right['valid'] - p['shared_pixels']
            self.assertLessEqual(union, left['pixels'])
            covered += union
            self.assertEqual(right['valid'], r['opposite_valid'])
            self.assertEqual(len(p['Right']['hits']),
                             right['pyramid']['retained'] + right['grid']['retained'])
            for counts, joint in [(r['counts'], left_pairs), (right, right['paired'])]:
                self.assertEqual(joint['tested']+joint['missing'], counts['pyramid']['tested'])
                self.assertLessEqual(joint['passed'], joint['tested'])
                best = joint['best']
                if not joint['tested']:
                    self.assertIsNone(best)
                else:
                    self.assertIsNotNone(best)
                    self.assertEqual(best['score'], min(best['primary']['score'],
                                                        best['opposite']['score']))
                    self.assertEqual(best['score'] >= LIMIT, joint['passed'] > 0)
        self.assertEqual(covered, 18874008)

    def test_supplement_does_not_inflate_survey(self):
        from tools.scan_progress import summary
        from tools.pyramid_north_pairs import PAIRED
        counted = set(summary()['reports'])
        root = FOLDER.parents[1]
        for report in (FOLDER/'run.json', PAIRED/'lada-north-run.json'):
            self.assertNotIn(report.relative_to(root).as_posix(), counted)
        records = read_json(PAIRED/'lada-north-run.json')['records']
        count = [r[side]['counts'] for r in records for side in LOOKS]
        self.assertEqual(sum(row['pyramid']['tested'] for row in count), 149068)
        self.assertEqual(sum(row['paired']['tested'] for row in count), 120213)
        self.assertEqual(sum(row['paired']['missing'] for row in count), 28855)
        self.assertEqual(sum(row['paired']['passed'] for row in count), 0)
        self.assertEqual(sum(row['grid']['retained'] for row in count), 0)
        hits = [(r['id'], side) for r in records for side in LOOKS
                for hit in r[side]['hits'] if hit['kind'] == 'pyramid']
        self.assertEqual(hits, [('LN04', 'Left'), ('LN04', 'Right'), ('LN04', 'Right')])
