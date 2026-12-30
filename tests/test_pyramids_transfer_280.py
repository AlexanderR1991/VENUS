"""B166-280. Fixed offsets, masks, returns and matching cross-field comparisons."""
from itertools import combinations
import runpy
import unittest

import numpy as np

from tools import focus_overlap, survey_controls as sc, survey_directions as dr, survey_grid as g

move = runpy.run_path(str(g.SURVEY/'B166-280-transfer.py'))
cross = move['CROSS']
DISTANCES = [48, 96, 144, 192, 240, 288, 336, 384]
DIRECTIONS = {'east': [1, 0], 'west': [-1, 0], 'south': [0, 1], 'north': [0, -1]}


class Transfer280(unittest.TestCase):
    def test_return_requires_a_measured_failure(self):
        def path(states):
            return move['sequence']([dict(distancePx=d, strict=v) for d, v in zip(DISTANCES, states)])
        gap = path([None, True, None, True])
        self.assertIsNone(gap['firstFailurePx'])
        self.assertIsNone(gap['firstReturnPx'])
        self.assertEqual(gap['firstUnavailablePx'], 48)
        self.assertEqual(path([True, False, False, True, False, True, None]),
                         dict(firstFailurePx=96, firstReturnPx=192, firstUnavailablePx=336,
                              completeToReturn=True))
        self.assertEqual(path([False, None, True]),
                         dict(firstFailurePx=48, firstReturnPx=144, firstUnavailablePx=96,
                              completeToReturn=False))

    def test_corner_and_gap(self):
        angles = np.deg2rad([99, 138])
        kx, ky = np.linalg.solve(np.column_stack((np.sin(angles), -np.cos(angles))), [1/78, 1/78])
        y, x = np.indices((432, 432))
        grid = 95 + 30*np.cos(2*np.pi*(kx*x+ky*y))
        grid[400, 0] = 0
        origin = dict(field=[0, 0], angles=[99, 138], km=[5.85, 5.85])
        item, = move['view_results'](grid, [origin])
        self.assertTrue(item['origin']['strict'])
        first = item['rays']['east']['steps'][0]
        self.assertEqual(first['field'], [48, 0])
        self.assertEqual({k: v for k, v in first['result'].items() if k != 'crops'},
                         dr.fixed(grid[:384, 48:], origin))
        self.assertEqual(item['rays']['south']['steps'][0]['state'], 'gap')
        self.assertEqual(item['rays']['north']['steps'][0]['state'], 'edge')
        stats = move['summary']([item])
        self.assertEqual(stats['origins']['total'], 1)
        self.assertEqual(stats['disjoint']['edge'], 4)
        self.assertEqual([stats['overlap'][k] for k in ('edge', 'gap', 'available', 'strict')], [26, 1, 1, 1])
        self.assertEqual(move['measure'](np.ones((384, 384)), 0, 0, {}), ('flat', None))

    def test_geometry_and_archives(self):
        focus_overlap.check('B166-280')
        focus = g.read(g.SURVEY/'B166-280-focus.json')
        detail = g.read(g.ROOT/focus['source'])
        doc = g.read(move['TARGET'])
        exchanges = g.read(cross['TARGET'])
        for proof in (doc, exchanges):
            self.assertEqual((proof['job'], proof['addedAreaKm2']), ('B166-280', 0))
            self.assertEqual(proof['plan'], g.digest(cross['PLAN'].read_bytes()))
            self.assertEqual(proof['source'], detail['source'])
            self.assertEqual(proof['second'], g.identity(detail['records']))
        geometry = doc['geometry']
        self.assertEqual(geometry, move['layout'](detail['records']))
        self.assertEqual(doc['geometrySHA256'], g.identity(geometry))
        self.assertEqual((geometry['stepsPx'], geometry['directions']), (DISTANCES, DIRECTIONS))
        self.assertEqual(doc['summary'], move['summary'](doc['results']))
        self.assertEqual(doc['cropOriginsXY'], [[x, y] for y in (0, 32, 64) for x in (0, 32, 64)])
        self.assertEqual(doc['cropSize'], dr.SUB)
        for src, row in zip(geometry['origins'], doc['results'], strict=True):
            self.assertTrue(row['origin']['strict'])
            self.assertEqual(row['origin']['field'], src['field'])
            self.assertEqual(set(row['rays']), set(DIRECTIONS))
            for key, (u, v) in DIRECTIONS.items():
                ray = row['rays'][key]
                self.assertEqual({k: val for k, val in ray.items() if k != 'steps'}, move['sequence'](ray['steps']))
                for d, test in zip(DISTANCES, ray['steps'], strict=True):
                    self.assertEqual(test['distancePx'], d)
                    self.assertEqual(test['field'], [src['field'][0]+u*d, src['field'][1]+v*d])
                    self.assertEqual(test['state'] == 'complete', test['result'] is not None)
                    if test['state'] == 'complete':
                        result = test['result']
                        self.assertEqual(len(result['crops']), 9)
                        self.assertEqual(result['joint'], sum(result['crops']))
                        self.assertEqual(test['strict'], sc.repeat(result))
                    else:
                        self.assertIsNone(test['strict'])
        for d, group in zip(DISTANCES, doc['summary']['byDistance'], strict=True):
            self.assertEqual(group['sharedPixels'], 384*(384-d))
            self.assertEqual(group['total'], 4*len(geometry['origins']))
            self.assertEqual(group['total'], sum(group[k] for k in ('edge', 'gap', 'flat', 'available')))
            self.assertEqual(group['available'], group['strict']+group['failed'])

    def test_local_pairs_and_displacements_agree(self):
        shifts = g.read(move['TARGET'])
        doc = g.read(cross['TARGET'])
        self.assertEqual(doc['groups'], cross['summary'](doc['pairs']))
        lookup = {}
        for origin, result in zip(shifts['geometry']['origins'], shifts['results'], strict=True):
            lookup[origin['window'], origin['look'], *origin['field']] = result
        expected = [(a, b) for a, b in combinations(lookup, 2) if a[:2] == b[:2]]
        seen = []
        for pair in doc['pairs']:
            key = pair['window'], pair['look']
            a, b = pair['a'], pair['b']
            seen.append(((*key, *a['field']), (*key, *b['field'])))
            self.assertTrue(cross['geometry'](a, b).items() <= pair.items())
            for src, dst, direction in ((a, b, 'aInB'), (b, a, 'bInA')):
                trial = pair[direction]
                self.assertEqual(trial['changed'], sum(i != 0 for i in trial['deltaPx']))
                self.assertEqual(trial['mirror'] is None, any(i < 21 or i > 79 for i in trial['mirrorPx']))
                series = lookup[(*key, *src['field'])]
                for ray in series['rays'].values():
                    for sample in ray['steps']:
                        if sample['field'] == dst['field']:
                            self.assertEqual({k: v for k, v in sample['result'].items() if k != 'crops'},
                                             trial['both'])
        self.assertCountEqual(seen, expected)
