"""B180-048. Single-axis lag controls and the eight shared crop displacements."""
import runpy
import unittest
from unittest.mock import patch

import numpy as np

from tools import focus_overlap, second_scan, survey_controls as sc, survey_directions as dr, survey_grid as g

near = runpy.run_path(str(g.SURVEY/'B180-048-transfer.py'))
cross = near['CROSS']
PASS = dict(joint=9, full=True, alternate=True)


def hit(x, y, angles, lags, opposite=None):
    return dict(x=x, y=y, angles=angles, km=[round(.075*n, 3) for n in lags], kind='offset',
                detail=dict(x=0, y=0), opposite=opposite)


class Directions180(unittest.TestCase):
    def test_sort_before_pairing_and_count_different_templates(self):
        a = hit(0, 0, [123, 51], [21, 79], PASS)
        b = hit(192, 0, [51, 123], [62, 34], dict(PASS, full=False))
        c = hit(0, 0, [33, 99], [53, 56], PASS)
        d = hit(192, 0, [42, 87], [46, 74])
        rows = [dict(id='x', views=dict(Left=dict(items=[a, b, dict(kind='unusual')]), Right=dict(items=[c, d])))]
        geometry = cross['layout'](rows)
        self.assertEqual(len(geometry['pairs']), 2)
        self.assertEqual(geometry['fields'][0]['angles'], [51, 123])
        self.assertEqual(geometry['fields'][0]['lagPx'], [79, 21])
        self.assertEqual(geometry['pairs'][0]['fieldPixels'], 384**2//2)
        self.assertEqual(geometry['pairs'][0]['detailPixels'], 0)
        selected = near['layout'](rows)
        self.assertEqual(len(selected['centres']), 2)
        self.assertEqual([selected[k] for k in ('positions', 'missing', 'failed')], [1, 1, 1])

    def test_signed_lags_and_zero_change(self):
        source = dict(angles=[36, 90], lagPx=[29, 75])
        target = dict(angles=[42, 114], lagPx=[25, 77])
        test = cross['variants'](source, target)
        self.assertEqual(test['deltaPx'], [4, -2])
        self.assertEqual([v['lagPx'] for v in test['tests'].values()],
                         [[29, 77], [21, 77], [25, 75], [25, 79], [29, 75], [21, 79], [25, 77], [29, 75]])
        self.assertTrue(all(v['status'] == 'tested' for v in test['tests'].values()))
        source = dict(target, lagPx=[25, 70])
        test = cross['variants'](source, target)
        self.assertEqual(test['changed'], 1)
        self.assertEqual([k for k, v in test['tests'].items() if v['status'] == 'unchanged'],
                         ['first', 'firstMirror', 'anglesOnly'])
        self.assertEqual([k for k, v in test['tests'].items() if v['status'] == 'outside'],
                         ['secondMirror', 'mirror'])
        self.assertEqual(test['tests']['mirror']['lagPx'], [25, 84])

    def test_transfer_matches_fixed(self):
        source = dict(angles=[39, 114], lagPx=[53, 67])
        target = dict(angles=[69, 159], lagPx=[55, 60])
        y, x = np.indices((384, 384))
        field = 115+25*np.sin(.087*x+.032*y)
        results = cross['transfer'](field, source, target)
        for key, entry in results['tests'].items():
            angles = source['angles'] if key in ('anglesOnly', 'both') else target['angles']
            distances = [round(.075*n, 3) for n in entry['lagPx']]
            expected = dr.fixed(field, dict(angles=angles, km=distances))
            self.assertEqual({k: v for k, v in entry['result'].items() if k != 'crops'}, expected)

    def test_brightness_edges_and_gaps(self):
        field = np.full((408, 408), 85.)
        field[:, 131:] = 120
        spec = dict(field=[0, 0], angles=[51, 123], km=[4.5, 5.25])
        sample = near['sample']
        self.assertEqual(sample(field, -24, 0, spec)['state'], 'edge')
        self.assertEqual(sample(np.ones_like(field), 0, 0, spec)['state'], 'flat')
        self.assertEqual(sample(None, 0, 0, spec)['state'], 'noLook')
        self.assertEqual(sample(field, 24, 24, spec)['steps']['x'],
                         dict(boundary=107, deltaDN=35, sameSign=384))
        self.assertEqual(near['step'](field[:384, :384].T)['deltaDN'], 0)
        other = field.copy()
        other[390, 390] = 0
        grids = dict(Left=field, Right=other)
        missing = near['position'](grids, spec, [24, 24])
        self.assertIsNone(missing['both'])
        self.assertEqual(missing['looks']['Right']['state'], 'gap')
        self.assertFalse(near['position'](grids, spec, [0, 0])['both'])

    def test_selected_corner_keeps_all_eight_neighbours(self):
        axes = np.deg2rad([99, 138])
        kx, ky = np.linalg.solve(np.column_stack((np.sin(axes), -np.cos(axes))), [1/78, 1/78])
        y, x = np.indices((408, 408))
        grid = 110 + 30*np.sin(2*np.pi*(kx*x+ky*y))
        other = grid.copy()
        other[-1, -1] = 0
        selected = hit(0, 0, [99, 138], [78, 78], PASS)
        rows = [dict(id='x', views=dict(Left=dict(items=[selected])))]
        with patch.object(second_scan, 'grids', return_value=dict(Left=grid, Right=other)):
            results = near['evaluate'](rows, near['layout'](rows))
        self.assertTrue(results[0]['origin']['both'])
        summary = near['summary'](results)
        self.assertEqual([summary[k] for k in ('total', 'evaluated', 'both', 'missing')], [8, 2, 2, 6])
        self.assertEqual(summary['byLook']['Right']['edge'], 5)
        self.assertEqual(summary['byLook']['Right']['gap'], 1)

    def test_offline_archive(self):
        focus_overlap.check('B180-048')
        focus = g.read(g.SURVEY/'B180-048-focus.json')
        detail = g.read(g.ROOT/focus['source'])
        for module in (cross, near):
            doc = g.read(module['TARGET'])
            self.assertEqual(doc['plan'], g.digest(cross['PLAN'].read_bytes()))
            self.assertEqual((doc['job'], doc['addedAreaKm2']), ('B180-048', 0))
            self.assertEqual(doc['source'], detail['source'])
            self.assertEqual(doc['second'], g.identity(detail['records']))
            layout = module['layout'](detail['records'])
            self.assertEqual(doc['geometry'], layout)
            self.assertEqual(doc['geometrySHA256'], g.identity(layout))
        doc = g.read(cross['TARGET'])
        geometry = doc['geometry']
        self.assertEqual(doc['summary'], cross['summary'](geometry['pairs'], doc['results']))
        for p, r in zip(geometry['pairs'], doc['results'], strict=True):
            for key, a, b in [('aInB', 'a', 'b'), ('bInA', 'b', 'a')]:
                expected = cross['variants'](geometry['fields'][p[a]], geometry['fields'][p[b]])
                self.assertEqual(r[key]['deltaPx'], expected['deltaPx'])
                self.assertEqual(set(r[key]['tests']), set(cross['MODES']))
                for mode, value in r[key]['tests'].items():
                    self.assertEqual({k: v for k, v in value.items() if k != 'result'}, expected['tests'][mode])
                    result = value['result']
                    self.assertEqual(result is None, value['status'] != 'tested')
                    if result is not None:
                        self.assertEqual(len(result['crops']), 9)
                        self.assertEqual(result['joint'], sum(result['crops']))
        doc = g.read(near['TARGET'])
        self.assertEqual(doc['summary'], near['summary'](doc['results']))
        self.assertEqual(doc['summary']['total'], 8*len(doc['geometry']['centres']))
        for centre, row in zip(doc['geometry']['centres'], doc['results'], strict=True):
            self.assertTrue(row['origin']['both'])
            self.assertEqual(row['origin']['field'], centre['field'])
            self.assertEqual([r['offset'] for r in row['neighbours']],
                             [[x, y] for y in (-24, 0, 24) for x in (-24, 0, 24) if x or y])
            for neighbour in row['neighbours']:
                expected = [n+d for n, d in zip(centre['field'], neighbour['offset'], strict=True)]
                self.assertEqual(neighbour['field'], expected)
                values = [v['result'] for v in neighbour['looks'].values()]
                self.assertIs(neighbour['both'], None if None in values else all(map(sc.repeat, values)))
