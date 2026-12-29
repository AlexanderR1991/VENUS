"""Offline checks for the fixed FMAP transects, counterlooks and controls."""
import unittest

from tools.edge_trial import read_json
from tools.pyramid_transects import (STRIPS, FOLDER, FOUR_FACE_MIN, LIMIT, LOOKS,
                                     SIDE_LIMIT, compare_result, fixed_pose, layout,
                                     series_folder, strongest)
from tools.planet_context import templates


class Transects(unittest.TestCase):
    def test_registered_sections(self):
        for group in STRIPS:
            tiles = read_json(FOLDER / (group+'.json'))
            records = read_json(FOLDER / (group+'-run.json'))['records']
            self.assertEqual(layout(group), [dict(id=t['id'], window=t['window']) for t in tiles])
            for t in tiles:
                for look in LOOKS:
                    self.assertRegex(t[look], r'^[0-9a-f]{64}$')
            edges = read_json(FOLDER / series_folder(group) / (group+'-seams.json'))
            self.assertEqual(edges['sourceWindows'], tiles)
            self.assertEqual(edges['threshold'], LIMIT)
            self.assertEqual([e['windows'] for e in edges['records']],
                             [[a['id'], b['id']] for a, b in zip(tiles, tiles[1:])])
            for edge in edges['records']:
                self.assertGreaterEqual(edge['before_nms'], len(edge['hits']))
                if edge['best']:
                    p = edge['best']
                    self.assertEqual(min(p['left'], p['right']), p['score'])
                    self.assertEqual(p['score'] >= LIMIT, bool(edge['hits']))
            expected = {'north10': ('N10-14', .42983), 'equator': ('EQ-11', .4)}
            if group in expected:
                key, _, pose = strongest(records)
                self.assertEqual((key, pose['score']), expected[group])

    def test_controls_and_secondary_seams(self):
        for group in STRIPS:
            extra = read_json(FOLDER / series_folder(group) / (group+'-extra.json'))
            self.assertEqual((extra['threshold'], extra['secondary']), (SIDE_LIMIT, FOUR_FACE_MIN))
            self.assertEqual([r['id'] for r in extra['records']], [t['id'] for t in layout(group)])
            for i, row in enumerate(extra['records'], 1):
                for look in LOOKS:
                    item = row[look]
                    counts = item['counts']
                    self.assertEqual(counts['tested']+counts['masked_or_border'], counts['proposed'])
                    self.assertEqual(len(item['strict'])+len(item['rejected']), item['additional'])
                    self.assertLessEqual(item['additional'], counts['retained'])
                    for hit in item['strict'] + item['rejected']:
                        self.assertEqual(hit['four_face'], hit in item['strict'])
                        self.assertEqual(hit['four_face'], hit['side_seams'] >= FOUR_FACE_MIN)
                        other = hit['opposite']
                        if other:
                            self.assertEqual(other['passed'], other['score'] >= SIDE_LIMIT
                                             and other['side_seams'] >= FOUR_FACE_MIN)
                self.assertEqual('controls' in row, i in (2, 6, 10, 14))
                if 'controls' not in row:
                    continue
                controls = row['controls']
                self.assertEqual(controls['seed'], STRIPS[group][-1]+i)
                for size in ('small', 'regular'):
                    self.assertEqual(set(controls[size]), {'A', 'B', 'two_tone'})
                    for trial in controls[size].values():
                        self.assertEqual(trial['inserted'] + controls['dropped'], 12)
                        self.assertLessEqual(trial['v1'], trial['combined_strict'])
                        self.assertLessEqual(trial['combined_strict'], trial['combined'])
                        self.assertLessEqual(trial['combined'], trial['inserted'])

    def test_reproduction_error_names_the_field(self):
        compare_result([dict(score=0.)], [dict(score=0)], 'run')
        with self.assertRaisesRegex(ValueError, r'run\[0\]\.score'):
            compare_result([dict(score=.5)], [dict(score=.51)], 'run')
        with self.assertRaises(ValueError):
            compare_result([dict(passed=True)], [dict(passed=1)], 'run')

    def test_preserve_diagonal(self):
        row = dict(x=55, y=57, deg=17, side_px=20)
        self.assertEqual(fixed_pose(dict(row, split_deg=152)), (55, 57, 20, 17))
        self.assertEqual(fixed_pose(dict(row, split_deg=62)), (55, 57, 20, 107))

    def test_no_counterlook_is_not_a_zero(self):
        records = read_json(FOLDER / 'equator-run.json')['records']
        for r in records[:2]:
            self.assertEqual(r['Right']['counts']['valid'], 0)
            views = {k: r[k] for k in LOOKS}
            point, = templates(r['id'], views, 'test')
            self.assertIsNone(point['opposite'])
            self.assertIsNone(point['pair'])
            self.assertEqual(list(templates(r['id'], {'Right': views['Right']}, 'test')), [])

    def test_multiple_hits_keep_their_own_ids(self):
        row = dict(kind='pyramid', lat=11, lon_e=76, score=.7, opposite_score=0,
                   side_km=2, deg=25)
        views = dict(Left=dict(counts={}, hits=[row]), Right=dict(counts={}, hits=[row, row]))
        self.assertEqual([p['id'] for p in templates('X', views, 'test')], ['X-L', 'X-R1', 'X-R2'])
