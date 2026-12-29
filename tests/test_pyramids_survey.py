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
        hashes = {"diagnostics.json":"d67fd738bcafccd300f8c169e99cd588353d4062b5ba4141556b7375dcc1cf78","first.json":"3a7158a7e21d8de629736069b825b647fd35ab4d15ea6ce2b266f5bca90b7e33","114bf609.png":"d559e8c8904a05f914de26f2411c9959e6f0a0b7e12052250a4733341a2025df","1af7378d.png":"a866e69355a93a55aaf70562b23e3d3ec6f5eff9f66fd63157b296afc5f7c73b","69ec752b.png":"c3f118712e968f66d1e1944655329705b3137c659bad132d5b037a6ef03ff58e","97724c2c.png":"4e6ead84083e40b126113eb4c941355278ad6699d515bf53f0dbffa2995d29bc","b5eb4b6d.png":"344464a3278727e4a8f9ae19ab9b58edc77dbac24c4ab923a90736f8493d40df"}
        follow = "114bf609\tmissing\tZwei schräg aufsteigende helle Linien stoßen in unterschiedlicher Höhe auf den steilen Abschnitt. Der Knick kann aus sich verzweigenden Bruchkanten entstehen. Der Rechtsblick fehlt. Im Stereostreifen liegt die Prüfmitte in einer Lücke.\tBeide Schrägzüge beidseits des steilen Abschnitts kartieren und im überlappenden Teil einer weiteren Aufnahme nach durchgehenden Kanten suchen.\n1af7378d\tmissing\tDie Sichel ist links hell und nach rechts offen. Unter ihr setzt sich ein breiter, unruhiger Saum fort. Der Rechtsblick fehlt. Im Stereobild steht eine ähnliche Sichel weiter links und tiefer. Ein geneigter Rand und Aufnahmegeometrie können das Bild erklären.\tDen Versatz außerhalb des Ausschnitts bestimmen und prüfen, ob er die Lage der zweiten Sichel vorhersagt. Beide Ränder danach getrennt verfolgen.\n69ec752b\tmissing\tDer kurze helle Bogen liegt unmittelbar an der Flanke eines schrägen Bandes. Rechts unten geht er in dessen breitere Aufhellung über. Ein Ausläufer des Hangs ist plausibel. Für dieses Detail fehlen Rechtsblick und Stereodaten.\tIn einem weiteren Blick testen, ob der Bogen als geschlossener Rand fortläuft oder dem schrägen Band folgt.\n97724c2c\tmissing\tMehrere kurze helle Züge staffeln sich quer zu einem längeren schrägen Zug. Eine schroffe, unterschiedlich beleuchtete Flanke könnte das Bündel erzeugen. Rechts fehlen Daten. Ein ähnliches helles Bündel erscheint im Stereobild links unterhalb der Prüfstelle.\tDen Bildversatz aus dem Umfeld schätzen und damit die Lage des Bündels vorhersagen. Das Ergebnis mit seitlich versetzten Prüfstellen vergleichen.\nb5eb4b6d\tmissing\tAm senkrechten Strich endet der helle Saum nicht eindeutig. Er läuft schwächer nach rechts und wird wieder heller. Eine lokale Stufe oder zwei sich überlagernde Rücken sind möglich. Die Prüfstelle fehlt im Rechtsblick und im Stereomosaik.\tDen Verlauf beider Säume über den Versatz hinaus verfolgen und prüfen, ob sich die kurze Stufe auch an einer benachbarten Kante wiederholt.\n"
        import io
        import runpy
        from tools import atlas_priority, planet_context, visual_sheets

        for name in ['diagnostics.json', 'first.json']:
            self.assertEqual(grid.digest((folder/name).read_bytes()), hashes[name])
        for path in folder.glob('????????.png'):
            self.assertEqual(grid.digest(path.read_bytes()), hashes[path.name])
        (folder/'follow.tsv').write_text(follow, encoding='utf8')
        print(command('tools.visual_review','seal','--id',job,'--reader',
                      'OpenAI Codex · KI-Bildprüfer, unmarkierte Erstlektüre und Detailvergleich'),flush=True)
        print(command('tools.visual_review','replay','--id',job),flush=True)
        target = vr.path(job, vr.method())
        evidence(target)
        for rec in grid.read(target)['records']:
            for v in rec['views'].values():
                if 'imageSHA256' in v:
                    evidence(vr.PREVIEWS/vr.preview_name(v['sha256'][:8], vr.method()))
        command('tools.survey','stage')
        pending = json.loads(command('tools.atlas_priority','--pending'))
        emit('pending.json', json.dumps(pending).encode())
        points = atlas_priority.named(json.loads(planet_context.build()))
        records = {r['id']:r for r in grid.read(sr.path_for(job,sr.method()))['records']}
        for key in pending:
            if key.startswith('finding:'):
                p = points[key]
                row = next(r for r in rows[job] if r['id']==p['window'])
                b = row['boundsDeg']
                x = round((p['lon']-b['west'])*row['shape'][1]/(b['east']-b['west'])-.5)
                y = round((b['north']-p['lat'])*row['shape'][0]/(b['north']-b['south'])-.5)
                detail = visual_sheets.pair(records[p['window']], p['look'], x, y)
                buf = io.BytesIO()
                detail.save(buf, format='PNG')
                emit(p['id']+'.png', buf.getvalue())
        print('PENDING',len(pending),flush=True)
        from tools import survey_stereo
        new = survey_stereo.run(job, download=True)
        self.assertTrue(new == grid.read(grid.SURVEY/(job+'-stereo.json')))
        helper = runpy.run_path(str(grid.ROOT/'research/survey/B078-224-offsets.py'))
        result = helper['calculate']()
        self.assertTrue(result == helper['calculate']())
        target = helper['OUTPUT']
        publish_local(result, target)
        evidence(target)
        print('REPEATED', grid.digest(target.read_bytes()), flush=True)
        helper = runpy.run_path(str(grid.ROOT/'research/survey/B078-224-check.py'))
        self.assertTrue(helper['calculate']() == grid.read(helper['OUTPUT']))
