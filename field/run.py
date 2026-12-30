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

plan=json.loads(command('tools.survey','next'))
print("VERIFIED next",str(plan)[:300])
assert not plan.get('action') and plan['job']
command('tools.survey','check')
choice=command('tools.visual_priority','--predict','--count','1','--exclude','B151-240')
emit('selection.json',choice.encode())
print('VERIFIED check and selection')
