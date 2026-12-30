"""Small deterministic controls for terrain context. Never use as a Venus detection rate."""
import json
import unittest

import numpy as np

from tools.terrain_predict import compare, scan


class TestTerrainPredict(unittest.TestCase):
    def test_incomplete_coverage_and_invalid_values(self):
        for bad in ([], [[256]], [[-1]], [[np.inf]], np.zeros((1, 2, 3))):
            with self.assertRaises(ValueError):
                scan(bad)
        for missing in (np.full((64, 64), np.nan), np.zeros((9, 9))):
            r = scan(missing)
            self.assertEqual(r['eligible'], 0)
            self.assertIsNone(r['background'])
            self.assertEqual(r['metrics'], {})
            self.assertEqual(compare(r, [r])['matched'], 0)

    def test_no_hole_edges_and_no_fictitious_rooms(self):
        z = np.full((160, 160), 96.)
        z[:, 75:80] = np.nan
        r = scan(z)
        self.assertEqual(r['boxes']['occupied'], [0]*4)
        self.assertIsNone(r['boxes']['slope'])
        self.assertEqual(r['spaces']['count'], 0)
        self.assertEqual(r['strips']['count'], 0)
        self.assertEqual(r['network']['segments'], 0)
        self.assertIsNone(r['metrics']['repeatFraction'])

    def test_cavity_and_missing_interior(self):
        z = np.full((160, 160), 88.)
        z[40:120, 40:120] = 180
        r = scan(z)
        self.assertEqual(r['spaces']['count'], 1)
        self.assertGreater(r['spaces']['examples'][0]['pixels'], 4800)
        self.assertTrue(.7 < r['boxes']['slope'] < 1.4)
        self.assertEqual(r['strips']['count'], 0)
        z[80, 80] = np.nan
        self.assertEqual(scan(z)['spaces']['count'], 0)

    def test_axis_warning_network_and_json_roundtrip(self):
        z = np.full((256, 256), 80.)
        z[80:83, :] = z[135:138, :] = z[:, 97:100] = 180
        r = scan(z)
        self.assertEqual(r, scan(z.copy()))
        self.assertEqual(json.loads(json.dumps(r, allow_nan=False)), r)
        self.assertGreaterEqual(r['network']['rightAngles'], 2)
        self.assertGreaterEqual(r['network']['links'], 1)
        self.assertEqual(r['strips']['count'], 6)
        step = np.full((96, 96), 90.)
        step[:, 40:] += 32
        for data, axis in [(step, 'x'), (step.T, 'y')]:
            self.assertEqual(scan(data)['strips']['examples'],
                             [dict(axis=axis, index=40, sign=1, fraction=1.)])

    def test_two_rotated_groups_and_missing_support(self):
        z = np.full((240, 240), 80.)
        for x, y in [(40, 40), (70, 50), (50, 70), (190, 160), (180, 190), (160, 170)]:
            z[y-2:y+3, x-2:x+3] = 200
        r = scan(z)['triangles']
        self.assertEqual((r['groups'], r['pairs'], r['repeats']), (2, 1, 1))
        z[54, 54] = np.nan
        self.assertEqual(scan(z)['triangles']['pairs'], 0)

    def test_matched_controls_deduplicate_and_abstain(self):
        def flat(value, size=96):
            return scan(np.full((size, size), value))
        target = flat(90)
        panel = [flat(x) for x in range(91, 96)]
        noise = scan(np.random.default_rng(42).integers(50, 130, (96, 96)))
        short = compare(target, [target, noise, flat(200), flat(90, 150), panel[0], *panel[:4]])
        self.assertEqual((short['distinctOthers'], short['matched']), (7, 4))
        self.assertIsNone(short['counts']['rightAngles']['atLeast'])
        full = compare(target, panel)
        self.assertEqual(full['counts']['rightAngles'], dict(n=5, atLeast=5))
        self.assertEqual(full['counts']['boxSlope'], dict(n=0, atLeast=None))
        with self.assertRaises(ValueError):
            compare(target, [dict(target, schema='older')])
