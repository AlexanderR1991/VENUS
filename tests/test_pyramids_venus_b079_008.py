"""Temporary acquisition on the VENUS measurement branch in a separate workspace."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv('GITHUB_REF') == 'refs/heads/research/venus-b079-008-messung' and
                         os.getenv('GITHUB_EVENT_NAME') == 'push','measurement branch only')
    def test_registered_batch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/'venus'
            shutil.copytree(Path(__file__).resolve().parents[1],folder,
                       ignore=shutil.ignore_patterns('.git','.github','__pycache__','.venv'))
            task = folder/'batch.py'
            task.write_text(SCRIPT,encoding='utf-8')
            subprocess.run([sys.executable,str(task)],cwd=folder,check=True)

SCRIPT = r"""
import base64, json, os, runpy, subprocess, sys, zlib, shutil
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr
from tools.survey_worker import publish_local
job = 'B079-008'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job,sr.method())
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

from tools import survey_worker, survey_controls as sc
old='B079-000'
expected=list(sc.tiles(old))+list(sc.tiles(job))
fresh=survey_worker.fetch(grid.windows(old)+grid.windows(job))
assert fresh==expected
print('VERIFIED RAW',len(fresh), flush=True)
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(grid.SURVEY/(job+'-notes.tsv'),folder/'notes.tsv')
print(command('tools.visual_review','focus','--id',job),flush=True)
for name in ['diagnostics.json','first.json','follow.tsv']:
    emit(name,(folder/name).read_bytes())
for p in sorted(folder.glob('????????.png')):
    emit(p.name,p.read_bytes())
def step(args):
    print(command(*args)[:260],flush=True)

for module in [('tools.survey_controls',job,'--previous',old),('tools.survey_stereo',job,'--download')]:
    step((*module,'--write'))
    evidence(grid.SURVEY/(job+('-controls.json' if module[0].endswith('controls') else '-stereo.json')))
for name in ['check','refine']:
    path=grid.SURVEY/(job+'-'+name+'.py')
    print(subprocess.check_output([sys.executable,str(path),'--write'],text=True)[:330],flush=True)
    evidence(grid.SURVEY/(job+('-transfer.json' if name=='check' else '-refine.json')))
    if name=='refine': evidence(grid.ROOT/'site/media/radar'/(job+'-refine.svg'))

"""
