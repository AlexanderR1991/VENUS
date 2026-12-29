"""Variable-width FMAP edge, fixed transfer and local angular controls."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

import numpy as np

from tools import pyramid_strip as strip, survey_controls as sc, survey_grid as g
from tools import survey_directions as dr
from tools.edge_trial import bounds
from tools.pyramid_atlas import point


class EdgeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(g.SURVEY/'B078-240-check.py'))
        cls.tiles = g.windows('B078-240')

    def test_exact_width_and_no_wrap(self):
        tiles = [g.windows('B078-232')[-1], *self.tiles]
        strip.check_layout(tiles, variable_width=True)
        self.assertEqual([sc.field_width(t) for t in tiles], [1536]*8+[2108])
        self.assertEqual(sum(sc.field_width(t)//dr.N*2 for t in self.tiles), 66)
        self.assertEqual(sc.field_width(tiles[-1]) % dr.N, 188)
        x, y, w, h = tiles[-1]['window']
        self.assertEqual(x+w, g.WIDTH)
        with self.assertRaises(ValueError):
            strip.check_layout(tiles)
        for window in ([x+1,y,w,h], [x-1,y,w,h], [x,y+1,w,h], [x,y,w,0], [x,y,0,h]):
            with self.subTest(window=window), self.assertRaises(ValueError):
                strip.check_layout([*tiles[:-1], dict(tiles[-1], window=window)], variable_width=True)

    def test_only_complete_direction_fields(self):
        tile = dict(self.tiles[-1], Left='L', Right='R')
        raw = np.random.default_rng(247).integers(1, 255, (768, 2801), dtype=np.uint8)
        with patch.object(sc, 'load_strip', side_effect=[raw, np.zeros_like(raw)]), \
                patch.object(dr, 'fixed', return_value={}) as fixed:
            rows = list(sc.fields(tile, {'test': {}}))
        self.assertEqual([r['field'] for r in rows], [r+c for r in 'AB' for c in '12345'])
        self.assertTrue(all(r['views']['Right'] is None for r in rows))
        self.assertEqual(fixed.call_count, 10)
        np.testing.assert_array_equal(fixed.call_args.args[0], dr._resize(raw, 2108)[384:,1536:1920])

    def test_wide_right_halo_and_owner_coordinates(self):
        tiles = [dict(t, Left='L', Right='R') for t in self.tiles[-2:]]
        rng = np.random.default_rng(248)
        left, right = [rng.integers(1, 255, (768, w), dtype=np.uint8) for w in (2041, 2801)]
        hit = dict(x=403, y=271, side_px=20)
        best = dict(x=319, y=289, side_px=24)
        with patch.object(strip, 'load_strip', side_effect=[left, left, right, right]), \
                patch.object(strip, 'seam', return_value=dict(hits=[hit], best=best)) as seam:
            data = strip.run(tiles, Path('.'), variable_width=True)
        self.assertEqual(data['records'][0]['windows'], ['V078-246', 'V078-247'])
        joined = np.hstack([strip.square_pixels(left, 1536)[:, -384:],
                            strip.square_pixels(right, 2108)[:, :384]])
        for look in seam.call_args.args:
            np.testing.assert_array_equal(look, joined)
        for p, t, x, width in [(hit, tiles[1], 19, 2108), (best, tiles[0], 1471, 1536)]:
            self.assertEqual(p['owner'], t['id'])
            expected = point(dict(p, x=x), bounds(t['window']), (768, width))
            self.assertTrue(expected.items() <= p.items())
        # A non-aligned width would shift any subsequent seam's sampling origin.
        tail = dict(id='beyond', window=[g.WIDTH,59904,2041,768])
        with self.assertRaises(ValueError):
            strip.run([*tiles, tail], Path('.'), variable_width=True)

    def test_swaps_keep_angles_and_local_controls_keep_distances(self):
        fixed, _ = self.code['references']()
        self.assertEqual(len(fixed), 5)
        for name in self.code['ORIGINAL']:
            pose = fixed[name]
            self.assertEqual(fixed[name+'-swapped'], dict(angles=pose['angles'], km=pose['km'][::-1]))
        hit = dict(field='A5', angles=[90, 0], km=[3.9, 5.475])
        good = dict(joint=9, full=True, alternate=True)
        with patch.object(dr, 'fixed', side_effect=[good, good, dict(good, alternate=False)]):
            result = self.code['probe'](None, hit)
        self.assertFalse(result['stable'])
        self.assertEqual([r['angles'] for r in result['trials']], [[90,0], [90,177], [90,3]])
        self.assertTrue(all(r['km']==hit['km'] for r in result['trials']))
