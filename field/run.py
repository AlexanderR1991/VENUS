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

job='B186-024'
folder=vr.CACHE/grid.identity(vr.method())[:16]/job
base=grid.receipt(job,grid.version())
numeric=sr.path_for(job,sr.method())
second=sl.path(job,sl.method())
visual=vr.path(job,vr.method())
extra=grid.ROOT/'field'
os.environ['PYTHONPATH']=str(grid.ROOT)
from tools import planet_context, visual_sheets
recs=grid.read(numeric)['records']
def crop(rec,side,x,y,key):
    pic=visual_sheets.pair(rec,side,round(x),round(y))
    buf=io.BytesIO()
    pic.save(buf,format="PNG")
    emit(key+'.png',buf.getvalue())

shutil.copytree(extra/'deliver',grid.ROOT,dirs_exist_ok=True)
result=subprocess.check_output([sys.executable,str(extra/'B186-024-gaps.py')])
assert result==subprocess.check_output([sys.executable,str(extra/'B186-024-gaps.py')])
emit('gaps.json',result)
for i,r in enumerate(json.loads(result)['records']):
    for j,(edge,n) in enumerate(zip(r['standard']['edges'],r['maxSharedPerOriginal'])):
        if n<6:
            continue
        p=edge[len(edge)//2]
        crop(next(v for v in recs if v['id']==r['window']),r['look'],p%r['width'],p//r['width'],'edge'+str(i)+'-'+str(j))
print('VERIFIED gap sensitivity')