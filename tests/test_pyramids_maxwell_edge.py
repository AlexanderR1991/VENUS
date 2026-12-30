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
    def test_header_scale_and_dark_to_light_endpoints(self):
        sites = json.loads((ROOT/'atlas/registered.json').read_text(encoding='utf-8'))
        tile = next(r['tile'] for r in sites if r['id'] == 'PIA00149')
        a3 = read(tile)[:384, 768:1152]
        gradient = np.gradient(gaussian_filter(a3, 1.3), axis=1)
        ends = [(237, 192), (251, 234)]
        for x, y in ends:
            # At the two manually selected rows, check a rising edge nearby.
            self.assertGreater(gradient[y, x], 0)
            self.assertEqual(np.argmax(gradient[y, x-3:x+4]), 3)
        km = math.dist(*ends) * step
        self.assertAlmostEqual(km, math.dist(*ends) * (576 / 384) * (5 / 100))
        for filename, decimal in [('index.html', ','), ('en.html', '.')]:
            page = (ROOT/'site'/filename).read_text(encoding='utf-8')
            markup = page.split('<g class="edge-span">')[1].split('</g>')[0]
            markers = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', markup)
            self.assertEqual([(float(x)-.5, float(y)-.5) for x, y in markers], ends)
            distance = f'{km:.1f}'.replace('.', decimal)
            self.assertIn(f'≈ {distance} km</span>', page)

    def test_interactive_windows_and_offline_bundle(self):
        module = (ROOT/'site/maxwell.js').read_text(encoding='utf-8')
        windows = [tuple(map(int, box.split(','))) for box in re.findall(r'box:\[([\d,]+)\]', module)]
        context = [(94, 34, 66, 83), (37, 127, 169, 123), (138, 353, 47, 38)]
        self.assertEqual(windows[:3], [(885+x, 120+y, w, h) for x, y, w, h in context])
        self.assertEqual(len(windows), 5)
        for x, y, width, height in windows:
            self.assertTrue(854 <= x < x+width <= 854+420)
            self.assertTrue(124 <= y < y+height <= 124+420)
        # Both endpoints of the independent eastern wedge in overview.md.
        x, y, width, height = windows[3]
        for col, row in [(524, 228), (557, 261)]:
            self.assertTrue(x <= col+1570*1536/3634 < x+width)
            self.assertTrue(y <= row+39 < y+height)
        bundle = (ROOT/'VENUS-01.html').read_bytes()
        self.assertEqual(bundle, (ROOT/'site/VENUS-01.html').read_bytes())
        self.assertIn(module.encode(), bundle)
