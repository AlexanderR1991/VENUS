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


class ZRegisteredMeasurement(unittest.TestCase):
    """Measure just the scheduled batch in this branch's first push."""
    def test_registered_work(self):
        import json
        import os
        import subprocess
        import sys

        if (os.getenv('GITHUB_REF') != 'refs/heads/research/venus-register-b078-192'
                or os.getenv('GITHUB_EVENT_NAME') != 'push'):
            self.skipTest('Acquisition run only')

        def command(*args):
            return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

        planned = json.loads(command('tools.survey', 'next'))
        self.assertEqual(planned['job'], 'B078-192')
        self.assertEqual(planned, grid.read(api.STATUS)['canonicalPlan']['next'])
        print('PLAN', planned, flush=True)
        print(command('tools.survey', 'work', '--download', '--jobs', '2'), flush=True)
        path = grid.receipt(planned['job'], grid.version())
        data = grid.read(path)
        grid.validate(data, grid.version())
        print(command('tools.survey_worker', planned['job'], '--check', '--download', '--jobs', '2'),
              flush=True)
        print('CHECKED', path.name, grid.digest(path.read_bytes()), flush=True)
        for i in range(0, len(path.read_bytes()), 3500):
            print('VENUS_FIELD', path.name, i, path.read_text()[i:i+3500].rstrip('\n'), flush=True)
        built = json.loads(command('tools.survey', 'build'))
        self.assertEqual(built, json.loads(command('tools.survey', 'check')))
        print('VERIFIED', built['standardArea'], built['canonicalPlan']['next']['job'], flush=True)
        files, _ = api.products()
        from tools import planet_context, scan_footprints, scan_progress
        for item in [*files, planet_context.OUTPUT, scan_footprints.OUTPUT, scan_progress.OUTPUT]:
            print('EXPORT', item.relative_to(grid.ROOT).as_posix(), grid.digest(item.read_bytes()), flush=True)

        from tools.pyramid_survey import read_cached
        from tools.edge_trial import bounds
        import numpy as np
        candidates = []
        for record in data['records']:
            for look in grid.LOOKS:
                best = record['standard'][look]['counts']['paired']['best']
                if best:
                    candidates.append((best['score'], record['tile'], best))
        if candidates:
            _, tile, pose = max(candidates, key=lambda x: x[0])
            print('TOP', tile['id'], pose, flush=True)
            meta = dict(window=tile['window'], **bounds(tile['window']))
            for look in grid.LOOKS:
                table = read_cached(dict(meta, stem=tile['id']+'-'+look, sha256=tile[look]))
                x = min(max(0, round(pose['x']-39.5)), table.shape[1]-80)
                y = min(max(0, round(pose['y']-39.5)), table.shape[0]-80)
                part = table[y:y+80, x:x+80]
                values = np.where(np.isfinite(part), np.rint(part), -1).astype(int).tolist()
                for j, row in enumerate(values):
                    print('PROFILE', look, x, y, j, json.dumps(row, separators=(',', ':')), flush=True)
