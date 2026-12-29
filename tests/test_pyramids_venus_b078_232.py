"""Temporary acquisition on the VENUS measurement branch in a separate workspace."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv('GITHUB_REF') == 'refs/heads/research/venus-b078-232-messung' and
                         os.getenv('GITHUB_EVENT_NAME') == 'push', 'measurement branch only')
    def test_registered_batch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/'venus'
            shutil.copytree(Path(__file__).resolve().parents[1], folder,
                            ignore=shutil.ignore_patterns('.git', '.github', '__pycache__', '.venv'))
            task = folder/'batch.py'
            task.write_text(SCRIPT, encoding='utf-8')
            subprocess.run([sys.executable, str(task)], cwd=folder, check=True)


SCRIPT = r"""
import base64, json, os, runpy, subprocess, sys, zlib
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr
from tools.survey_worker import publish_local

job = 'B078-232'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job, sr.method())
visual = vr.path(job, vr.method())

def command(*args):
    return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

def emit(key, raw):
    data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0, len(data), 4800):
        print('VENUSDATA', key, i, data[i:i+4800], flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(), path.read_bytes())

def put(name, value):
    (grid.ROOT/name).write_text(value, encoding='utf8')

def restore_doc(path, packed, expected):
    data = zlib.decompress(base64.b64decode(packed))
    assert grid.digest(data) == expected
    dest=grid.ROOT/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(data)
restore_doc("research/survey/runs/B078-232-8ebeed49bc341d49.json",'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','21e4b9ee2604920f4ee03e44596df7d89c85d4d24a46e39d1ace62ce72d41ac0')
restore_doc("research/review/runs/B078-232-3361b4008074b2fa.json",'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','540078d92b4fd79e47fcf325fc3197c69ecda5dc227985705b02d11f185b7165')

put('research/survey/B078-232-plan.md', "# B078-232 · Vorab festgelegter Übertragungsversuch\n\nAusgangspunkt ist `ae7afcf`. Vor dem Öffnen der neuen Bilder wird die Frage aus [Lektion 024](../review/lessons/024-angle-227.json) übernommen. Bleiben die beiden Verschiebungen aus dem Linksblick von V078-227 A2 im anschließenden Streifen V078-232 bis V078-239 gemeinsam erkennbar?\n\n- Auf alle 64 Felder A1 bis B4 der acht Fenster beide Verschiebungen unverändert übertragen. Erste Richtung 120° bei 5,700 km, zweite Richtung 159° bei 3,375 km. Keine Anpassung an die neuen Bilder und keine Vorauswahl nach örtlichen Maxima.\n- Jedes gültige Feld eines jeden Blicks einzeln prüfen. Eine strenge Wiederholung verlangt neun von neun überlappenden Ausschnitten sowie beide Ganzfeldfilter. Den vollständigen Verlauf von null bis neun melden. Eine beidseitige Wiederholung verlangt denselben Feldort. Fehlende Daten bleiben offen.\n- Die Vergleichspaare aus Maxwell A3 und Artemis A27 B3 sowie alle acht Nähte einschließlich V078-231 prüfen. Bei durchgehend fehlendem Rechtsblick die festen Formmaxima und Richtungspaare im Stereomosaik gegenprüfen. Das übertragene Paar auch dort ohne Anpassung auf alle Felder anwenden. Stereo getrennt zählen.\n- Ergebnisse der freien Suche getrennt berichten. Kein Anpassungsversuch an den besten Ort. Auch ein positiver Test kann auf [einer einzigen Streifenschar](../review/lessons/025-stripes-227.json) beruhen. Die Zusatzprüfungen erhöhen weder die Fläche noch die Zahl der Standardvergleiche.\n\nDie Sichtprüfung beginnt mit den unmarkierten Tafeln. Erst nach den Erstnotizen werden Details, Diagnostik und Gegenbilder geöffnet. Alle bisherigen Bewertungen und Schwellen bleiben erhalten.\n")
put('research/survey/B078-232-check.py', "\"\"\"Transfer the frozen V078-227 A2 pair to B078-232, without local selection.\"\"\"\nimport cv2 as cv\nimport numpy as np\n\nfrom tools import survey_controls as sc, survey_grid as grid, survey_stereo\nfrom tools.survey_review import method, path_for\n\n\nJOB = 'B078-232'\nNAME = 'V078-227-A2'\nPAIR = dict(angles=[120, 159], km=[5.7, 3.375])\nOUTPUT = grid.SURVEY/(JOB+'-transfer.json')\n\n\ndef distribution(values):\n    valid = [v for v in values if v is not None]\n    counts = [sum(v['joint'] == n for v in valid) for n in range(10)]\n    assert sum(counts) == len(valid)\n    return dict(valid=len(valid), missing=len(values)-len(valid),\n                joint0to9=counts, strict=sum(int(sc.repeat(v)) for v in valid))\n\n\ndef calculate():\n    cv.setNumThreads(1)\n    source = path_for('B078-224', method())\n    reference = grid.read(source)\n    target = grid.read(path_for(JOB, method()))\n    for doc in (reference, target):\n        if grid.identity(doc['records']) != doc['payload_sha256']:\n            raise ValueError('Different source measurements')\n    row, = [r for r in reference['records'] if r['id'] == 'V078-227']\n    hit, = [r for r in row['views']['Left']['directions']['hits'] if r['field'] == 'A2']\n    if hit['joint'] != 9 or any(hit[k] != PAIR[k] for k in PAIR):\n        raise ValueError('Frozen template changed')\n\n    tiles = list(sc.tiles(JOB))\n    rows = [r for tile in tiles for r in sc.fields(tile, {NAME: PAIR})]\n    if len(tiles) != 8 or len({(r['id'], r['field']) for r in rows}) != 64:\n        raise ValueError('Unexpected field layout')\n    summary = sc.summarise(rows, NAME)\n    looks = {side: distribution([r['views'][side][NAME] if r['views'][side] else None\n                                 for r in rows]) for side in grid.LOOKS}\n    stereo_sha = None\n    if all(r['views']['Right'] is None for r in target['records']):\n        proof = grid.read(grid.SURVEY/(JOB+'-stereo.json'))\n        raw = survey_stereo.stereolook(JOB, proof['window'], False)\n        stereo_sha = grid.digest(raw.tobytes())\n        if stereo_sha != proof['sha256'] or proof['review'] != target['payload_sha256']:\n            raise ValueError('Different stereo source')\n        for index, tile in enumerate(np.hsplit(raw, len(tiles))):\n            fields = rows[index*8:(index+1)*8]\n            probes = [dict(field=r['field'], **PAIR) for r in fields]\n            for field, test in zip(fields, survey_stereo.fixed_directions(tile, probes), strict=True):\n                if field['field'] != test['field'] or field['id'] != proof['records'][index]['id']:\n                    raise ValueError('Field identity changed')\n                field['stereo'] = test['stereo']\n        looks['StereoLook'] = distribution([r['stereo'] for r in rows])\n    return dict(job=JOB, source=source.relative_to(grid.ROOT).as_posix(),\n                reference=reference['payload_sha256'], review=target['payload_sha256'],\n                template=NAME, look='Left', pair=PAIR, stereo=stereo_sha,\n                addedAreaKm2=0, regular=summary, byLook=looks, records=rows)\n\n\nif __name__ == '__main__':\n    if calculate() != grid.read(OUTPUT):\n        raise SystemExit('Fixed transfer differs')\n    print(JOB, NAME, 'reproduced')\n")
rows = api.batches(api.products()[0])
sr.restore(rows[job], True)
command('tools.visual_review','prepare','--id',job)
assert {p.name:grid.digest(p.read_bytes()) for p in folder.glob('[0-9][0-9][0-9].png')} == {"001.png":"defbb85f1e206b6ca6d6ddb5c257d7cba876527210ffebed11fd7e9ed3b2e1b6","002.png":"9d470ef54ec20268aac50ea22fc7416f6737e93eef6cf821a4153f0dd36b8b88"}
(folder/'notes.tsv').write_text("1a00391e\t716\t749\talarm\tIm rechten unteren Viertel sitzt ein kleiner heller Bogen über einer dunkleren Stelle. Er läuft quer zu den langen, fast senkrechten Bändern. Rechts davon steigt ein breiter heller Zug steil an. Nach unten bleibt der kleine Bogen offen.\n413e69e0\t253\t448\talarm\tVon oben biegt eine auffallend feine helle Linie nach rechts und wird fast senkrecht. Etwa auf halber Höhe bricht sie ab. Links oben schneiden schwächere, quer laufende Säume den Bogen. Unterhalb sind nur kurze Stücke zu sehen.\n698d1e56\t507\t892\talarm\tUnterhalb der Mitte umschließt eine dünne helle Linie einen Teil eines großen dunklen Feldes. Am unteren Rand biegt sie nach rechts oben zu einem breiteren hellen Fleck ab. Oben bleibt der Rand schwer zu verfolgen. Links unten ist noch eine kurze helle Sichel zu sehen.\n95afb25b\t343\t276\tnormal\tLinks der Mitte knickt eine helle gezackte Linie schräg nach links unten ab. Ein schwächerer Ast läuft nach rechts über die dunklere Fläche. Unten links trifft die Linie auf einen viel flacheren, breiteren Saum. Die Abstände der Äste wechseln.\na0c0a0b3\t333\t529\tnormal\tLinks der Mitte liegen zwei helle, fast senkrechte Streifen mit einem schmalen dunklen Zwischenraum. Der linke wird nach unten schwächer. Weiter rechts laufen feinere Linien schräg zu einer stufigen Kante am unteren Bildrand.\na147e6f5\t622\t409\tnormal\tIn der rechten Bildhälfte spaltet sich ein heller Schrägzug in mehrere kurze, gekrümmte Linien. Eine davon biegt zum oberen Rand ab. Daneben verlaufen breite helle und dunkle Bänder fast parallel durch das ganze Bild.\ncdf915e8\t678\t329\talarm\tRechts oberhalb der Mitte biegt ein schmaler heller Zug nach unten um. Von der Biegung laufen zwei flache Linien nach rechts, dazwischen liegt ein längliches dunkleres Feld. Ob beide am rechten Ende zusammenlaufen, ist unklar.\ndb7c0b6f\t407\t660\talarm\tEtwas links der Mitte hebt sich ein sehr kleiner heller Punkt in einer dunklen, fast runden Einfassung ab. Links davon verläuft eine steile helle Linie. Unter dem Punkt liegt ein heller Fächer mit mehreren kurzen schrägen Strichen.\n", encoding='utf8')
command('tools.visual_review','focus','--id',job)
print('FIRST',grid.digest((folder/'first.json').read_bytes()),flush=True)
from tools import survey_controls, survey_stereo, visual_sheets, visual_features, crater_context
from tools.pyramids import square_pixels
import numpy as np
import io
for name in ['diagnostics.json','first.json']:
    emit(name,(folder/name).read_bytes())
for path in sorted(folder.glob('????????.png')):
    emit(path.name,path.read_bytes())
sr.restore(rows['B078-224'][-1:], True)
control = survey_controls.run(job, 'B078-224')
assert control == survey_controls.run(job, 'B078-224')
p = grid.SURVEY/(job+'-controls.json')
publish_local(control, p)
evidence(p)
records=grid.read(numeric)['records']
strip=None
if all(r['views']['Right']['state'] == 'no_data' for r in rows[job]):
    stereo = survey_stereo.run(job, download=True)
    assert stereo == survey_stereo.run(job)
    p = grid.SURVEY/(job+'-stereo.json')
    publish_local(stereo, p)
    evidence(p)
    strip=survey_stereo.stereolook(job, stereo['window'], False)
helper = runpy.run_path(str(grid.SURVEY/(job+'-check.py')))
result = helper['calculate']()
assert result == helper['calculate']()
publish_local(result, helper['OUTPUT'])
evidence(helper['OUTPUT'])
checks={}
catalogue=crater_context.catalogue()
for i, (row, rec) in enumerate(zip(rows[job], records, strict=True)):
    for side in grid.LOOKS:
        if not rec['views'][side]:
            continue
        key = rec['sha256'][side][:8]
        note = vr.notes_file(folder/'notes.tsv')[key]
        if note['status'] != 'alarm':
            continue
        x,y,lat,lon = vr.coordinates(row,note)
        meta=dict(id=row['id'],side=side,x=x,y=y,lat=lat,lon=lon,
                  lpi=crater_context.nearby(lat,lon,catalogue,extent=16))
        if strip is not None:
            left = visual_sheets.grid(rec, side)
            alt = square_pixels(strip[:, i*2041:(i+1)*2041],1536)
            u, v = max(0, min(1236, x-150)), max(0, min(468, y-150))
            chip = alt[v:v+300,u:u+300]
            meta.update(valid=int(np.isfinite(chip).sum()), stereo=visual_features.comparisons(left,alt,x,y))
            if np.isfinite(chip).any():
                pic = visual_sheets.pair(rec, side, x,y)
                pic.paste(visual_sheets.overview(chip, 1), (300,0))
                buf = io.BytesIO()
                pic.save(buf, format='PNG')
                emit('stereo-'+key+'.png', buf.getvalue())
        checks[key]=meta
emit('context.json',json.dumps(checks,allow_nan=False).encode())
print('REPEATED',job,flush=True)
"""
