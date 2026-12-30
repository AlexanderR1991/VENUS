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

from tools import image_catalogue, atlas_priority, view_previews
before=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
priority=grid.read(atlas_priority.OUTPUT)
print('PENDING',command('tools.atlas_priority','--pending'),flush=True)
command('tools.survey','build')
command('tools.survey','check')
after=grid.read(image_catalogue.OUTPUT)
new=grid.read(image_catalogue.INDEX)
assert index['oldestFirst']==new['oldestFirst']
assert new['views']==index['views']==298
assert priority==grid.read(atlas_priority.OUTPUT)
assert after['rows'][8:]==before['rows'][8:]
for a,b in zip(after['rows'][:8],before['rows'][:8],strict=True):
    assert 'second' in a and a['side']=='Left'
    assert {k:v for k,v in a.items() if k!='second'}==b
for k in (image_catalogue.INDEX,image_catalogue.OUTPUT,grid.ROOT/'research/review/status.json',grid.ROOT/'research/survey/status.json'):
    evidence(k)
print('VERIFIED 298 views and 8 annotations',flush=True)

"""
