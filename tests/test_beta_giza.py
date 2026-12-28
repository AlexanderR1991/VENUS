import unittest

import numpy as np

from tools.beta_giza import BASE, OFFSETS, SECTORS, grid_for, read_json, sector
from tools.giza_pilot import plant


class BetaGizaTests(unittest.TestCase):
    def setUp(self):
        self.background = np.full((512, 768), 120., dtype='f')
        self.tile = dict(north=20., south=19., west=-74., east=-73.)

    def test_whole_layout_reflection_is_not_a_swap_of_the_third_centre(self):
        for deg in SECTORS:
            with self.subTest(deg=deg):
                planted, _ = plant(self.background, 75, deg)
                original = sector(planted, self.tile, deg, False, (75,))
                flipped = sector(planted[:, ::-1], self.tile, -deg, True, (75,))
                wrong = sector(planted[:, ::-1], self.tile, -deg, False, (75,))
                self.assertEqual(original['pairs'], flipped['pairs'])
                self.assertTrue(original['result']['first']['layout'])
                self.assertFalse(flipped['result']['first']['reflected'])
                self.assertFalse(wrong['result']['first']['layout'])
                a, b = original['result'], flipped['result']
                self.assertEqual(a['first'], b['first'])
                self.assertEqual(b['angle_deg'], -deg)
                for (lat, lon), (new_lat, new_lon) in zip(a['centres'], b['centres']):
                    self.assertEqual(lat, new_lat)
                    self.assertAlmostEqual(lon + new_lon, 286 + 287, places=5)

    def test_void_is_not_a_negative(self):
        self.background.fill(np.nan)
        for flipped in (False, True):
            result = sector(self.background, self.tile, 0, flipped, (75,))
            self.assertEqual(result['pairs'], 0)
            self.assertIsNone(result['result'])

    def test_registered_source_and_separate_windows(self):
        tiles = read_json(BASE/'windows.json')
        self.assertCountEqual([row['id'] for row in tiles], OFFSETS.keys())
        for tile in tiles:
            grid = grid_for(tile)
            self.assertEqual(grid.shape[0], 512)
            for change in (dict(look='Right'), dict(east=tile['east']+.01),
                           dict(window=[149977, 88456, 823, 512]), dict(sha256='')):
                with self.assertRaises(ValueError):
                    grid_for({**tile, **change})


if __name__ == '__main__':
    unittest.main()
