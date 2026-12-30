"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-planet-6424b92-messung" and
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
plan_doc="# Vor der Sichtung · Weltweite Auswahl\n\nAusgangsstand [6424b92](https://github.com/AlexanderR1991/VENUS/commit/6424b9220c3dfa2bd8d8b7514ec4b5fa1d43102b) vom 30. Dezember 2026. Beim Abgleich betrifft der offene Beitrag #71 die Sortierung der Galerie. Bei freier Wahl nach `survey next` und `survey check` gilt der erste Vorschlag von `python -m tools.visual_priority --planet --count 1`. Vor dem Abruf außerhalb des Registers sichern. Genau ein Paket untersuchen, alle verwendbaren Ansichten lesen und Lücken festhalten.\n\n1. Grundmessung, Nachprüfung und Detailraster wiederholen. Zwei getrennte KI-Lesungen der anonymen Bilder vor der Einsicht in Messwerte festhalten. Gleiche Pixel liefern keine unabhängige Bestätigung. Nach [Lektion 092](../review/lessons/092-same-point-109.json) je Urteilspaar den Abstand der Marken und die Schnittfläche der beiden 65 × 65 Pixel großen Prüffelder im korrigierten Raster ausgeben. Geometrische Überlappung und beidseitig gültige Fläche unterscheiden.\n2. Jedes lokale Feinmaximum am selben Ort mit festem Winkel und Maßstab im Gegenblick prüfen. Für [Lektion 094](../review/lessons/094-tie-109.json) je Ansicht alle gleich hohen Feinmaxima vor dem Runden zählen, unterschiedliche Mittelpunkte und Seitenlängen erfassen und mit der auf fünf Nachkommastellen gerundeten Auswahl vergleichen. Stärkstes gespeichertes Feinmaximum zusätzlich im Bild öffnen, bei Gleichstand nach Fensterkennung und dann Links vor Rechts.\n3. [Lektion 093](../review/lessons/093-transfer-104.json) für alle Paare stabiler Richtungsfelder innerhalb derselben Ansicht prüfen. Achsen aufsteigend ab Nord sortieren. Vor jedem Tausch die Zahl der geänderten Abstände und die Differenzen in Pixeln ermitteln. Die Winkel allein, die Abstände allein und beide zusammen übertragen. Bei lokalen Winkeln die Distanzänderung zusätzlich in umgekehrter Richtung vom Zielwert aus testen. Außerhalb des Suchbereichs von 21 bis 79 Pixeln diese Gegenprobe offenlassen. Anzahl gemeinsamer Feld- und Detailpixel sowie beide Übertragungsrichtungen angeben.\n4. Nach [Lektion 104](../review/lessons/104-matrix-106.json) helle und dunkle Punktfolgen, Lücken und Bildränder schon in der Blindlesung beachten. Danach die helle Punktmatrix sichern und wiederholen. Die vollständigen Quadrate sowie Viererreihen mit vier nahen Treffern sowohl roh als auch im Gaußbild und mindestens zwei Treffern auf jeder der beiden parallelen Linien einer Seite im Bild prüfen. Für solche Viererreihen das parallele Muster zusätzlich ohne Glättung und auf der anderen Seite kontrollieren. Fehlende Daten von fehlenden Spitzen trennen. Keine Bestätigung durch Filter desselben Bildes.\n5. Alle Alarmpaare und die Detailtafeln nach der Festlegung prüfen. Zusätzliche Erkundungen von den vorab bestimmten Vergleichen trennen. Keine Schwellen oder Prüfverfahren verändern.\n"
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
