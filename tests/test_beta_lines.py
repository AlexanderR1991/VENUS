"""Regression checks for the Beta out-of-training windows."""
import unittest

import numpy as np

from tools import beta_lines as beta


class BetaLinesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.grids, cls.hashes = beta.load()
        cls.lines = beta.read_json(beta.OVERLAYS)
        cls.report = beta.read_json(beta.REPORT)

    def test_training_split(self):
        variant = beta.fit_variant(self.model)
        self.assertEqual(self.report['baseline_sha256'], beta.FROZEN)
        self.assertEqual(self.hashes, self.report['sources'])
        self.assertEqual(variant['train'], self.model['train'])
        self.assertFalse(set(self.hashes.values()) & set(self.model['sources'].values()))
        self.assertEqual(len(variant['train']), 7)
        self.assertEqual(variant['threshold'], self.model['threshold'])
        self.assertEqual(variant['rows'], 2688)
        self.assertEqual(variant['interrupted_rows'], 224)
        self.assertEqual(variant['weighted_rows'], 3360)
        np.testing.assert_allclose(variant['weights'], self.report['variant']['weights'],
                                   atol=1e-7)

    def test_blind_scan(self):
        self.assertEqual(beta.scan(self.grids, self.model), self.lines)
        self.assertEqual({k:len(v) for k,v in self.lines.items()},
                         {'BETA-N': 1, 'BETA-E': 0, 'BETA-SE': 0})
        hit, = self.lines['BETA-N']
        h, w = self.grids['BETA-N'].shape
        east = (hit['x2'] - hit['x1'])*w
        north = (hit['y1'] - hit['y2'])*h
        self.assertAlmostEqual(beta.radar.STEP*np.hypot(east, north), hit['km'], places=4)
        self.assertAlmostEqual(np.degrees(np.arctan2(east, north)) % 180, hit['deg'], places=4)
        self.assertTrue(all(0 <= hit[k] <= 1 for k in ('x1','y1','x2','y2')))

    def test_paired_evaluation(self):
        self.assertEqual(set(self.report['seeds'].values()), {350131, 350132, 350133})
        samples = []
        for k, grid in self.grids.items():
            batch = beta.radar.examples(grid, 'SIM' + str(beta.OFFSETS[k]))
            actual = beta.compare([batch], self.model, self.report['variant'])
            self.assertEqual(actual, self.report['windows'][k])
            samples.append(batch)
        total = beta.compare(samples, self.model, self.report['variant'])
        self.assertEqual(total, self.report['total'])
        old, new = total['baseline'], total['variant']
        for result in (old, new):
            self.assertEqual(result['tp'] + result['fn'], 576)
            self.assertEqual(result['fp'] + result['tn'], 576)
            self.assertEqual(result['by_pattern']['interrupted']['accepted'], result['fp'])
        self.assertEqual(total['corrected'], 4)
        self.assertEqual(total['regressed'], 18)
        self.assertEqual((new['tp'] + new['tn'])-(old['tp'] + old['tn']),
                         total['corrected']-total['regressed'])


if __name__ == '__main__':
    unittest.main()
