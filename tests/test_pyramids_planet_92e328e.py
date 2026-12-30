"""Review a registered public Magellan batch on the dedicated measurement branch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv("GITHUB_REF") == "refs/heads/research/venus-planet-92e328e-messung" and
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
job = 'B161-232'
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
    data = base64.b64encode(raw).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800],flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(),path.read_bytes())

from tools import survey_worker, visual_sheets
restored=survey_worker.fetch(grid.windows(job))
assert restored == [r['tile'] for r in grid.read(base)['records']]
print('VERIFIED RAW', flush=True)
from tools.second_scan import render
platesdir=folder/'second-look'
for r,v in zip(grid.read(numeric)['records'],grid.read(second)['records'],strict=True):
    render(r,v,platesdir)

import io
from PIL import Image
import numpy as np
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

assert len(plates)==31
for plate in plates[1::3]:
    emit(plate.name,compress(plate))
"""
