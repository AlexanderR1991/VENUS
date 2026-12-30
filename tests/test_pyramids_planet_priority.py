"""Global scheduling uses existing FMAP jobs and never reserves or observes them."""
from collections import Counter
import unittest
from unittest.mock import patch

from tools import survey, visual_priority as p


def row(k, s, h=1):
    return dict(job=k, sector=s, coast=h, dry=h, relief=h, samples=72)


class PlanetSelection(unittest.TestCase):
    def test_equal_coverage_before_score_and_within_region(self):
        rows = [row('A', 1, .9), row('B', 0, .1), row('C', 0, .2)]
        order = p.planet_rank(rows, {0: 10, 1: 20}, {0: 0, 1: 1}, 3, 0)
        self.assertEqual([x['job'] for x in order], ['C','A','B'])
        self.assertEqual([x['sectorBefore'] for x in order], [0,1,1])

    def test_prefix_replay_and_weights(self):
        rows = [row(str(i), i % 4) for i in range(60)]
        count = dict.fromkeys(range(4), 15)
        full = p.planet_rank(rows, count, {}, 60, 14)
        self.assertEqual(len({x['job'] for x in full}), 60)
        self.assertEqual(Counter(x['group'] for x in full[:20]), p.WEIGHTS)
        self.assertEqual(p.planet_rank(rows[::-1], count, {}, 6, 14), full[:6])
        self.assertEqual(len({x['sector'] for x in full[:4]}), 4)

    def test_exhaustion_and_unknown_heights(self):
        result, = p.planet_rank([row('only', 1, 0)], {1: 1}, {}, 20, 0)
        self.assertEqual((result['target'], result['group']), ('coast', 'control'))
        self.assertEqual(p.planet_rank([], {}, {}, 1, 0), [])

    def test_global_dry_run_all_jobs_including_legacy(self):
        keys = [k for k, _ in survey.jobs()]
        blocked = survey.windows(keys[42])[0]['window']
        plan = p.planet_plan(keys, {'legacy':[dict(window=blocked)]},
                             *p.load_terrain(), len(keys), 0)
        self.assertEqual(plan['sectors'], 48)
        self.assertEqual(plan['withLegacyOverlap'], 1)
        self.assertEqual([r['job'] for r in plan['picks'] if r['legacyOverlap']], [keys[42]])
        self.assertCountEqual([r['job'] for r in plan['picks']], keys)
        for r in plan['picks']:
            self.assertLess(r['sectorBefore'], r['sectorJobs'])
            lat, lon = r['centreDeg']
            self.assertTrue(-90 < lat < 90 and -180 <= lon < 180)

    def test_handoff_slot_leases_and_exclusions(self):
        groups = survey.batches(survey.products()[0])
        free = list(survey.next_jobs(groups, 1, 5))
        with patch.object(p, 'leases', return_value={free[0]}), patch.object(
                survey, 'reserve', side_effect=AssertionError):
            data = p.recommend(3, 1, 5, [free[1]], planet=True)
            if data['action'] == 'recommend':
                self.assertTrue(all(r['job'] in free[2:] for r in data['picks']))
                self.assertIn('--slot 1 --workers 5', data['run'])
                self.assertIn('--id '+data['job'], data['run'])
            with patch.object(survey, 'queue', return_value=iter(['legacy'])):
                self.assertEqual(p.recommend(planet=True)['action'], 'resume')
            with patch.object(survey, 'queue', return_value=iter([])), patch.object(
                    survey, 'export_task', return_value={'action':'stage','job':None}):
                self.assertEqual(p.recommend(planet=True)['action'], 'stage')
