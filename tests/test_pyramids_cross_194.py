"""B194-104. Ordered hybrid templates, geometry and receipt without cached FMAP."""
import math
import runpy
import unittest
from unittest.mock import patch

import numpy as np

from tools import focus_overlap, second_scan, survey_controls as sc, survey_directions as dr, survey_grid as g

check = runpy.run_path(str(g.SURVEY/'B194-104-cross.py'))


def hit(x, y, angles, lags, dx=0, dy=0):
    return dict(x=x, y=y, angles=angles, km=[round(.075*n, 3) for n in lags],
                kind='offset', detail=dict(x=dx, y=dy))


class Cross194(unittest.TestCase):
    def test_distance_and_half_open_overlap_within_one_view(self):
        a = hit(0, 0, [102, 18], [67, 79], 240, 336)
        b = hit(192, 192, [150, 33], [35, 74], 48, 144)
        c = hit(384, 0, [144, 75], [79, 66])
        rows = [dict(id='x', views=dict(Left=dict(items=[a, b, c, dict(kind='unusual')]),
                                        Right=dict(items=[a]))),
                dict(id='y', views=dict(Left=dict(items=[b])))]
        geometry = check['layout'](rows)
        self.assertEqual(len(geometry['fields']), 5)
        self.assertEqual([(p['a'], p['b']) for p in geometry['pairs']], [(0, 1), (0, 2), (1, 2)])
        first, touching, _ = geometry['pairs']
        self.assertEqual([first['fieldPixels'], first['detailPixels']], [192**2, 48**2])
        self.assertAlmostEqual(first['centreDistanceKm'], math.sqrt(2)*192*.075)
        self.assertEqual(touching['fieldPixels'], 0)
        self.assertEqual(check['shared']([688, 192], [696, 192], 48), 40*48)

    def test_order_and_recipient(self):
        a = hit(0, 0, [144, 75], [79, 66])
        b = hit(384, 0, [99, 138], [78, 78])
        self.assertEqual(check['variants'](a, b), {
            'anglesOnly': dict(angles=[144, 75], lagPx=[78, 78]),
            'distancesOnly': dict(angles=[99, 138], lagPx=[79, 66]),
            'both': dict(angles=[144, 75], lagPx=[79, 66])})
        rows = [dict(id='synthetic', views=dict(Left=dict(items=[a, b])))]
        geometry = check['layout'](rows)
        y, x = np.indices((384, 384))
        fields = []
        for source in (a, b):
            angles = np.deg2rad(source['angles'])
            axes = np.column_stack((np.sin(angles), -np.cos(angles)))
            kx, ky = np.linalg.solve(axes, .075/np.array(source['km']))
            fields.append(110 + 30*np.sin(2*np.pi*(kx*x+ky*y)))
        with patch.object(second_scan, 'grids', return_value=dict(Left=np.hstack(fields))):
            result, = check['transfers'](rows, geometry)
        for key, source, target, image in [('aInB', a, b, fields[1]), ('bInA', b, a, fields[0])]:
            self.assertTrue(sc.repeat(dr.fixed(image, target)))
            for mode in check['MODES']:
                spec = dict(angles=target['angles'] if mode == 'distancesOnly' else source['angles'],
                            km=target['km'] if mode == 'anglesOnly' else source['km'])
                response = result[key][mode]
                self.assertEqual({k: v for k, v in response.items() if k != 'crops'}, dr.fixed(image, spec))
            self.assertFalse(sc.repeat(result[key]['both']))

    def test_archive(self):
        doc = g.read(check['OUTPUT'])
        self.assertEqual((doc['job'], doc['addedAreaKm2']), ('B194-104', 0))
        self.assertEqual(doc['plan'], g.digest(check['PLAN'].read_bytes()))
        focus_overlap.check(doc['job'])
        focus = g.read(g.SURVEY/'B194-104-focus.json')
        detail = g.read(g.ROOT/focus['source'])
        self.assertEqual(doc['source'], detail['source'])
        self.assertEqual(doc['second'], g.identity(detail['records']))
        geometry = check['layout'](detail['records'])
        self.assertEqual(doc['geometry'], geometry)
        self.assertEqual(doc['geometrySHA256'], g.identity(geometry))
        self.assertEqual(doc['cropSize'], 320)
        self.assertEqual(doc['cropOriginsXY'], [[x, y] for y in (0, 32, 64) for x in (0, 32, 64)])
        self.assertEqual(len(doc['results']), len(geometry['pairs']))
        for pair in doc['results']:
            self.assertEqual(set(pair), {'aInB', 'bInA'})
            for result in pair.values():
                self.assertEqual(set(result), set(check['MODES']))
                for trial in result.values():
                    self.assertEqual(len(trial['crops']), 9)
                    self.assertEqual(trial['joint'], sum(trial['crops']))
        summary = doc['summary']
        self.assertEqual(summary, check['summary'](geometry['pairs'], doc['results']))
        for name in ('byField', 'byDetail'):
            self.assertEqual(sum(r['pairs'] for r in summary[name]), len(geometry['pairs']))
            for group in summary[name]:
                for mode in check['MODES']:
                    self.assertEqual(sum(group[mode]['joint0to9']), 2*group['pairs'])
