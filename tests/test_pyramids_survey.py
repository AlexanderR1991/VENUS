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
    """Run the bounded, image-reviewed survey on the acquisition branch only."""
    def test_registered_work(self):
        import base64
        import json
        import os
        import subprocess
        import sys
        import zlib
        from tools import visual_review as vr, survey_review as sr

        if (os.getenv('GITHUB_REF') != 'refs/heads/research/venus-register-b078-224'
                or os.getenv('GITHUB_EVENT_NAME') != 'push'):
            self.skipTest('Acquisition run only')

        job = 'B078-224'
        def command(*args):
            return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

        def emit(key, raw):
            data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
            print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
            for i in range(0, len(data), 4800):
                print('VENUSDATA', key, i, data[i:i+4800], flush=True)

        def evidence(path):
            emit(path.relative_to(grid.ROOT).as_posix(), path.read_bytes())

        folder = vr.CACHE/grid.identity(vr.method())[:16]/job
        rows = api.batches(api.products()[0])
        sr.restore(rows[job], True)
        command('tools.visual_review', 'prepare', '--id', job)
        self.assertEqual({p.name: grid.digest(p.read_bytes()) for p in folder.glob('[0-9][0-9][0-9].png')},
                         {"001.png":"74bb5174ff5a3edfcf838a77c2456b23ec2dccc2da91d4046df900379c85c81c","002.png":"26616d1218593ededb99d67071d29198a289cc182a4beec5f790315addf0ebdc"})
        (folder/'notes.tsv').write_text("114bf609\t190\t777\talarm\tUnten links biegt ein schmaler heller Zug fast senkrecht nach unten ab. Auf der Innenseite des Knicks liegt ein kleiner zweiter Bogen. Nach rechts oben trennen sich zwei Striche. Weit rechts unterbricht ein schwarzer Streifen das ganze Bild.\n1af7378d\t830\t93\talarm\tKnapp unter dem oberen Rand rechts fällt eine kleine helle Sichel um eine dunkle Stelle auf. Unter ihr verläuft ein viel breiterer, flach durchhängender heller Saum. Zwischen beiden bleibt ein dunkles Band. Einen geschlossenen kleinen Ring erkenne ich nicht.\n28aa2692\t420\t133\tnormal\tIm oberen Drittel laufen zwei unruhige helle Säume ein Stück parallel. Unter dem flachen Scheitel in der linken Hälfte wird der untere Saum schwächer und reißt auf. Ein breites dunkleres Feld trennt sie vom sehr hellen, schrägen unteren Rand.\n3f75b374\t625\t550\tnormal\tEtwas rechts unterhalb der Mitte steigt ein heller Rücken in einem flachen Bogen nach rechts an. Ein feinerer Strich zieht schräg nach links unten weg. Oberhalb folgen mehrere ähnlich gewellte Züge mit wechselnden Lücken und Abständen.\n69ec752b\t890\t438\talarm\tZwischen den steilen hellen Bändern rechts sitzt ein kleiner, nach rechts offener heller Haken an einer dunklen Stelle. Ein feiner Strich läuft von links auf ihn zu. Die breiten, schrägen Streifen ziehen nach unten weit über den Haken hinaus.\n97724c2c\t814\t231\talarm\tIm oberen rechten Viertel hebt sich ein ausgesprochen helles, zerklüftetes Bündel von den feinen schrägen Linien links ab. Am unteren Ende verengt es sich zu einem dünnen Zug, der nach unten abknickt. Eine zweite, kleinere Aufhellung ist am rechten Bildrand angeschnitten.\nb5eb4b6d\t551\t467\talarm\tKnapp rechts der Mitte fällt ein fast senkrechter kurzer heller Strich in einem flach gewellten Querzug auf. Der Querzug liegt beidseits des Strichs etwas versetzt. Darunter zieht eine schwächere schräge Linie vorbei, ohne klaren Anschluss.\ne2d7119c\t437\t333\tnormal\tLinks oberhalb der Mitte fächert der von links kommende helle Querzug in mehrere dünne Linien auf. Schräg aufsteigende und fast senkrechte Spuren kreuzen das Bündel. Die Zwischenräume sind verschieden breit und nach unten mehrfach offen.\n", encoding='utf8')
        command('tools.visual_review', 'focus', '--id', job)
        print('FIRST', grid.digest((folder/'first.json').read_bytes()), flush=True)
        for name in ['diagnostics.json', 'first.json', 'follow.tsv']:
            emit(name, (folder/name).read_bytes())
        for p in sorted(folder.glob('????????.png')):
            emit(p.name, p.read_bytes())
        import runpy
        from tools import survey_controls, survey_stereo
        helper = runpy.run_path(str(grid.ROOT/'research/survey/B078-224-check.py'))
        result = helper['calculate']()
        self.assertEqual(result, helper['calculate']())
        target = helper['OUTPUT']
        publish_local(result, target)
        evidence(target)
        sr.restore(rows['B078-216'][-1:], True)
        control = survey_controls.run(job, 'B078-216')
        self.assertTrue(control == survey_controls.run(job, 'B078-216'))
        path = grid.SURVEY/(job+'-controls.json')
        publish_local(control, path)
        evidence(path)
        if all(r['views']['Right']['state'] == 'no_data' for r in rows[job]):
            stereo = survey_stereo.run(job, download=True)
            self.assertTrue(stereo == survey_stereo.run(job))
            path = grid.SURVEY/(job+'-stereo.json')
            publish_local(stereo, path)
            evidence(path)
            import io
            import numpy as np
            from PIL import Image
            from tools import visual_sheets, visual_features
            from tools.pyramids import square_pixels
            strip = survey_stereo.stereolook(job, stereo['window'], False)
            records = grid.read(sr.path_for(job,sr.method()))['records']
            fixed = {}
            for i, (row, rec) in enumerate(zip(rows[job], records, strict=True)):
                key = rec['sha256']['Left'][:8]
                note = vr.notes_file(folder/'notes.tsv')[key]
                if note['status'] != 'alarm':
                    continue
                x, y, lat, lon = vr.coordinates(row, note)
                left = visual_sheets.grid(rec, 'Left')
                alt = square_pixels(strip[:, i*2041:(i+1)*2041],1536)
                u, v = max(0, min(1236, x-150)), max(0, min(468, y-150))
                chip = alt[v:v+300,u:u+300]
                fixed[key] = dict(id=row['id'], x=x, y=y, lat=lat, lon=lon,
                                  valid=int(np.isfinite(chip).sum()),
                                  check=visual_features.comparisons(left,alt,x,y))
                pic = visual_sheets.pair(rec, 'Left', x,y)
                if np.isfinite(chip).any():
                    pic.paste(visual_sheets.overview(chip, 1), (300, 0))
                buf = io.BytesIO()
                pic.save(buf, format='PNG')
                emit('stereo-'+key+'.png', buf.getvalue())
            emit('fixedStereo.json', json.dumps(fixed, allow_nan=False).encode())
        print('REPEATED',job,flush=True)
