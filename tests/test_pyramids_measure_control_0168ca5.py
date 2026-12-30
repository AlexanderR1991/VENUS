"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-kontrollfeld-0168ca5-messung" and
                         os.getenv("GITHUB_EVENT_NAME") == "push","measurement branch only")
    def test_registered_batch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/"venus"
            shutil.copytree(Path(__file__).resolve().parents[1],folder,
                       ignore=shutil.ignore_patterns(".git",".github","__pycache__",".venv"))
            task = folder/"batch.py"
            task.write_text(SCRIPT,encoding="utf-8")
            subprocess.run([sys.executable,str(task)],cwd=folder,check=True)

SCRIPT = r"""
import base64, json, os, runpy, subprocess, sys, zlib, shutil
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr, second_look as sl
from tools.survey_worker import publish_local
def command(*args):
    return subprocess.check_output([sys.executable,'-m',*args],text=True,cwd=grid.ROOT)

def emit(key,raw):
    data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800],flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(),path.read_bytes())


plan=json.loads(command('tools.survey','next'))
assert not plan.get('action') and plan['job']
command('tools.survey','check')
choice=command('tools.visual_priority','--planet','--count','1','--exclude','B151-320')
selected=json.loads(choice)
job=selected['job']
print('PLAN',plan['job'],job,selected.get('run'),flush=True)
assert selected.get('action')=='recommend' and job!='B151-320' and selected['run']==f'python -m tools.survey work --id {job} --download --jobs 2'
assert selected['picks'][0]['group']=='control'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job,sr.method())
second = sl.path(job,sl.method())
visual = vr.path(job,vr.method())
os.environ['PYTHONPATH']=str(grid.ROOT)
extra = grid.ROOT/'tests'/'supplement'
if extra.is_dir():
    shutil.copytree(extra,grid.ROOT,dirs_exist_ok=True)


planned=grid.SURVEY/(job+'-plan.md')
assert not planned.exists()
extra.mkdir(parents=True,exist_ok=True)
choice_path=extra/'selection.json'
choice_path.write_text(choice,encoding='utf-8')
extra.joinpath('pre.md').write_text("# Kontrollfeld · Prüfplan vor der Bildsichtung\n\nStand [0168ca5](https://github.com/AlexanderR1991/VENUS/commit/0168ca50d011bffff3deaab813c9a24885d831b2), 30. Dezember 2026. Erst `survey next` und `survey check`. Kein offener Schritt darf übersprungen werden. Die Auswahl folgt dem ersten Vorschlag aus `python -m tools.visual_priority --planet --count 1 --exclude B151-320`. Das Kontrollgebiet B151-320 ist bereits im [Parallelzweig](https://github.com/AlexanderR1991/VENUS/commit/72f0e34b6a5c806c35162e204f17753ce810864a) belegt. Die Ausgabe wird vor dem Datenabruf gesichert. Nur ein Paket.\n\n1. Grundmessung, Nachprüfung und Detailraster wiederholen. Jede verfügbare Aufnahme anonym lesen, alle Erstmarken vor Einsicht in die Messwerte festhalten. Pro Alarm das Paar und nach der Festlegung alle Zusatztafeln prüfen.\n2. Für jede auswertbare Ansicht die beste lokale quadratische Schablone mit Lage, Größe und Winkel im Gegenblick prüfen. Den stärksten Ausgangswert separat zeigen. Bei Gleichstand zuerst kleinere Fensterkennung, dann Links. Messlücken separat zählen. Für fehlende Gegenblicke prüfen, ob das Stereomosaik den stärksten Punkt abdeckt.\n3. [Lektion 081](../review/lessons/081-pose-297.json) mit allen Erstmarken prüfen. Abstand zum lokalen Formmaximum derselben Ansicht höchstens 1 km. Acht Kontrollen um −2, 0, +2 km pro Achse ohne Ursprung. Abstände mit exakten Verschiebungen, Maskenprüfung am nächsten Pixel. Fehlendes Maximum, ungültiges Zentrum und Randverlust trennen. Die Kontrollen sind abhängig.\n4. Bei regulären und überlappenden Richtungstreffern Anzahlen, feste Gegenwerte und Bildzusammenhang trennen. Ein Muster auf mehreren Tafeln kann dieselbe Geländestruktur zeigen. Keine Schwelle ändern. Zusätzliche Hypothesen nach der Sichtung ausdrücklich als solche kennzeichnen.\n",encoding='utf-8')
evidence(choice_path)
command('tools.survey','work','--id',job,'--download','--jobs','2')
print('VERIFIED work',flush=True)
shutil.copyfile(extra/'pre.md',planned)
shutil.copyfile(choice_path,grid.SURVEY/(job+'-selection.json'))
command('tools.visual_review','prepare','--id',job)
for board in sorted(folder.glob('*.png')):
    emit(board.name,board.read_bytes())
for receipt in (base,numeric,second,grid.SURVEY/(job+'-selection.json')):
    evidence(receipt)
emit("notes.tsv",(folder/'notes.tsv').read_bytes())
"""
