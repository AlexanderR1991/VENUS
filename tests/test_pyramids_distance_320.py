"""Frozen V233 pairs, missing controls and second-look overlaps in B151-320."""
import runpy
import unittest

import numpy as np

from tools import focus_overlap, second_scan, survey_controls as sc, survey_directions as dr, survey_grid as g

check = runpy.run_path(str(g.SURVEY/'B151-320-distance.py'))


class DirectionControls320(unittest.TestCase):
    def test_single_wave_per_template(self):
        templates, _ = check['references']()
        self.assertEqual(templates, {
            'V233-137': dict(angles=[99, 138], km=[5.85, 5.85], lagPx=[78, 78]),
            'V233-138': dict(angles=[144, 75], km=[5.925, 4.95], lagPx=[79, 66])})
        y, x = np.indices((dr.N, dr.N))
        for key, spec in templates.items():
            angles = np.deg2rad(spec['angles'])
            axes = np.column_stack((np.sin(angles), -np.cos(angles)))
            # Both displacements advance the same family of stripes by one period.
            kx, ky = np.linalg.solve(axes, 1/np.array(spec['lagPx']))
            wave = 110 + 30*np.sin(2*np.pi*(kx*x+ky*y))
            results = check['DISTANCE']['measure'](wave, templates)
            self.assertEqual([k for k, v in results.items() if sc.repeat(v)], [key])
            for name, response in results.items():
                self.assertEqual(dr.fixed(wave, templates[name]),
                                 {k: v for k, v in response.items() if k != 'crops'})
            wave[0, 0] = 0
            self.assertIsNone(check['DISTANCE']['measure'](wave, templates))

    def test_reverses_and_touching_edges(self):
        passed = dict(full=True, alternate=True, joint=9)
        items = [dict(x=0, y=0, kind='baseline', opposite=passed),
                 dict(x=192, y=0, kind='offset', opposite=None),
                 dict(x=384, y=0, kind='recovered', opposite=dict(passed, joint=8)),
                 dict(x=192, y=0, kind='unusual')]
        view = dict(items=items, tested=4, valid=3, originalValid=2)
        result = check['local_counts']([dict(views=dict(Left=view))])
        self.assertEqual([result[k] for k in ('directionPairs', 'overlappingPairs', 'texture')], [3, 2, 1])
        self.assertEqual([result[k] for k in ('strictOpposite', 'failedOpposite', 'missingOpposite')], [1]*3)
        pairs = [dict(views=dict(Left=dict(test=passed), Right=v)) for v in
                 (dict(test=passed), dict(test=dict(passed, full=False)), None)]
        counts = check['summary'](pairs, 'test')
        self.assertEqual([counts[k] for k in ('strictViews', 'strictBoth', 'strictOpposite',
                                              'failedOpposite', 'missingOpposite')], [4, 1, 2, 1, 1])

    def test_exploratory_exchange(self):
        doc = g.read(check['OUTPUT'])
        self.assertTrue(doc['cross']['exploratory'])
        pairs = doc['cross']['pairs']
        self.assertEqual(len(pairs), doc['local']['directionPairs'])
        self.assertEqual([p['window'] for p in pairs], ['V151-321', 'V151-322', 'V151-326', 'V151-327'])
        for pair in pairs:
            a, b = pair['trials']
            self.assertTrue(sc.repeat(a['own']) and sc.repeat(b['own']))
            self.assertEqual(pair['sharedXY'], [max(0, dr.N-abs(x-y)) for x, y in
                                                zip(a['origin'], b['origin'], strict=True)])
        overlap, = (p for p in pairs if all(p['sharedXY']))
        self.assertEqual(overlap['sharedXY'], [280, 384])
        self.assertEqual([t['origin'] for t in overlap['trials']], [[472, 0], [576, 0]])
        self.assertEqual([t['other'] for t in overlap['trials']],
                         [dict(joint=1, full=v, alternate=False) for v in (True, False)])

    def test_evidence_without_cache(self):
        doc = g.read(check['OUTPUT'])
        templates, origins = check['references']()
        self.assertEqual((doc['templates'], doc['references']), (templates, origins))
        self.assertEqual(doc['plan'], g.digest(check['PLAN'].read_bytes()))
        self.assertEqual((doc['job'], doc['addedAreaKm2']), ('B151-320', 0))
        source = g.read(g.ROOT/doc['source'])
        self.assertEqual(doc['payload_sha256'], g.identity(source['records']))
        self.assertEqual(doc['cropOriginsXY'], [[x, y] for y in (0, 32, 64) for x in (0, 32, 64)])
        self.assertEqual(doc['cropSize'], dr.SUB)
        expected = []
        for row in source['records']:
            h, w = row['shape']
            expected.extend((row['id'], chr(65+j)+str(i+1))
                            for j in range(h//dr.N) for i in range(second_scan.width(w)//dr.N))
        rows = doc['records']
        self.assertEqual([(r['id'], r['field']) for r in rows], expected)
        for row in rows:
            self.assertEqual(set(row['views']), set(g.LOOKS))
            for side, values in row['views'].items():
                if row['validPixels'][side] < dr.N**2:
                    self.assertIsNone(values)
                if values is not None:
                    self.assertEqual(set(values), set(templates))
                    for response in values.values():
                        self.assertEqual(len(response['crops']), 9)
                        self.assertEqual(response['joint'], sum(response['crops']))
        self.assertEqual(doc['summary'], {k: check['summary'](rows, k) for k in templates})
        focus_overlap.check(doc['job'])
        focus = g.read(g.SURVEY/'B151-320-focus.json')
        detail = g.read(g.ROOT/focus['source'])
        self.assertEqual(doc['second'], g.identity(detail['records']))
        self.assertEqual(doc['local'], check['local_counts'](detail['records']))
        for summary in doc['summary'].values():
            self.assertEqual(summary['validViews'], doc['local']['standardValid'])
        self.assertEqual(focus['summary']['boards'],
                         sum(doc['local'][k] for k in (*check['KINDS'], 'texture')))
