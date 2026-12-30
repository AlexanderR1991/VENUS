"""Fixed projection to the southern band. These tests require no cached strips."""
import runpy
import unittest

import numpy as np

from tools import survey_directions, survey_grid

study = runpy.run_path(str(survey_grid.SURVEY / 'B195-104-south.py'))


class SouthTransfer(unittest.TestCase):
    def test_receipts_use_the_original_plan(self):
        batch = study['SOUTH']
        plan = survey_grid.SURVEY / f'{batch}-plan.md'
        expected = survey_grid.digest(plan.read_bytes())
        for check in ('cross', 'south', 'offsets'):
            with self.subTest(check=check):
                receipt = survey_grid.read(survey_grid.SURVEY / f'{batch}-{check}.json')
                self.assertEqual(receipt['plan'], expected)

    def test_longitude_from_source_pixel_edges(self):
        doc = survey_grid.read(study['OUTPUT'])
        north = survey_grid.windows(study['NORTH'])
        south = survey_grid.windows(study['SOUTH'])
        self.assertEqual(doc['records'].keys(), study['FORECAST'].keys())
        self.assertEqual(south[0]['window'][1], north[0]['window'][1] + 768)
        for key, row in doc['records'].items():
            window, field = key.split('.')
            left, _, width, _ = next(t['window'] for t in north if t['id'] == window)
            centre = left + (int(field[1]) - .5) * width/4
            self.assertEqual(row['sourceColumn'], centre)
            self.assertEqual(row['original']['result'], dict(full=True, alternate=True, joint=9))
            tests = row['south']
            x = tests['projected']['x']
            recovered = south[0]['window'][0] + (x+192)*south[0]['window'][2]/1536
            self.assertLessEqual(abs(recovered-centre), .5*south[0]['window'][2]/1536)
            self.assertEqual([tests[k]['x'] for k in ('west', 'east')], [x-384, x+384])
            self.assertGreater(abs(tests['sameIndex']['x']-x), 384)

    def test_cross_tile_sample_and_missing_data(self):
        sample = study['sample']
        x = study['FORECAST']['V194-106.B2'][2]
        grid = np.empty((384, 3072+384))
        grid[:, :3072] = 85.
        grid[:, 3072:] = 115.
        angles, km, _ = study['FORECAST']['V194-106.B2']
        hit = dict(angles=angles, km=km)
        expected = survey_directions.fixed(grid[:, x:x+384], hit)
        self.assertEqual(sample(grid, x, 0, hit)['result'], expected)
        self.assertEqual(sample(grid, -1, 0, hit)['reason'], 'outside')
        self.assertEqual(sample(grid, 0, 0, hit)['reason'], 'low variation')
        grid[-1, x+383] = 0
        test = sample(grid, x, 0, hit)
        self.assertEqual((test['reason'], test['missing'], test['result']), ('gaps', 1, None))
