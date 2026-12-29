"""Follow-up must keep held-out pixels separate and identical between patterns."""
import unittest
from collections import Counter

import numpy as np

from tools import sidelook_transfer as trial
from tools import sensitivity


class FollowUpTest(unittest.TestCase):
    def test_strips_and_reverse(self):
        report = trial.read_json(trial.OUTPUT)
        actual = list(trial.inputs())
        self.assertEqual(Counter(row[0] for row in actual), {'strips': 6, 'reverse': 2})
        for i, (entry, (group, name, tile, grid)) in enumerate(zip(report['tiles'], actual, strict=True)):
            self.assertEqual((entry['group'], entry['id'], entry['sha256'], entry['window']),
                             (group, name, tile['sha256'], tile['window']))
            poses, dropped = trial.positions(grid, trial.SEED+i)
            self.assertEqual(dropped, entry['dropped'])
            self.assertEqual(entry['seed'], trial.SEED+i)
            for key in trial.PATTERNS:
                self.assertEqual(entry['counts'][key]['inserted'], len(poses))
                self.assertTrue(np.array_equal(np.isnan(trial.render(grid, poses, 40, key)), np.isnan(grid)))
        for group, values in report['totals'].items():
            for kind, counts in values.items():
                total = Counter()
                for row in report['tiles']:
                    if row['group'] == group:
                        total.update(row['counts'][kind])
                self.assertEqual(dict(total), counts)
        self.assertEqual(sensitivity.build(), trial.read_json(sensitivity.OUTPUT))

    def test_no_backfilling_voids(self):
        grid = np.zeros((384, 1536), dtype='f')
        poses, dropped = trial.positions(grid, trial.SEED)
        self.assertEqual((len(poses), dropped), (4, 0))
        x, y = poses[0][:2]
        grid[y, x] = np.nan
        self.assertEqual(trial.positions(grid, trial.SEED), (poses[1:], 1))

    def test_one_shared_pixel_is_overlap(self):
        self.assertFalse(trial.disjoint([0, 0, 4, 4], [3, 3, 4, 4]))
        self.assertTrue(trial.disjoint([0, 0, 4, 4], [4, 3, 4, 4]))
