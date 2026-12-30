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
print(command('tools.focus_overlap','--id',job,'--check','--pixels'),flush=True)
def script(suffix, write):
    path=grid.SURVEY/(job+'-'+suffix+'.py')
    print(subprocess.check_output([sys.executable,str(path)]+(['--download'] if suffix=='stereo' else [])+(['--write'] if write else []),text=True)[:110],flush=True)

control=survey_worker.fetch(grid.windows("B233-136"))
assert control == [r['tile'] for r in grid.read(grid.receipt('B233-136',grid.version()))['records']]
failures=[]
for name in ['check','marks','stereo','refine','offsets','cross']:
    try: script(name,True)
    except subprocess.CalledProcessError:
        print('ERROR in',name,flush=True)
        failures.append(name)
        continue
    p=grid.SURVEY/(job+'-'+{'check':'transfer','stereo':'left-stereo'}.get(name,name)+'.json')
    evidence(p)
for image in sorted((grid.ROOT/'site/media/radar').glob(job+'-*.svg')):
    evidence(image)
print('EXTRA EVIDENCE',flush=True)
import io
for rec in grid.read(numeric)['records']:
    for side, view in rec['views'].items():
        if view is None: continue
        tests={}
        for name,c in view['contours'].items():
            b=c.get('best')
            if b and b['opposite'] and b['controls']>=4 and b['score']>b['control_max'] and b['score']>0:
                tests[name]=b
        if rec['id']=='V187-303' and side=='Right':
            tests['pair']=view['shapes']['bestPair']
        if rec['id']=='V187-303' and side=='Left':
            tests['runner']=view['shapes']['refineBest']
        for k,r in tests.items():
            raw=io.BytesIO()
            visual_sheets.pair(rec,side,round(r['x']),round(r['y'])).save(raw,format='PNG')
            emit(rec['id']+'-'+side+'-'+k+'.png',raw.getvalue())

assert not failures, failures
print('VERIFIED EVIDENCE',flush=True)

"""
