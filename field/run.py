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

job='B260-160'
folder=vr.CACHE/grid.identity(vr.method())[:16]/job
base=grid.receipt(job,grid.version())
numeric=sr.path_for(job,sr.method())
second=sl.path(job,sl.method())
visual=vr.path(job,vr.method())
extra=grid.ROOT/'field'
if not base.exists():
    print('Cache missing, restore the pinned data',flush=True)
    from tools.survey_worker import fetch
    for target in (base,numeric,second):
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(extra/target.name.replace(job+'-',target.parent.name+'-'+job+'-'), target)
    assert fetch(grid.windows(job)) == [r['tile'] for r in grid.read(base)['records']]
os.environ['PYTHONPATH']=str(grid.ROOT)
script=grid.SURVEY/(job+'-alignment.py')
shutil.copyfile(extra/script.name,script)
shutil.copyfile(extra/'supplement/research/survey'/ (job+'-detail.json'),grid.SURVEY/(job+'-detail.json'))
a=subprocess.check_output([sys.executable,str(script)])
script.with_suffix('.json').write_bytes(a)
assert a==subprocess.check_output([sys.executable,str(script)])
evidence(script.with_suffix('.json'))
print('VERIFIED alignment')
