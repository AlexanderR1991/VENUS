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
script=grid.SURVEY/(job+'-context.py')
module=runpy.run_path(str(script))
offsets, context, images=module['run']()
assert offsets==grid.read(grid.SURVEY/(job+'-offsets.json'))
original=grid.read(grid.SURVEY/(job+'-context.json'))
trimmed=json.loads(json.dumps(context))
for v in trimmed['records'].values():
    v.pop('exploratoryScales')
assert trimmed==original
emit(job+'-context.json',(json.dumps(context,separators=(',',':'),allow_nan=False)+'\n').encode())
for p,svg in images.items():
    if p.endswith('-angles.svg'):
        emit('site/'+p,svg.encode())
    else:
        assert (grid.ROOT/'site'/p).read_text('utf8')==svg
print('VERIFIED both batches and scales',flush=True)

"""
