"""Offline checks for the fixed FMAP transects, counterlooks and controls."""
import math
import unittest

from tools.edge_trial import read_json
from tools.pyramid_transects import (STRIPS, FOLDER, FOUR_FACE_MIN, LIMIT, LOOKS,
                                     SIDE_LIMIT, compare_result, fixed_pose, layout,
                                     series_folder, strongest)
from tools.planet_context import templates
from tools.scan_progress import ROOT, STEP_KM, THRESHOLDS, footprints, register, summary
from tools.scan_footprints import extent, RADIUS_KM


class Transects(unittest.TestCase):
    def test_archived_coverage_and_reports(self):
        # The six historical strips have their own ledger, independent of atlas progress.
        active = summary()['reports']
        seen = {s['id'] for s in read_json(ROOT/'research/layers/run.json')['scenes']}
        for group in ('tellus', 'artemis', 'nasa'):
            seen.update(t['id'] for t in read_json(ROOT/'research/paired'/(group+'.json')))
        areas = {}
        usable = shared = tested = missing = 0
        for group in STRIPS:
            path = FOLDER / (group+'-run.json')
            self.assertNotIn(path.relative_to(ROOT).as_posix(), active)
            report = read_json(path)
            self.assertEqual(report['thresholds'], THRESHOLDS)
            self.assertEqual(report['group'], group)
            for record in footprints(path, report):
                register(areas, *record)
            tiles = read_json(FOLDER / (group+'.json'))
            self.assertEqual(len(report['records']), 16)
            for tile, row in zip(tiles, report['records'], strict=True):
                self.assertEqual(tile['id'], row['id'])
                self.assertNotIn(row['id'], seen)
                seen.add(row['id'])
                self.assertNotEqual(tile['Left'], tile['Right'])
                shared += row['shared_pixels']
                for look in LOOKS:
                    c = row[look]['counts']
                    usable += bool(c['valid'])
                    self.assertLessEqual(row['shared_pixels'], c['valid'])
                    pair = c['paired']
                    tested += pair['tested']
                    missing += pair['missing']
                    self.assertEqual(pair['tested']+pair['missing'], c['pyramid']['tested'])
                    self.assertEqual(pair['best'] is None, pair['tested'] == 0)
                    self.assertEqual(pair['passed'], 0)
                    if pair['best']:
                        p = pair['best']
                        self.assertEqual(p['score'], min(p['primary']['score'], p['opposite']['score']))
                        self.assertLess(p['score'], LIMIT)
        self.assertEqual((len(areas), usable, tested, missing), (96, 136, 133146, 68659))
        self.assertEqual((sum(n for _, n in areas.values()), shared), (107006807, 42747265))

    def test_registered_maxima_and_extents(self):
        transform = read_json(ROOT/'atlas/sources.json')['Left']['transform']
        for group in STRIPS:
            path = FOLDER / (group+'-run.json')
            tiles = read_json(FOLDER / (group+'.json'))
            for tile, row in zip(tiles, read_json(path)['records'], strict=True):
                bounds = extent(tile['window'], transform)
                extent_x = math.radians(bounds['east']-bounds['west']) * RADIUS_KM
                extent_y = math.radians(bounds['north']-bounds['south']) * RADIUS_KM
                lat = math.radians((bounds['north']+bounds['south']) / 2)
                self.assertEqual(row['shape'], [round(extent_y/STEP_KM),
                                                round(extent_x*math.cos(lat)/STEP_KM)])
                views = {k: row[k] for k in LOOKS}
                points = list(templates(row['id'], views, path.relative_to(ROOT).as_posix()))
                hits = sum(h['kind'] == 'pyramid' for v in views.values() for h in v['hits'])
                measured = any(v['counts']['pyramid']['best'] for v in views.values())
                self.assertEqual(len(points), hits or int(measured))
                peak = strongest([row])
                for point in points:
                    pair = point['pair']
                    for p in (point, pair):
                        if p is not None:
                            self.assertLess((p['lon']-bounds['west']) % 360, bounds['east']-bounds['west'])
                            self.assertTrue(bounds['south'] < p['lat'] < bounds['north'])
                    if peak is None:
                        self.assertIsNone(pair)
                        continue
                    key, look, winner = peak
                    self.assertEqual(pair['id'], key)
                    self.assertEqual(pair['score'], winner['score'])
                    self.assertEqual(pair['score'], min(pair['left'], pair['right']))
                    self.assertEqual(pair['deg'], winner['deg'])
                    self.assertEqual(pair['side'], winner['side_km'])
                    self.assertEqual(pair[look.lower()], winner['primary']['score'])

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
