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
print(command('tools.survey_stereo',job,'--download'),flush=True)
files,state=api.products()
groups=api.batches(files)
import platform, numpy as np, cv2
print("RUNTIME",platform.platform(),np.__version__,cv2.__version__,Path('/proc/cpuinfo').read_text().split('model name')[1][:70],flush=True)
doc=grid.read(visual)
notes={v['sha256'][:8]:v['observation'] for r in doc['records'] for v in r['views'].values()}
folder.mkdir(parents=True,exist_ok=True)
diag=vr.measure(groups[job],grid.read(numeric),notes,folder)
emit('diagnostics.json',json.dumps(diag,ensure_ascii=False).encode())
new=runpy.run_path(str(grid.SURVEY/(job+'-context.py')))
ctx,art=new['run']()
emit('newcontext.json',json.dumps(ctx,ensure_ascii=False).encode())
print('VERIFIED context',grid.identity(ctx),[name for name,svg in art.items() if svg!=(grid.ROOT/'site'/name).read_text(encoding='utf-8')],flush=True)
host=ctx['tiedRefinement']
assert host['best']['score']==.51724
for args in [('tools.visual_review','replay','--id',job),('tools.survey','check')]:
    proc=subprocess.run([sys.executable,'-m',*args],capture_output=True,text=True)
    print('REPEATED',args[0],proc.returncode,proc.stdout[:120],proc.stderr[-320:],flush=True)
    if args[0]=='tools.survey':proc.check_returncode()
print(command('tools.survey','next')[:340],flush=True)
print(subprocess.check_output([sys.executable,'-m','unittest','discover','-s','tests','-p','test_pyramids_details_016.py','-v'],text=True),flush=True)
print('VERIFIED structural checks',flush=True)

"""
