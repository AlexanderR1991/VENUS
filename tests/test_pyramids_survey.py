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
    """Run one assigned research job on this acquisition branch only."""
    def test_registered_work(self):
        import json
        import os
        import subprocess
        import sys
        import runpy

        if (os.getenv('GITHUB_REF') != 'refs/heads/research/venus-register-b078-216'
                or os.getenv('GITHUB_EVENT_NAME') != 'push'):
            self.skipTest('Acquisition run only')

        def command(*args):
            return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

        import base64
        import zlib

        def emit(key, raw):
            data = base64.b64encode(zlib.compress(raw, 9)).decode('ascii')
            print('SURVEYFILE', key, grid.digest(raw), len(raw), flush=True)
            for i in range(0, len(data), 3200):
                print('SURVEYDATA', key, i, data[i:i+3200], flush=True)

        def export():
            paths = subprocess.check_output(
                ['git', 'ls-files', '--modified', '--others', '--exclude-standard'],
                text=True, cwd=grid.ROOT).splitlines()
            for name in sorted(set(paths)):
                if name.startswith(('research/', 'site/media/radar/')) and name.endswith(('.json', '.jsonl')):
                    emit(name, (grid.ROOT/name).read_bytes())
        subprocess.run(['git', 'fetch', '--depth=1', 'origin', 'main'], cwd=grid.ROOT, check=True)
        base = subprocess.check_output(['git', 'rev-parse', 'FETCH_HEAD'], cwd=grid.ROOT, text=True)
        self.assertEqual(base.strip(), '0acc334bcefd837ccf7a3b3e0cf56b8280db5706')
        planned = json.loads(command('tools.survey', 'next'))
        print('PLAN', planned, flush=True)
        self.assertEqual(planned['job'], 'B078-208')
        self.assertNotEqual(planned.get('action'), 'resume')
        job = 'B078-216'
        self.assertEqual([k for k, _ in zip(api.queue(api.products()[0], 0, 1), range(2))],
                         ['B078-208', job])
        assigned = api.task(job, grid.version())
        print('ASSIGNED', assigned, flush=True)
        measured = command(*assigned['run'].split()[2:])
        print('MEASURED', measured, flush=True)
        self.assertTrue(json.loads(measured[measured.rfind('{'):])['atlasBuilt'])
        built = json.loads(command('tools.survey', 'build'))
        self.assertEqual(built, json.loads(command('tools.survey', 'check')))
        print('VERIFIED', built['standardArea'], flush=True)
        export()
        controls = runpy.run_path(str(grid.ROOT/'research/survey/B078-216-check.py'))
        result = controls['calculate']()
        raw = (json.dumps(result, separators=(',', ':'), allow_nan=False)+'\n').encode()
        target = grid.SURVEY/(job+'-controls.json')
        target.write_bytes(raw)
        emit(target.relative_to(grid.ROOT).as_posix(), raw)
        self.assertEqual(result, controls['calculate']())
        print('REPEATED', grid.digest(raw), flush=True)

        import numpy as np
        rows = grid.read(grid.receipt(job, grid.version()))['records']
        for field in ('paired', 'pyramid'):
            choices = [(row, row['standard'][look]['counts'][field]['best'], look)
                       for row in rows for look in grid.LOOKS
                       if row['standard'][look]['counts'][field]['best']]
            if not choices:
                continue
            record, pose, look = max(choices, key=lambda a: a[1]['score'])
            tile = record['tile']
            profiles = dict(id=tile['id'], pose=pose, source=look)
            for side, data in controls['grids'](tile).items():
                n = min(256, max(80, int(pose['side_px']*2)))
                x = min(max(0, round(pose['x']-(n-1)/2)), data.shape[1]-n)
                y = min(max(0, round(pose['y']-(n-1)/2)), data.shape[0]-n)
                part = data[y:y+n, x:x+n]
                profiles.update(x=x, y=y)
                profiles[side] = np.where(np.isfinite(part), np.rint(part), -1).astype(int).tolist()
            emit('radar-'+field+'.json', json.dumps(profiles, separators=(',', ':')).encode())
        subprocess.run([sys.executable, 'tools/compose_atlas.py'], cwd=grid.ROOT, check=True)
        subprocess.run(['node', 'tests/check.mjs'], cwd=grid.ROOT, check=True)
