"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-planet-9822484-messung" and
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
import base64, json, os, subprocess, sys, shutil
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr, second_look as sl
from tools.survey_worker import publish_local
def command(*args):
    return subprocess.check_output([sys.executable,'-m',*args],text=True,cwd=grid.ROOT)

def emit(key,raw):
    data = base64.b64encode(raw).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800],flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(),path.read_bytes())


plan=json.loads(command('tools.survey','next'))
assert not plan.get('action') and plan['job']
command('tools.survey','check')
choice=command('tools.visual_priority','--planet','--count','1')
selected=json.loads(choice)
job=selected['job']
print('PLAN',plan['job'],job,selected.get('run'),flush=True)
assert selected.get('action')=='recommend' and selected['run']==f'python -m tools.survey work --id {job} --download --jobs 2'
assert job == selected['picks'][0]['job']
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job,sr.method())
second = sl.path(job,sl.method())
visual = vr.path(job,vr.method())
os.environ['PYTHONPATH']=str(grid.ROOT)
extra = grid.ROOT/'tests'/'supplement'
if extra.is_dir():
    shutil.copytree(extra,grid.ROOT,dirs_exist_ok=True)


choice_path=grid.ROOT/'selection.json'
choice_path.write_text(choice,encoding='utf-8')
evidence(choice_path)
plan_doc="# Weltweite Stichprobe · Prüfplan vor der Sichtung\n\nAusgangspunkt ist [9822484](https://github.com/AlexanderR1991/VENUS/commit/98224844ac5a837f163390ea4e319b5d87e26bad) vom 30. Dezember 2026. Beim Abgleich lag keine offene Zuteilung vor. Nach `survey next` ohne vorrangige Aktion und erfolgreichem `survey check` gilt genau die erste Wahl von `python -m tools.visual_priority --planet --count 1`. Die Ausgabe vor dem Abruf sichern.\n\n1. Grundmessung, Nachprüfung und Detailraster wiederholen. Jede verfügbare Aufnahme anonym lesen. Erstmarken vor Einsicht in Messwerte festhalten. Jedes Alarmpaar und sämtliche Zusatztafeln nach der Festlegung prüfen.\n2. Für jede Ansicht mit lokalem Formmaximum dessen Position, Größe und Winkel im Gegenblick beibehalten. Das stärkste Maximum separat im Bild prüfen, bei Gleichstand nach Fensterkennung und dann Links vor Rechts. Fehlende Werte getrennt von gemessenen Nullen zählen.\n3. [Lektion 081](../review/lessons/081-pose-297.json) mit allen Erstmarken prüfen. Abstand zum lokalen Formmaximum derselben Ansicht höchstens 1 km. Acht Kontrollen um −2, 0, +2 km pro Achse ohne Ursprung. Masken am nächsten Pixel prüfen. Ungültige Zentren, Randverlust und fehlendes Maximum ausweisen. Die Kontrollen sind abhängig.\n4. [Lektion 088](../review/lessons/088-transfer-238.json) weiterverfolgen. Für alle stabilen Richtungsfelder die festen Gegenwerte prüfen. Mehrfach gewählte 48er-Quadrate derselben Ansicht nur einmal als Ort zählen und ihre Lage mit den überlappenden Feldern vergleichen. Zusätzliche Analysen nach der Sichtung separat kennzeichnen. Keine Änderung der Schwellen.\n"
command('tools.survey','work','--id',job,'--download','--jobs','2')
print('VERIFIED work',flush=True)
planned=grid.SURVEY/(job+'-plan.md')
planned.write_text(plan_doc,encoding='utf-8')
shutil.copyfile(choice_path,grid.SURVEY/(job+'-selection.json'))
command('tools.visual_review','prepare','--id',job)
for board in sorted(folder.glob('*.png')):
    emit(board.name,board.read_bytes())
for receipt in (base,numeric,second,planned,grid.SURVEY/(job+'-selection.json')):
    evidence(receipt)
emit("notes.tsv",(folder/'notes.tsv').read_bytes())
"""
