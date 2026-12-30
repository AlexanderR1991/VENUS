"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-b079-016-messung" and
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
job = 'B079-016'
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

from tools import survey_worker, visual_sheets
restored=survey_worker.fetch(grid.windows('B079-008')+grid.windows(job))
for group, target in [(restored[:8],grid.receipt('B079-008',grid.version())),(restored[8:],base)]:
    assert group == [r['tile'] for r in grid.read(target)['records']]
print('VERIFIED RAW', flush=True)
from tools import atlas_priority,image_catalogue,view_previews
catalogue=grid.read(image_catalogue.OUTPUT)
old_index=grid.read(image_catalogue.INDEX)
previous=grid.read(atlas_priority.OUTPUT)
seen=set((grid.ROOT/'research/review/runs/priorities').glob('*.json'))
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',len(todo),flush=True)
assert todo=={}
print('BEFORE',command('tools.survey','next')[:210],flush=True)
command('tools.survey','build')
command('tools.survey','check')
files,state=api.products()
groups=api.batches(files)
files.update(sr.index(groups))
files.update(sl.index(groups))
paths=set(files) | {grid.ROOT/'site/media/radar'/p for p in ['footprints.json','context.json','scan-progress.json','priorities.json','gallery.json']}
paths.add(image_catalogue.INDEX)
paths.update(set((grid.ROOT/'research/review/runs/priorities').glob('*.json')) - seen)
after=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
new=grid.read(atlas_priority.OUTPUT)
for rec in grid.read(numeric)['records']:
    for side, v in rec['views'].items():
        if v:
            paths.add(view_previews.path(rec['sha256'][side]))
for file in sorted(paths):
    evidence(file)
assert index['oldestFirst']==old_index['oldestFirst']+[job]
assert after['rows'][8:]==catalogue['rows']
assert [r['side'] for r in after['rows'][:8]]==['Left']*8
assert all(v==new['records'][key] for key,v in previous['records'].items())
assert state['standardArea']['windows']==196
assert state['standardArea']['pairedAreaKm2']==605356
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)
print(command('tools.survey','next')[:330],flush=True)
import platform, numpy as np, cv2
print("RUNTIME",platform.platform(),np.__version__,cv2.__version__,Path('/proc/cpuinfo').read_text().split('model name')[1][:70],flush=True)
doc=grid.read(visual)
notes={v['sha256'][:8]:v['observation'] for r in doc['records'] for v in r['views'].values()}
folder.parent.parent.mkdir(parents=True,exist_ok=True)
diag=vr.measure(groups[job],grid.read(numeric),notes,folder.parent.parent)
emit('diagnostics.json',json.dumps(diag,ensure_ascii=False).encode())
checks=[]
for args in [('tools.visual_review','replay','--id',job),('tools.survey','review','--id',job,'--check','--jobs','2'),('tools.second_look','--id',job,'--check','--jobs','2'),('tools.survey_stereo',job,'--download'),('tools.survey_controls',job,'--previous','B079-008')]:
    proc=subprocess.run([sys.executable,'-m',*args],capture_output=True,text=True)
    print('REPEATED',args[0],proc.returncode,proc.stdout[:120],proc.stderr[-320:],flush=True)
    checks.append(proc.returncode)
for name in ['check','offsets','refine','context']:
    proc=subprocess.run([sys.executable,str(grid.SURVEY/(job+'-'+name+'.py'))],capture_output=True,text=True)
    print('REPEATED',name,proc.returncode,proc.stdout[:110],proc.stderr[-320:],flush=True)
    checks.append(proc.returncode)
assert not any(checks),checks

"""
