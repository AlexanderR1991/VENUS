import unittest

import numpy as np

from tools.pyramid_north import FOLDER, GROUPS, N, W, H, X, Y, fields, mask_seams, read_json


class TestNorth(unittest.TestCase):
    def test_registered_fields(self):
        rectangles = [r['window'] for r in read_json(FOLDER.parent/'layers/run.json')['scenes'] if r['window']]
        self.assertEqual(len(rectangles), 28)
        self.assertEqual((N, W, H, X, Y), (16, 2403, 768, 263658, 188689))
        for index, (key, group, window) in enumerate(fields()):
            self.assertEqual(key, f'LN{index+1:02d}')
            self.assertEqual(group, GROUPS[index % 2])
            x, y, w, h = window
            self.assertEqual([x, y, w, h], [X+index*W, Y, W, H])
            for i, j, a, b in rectangles:
                self.assertTrue(x+w <= i or i+a <= x or y+h <= j or j+b <= y)
            rectangles.append(window)

    def test_signed_step_and_gap(self):
        raw = np.full((576, 128), 70., 'f')
        raw[:384, 55:] += 12
        raw[:2, :3] = np.nan
        out, meta = mask_seams(raw)
        self.assertIn(55, meta['cols'])
        self.assertTrue(np.isnan(out[:, 51:59]).all())
        self.assertEqual(meta['void'], 6)
        self.assertTrue(np.isfinite(raw[:, 51:59]).all())
        self.assertEqual(mask_seams(raw.T)[1]['rows'], meta['cols'])
        raw[320:384, 55:] -= 24
        self.assertFalse(mask_seams(raw)[1]['cols'])

    def test_missing_data_does_not_vote(self):
        image = np.full((768, 100), np.nan, 'f')
        image[:320] = 60
        image[:320, 40:] = 110
        self.assertEqual(mask_seams(image)[1]['cols'], [])

    def test_archived_evidence(self):
        from tools.pyramid_north import summary, LIMIT, GRID_LIMIT
        from tools.pyramid_atlas import point
        from tools.edge_trial import bounds
        from tools.motif_data import META

        report = read_json(FOLDER/'run.json')
        scenes = report['scenes']
        self.assertEqual(len(scenes), 18)
        self.assertEqual([s['id'] for s in scenes[:2]], ['PIA00083', 'PIA00106'])
        self.assertEqual([(s['id'], s['group'], s['window']) for s in scenes[2:]], list(fields()))
        self.assertEqual(report['summary'], summary(scenes))
        self.assertEqual(report['thresholds'], {'pyramid': LIMIT, 'grid': GRID_LIMIT})
        for look in ('Left', 'Right'):
            for key in ('url', 'etag', 'transform'):
                self.assertEqual(report['sources'][look][key], META[look][key])
        accepted = []
        for s in scenes:
            counts = s['counts']
            self.assertEqual(s['looks'], ['Right', 'Left'] if s['group']=='known' else ['Left', 'Right'])
            self.assertEqual(len(s['sha256']), 2)
            for sha in s['sha256']:
                self.assertRegex(sha, r'^[0-9a-f]{64}$')
            self.assertEqual(counts['pixels'], int(np.prod(s['shape'])))
            for mask, n in zip(s['masks'], (counts['valid'], s['opposite_valid'])):
                self.assertEqual(n + mask['void'] + mask['excluded'], counts['pixels'])
            if s['group'] != 'known':
                self.assertEqual([i['dn'] for i in s['injections']], [20, 40])
                for i in s['injections']:
                    self.assertEqual(i['attempted'], 12)
                    self.assertTrue(0 <= i['matched'] <= i['valid'] <= 12)
            for kind, threshold in [('pyramid', LIMIT), ('grid', GRID_LIMIT)]:
                passed = [h for h in s['hits'] if h['kind']==kind]
                self.assertEqual(counts[kind]['retained'], len(passed))
                self.assertTrue(all(h['score'] >= threshold for h in passed))
                best = counts[kind]['best']
                if best:
                    self.assertLess(best['score'], threshold)
                for row in passed + ([best] if best else []):
                    pos = point(row, bounds(s['window']), s['shape'])
                    for k, v in pos.items():
                        self.assertEqual(row[k], v)
                    if kind == 'pyramid':
                        score = min(row['explained'], row['edge_min'], row['diagonal_min'],
                                    row['adjacent_dn']/20)
                        self.assertAlmostEqual(row['score'], score, delta=.000011)
                    else:
                        score = max(0, min(row['support'], row['min_dn']/18))
                        self.assertAlmostEqual(row['score'], score, delta=.00004)
            accepted.extend(dict(scene=s['id'], **h) for h in s['hits'])
        accepted.sort(key=lambda hit: (hit['tier'], -hit['score'], hit['scene']))
        self.assertEqual(report['hits'], accepted)

    def test_recompute_reverse_controls(self):
        from tools.pyramid_north import assess, known_views
        scenes = read_json(FOLDER/'run.json')['scenes']
        self.assertEqual([assess(*args) for args in known_views()], scenes[:2])
