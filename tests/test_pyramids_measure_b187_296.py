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

from tools import survey_worker
restored=survey_worker.fetch(grid.windows(job))
assert restored == [r['tile'] for r in grid.read(base)['records']]
survey_worker.fetch(grid.windows('B233-136'))
print('VERIFIED RAW', flush=True)
command('tools.survey','stage')
assert json.loads(command('tools.atlas_priority','--pending'))=={}
command('tools.survey','build')
command('tools.survey','check')
print('VERIFIED BUILD',flush=True)
subprocess.run([sys.executable,'tools/compose_atlas.py'],check=True)
unit = subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_pyramids_forecast_296.py','-v'])
failed = []
for name in ['stereo','check','refine','offsets','cross','marks','rotation']:
    path = grid.SURVEY/(job+'-'+name+'.py')
    args = [sys.executable,str(path)]+(['--download'] if name=='stereo' else [])
    proc = subprocess.run(args)
    if proc.returncode:
        failed.append(name)
        try:
            mod=runpy.run_path(str(path))
            suffix={'stereo':'left-stereo','check':'transfer'}.get(name,name)
            if name=='refine': continue
            if name=='offsets': mod=runpy.run_path(str(grid.SURVEY/'B079-008-offsets.py'))
            result=mod['calculate']() if name=='check' else mod['run'](job,stereo_suffix='left-stereo') if name=='offsets' else mod['run']()
            if isinstance(result,tuple): result=result[0]
            prev=grid.read(grid.SURVEY/(job+'-'+suffix+'.json'))
            print('DIFF',name,grid.identity(prev),grid.identity(result),flush=True)
            def diff(a,b,p):
                if a==b: return
                if isinstance(a,dict) and isinstance(b,dict):
                    for k in set(a)|set(b): diff(a.get(k),b.get(k),p+'.'+k)
                elif isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)) and len(a)==len(b):
                    for i,(l,r) in enumerate(zip(a,b)): diff(l,r,p+'.'+str(i))
                else: print('DIFF',p,str(a)[:50],str(b)[:50],flush=True)
            diff(prev,result,name)
            emit('delta-'+name+'.json',json.dumps(result,ensure_ascii=False,separators=(',',':')).encode())
        except Exception as e: print('DIFF ERROR',e,flush=True)
    else:
        print('REPEATED',name,flush=True)
assert not unit.returncode and not failed, failed
print('VERIFIED new evidence',flush=True)

"""
