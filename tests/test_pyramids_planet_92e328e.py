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
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
command('tools.visual_review','focus','--id',job)
shutil.copyfile(extra/'follow.tsv',folder/'follow.tsv')
assert (folder/'first.json').read_bytes()==(extra/'first.json').read_bytes()
current=grid.read(folder/'diagnostics.json')
expected=grid.read(extra/'diagnostics.json')
emit('recomputed.json',(folder/'diagnostics.json').read_bytes())
print('VERIFIED compare',current==expected,flush=True)
assert [v['observation'] for r in current for v in r['views'].values()] == [v['observation'] for r in expected for v in r['views'].values()]
assert [[v['check'] for v in r['views'].values()] for r in current] == [[v['check'] for v in r['views'].values()] for r in expected]
print(command('tools.visual_review','seal','--id',job,'--reader','Codex · unmarkierte Erstlesung, Diagnose und Bildvergleich'),flush=True)
print(command('tools.visual_review','replay','--id',job),flush=True)
evidence(visual)
for r in grid.read(visual)['records']:
    for v in r['views'].values():
        if 'followUp' in v:
            evidence(vr.PREVIEWS/vr.preview_name(v['sha256'][:8],vr.method()))

# Use a separate cache and separate evidence targets for the second reader.
prior_paths=vr.CACHE,vr.RUNS,vr.PREVIEWS
vr.CACHE=grid.ROOT/'cache'/'reader2'
vr.RUNS=vr.CACHE/'runs'
vr.PREVIEWS=vr.CACHE/'pairs'
other=vr.CACHE/grid.identity(vr.method())[:16]/job
other.mkdir(parents=True,exist_ok=True)
shutil.copyfile(extra/'notes2.tsv',other/'notes.tsv')
rows=api.batches(api.products()[0])[job]
vr.process('focus',job,rows,None,False)

assert (extra/'two-first.json').read_bytes()==(other/'first.json').read_bytes()
shutil.copyfile(extra/'follow2.tsv',other/'follow.tsv')
vr.process('seal',job,rows,'Codex · zweite getrennte KI-Lesung mit anonymen Tafeln und Detailpaaren',False)
vr.process('replay',job,rows,None,False)
archive=grid.SURVEY/(job+'-second.json')
shutil.copyfile(vr.path(job,vr.method()),archive)
evidence(archive)
for key in vr.notes_file(other/'follow.tsv',True):
    dest=grid.SURVEY/job/(key+'.svg')
    dest.parent.mkdir(exist_ok=True)
    shutil.copyfile(vr.PREVIEWS/vr.preview_name(key,vr.method()),dest)
    evidence(dest)
vr.CACHE,vr.RUNS,vr.PREVIEWS=prior_paths
path=grid.SURVEY/(job+'-readings.py')
for args in (['--write','--pixels'],['--pixels']):
    subprocess.run([sys.executable,str(path)]+args,check=True)
evidence(path.with_suffix('.json'))

nexttask=json.loads(command('tools.survey','next'))
assert nexttask['action']=='stage',nexttask
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',len(todo),flush=True)
emit('pending.json',json.dumps(todo).encode())

from tools import planet_context
ctx=json.loads(planet_context.build())
emit('newpoints.json',json.dumps([r for k in ('visual','finding') for r in ctx[k] if k+':'+r['id'] in todo]).encode())
emit('summary.json', json.dumps(api.products()[1]['standardArea']).encode())
for v in grid.read(numeric)['records']:
    for side,view in v['views'].items():
        if view and view['shapes']['sidelook']['loose']:
            pose=view['shapes']['sidelook']['best']
            x,y=round(pose['x']),round(pose['y'])
            name=v['id']+'-'+side+'-sidelook.png'
            print('DIAGONAL',name,x,y,flush=True)
            pic=visual_sheets.pair(v,side,x,y)
            pic.save(name)
            emit(name,Path(name).read_bytes())
path=grid.SURVEY/(job+'-marks.py')
for args in (['--write','--pair','max.png'],[]):
    subprocess.run([sys.executable,str(path)]+args,check=True)
evidence(path.with_suffix('.json'))
emit('max.png',Path('max.png').read_bytes())
print(command('tools.focus_overlap','--id',job,'--check','--pixels'),flush=True)
print('VERIFIED marks and visual replay',flush=True)
script=grid.SURVEY/(job+'-controls.py')
for args in (['--write','--pairs','.'],[]):
    subprocess.run([sys.executable,str(script)]+args,check=True)
evidence(script.with_suffix('.json'))
for k,r in grid.read(script.with_suffix('.json'))['records'].items():
    evidence(grid.ROOT/'site'/r['image'])
    emit(k+'.png', Path(k+'.png').read_bytes())
script=grid.SURVEY/(job+'-transfer.py')
for args in (['--write'],[]):
    subprocess.run([sys.executable,str(script)]+args,check=True)
evidence(script.with_suffix('.json'))
evidence(grid.ROOT/'site'/'media'/'radar'/(job+'-B1.svg'))
script=grid.SURVEY/(job+'-stereo-fields.py')
for args in (['--write','--download','--pairs','.'],[]):
    subprocess.run([sys.executable,str(script)]+args,check=True)
evidence(script.with_suffix('.json'))
for pair in sorted(Path('.').glob('*-stereo.png')):
    emit(pair.name,pair.read_bytes())
print('VERIFIED stereo',flush=True)
"""
