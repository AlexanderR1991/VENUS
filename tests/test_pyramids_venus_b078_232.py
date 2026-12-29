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

command('tools.survey','check')
task = json.loads(command('tools.survey','next'))
print('PLAN', task['job'], task.get('action'), flush=True)
assert task['job'] == job and task['run'] == 'python -m tools.survey work --id B078-232 --download --jobs 2'
put('research/survey/B078-232-plan.md', "# B078-232 · Vorab festgelegter Übertragungsversuch\n\nAusgangspunkt ist `ae7afcf`. Vor dem Öffnen der neuen Bilder wird die Frage aus [Lektion 024](../review/lessons/024-angle-227.json) übernommen. Bleiben die beiden Verschiebungen aus dem Linksblick von V078-227 A2 im anschließenden Streifen V078-232 bis V078-239 gemeinsam erkennbar?\n\n- Auf alle 64 Felder A1 bis B4 der acht Fenster beide Verschiebungen unverändert übertragen. Erste Richtung 120° bei 5,700 km, zweite Richtung 159° bei 3,375 km. Keine Anpassung an die neuen Bilder und keine Vorauswahl nach örtlichen Maxima.\n- Jedes gültige Feld eines jeden Blicks einzeln prüfen. Eine strenge Wiederholung verlangt neun von neun überlappenden Ausschnitten sowie beide Ganzfeldfilter. Den vollständigen Verlauf von null bis neun melden. Eine beidseitige Wiederholung verlangt denselben Feldort. Fehlende Daten bleiben offen.\n- Die Vergleichspaare aus Maxwell A3 und Artemis A27 B3 sowie alle acht Nähte einschließlich V078-231 prüfen. Bei durchgehend fehlendem Rechtsblick die festen Formmaxima und Richtungspaare im Stereomosaik gegenprüfen. Das übertragene Paar auch dort ohne Anpassung auf alle Felder anwenden. Stereo getrennt zählen.\n- Ergebnisse der freien Suche getrennt berichten. Kein Anpassungsversuch an den besten Ort. Auch ein positiver Test kann auf [einer einzigen Streifenschar](../review/lessons/025-stripes-227.json) beruhen. Die Zusatzprüfungen erhöhen weder die Fläche noch die Zahl der Standardvergleiche.\n\nDie Sichtprüfung beginnt mit den unmarkierten Tafeln. Erst nach den Erstnotizen werden Details, Diagnostik und Gegenbilder geöffnet. Alle bisherigen Bewertungen und Schwellen bleiben erhalten.\n")
print(command('tools.survey','work','--id',job,'--download','--jobs','2'),flush=True)
assert json.loads(command('tools.survey','next'))['action'] == 'visual'
command('tools.visual_review','prepare','--id',job)
for path in sorted(folder.glob('[0-9][0-9][0-9].png')):
    emit(path.name, path.read_bytes())
emit('notes.tsv', (folder/'notes.tsv').read_bytes())
evidence(base)
evidence(numeric)
print('MEASURED', job, flush=True)
"""
