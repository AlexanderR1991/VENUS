"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-b233-136-messung" and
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
job = 'B233-136'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job,sr.method())
second = sl.path(job,sl.method())
visual = vr.path(job,vr.method())
os.environ['PYTHONPATH']=str(grid.ROOT)
extra = grid.ROOT/'tests'/'supplement'
if extra.is_dir():
    shutil.copytree(extra,grid.ROOT,dirs_exist_ok=True)

def command(*args):
    return subprocess.check_output([sys.executable,'-m',*args],text=True,cwd=grid.ROOT)

def emit(key,raw):
    data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800],flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(),path.read_bytes())

planned=grid.SURVEY/(job+'-plan.md')
assert not planned.exists()
plan=json.loads(command('tools.survey','next'))
assert not plan.get('action') and plan['job']
command('tools.survey','check')
choice=command('tools.visual_priority','--planet','--count','1')
choice_path=extra/'selection.json'
choice_path.write_text(choice,encoding='utf-8')
selected=json.loads(choice)
print('PLAN',plan['job'],selected['job'],selected.get('run'),flush=True)
assert selected.get('action')=='recommend' and selected['job']==job and selected['run']=='python -m tools.survey work --id B233-136 --download --jobs 2'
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
