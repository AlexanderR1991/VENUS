"""Small, offline checks. The full seven-background experiment runs separately."""
from collections import Counter
import json
import unittest

import numpy as np

from tools.benchmark_sidelook import CHANNELS, OUTPUT, PILOT, fresh_positions, render
from tools.pyramid_injection import inject
from tools.pyramid_layers import pyramid_scan
from tools.pyramid_recovery import matches
from tools.pyramid_sidelook import combine, combined_scan, measure, sidelook_scan


class SidelookTests(unittest.TestCase):
    def setUp(self):
        self.base = np.full((256, 256), 120, dtype='f')
        self.truth = [(122, 130, 64, 37.)]

    def test_adjacent_and_reverse_contrast(self):
        for deg in (0., 37., 88., 121.):
            truth = [(122, 130, 64, deg)]
            z = render(self.base, truth, 50, 'B')
            for image in (z, 255-z):
                rows, counts = sidelook_scan(image)
                self.assertEqual(len(rows), 1)
                self.assertEqual(matches(truth, rows), set(truth))
                self.assertTrue(rows[0]['four_face'])
                self.assertEqual(counts['tested']+counts['masked_or_border'], counts['proposed'])
                self.assertLessEqual(abs((rows[0]['split_deg']-deg-135+90) % 180-90), 10)

    def test_lookalikes(self):
        for shape in ('flat', 'split_disk', 'split_rectangle'):
            z = render(self.base, self.truth, 50, shape)
            self.assertFalse(sidelook_scan(z)[0], shape)
        z = render(self.base, self.truth, 50, 'two_tone')
        rows, _ = sidelook_scan(z)
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]['four_face'])
        self.assertFalse(combined_scan(z, strict=True)[0])

    def test_missing_data_and_invalid_input(self):
        z = render(self.base, self.truth, 50, 'B')
        z[130, 122] = np.nan
        for g in (z, self.base, np.full_like(z, np.nan), self.base[:8, :8]):
            self.assertFalse(sidelook_scan(g)[0])
        for bad in ([], np.zeros((3, 5, 6)), [[256]], [[-1]], [[np.inf]]):
            with self.assertRaises(ValueError):
                sidelook_scan(bad)

    def test_batch_isolation(self):
        z = render(self.base, self.truth, 60, 'B')
        first = measure(z, self.truth)[0]
        batch = measure(z, [(60, 60, 32, 0), *self.truth, (178, 160, 64, 90)])
        np.testing.assert_allclose(first, batch[1], atol=1e-5)

    def test_old_channel_unchanged(self):
        z = render(self.base, self.truth, 50, 'A')
        original, _ = pyramid_scan(z)
        self.assertTrue(original)
        self.assertEqual(combined_scan(z)[0], original)
        extra = dict(original[0], score=1., via='sidelook')
        self.assertEqual(combine(original, [extra]), original)

    def test_geometry_and_pilot_parity(self):
        base = np.full((768, 1536), 120, dtype='f')
        for i in range(7):
            control = base.copy()
            pilot = inject(control, np.random.default_rng(PILOT+i), 40)
            np.testing.assert_array_equal(render(base, pilot, 40, 'A'), control)
            fresh = fresh_positions(i)
            self.assertEqual(len(fresh), 12)
            for x, y, d, _ in fresh:
                for a, b, side, _ in pilot:
                    self.assertGreater(np.hypot(x-a, y-b), (d+side)/np.sqrt(2))

    def test_published_totals(self):
        report = json.loads(OUTPUT.read_text(encoding='utf-8'))
        self.assertEqual(len({t['id'] for t in report['tiles']}), 7)
        self.assertEqual(len(report['totals']), 17)
        for key, actual in report['totals'].items():
            total = Counter()
            for tile in report['tiles']:
                total.update(tile['counts'][key])
            self.assertEqual(dict(total), actual)
            self.assertEqual(actual['inserted'], 0 if key == 'unaltered' else 84)
            for channel in CHANNELS:
                self.assertLessEqual(actual[channel], actual['inserted'])
                self.assertGreaterEqual(actual[channel+'_unmatched'], 0)
            self.assertLessEqual(actual['v1'], actual['combined_strict'])
            self.assertLessEqual(actual['combined_strict'], actual['combined'])


if __name__ == '__main__':
    unittest.main()
