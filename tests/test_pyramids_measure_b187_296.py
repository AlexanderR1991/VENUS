"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-b187-296-messung" and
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
job = 'B187-296'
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
restored=survey_worker.fetch(grid.windows(job))
assert restored == [r['tile'] for r in grid.read(base)['records']]
print('VERIFIED RAW', flush=True)
for name in ['rotation','cross']:
    if name=='cross': survey_worker.fetch(grid.windows('B233-136'))
    path=grid.SURVEY/(job+'-'+name+'.py')
    subprocess.run([sys.executable,str(path),'--write'],check=True)
    evidence(path.with_suffix('.json'))
    evidence(grid.ROOT/'site/media/radar'/(job+('-side.svg' if name=='rotation' else '-core.svg')))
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
assert after['rows'][16:]==catalogue['rows']
assert sorted(r['side'] for r in after['rows'][:16])==['Left']*8+['Right']*8
assert all(v==new['records'][key] for key,v in previous['records'].items())
assert state['standardArea']['windows']==228
assert state['standardArea']['pairedAreaKm2']>623505
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)
print(command('tools.survey','next')[:330],flush=True)
print('NEXT-GLOBAL',command('tools.visual_priority','--planet','--count','1')[:1500],flush=True)
print(command('tools.focus_overlap','--id',job,'--check','--pixels'),flush=True)
for name in ['stereo','check','refine','offsets','cross','marks','rotation']:
    print('REPEATED',name,subprocess.check_output([sys.executable,str(grid.SURVEY/(job+'-'+name+'.py'))]+(['--download'] if name=='stereo' else []),text=True)[:110],flush=True)
subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_pyramids_forecast_296.py','-v'],check=True)
subprocess.run([sys.executable,'tools/compose_atlas.py'],check=True)
print('VERIFIED new evidence',flush=True)


"""
