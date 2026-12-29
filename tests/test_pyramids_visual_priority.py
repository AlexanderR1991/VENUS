"""Offline checks for advisory selection. No downloads or claims."""
from collections import Counter
import unittest
from unittest.mock import patch

import numpy as np

from tools import survey, visual_priority as p


class PriorityTest(unittest.TestCase):
    def test_strata_and_blind_controls(self):
        rows = [dict(job=str(i), samples=72, coast=.5, dry=.3, relief=.7) for i in range(60)]
        ranked = p.rank(rows, 20, 7)
        self.assertEqual(Counter(r['group'] for r in ranked), p.WEIGHTS)
        self.assertEqual(len({r['job'] for r in ranked}), 20)
        self.assertEqual(p.rank(rows[::-1], 5, 7), ranked[:5])
        water = [dict(r, coast=0., dry=0., relief=0.) for r in rows]
        self.assertEqual([r['job'] for r in p.rank(water, 20, 7)],
                         [r['job'] for r in ranked if r['group'] == 'control'])
        self.assertEqual(p.rank([], 20, 0), [])

    def test_wrap_and_unknown(self):
        z = np.full((5, 8), 900, dtype=int)
        z[2, -1] = 50
        z[2, 4] = -32768
        z[2, 6] = 1600
        values = p.indicators(z, {100: 100, 310: 200, 500: 300, 700: 1350},
                              np.array([2, 2, 2]), np.array([0, 3, 6]))
        self.assertGreater(values['coast'][0], 0)
        self.assertEqual(values['dry'].tolist(), [False, False, True])
        self.assertEqual(values['relief'].tolist(), [True, False, True])
        self.assertFalse(any(v[1] for v in values.values()))

    def test_real_grid_and_legacy_overlap(self):
        z, levels = p.load_terrain()
        self.assertEqual(z[214, 976], 884)
        excluded = survey.windows('B078-168')[3]['window']
        row, = p.features(['B078-168', 'B078-176'], [excluded], z, levels)
        self.assertEqual((row['job'], row['samples']), ('B078-176', 72))

    def test_slot_exclusions_and_resume(self):
        files, _ = survey.products()
        done = survey.batches(files)
        keys = list(survey.next_jobs(done, 2, 11))
        with patch.object(p, 'leases', return_value={keys[0]}), patch.object(survey, 'reserve',
                                                                          side_effect=AssertionError):
            data = p.recommend(slot=2, workers=11, exclude=[keys[1]])
            self.assertFalse(data['reserved'])
            if data['action'] == 'recommend':
                self.assertTrue(all(row['job'] in keys[2:] for row in data['picks']))
            with patch.object(survey, 'queue', return_value=iter(['legacy'])):
                item = p.recommend()
                self.assertEqual((item['action'], item['job'], item['picks']), ('resume', 'legacy', []))


if __name__ == '__main__':
    unittest.main()
