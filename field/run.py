import base64, json, os, subprocess, sys, shutil, io
from pathlib import Path
from tools import survey as api, survey_grid as grid, survey_review as sr, visual_review as vr, second_look as sl
from tools.survey_worker import publish_local
def command(*args):
    return subprocess.check_output([sys.executable,'-m',*args],text=True,cwd=grid.ROOT)

def emit(key,raw):
    data = base64.b64encode(raw).decode('ascii')
    print('VENUSFILE', key, grid.digest(raw), len(raw), flush=True)
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800],flush=True)

def evidence(path):
    emit(path.relative_to(grid.ROOT).as_posix(),path.read_bytes())

job='B193-104'
folder=vr.CACHE/grid.identity(vr.method())[:16]/job
base=grid.receipt(job,grid.version())
numeric=sr.path_for(job,sr.method())
second=sl.path(job,sl.method())
visual=vr.path(job,vr.method())
extra=grid.ROOT/'field'
os.environ['PYTHONPATH']=str(grid.ROOT)
plan=json.loads(command('tools.survey','next'))
assert not plan.get('action') and plan['job'],plan
command('tools.survey','check')
choice=json.loads(command('tools.visual_priority','--predict','--count','1','--exclude','B199-128'))
assert choice==grid.read(extra/(job+'-selection.json')) and choice['job']==job and not base.exists()
print('VERIFIED baseline, next',plan['job'],flush=True)
subprocess.run([sys.executable,'-m','tools.survey','work','--id',job,'--download','--jobs','2'],stdout=(extra/'work.txt').open('w'),check=True)
print('VERIFIED measurements',flush=True)
command('tools.visual_review','prepare','--id',job)
for board in sorted(folder.glob('*.png')):
    emit(board.name,board.read_bytes())
emit("notes.tsv",(folder/'notes.tsv').read_bytes())
print("VERIFIED anonymous boards")
