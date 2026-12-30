"""Both landing pages use the same projected A3 span, in pixel centres."""
import json
import math
from pathlib import Path
import re
import unittest

import numpy as np
from scipy.ndimage import gaussian_filter

from tools.correlate import read, step

ROOT = Path(__file__).resolve().parents[1]


class MaxwellEdgeTests(unittest.TestCase):
    def test_short_light_to_dark_edge(self):
        sites = json.loads((ROOT/'atlas/registered.json').read_text(encoding='utf-8'))
        tile = next(r['tile'] for r in sites if r['id'] == 'PIA00149')
        a3 = read(tile)[:384, 768:1152]
        for sigma in (1.3, 1.0, 0.7):
            with self.subTest(sigma=sigma):
                # Include one row above and below the small triangle. The
                # brighter gap separates it from the long streak above.
                dx = np.gradient(gaussian_filter(a3, sigma), axis=1)[226:238, 238:247]
                rows = np.flatnonzero(dx.min(axis=1) < -5) + 226
                self.assertEqual(rows.tolist(), list(range(227, 237)))
                ends = [(238 + dx[y-226].argmin(), y) for y in (rows[0], rows[-1])]
                self.assertEqual(ends, [(241 if sigma == 1.3 else 240, 227), (243, 236)])
                km = math.dist(*ends) * step
                self.assertAlmostEqual(km, math.dist(*ends) * (576 / 384) * (5 / 100))
                self.assertEqual(round(km * 1000, -2), 700)

    def test_header_measurement(self):
        for filename in ('index.html', 'en.html'):
            page = (ROOT/'site'/filename).read_text(encoding='utf-8')
            self.assertEqual(page.count('<g class="edge-span">'), 1)
            markup = page.split('<g class="edge-span">')[1].split('</g>')[0]
            markers = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', markup)
            self.assertEqual([(float(x)-.5, float(y)-.5) for x, y in markers], [(241, 227), (243, 236)])
            self.assertEqual(re.findall(r'<span class="edge-length"[^>]*>([^<]+)', page), ['≈ 700 m'])

    def test_interactive_windows_and_offline_bundle(self):
        module = (ROOT/'site/maxwell.js').read_text(encoding='utf-8')
        windows = [tuple(map(int, box.split(','))) for box in re.findall(r'box:\[([\d,]+)\]', module)]
        self.assertEqual(windows, [(964, 154, 100, 100), (904, 270, 184, 144), (998, 446, 84, 84)])
        for x, y, width, height in windows:
            self.assertTrue(854 <= x < x+width <= 854+420)
            self.assertTrue(124 <= y < y+height <= 124+420)
        # A3 starts at (768, 0) in the corrected full raster.
        x, y, width, height = windows[0]
        for col, row in [(241, 227), (243, 236)]:
            self.assertTrue(x <= col+768 < x+width)
            self.assertTrue(y <= row < y+height)
        bundle = (ROOT/'VENUS-01.html').read_bytes()
        self.assertEqual(bundle, (ROOT/'site/VENUS-01.html').read_bytes())
        self.assertTrue(module.encode() in bundle, 'Refresh the offline atlas with the current Maxwell module')
