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
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
command('tools.visual_review','focus','--id',job)
shutil.copyfile(extra/'follow.tsv',folder/'follow.tsv')
assert (folder/'first.json').read_bytes()==(extra/'first.json').read_bytes()
current=grid.read(folder/'diagnostics.json')
expected=grid.read(extra/'diagnostics.json')
emit('fresh.json',(folder/'diagnostics.json').read_bytes())
print('VERIFIED compare',current==expected,grid.digest((folder/'diagnostics.json').read_bytes()),grid.digest((extra/'diagnostics.json').read_bytes()),flush=True)
assert current==expected
print(command('tools.visual_review','seal','--id',job,'--reader','Codex · unmarkierte Erstlesung, Diagnose und Bildvergleich'),flush=True)
print(command('tools.visual_review','replay','--id',job),flush=True)
evidence(visual)
for r in grid.read(visual)['records']:
    for v in r['views'].values():
        if 'followUp' in v:
            evidence(vr.PREVIEWS/vr.preview_name(v['sha256'][:8],vr.method()))
nexttask=json.loads(command('tools.survey','next'))
assert nexttask['action']=='stage',nexttask
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',len(todo),flush=True)
emit('pending.json',json.dumps(todo).encode())
meas=grid.read(numeric)
import io
for rec in meas['records']:
    for look, v in rec['views'].items():
        if not v: continue
        seen=set()
        for key in ['best','refineBest','side']:
            item=v['shapes'][key] if key!='side' else v['shapes']['sidelook']['best']
            if not item: continue
            x,y=round(item['x']),round(item['y'])
            if any((x-u)**2+(y-v)**2<45**2 for u,v in seen): continue
            seen.add((x,y))
            buf=io.BytesIO()
            visual_sheets.pair(rec,look,x,y).save(buf,format='PNG')
            emit(rec['id']+'-'+key+'.png',buf.getvalue())
def script(suffix, write):
    path=grid.SURVEY/(job+'-'+suffix+'.py')
    print(subprocess.check_output([sys.executable,str(path)]+(['--write'] if write else []),text=True)[:110],flush=True)

command('tools.survey_controls',job,'--previous','B079-008','--write')
command('tools.survey_stereo',job,'--download','--write')
for name in ['check','offsets','refine']:
    script(name,True)
for name in ['controls','stereo','transfer','offsets','refine']:
    evidence(grid.SURVEY/(job+'-'+name+'.json'))
for image in sorted((grid.ROOT/'site/media/radar').glob(job+'-*.svg')):
    evidence(image)
print('VERIFIED EVIDENCE',flush=True)

"""
