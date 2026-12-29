"""Known geometry and counterexamples for the second search tier."""
import unittest
import numpy as np
from tools.pyramid_grid import grid_scan, grid_score, LIMIT


def scene(angle, dx=32, dy=24, kind='grid', strength=70):
    y, x = np.mgrid[-128:128, -128:128].astype('f')
    a = np.deg2rad(angle)
    u, v = x*np.cos(a)+y*np.sin(a), y*np.cos(a)-x*np.sin(a)

    def stripe(z, d):
        return np.maximum(0, 1-abs(z-d)/2.8)

    col = stripe(u, 0)
    row = stripe(v, 0)
    if kind == 'tee':
        col *= v >= 0
    if kind == 'frame':
        col *= 0
        row *= 0
    if kind == 'parallel':
        row *= 0
    if kind not in ('tee', 'cross'):
        col += stripe(u, dx)+stripe(u, -dx*(.6 if kind == 'uneven' else 1))
        if kind != 'parallel':
            row += stripe(v, dy)+stripe(v, -dy)
    col *= abs(v) <= dy
    row *= abs(u) <= dx
    if kind == 'missing':
        col[(u > dx/2) & (v > 0)] = 0
    noise = np.random.default_rng(42).normal(0, 6, x.shape)
    return (120 + strength*np.maximum(col, row) + noise).astype('f')


class GridTest(unittest.TestCase):
    def test_recover(self):
        for angle, dx, dy, signal in [(0, 32, 24, 70), (17, 26, 34, -70),
                                      (46, 34, 24, 70), (70, 32, 32, 70),
                                      (89, 48, 69, 70)]:
            with self.subTest(angle=angle):
                grid = scene(angle, dx, dy, strength=signal)
                rows, counts = grid_scan(grid)
                self.assertEqual(len(rows), 1, counts)
                hit = rows[0]
                self.assertLess(np.hypot(hit['x']-128, hit['y']-128), 2)
                self.assertLess(abs(hit['deg']-angle), 4)
                self.assertAlmostEqual(hit['width_px'], 2*dx, delta=4)
                self.assertAlmostEqual(hit['height_px'], 2*dy, delta=4)
                self.assertEqual(grid_score(grid, hit), hit['score'])
                self.assertGreaterEqual(grid_score(255-grid, hit), LIMIT)
                self.assertLess(grid_score(np.roll(grid, 9, axis=1), hit), LIMIT)

    def test_counterexamples(self):
        for kind in ('tee', 'cross', 'parallel', 'frame', 'uneven', 'missing'):
            self.assertFalse(grid_scan(scene(35, kind=kind))[0], kind)
        self.assertFalse(grid_scan(scene(20, strength=5))[0])

    def test_mask(self):
        grid = scene(0)
        hit = grid_scan(grid)[0][0]
        grid[130, 124] = np.nan
        self.assertIsNone(grid_score(grid, hit))
        self.assertFalse(grid_scan(grid)[0])
        self.assertFalse(grid_scan(grid[:10, :10])[0])
        grid.fill(np.nan)
        self.assertFalse(grid_scan(grid)[0])


if __name__ == '__main__':
    unittest.main()
