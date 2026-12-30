"""Regression cases for the independent, numerical projection lab."""
import json
import unittest

import numpy as np
from scipy import ndimage as ndi

from tools import virtual_magellan as vm


class TestVirtualMagellan(unittest.TestCase):
    def test_scale_and_layout(self):
        z = vm.terrain('giza8')
        components, n = ndi.label(z > 0)
        self.assertEqual(n, 3)
        centres = ndi.center_of_mass(z, components, [1, 2, 3])
        first = np.array(centres[0])
        for (dy, dx), (east, south) in zip(np.array(centres[1:])-first,
                                           [(-13165.8, 13931.6), (-22616, 29102)]):
            np.testing.assert_allclose([dx*vm.STEP, dy*vm.STEP],
                                       np.array([east, south])*.0254*8, atol=vm.STEP)
        self.assertLess(vm.SIDE/75, 4)
        self.assertGreater(vm.SIDE*8/75, 20)
        self.assertLess(vm.terrain('giza8', 'worn').max(), z.max())
        self.assertAlmostEqual(vm.terrain('giza8', 'buried').max(), .6*z.max())

    def test_flat_and_mirror(self):
        z = np.zeros((12, 72))
        flat, info = vm.project(z, 'Left', 25.)
        np.testing.assert_allclose(flat, 128)
        self.assertEqual(info, dict(shadowCells=0, reversedSteps=0))
        z[:, 31:35] = 165
        a, meta = vm.project(z, 'Left', 25.)
        b, other = vm.project(z[:, ::-1], 'Right', 25.)
        np.testing.assert_allclose(a, b[:, ::-1])
        self.assertEqual(meta, other)
        self.assertGreater(meta['shadowCells'], 0)
        self.assertGreater(meta['reversedSteps'], 0)
        self.assertFalse(np.allclose(vm.project(z, 'Left', 40.)[0], a))

    def test_layover_without_shadow(self):
        # A 45 degree slope crosses the 25 degree layover limit but not the 65 degree shadow limit.
        z = np.tile(vm.STEP*np.maximum(0, 5-abs(np.arange(60)-30)), (9, 1))
        _, info = vm.project(z, 'Left', 25.)
        self.assertEqual(info['shadowCells'], 0)
        self.assertGreater(info['reversedSteps'], 0)

    def test_frozen_prediction(self):
        a = np.array([[1., 0.], [1., 0.]])
        b = a.T
        templates = {'a': (vm._unit(a), vm._unit(a)), 'b': (vm._unit(b), vm._unit(b))}
        r = vm.compare(a, b, templates)
        self.assertEqual((r['leftChoice'], r['leftRunnerUp']), ('a', 'b'))
        self.assertLess(r['rightMargin'], 0)

    def test_noise_and_invalid_inputs(self):
        z = np.zeros((30, 30))
        def noisy(seed):
            return vm.project(z, 'Left', 30., np.random.default_rng(seed))[0]
        np.testing.assert_array_equal(noisy(1), noisy(1))
        self.assertFalse(np.array_equal(noisy(1), noisy(2)))
        for args in [(z, 'West', 31), (z, 'Left', 0), (z, 'Left', np.nan),
                     (z[:5], 'Left', 30), (z+np.nan, 'Right', 30)]:
            with self.assertRaises(ValueError):
                vm.project(*args)

    def test_benchmark(self):
        result = vm.benchmark()
        json.dumps(result, allow_nan=False)
        self.assertTrue(result['synthetic'])
        self.assertEqual(result['addedAreaKm2'], 0)
        self.assertEqual(len(result['cases']), len(vm.STATES)*len(vm.KINDS))
        self.assertTrue(any(c['standardLeft']['tested'] for c in result['cases']))
        by_id = {(r['scene'], r['state']): r for r in result['cases']}
        self.assertEqual(by_id['giza8', 'fresh']['leftChoice'], 'giza8')
        self.assertGreater(by_id['giza8', 'fresh']['rightMargin'], .1)
        self.assertLess(by_id['giza', 'fresh']['leftCorrelation'], .1)


if __name__ == '__main__':
    unittest.main()
