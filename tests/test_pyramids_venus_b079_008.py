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

from tools import atlas_priority, image_catalogue, planet_context, view_previews, visual_sheets, survey_worker
import io
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',len(todo),flush=True)
assert todo=={}
catalogue=grid.read(image_catalogue.OUTPUT)
old_index=grid.read(image_catalogue.INDEX)
previous=grid.read(atlas_priority.OUTPUT)
seen=set((grid.ROOT/'research/review/runs/priorities').glob('*.json'))
restored=survey_worker.fetch(grid.windows('B079-000')+grid.windows(job))[8:]
assert restored==[r['tile'] for r in grid.read(base)['records']]
print('VERIFIED RAW',flush=True)
meas=grid.read(numeric)
rec=meas['records'][3]
assert rec['id']=='V079-011'
pt=rec['views']['Left']['shapes']['sidelook']['best']
buf=io.BytesIO()
visual_sheets.pair(rec,'Left',round(pt['x']),round(pt['y'])).save(buf,format='PNG')
emit('V079-011-side.png',buf.getvalue())
print(command('tools.survey_stereo',job,'--download'),flush=True)
print(subprocess.check_output([sys.executable,str(grid.SURVEY/(job+'-context.py'))],text=True),flush=True)
print(command('tools.visual_review','replay','--id',job),flush=True)
command('tools.survey','build')
command('tools.survey','check')
files,state=api.products()
files.update(sr.index(api.batches(files)))
paths=set(files) | {grid.ROOT/'site/media/radar'/p for p in ['footprints.json','context.json','scan-progress.json','priorities.json','gallery.json']}
paths.add(image_catalogue.INDEX)
paths.update(set((grid.ROOT/'research/review/runs/priorities').glob('*.json')) - seen)
after=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
new=grid.read(atlas_priority.OUTPUT)
assert index['oldestFirst']==old_index['oldestFirst']+[job]
assert after['rows'][8:]==catalogue['rows']
assert [r['side'] for r in after['rows'][:8]]==['Left']*8
assert all(v==new['records'][key] for key,v in previous['records'].items())
assert state['standardArea']['windows']==188
assert state['standardArea']['pairedAreaKm2']==605356
for path in meas['records']:
    for side, v in path['views'].items():
        if v:
            paths.add(view_previews.path(path['sha256'][side]))
for file in sorted(paths):
    evidence(file)
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)
print(command('tools.survey','next')[:330],flush=True)
"""
