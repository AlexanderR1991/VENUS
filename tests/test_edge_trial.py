import unittest

import numpy as np

from tools.edge_trial import (Raster, bounds, decisions, line_test, load_strip,
                              panels, patch, read_json, sources, ROOT)


class Edges(unittest.TestCase):
    def test_strip_separation_and_coverage(self):
        def disjoint(p, q):
            x, y, w, h = p
            a, b, c, d = q
            return x+w <= a or a+c <= x or y+h <= b or b+d <= y
        occupied = [s['tile']['window'] for s in read_json(ROOT/'atlas/registered.json')]
        seen = complete = 0
        for _, path, row in sources():
            window = row['window']
            self.assertTrue(all(disjoint(window, other) for other in occupied))
            occupied.append(window)
            dn = load_strip(path, row)
            for _, tile, geo in panels(dn, row):
                self.assertGreater(geo['east'], geo['west'])
                seen += 1
                complete += int(tile.min() > 0)
            for name in ('east', 'west', 'north', 'south'):
                if name in row:
                    self.assertAlmostEqual(bounds(window)[name], row[name])
        self.assertEqual((len(occupied), seen, complete), (13, 40, 36))

    def test_four_rotations_and_network(self):
        blank = np.full((224, 224), 135., dtype='f')
        pos, axis = 112+112j, 48*np.exp(.39j)
        for k in range(4):
            for mode, counts in [('intact', (4, 4)), ('one', (3, 3)),
                                 ('two', (2, 2)), ('absent', (0, 0)),
                                 ('network', (4, 0))]:
                r = Raster(patch(blank, pos, axis, (-1)**k, k, mode))
                line = line_test(r, r.smooth(48), pos, axis)
                with self.subTest(k=k, mode=mode):
                    self.assertEqual((line['supported'], line['bounded']), counts)
                    if mode == 'one':
                        self.assertEqual(np.argmin(line['edges']), k)
                    self.assertFalse(decisions(False, line)['open3'])
        self.assertTrue((blank == 135).all())

    def test_incomplete_outer_window(self):
        z = np.full((200, 200), 100., dtype='f')
        z[100, 147] = np.nan
        r = Raster(z)
        partial = line_test(r, r.smooth(40), 100+100j, 40)
        self.assertIsNone(partial['beyond'])
        self.assertIsNone(decisions(True, partial)['bounded3'])
        self.assertIsNone(line_test(r, r.smooth(40), 130+100j, 40))

    def test_atlas_remainders(self):
        dn = np.arange(384*1538).reshape(384, 1538)
        row = dict(window=[260095, 26369, 1538, 384])
        parts = list(panels(dn, row))
        self.assertEqual([p.shape[1] for _, p, _ in parts], [384, 385, 384, 385])
        np.testing.assert_array_equal(np.hstack([p for _, p, _ in parts]), dn)
        for left, right in zip(parts, parts[1:]):
            self.assertAlmostEqual(left[2]['east'], right[2]['west'])
        self.assertAlmostEqual(parts[-1][2]['east'], bounds(row['window'])['east'])
