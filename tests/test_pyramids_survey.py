"""Public claims are derived from measurements, not from queue lengths."""
import copy
from pathlib import Path
import tempfile
import unittest

from tools import survey as api
from tools import survey_grid as grid
from tools.survey_worker import publish_local


class MissionTests(unittest.TestCase):
    def test_partition_has_no_gap_even_at_the_edges(self):
        names = set()
        area = 0
        left = top = 0
        for key, n in grid.jobs():
            plan = grid.windows(key)
            self.assertEqual(len(plan), n)
            for cell in plan:
                self.assertNotIn(cell['id'], names)
                names.add(cell['id'])
                x, y, w, h = cell['window']
                self.assertEqual((left, top), (x, y))
                self.assertLessEqual(x+w, grid.WIDTH)
                self.assertGreater(min(w,h), 0)
                area += w*h
                left += w
                if left == grid.WIDTH:
                    left, top = 0, top+h
        self.assertEqual((left, top, area), (0, grid.HEIGHT, grid.WIDTH*grid.HEIGHT))
        self.assertEqual((len(names), len(dict(grid.jobs()))), (68627, 8713))
        for bad in ['B078-169', '../runs', 'B000-992', 'B301-000']:
            with self.assertRaises(ValueError):
                grid.windows(bad)

    def test_workers_have_stable_nonoverlapping_queues(self):
        parts = [set(api.next_jobs({}, i, 3)) for i in range(3)]
        self.assertEqual(sum(map(len, parts)), len(set.union(*parts)))
        self.assertEqual(set.union(*parts), set(dict(grid.jobs())))
        done = set(list(api.next_jobs({}))[:10])
        self.assertEqual(set(api.next_jobs(done, 2, 3)), parts[2]-done)
        with self.assertRaises(ValueError):
            next(api.next_jobs({}, 2, 2))

    def test_crash_recovery_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder)/'jobs.db'
            keys = ['a', 'b']
            first, token = api.reserve(keys, 'old', db, ttl=-1)
            key, next_token = api.reserve(keys, 'old', db)
            self.assertEqual(key, first)
            api.release(first, token, 'old', db)
            self.assertEqual(api.reserve(keys, 'old', db)[0], 'b')
            self.assertIsNone(api.reserve(keys, 'old', db))
            self.assertEqual(api.reserve(keys, 'new', db)[0], 'a')
            api.release(key, next_token, 'old', db)
            self.assertEqual(api.reserve(keys, 'old', db)[0], 'a')
            f = Path(folder)/'test.json'
            publish_local({'a':1}, f)
            with self.assertRaises(FileExistsError):
                publish_local({'a':2}, f)
            self.assertEqual(grid.read(f), {'a':1})

    def test_receipt_integrity_and_epoch(self):
        ver = grid.version()
        obj = grid.read(grid.receipt('B078-168', ver))
        grid.validate(obj, ver)
        changed = dict(ver, source='updated')
        self.assertNotEqual(grid.receipt(obj['job'], changed), grid.receipt(obj['job'], ver))
        self.assertIn(obj['job'], api.next_jobs(api.payloads(changed)[0]))
        with self.assertRaises(ValueError):
            grid.validate(obj, changed)
        for f in [lambda r: r['records'].pop(),
                  lambda r: r['records'][0]['tile']['window'].__setitem__(0, 0),
                  lambda r: r['records'][0]['standard'].update(shared_pixels=9999999),
                  lambda r: r.update(payload_sha256='0'*64)]:
            data = copy.deepcopy(obj)
            f(data)
            with self.assertRaises(ValueError):
                grid.validate(data, ver)

    def test_no_data_is_not_a_zero_score(self):
        self.assertEqual([grid.status(v, 10) for v in (0, 9, 10)], ['no_data','partial','complete'])
        self.assertTrue(api.overlaps([0,0,10,8], [9,7,5,5]))
        self.assertFalse(api.overlaps([0,0,10,8], [5,8,2,7]))
        self.assertFalse(api.overlaps([0,0,10,8], [10,4,2,7]))
        with self.assertRaises(ValueError):
            api.unique([{'id':'a'},{'id':'a'}])

    def test_checked_in_index(self):
        state = api.refresh()
        self.assertEqual(state['legacy']['windows'],92)
        self.assertEqual(state['legacy']['moduleConfirmed'],0)
        self.assertEqual(state['canonical']['windows'], state['canonicalPlan']['completedTiles'])
        self.assertEqual(state['standardArea']['windows'],grid.read(api.ATLAS/'scan-progress.json')['windows'])
        self.assertEqual(state['history'], 'research/survey/history.json')
