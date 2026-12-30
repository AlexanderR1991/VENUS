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

from tools import survey_worker, visual_sheets
restored=survey_worker.fetch(grid.windows(job))
assert restored == [r['tile'] for r in grid.read(base)['records']]
print('VERIFIED RAW', flush=True)
plan=json.loads(command('tools.survey','next'))
print('PLAN',plan['job'],plan.get('action'),flush=True)
assert plan['job']==job and plan.get('action')=='visual'
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
command('tools.visual_review','focus','--id',job)
for f in ('first.json','diagnostics.json'):
    emit(f,(folder/f).read_bytes())
from tools import focus_overlap
import io
from PIL import Image
import numpy as np
doc=focus_overlap.report(job)
doc['boundaries']=focus_overlap.boundaries(doc)
emit('focus.json',json.dumps(doc,ensure_ascii=False).encode())
def compress(plate):
    # Use a palette only when it preserves every pixel of the source board.
    im=Image.open(plate).convert('RGB')
    colors=im.getcolors(256)
    if not colors:return plate.read_bytes()
    source=im.tobytes()
    arr=np.array(im,dtype=np.uint32)
    rgb=arr[:,:,0]*65536+arr[:,:,1]*256+arr[:,:,2]
    pal,idx=np.unique(rgb.ravel(),return_inverse=True)
    fitted=Image.fromarray(idx.astype('uint8').reshape(rgb.shape))
    fitted.putpalette([int(k>>shift)&255 for k in pal for shift in (16,8,0)])
    out=io.BytesIO()
    fitted.save(out,format='PNG',optimize=True)
    assert Image.open(io.BytesIO(out.getvalue())).convert('RGB').tobytes()==source
    return out.getvalue()
plates=sorted((folder/'second-look').rglob('*.png'))

items = [(b.name,b.read_bytes()) for b in sorted(folder.glob('*.png'))] + [(b.name,compress(b)) for b in plates]
print('ORDER',json.dumps([(key,len(data)) for key,data in items]),flush=True)
budget=2440000
for key,data in items[15:]:
    if len(data)>budget: break
    budget-=len(data)
    emit(key,data)
print('VERIFIED boards',len(plates),budget,flush=True)

def compute(name):
    script=grid.SURVEY/(job+'-'+name+'.py')
    args=[sys.executable,str(script),'--write'] + (['--download'] if name=='stereo' else [])
    print('MEASURED',name,subprocess.check_output(args,text=True)[:110],flush=True)

for name, suffix in [('check','transfer'),('stereo','stereo'),('refine','refine')]:
    compute(name)
    evidence(grid.SURVEY/(job+'-'+suffix+'.json'))
evidence(grid.ROOT/'site/media/radar'/(job+'-refine.svg'))

"""
