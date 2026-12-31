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

job='B062-016'
folder=vr.CACHE/grid.identity(vr.method())[:16]/job
base=grid.receipt(job,grid.version())
numeric=sr.path_for(job,sr.method())
second=sl.path(job,sl.method())
visual=vr.path(job,vr.method())
extra=grid.ROOT/'field'
os.environ['PYTHONPATH']=str(grid.ROOT)
assert base.exists() and numeric.exists() and second.exists(), "missing initial measurement cache"
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
print(command('tools.visual_review','focus','--id',job))
for name in ['diagnostics.json','first.json','point-matrix.json','prediction.json','nested-edges.json','follow.tsv']:
    emit(name,(folder/name).read_bytes())
emit('focus.json',command('tools.focus_overlap','--id',job,'--pixels').encode())
for receipt in (base,numeric,second):
    evidence(receipt)
for board in sorted(folder.glob('????????.png')):
    emit(board.name,board.read_bytes())
plates=sorted((folder/'second-look').rglob('*.png'))
print('VERIFIED',len(plates),'plates')
command('tools.point_matrix','--id',job)
command('tools.point_matrix','--id',job,'--check')
matrix=grid.ROOT/'research/review/runs/matrix'/(job+'.json')
assert grid.read(matrix)==grid.read(folder/'point-matrix.json')
data=subprocess.check_output([sys.executable,str(extra/(job+'-four.py'))])
emit('four.json',data)
print('VERIFIED fixed comparison')
