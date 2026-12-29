"""Temporary acquisition on the VENUS measurement branch in a separate workspace."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class BatchAcquisition(unittest.TestCase):
    @unittest.skipUnless(os.getenv('GITHUB_REF') == 'refs/heads/research/venus-b078-232-messung' and
                         os.getenv('GITHUB_EVENT_NAME') == 'push', 'measurement branch only')
    def test_registered_batch(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)/'venus'
            shutil.copytree(Path(__file__).resolve().parents[1], folder,
                            ignore=shutil.ignore_patterns('.git', '.github', '__pycache__', '.venv'))
            task = folder/'batch.py'
            task.write_text(SCRIPT, encoding='utf-8')
            subprocess.run([sys.executable, str(task)], cwd=folder, check=True)


SCRIPT = r"""
import base64, json, os, runpy, subprocess, sys, zlib
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr
from tools.survey_worker import publish_local

job = 'B078-232'
folder = vr.CACHE/grid.identity(vr.method())[:16]/job
base = grid.receipt(job, grid.version())
numeric = sr.path_for(job, sr.method())
visual = vr.path(job, vr.method())

def command(*args):
    return subprocess.check_output([sys.executable, '-m', *args], text=True, cwd=grid.ROOT)

def emit(key, raw):
    data = base64.b64encode(raw if key.endswith('.png') else zlib.compress(raw, 9)).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0, len(data), 4800):
        print('VENUSDATA', key, i, data[i:i+4800], flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(), path.read_bytes())

def put(name, value):
    (grid.ROOT/name).write_text(value, encoding='utf8')

from tools import image_catalogue, atlas_priority, planet_context, scan_footprints, scan_progress
from pathlib import Path
src = grid.ROOT/'tests'/'supplement'
import shutil
shutil.copytree(src, grid.ROOT, dirs_exist_ok=True)
os.environ['PYTHONPATH']=str(grid.ROOT)
files, state=api.products()
files.update(sr.index(api.batches(files)))
paths = set(files) | {planet_context.OUTPUT,scan_footprints.OUTPUT,scan_progress.OUTPUT,atlas_priority.OUTPUT,image_catalogue.INDEX,image_catalogue.OUTPUT}
before={p:p.read_bytes() for p in paths}
command('tools.survey','stage')
assert json.loads(command('tools.atlas_priority','--pending'))=={}
print('PENDING 0',flush=True)
command('tools.survey','build')
command('tools.survey','check')
after=grid.read(image_catalogue.OUTPUT)
old=json.loads(before[image_catalogue.OUTPUT])
assert len(after['rows'])==len(old['rows'])==274
extras = []
for r, other in zip(after['rows'],old['rows'],strict=True):
    if r['job']==job:
        extras.append(r.pop('second'))
    assert r == other
assert len(extras)==8 and sum('point' in r for r in extras)==5
old_index=json.loads(before[image_catalogue.INDEX])
index=grid.read(image_catalogue.INDEX)
assert [k for k in index if index[k]!=old_index[k]]==['gallery']
assert grid.read(atlas_priority.OUTPUT)==json.loads(before[atlas_priority.OUTPUT])
assert state['standardArea']['windows']==164
for p in sorted(paths):
    if before[p]!=p.read_bytes():
        evidence(p)
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(extras),flush=True)
print(command('tools.survey','next')[:520],flush=True)
from tools import survey_worker, survey_stereo
print(command('tools.survey','next')[:600],flush=True)
proof = grid.read(grid.SURVEY/(job+'-stereo.json'))
tiles = survey_worker.fetch(grid.windows(job))
assert tiles == [r['tile'] for r in grid.read(base)['records']]
strip = survey_stereo.stereolook(job, proof['window'], True)
assert grid.digest(strip.tobytes())==proof['sha256']
print('VERIFIED RAW',flush=True)
for k in ('rotation','stereo-fields','context'):
    runpy.run_path(str(grid.SURVEY/(job+'-'+k+'.py')),run_name='__main__')
    print('VERIFIED',k,flush=True)
print(command('tools.atlas_priority','--pending'),flush=True)
print(command('tools.survey','check')[:350],flush=True)
"""
