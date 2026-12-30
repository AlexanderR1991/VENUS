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

from tools import survey_worker, survey_controls as sc
old='B079-000'
expected=list(sc.tiles(old))+list(sc.tiles(job))
fresh=survey_worker.fetch(grid.windows(old)+grid.windows(job))
assert fresh==expected
print('VERIFIED RAW',len(fresh), flush=True)
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(grid.SURVEY/(job+'-notes.tsv'),folder/'notes.tsv')
print(command('tools.visual_review','focus','--id',job),flush=True)
assert grid.read(folder/'first.json')=={"job":"B079-008","survey":"6e97c80b5470466ee1116788e21278e5c8d0b34eff5d8a214bfee4efac14f8b3","epoch":"eb38a0bf35b6cd13a72f885385c4940e8021e52b73dcb80f51843be31c807858","notes":"cd4986568b0923974572b4b52223393ba10e129b80396b5537b2bd0e4084cca3"}
shutil.copyfile(grid.SURVEY/(job+'-follow.tsv'),folder/'follow.tsv')
print(command('tools.visual_review','seal','--id',job,'--reader','OpenAI Codex · KI-Sichtprüfung beider unmarkierter Tafeln und der fünf Detailpaare'),flush=True)
print(command('tools.visual_review','replay','--id',job),flush=True)
evidence(visual)
for r in grid.read(visual)['records']:
    for v in r['views'].values():
        if 'followUp' in v:
            evidence(vr.PREVIEWS/vr.preview_name(v['sha256'][:8],vr.method()))
command('tools.survey','stage')
emit('pending.json',command('tools.atlas_priority','--pending').encode())
from tools import visual_sheets, survey_stereo
import io
for rec in grid.read(numeric)['records']:
    img=visual_sheets.grid(rec,'Left')
    for k in ['best','refineBest']:
        pose=rec['views']['Left']['shapes'][k]
        if pose is None: continue
        x,y=pose['x'],pose['y']
        u,v=max(0,min(1236,round(x+.5)-150)),max(0,min(468,round(y+.5)-150))
        crop=visual_sheets.overview(img[v:v+300,u:u+300],1)
        buf=io.BytesIO()
        crop.save(buf,format='PNG')
        emit(rec['id']+'-'+k+'.png',buf.getvalue())
print(command('tools.survey_stereo',job,'--download'),flush=True)
print(command('tools.survey_controls',job,'--previous',old)[:150],flush=True)
for k in ['context','check','refine']:
    path=grid.SURVEY/(job+'-'+k+'.py')
    args=[sys.executable,str(path)]
    if k=='context':
        print(subprocess.check_output([*args,'--write'],text=True),flush=True)
        for t in ['context','offsets']:evidence(grid.SURVEY/(job+'-'+t+'.json'))
        for p in (grid.ROOT/'site/media/radar').glob(job+'-ring-*.svg'):evidence(p)
    print(subprocess.check_output(args,text=True)[:170],flush=True)
    print('VERIFIED',k,flush=True)

"""
