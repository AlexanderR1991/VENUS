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

from tools import survey_worker, survey_stereo
print(command('tools.survey','next')[:600],flush=True)
proof = grid.read(grid.SURVEY/(job+'-stereo.json'))
tiles = survey_worker.fetch(grid.windows(job))
assert tiles == [r['tile'] for r in grid.read(base)['records']]
strip = survey_stereo.stereolook(job, proof['window'], True)
assert grid.digest(strip.tobytes())==proof['sha256']
print('VERIFIED RAW',flush=True)
rotate=runpy.run_path(str(grid.SURVEY/(job+'-rotation.py')))
data=rotate['calculate']()
publish_local(data, rotate['OUTPUT'])
evidence(rotate['OUTPUT'])
for k in ('rotation','stereo-fields','context'):
    runpy.run_path(str(grid.SURVEY/(job+'-'+k+'.py')),run_name='__main__')
    print('VERIFIED',k,flush=True)
print(command('tools.atlas_priority','--pending'),flush=True)
print(command('tools.survey','check')[:350],flush=True)
"""
