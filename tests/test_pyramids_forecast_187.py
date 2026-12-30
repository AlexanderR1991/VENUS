"""Frozen V233-137 prediction, including a single-stripe control."""
import runpy
import unittest

import numpy as np

from tools import focus_overlap, survey_controls as sc, survey_directions as dr, survey_grid as g

check = runpy.run_path(str(g.SURVEY/'B187-296-distance.py'))


class Forecast187Test(unittest.TestCase):
    def test_one_family_of_stripes_can_reproduce_each_pair(self):
        templates, _ = check['references']()
        self.assertEqual(list(templates), ['78-78', '58-78', '78-53', '58-53'])
        y, x = np.indices((dr.N, dr.N))
        angles = np.deg2rad([99, 138])
        axes = np.column_stack((np.sin(angles), -np.cos(angles)))
        # Each displacement advances the same one-dimensional wave by one cycle.
        for key in templates:
            first, second = map(int, key.split('-'))
            kx, ky = np.linalg.solve(axes, (1/first, 1/second))
            image = 110 + 30*np.sin(2*np.pi*(kx*x+ky*y))
            results = check['measure'](image, templates)
            self.assertEqual([k for k, v in results.items() if sc.repeat(v)], [key])
            if key == '78-78':
                for name, spec in templates.items():
                    self.assertEqual(dr.fixed(image, spec), {k: v for k, v in results[name].items()
                                                             if k != 'crops'})

    def test_one_missing_value_excludes_the_whole_field(self):
        image = np.indices((dr.N, dr.N))[0].astype(float) % 128 + 1
        image[0, 0] = 0
        self.assertIsNone(check['measure'](image, {}))
        self.assertIsNone(check['measure'](None, {}))

    def test_receipt_without_cache(self):
        doc = g.read(check['OUTPUT'])
        templates, origin = check['references']()
        self.assertEqual((doc['templates'], doc['reference']), (templates, origin))
        self.assertEqual(doc['plan'], g.digest(check['PLAN'].read_bytes()))
        self.assertEqual(doc['payload_sha256'], g.identity(g.read(g.ROOT/doc['source'])['records']))
        self.assertEqual((doc['primary'], doc['addedAreaKm2']), ('78-78', 0))
        expected = [(f'V187-{i}', f'{a}{b}') for i in range(296, 304) for a in 'AB' for b in range(1, 5)]
        self.assertEqual([(r['id'], r['field']) for r in doc['records']], expected)
        self.assertEqual(doc['cropOriginsXY'], [[x, y] for y in (0, 32, 64) for x in (0, 32, 64)])
        self.assertEqual(doc['summary'], {k: check['summarise'](doc['records'], k) for k in templates})
        for row in doc['records']:
            for side, values in row['views'].items():
                if row['validPixels'][side] < dr.N**2:
                    self.assertIsNone(values)
                if values is not None:
                    self.assertEqual(set(values), set(templates))
                    for response in values.values():
                        self.assertEqual(len(response['crops']), 9)
                        self.assertEqual(response['joint'], sum(response['crops']))
        focus_overlap.check('B187-296')
        self.assertEqual(doc['second'], g.read(g.SURVEY/'B187-296-focus.json')['digest'])
