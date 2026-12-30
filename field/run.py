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
assert base.exists() and numeric.exists() and second.exists(), "missing initial measurement cache"
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
print(command('tools.visual_review','focus','--id',job))
for name in ['diagnostics.json','first.json','point-matrix.json','prediction.json','follow.tsv']:
    emit(name,(folder/name).read_bytes())
emit('focus.json',command('tools.focus_overlap','--id',job,'--pixels').encode())
for receipt in (base,numeric,second):
    evidence(receipt)
from tools import visual_sheets, point_matrix
from scipy import ndimage as ndi
import numpy as np
views=grid.read(folder/'point-matrix.json')['views']
for rec in grid.read(numeric)['records']:
    for v in (w for w in views if w['window']==rec['id']):
        chosen=[a for a in v['anchors'] if a['near']['raw']==a['near']['gauss']==4 and (a['step']==[0,6] or any(s and min(s)>=2 for s in a['sides']))]
        if not chosen:
            continue
        z=visual_sheets.grid(rec,v['look'])
        masks,inside=point_matrix.maxima(z)
        avg=ndi.uniform_filter(np.where(np.isfinite(z),z,0).astype('f8'),3)
        for anchor in chosen:
            x,y=anchor['start']
            dx,dy=anchor['step']
            cx=max(32,min(z.shape[1]-32,round(x+1.5*dx)))
            cy=max(32,min(z.shape[0]-32,round(y+1.5*dy)))
            cut=np.s_[cy-32:cy+32,cx-32:cx+32]
            info={'anchor':anchor,'origin':[cx-32,cy-32],'raw':np.where(np.isfinite(z[cut]),z[cut],-1).round(2).tolist(),'mean3':np.where(np.isfinite(z[cut]),avg[cut],-1).round(2).tolist(),'peaks':{k:np.argwhere(m[cut])[:,::-1].tolist() for k,m in masks.items()}}
            emit(f"cells-{v['window']}-{v['look']}-{x}-{y}.json",json.dumps(info).encode())
for board in sorted(folder.glob('????????.png')):
    emit(board.name,board.read_bytes())
for board in sorted((folder/'second-look').rglob('*.png')):
    emit(board.name,board.read_bytes())
print('VERIFIED focus and plates')
