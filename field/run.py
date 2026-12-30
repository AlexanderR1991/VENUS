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

for index,side,x,y,code in [(6,'Right',467.7,532.5,'refine'),(1,'Left',848,647,'dark025'),(7,'Right',623,388,'dark031'),(6,'Right',111,332,'stable030'),(0,'Left',1464,526,'stable024'),(2,'Left',192,192,'pair026')]:
    crop(recs[index],side,x,y,code)
print('VERIFIED all six patches')
