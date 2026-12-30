"""Fixed westward blocks in a synthetic, fully known image."""
import runpy
import unittest

import numpy as np

from tools import survey_grid as grid


class Westward008(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(grid.SURVEY/'B079-008-context.py'))

    def test_band_edges_and_strict_darker_condition(self):
        image = np.full((400, 600), 50., dtype=float)
        # d=192..287, y=180, north rows 52..116, centre 148..212, south 244..308
        image[148:213, 213:309] = 15
        image[244:309, 213:309] = 20
        measured = self.code['sample'](image, 500, 180, 0, 192)
        self.assertEqual(measured, dict(north=50., middle=15., south=20., contrast=5., darker=True))
        image[52:117, 213:309] = 15
        self.assertFalse(self.code['sample'](image, 500, 180, 0, 192)['darker'])
        image[308, 308] = np.nan
        self.assertEqual(self.code['sample'](image, 500, 180, 0, 192), dict(missing='mask'))

    def test_straddling_block_excluded_from_west_and_incomplete_blocks_not_failures(self):
        image = np.full((400, 600), 50., dtype=float)
        result = self.code['profile'](image, (500, 180), (200, 180), 0)
        self.assertEqual([b['zone'] for b in result['blocks']], ['east', 'straddling', 'west', 'west'])
        self.assertEqual(result['summary']['valid'], 3)
        self.assertEqual(result['west']['valid'], 1)
        self.assertEqual(result['west']['missing'], 1)
        self.assertEqual(result['lastPoint'], [21, 180])
        self.assertEqual(result['bearingDeg'], 270)
        steep = self.code['profile'](image, (500, 180), (200, 480), 1)
        self.assertIsNone(steep['lastPoint'])
        self.assertEqual(steep['summary']['valid'], 0)
        self.assertEqual(steep['blocks'][0]['missing'], 'rows')
