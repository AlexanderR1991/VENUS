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
os.environ['PYTHONPATH']=str(grid.ROOT)
shutil.copytree(extra/'combined',grid.ROOT,dirs_exist_ok=True)
from tools import atlas_priority,image_catalogue,view_previews,survey_worker
from tools import survey_review
geo=grid.ROOT/'research/review/geology.json'
old=grid.read(geo)
adds=grid.read(extra/'added.json')
assert not (old.keys() & adds.keys())
old.update(adds)
geo.write_text(json.dumps(old,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
catalogue=grid.read(image_catalogue.OUTPUT)
old_index=grid.read(image_catalogue.INDEX)
previous=grid.read(atlas_priority.OUTPUT)
if not all((survey_worker.CACHE/(w['id']+'-'+k+'.png')).exists() for w in grid.windows(job) for k in grid.LOOKS):
    assert survey_worker.fetch(grid.windows(job)) == [r['tile'] for r in grid.read(base)['records']]
print('VERIFIED files staged, checking source hashes at replay',flush=True)
script=grid.SURVEY/(job+'-transfer.py')
subprocess.run([sys.executable,str(script)],check=True)
subprocess.run([sys.executable,str(grid.SURVEY/(job+'-detail.py'))],check=True)
subprocess.run([sys.executable,str(grid.SURVEY/(job+'-alignment.py'))],check=True)
print(command('tools.visual_review','replay','--id',job))
assert (grid.SURVEY/(job+'-network.json')).read_text()==command('tools.network_trial','--id',job)
command('tools.point_matrix','--id',job,'--check')
command('tools.predict','--id',job,'--check')
print('VERIFIED replays',flush=True)
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',todo,flush=True)
assert todo=={}
print('BEFORE',command('tools.survey','next')[:210],flush=True)
command('tools.survey','build')
command('tools.survey','check')
after=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
new=grid.read(atlas_priority.OUTPUT)
assert index['oldestFirst']==old_index['oldestFirst']+[job]
n=len(vr.entries(grid.read(numeric)))
rows=after['rows'][:n]
assert {r['id'] for r in rows}=={rec['sha256'][side][:16] for _,rec,side in vr.entries(grid.read(numeric))}
assert all(r['job']==job for r in rows)
assert [r['id'] for r in after['rows'][n:]] == [r['id'] for r in catalogue['rows']]
assert all((r['window'],r['side']) == next((rec['id'],side) for _,rec,side in vr.entries(grid.read(numeric)) if rec['sha256'][side][:16]==r['id']) for r in rows)
print("VERIFIED prior changes",[k for k,v in previous['records'].items() if v!=new['records'].get(k)],flush=True)
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)
print(command('tools.survey','next')[:330],flush=True)


paths=subprocess.check_output(['git','ls-files','-mo','--exclude-standard','--','research','site'],text=True).splitlines()
print('VERIFIED paths',len(paths),flush=True)
for path in sorted(set(paths)):
    other = extra/'combined'/path
    if not other.is_file() or other.read_bytes() != (grid.ROOT/path).read_bytes():
        evidence(grid.ROOT/path)
print("VERIFIED export",len(paths),flush=True)
subprocess.run([sys.executable,'tools/compose_atlas.py'],check=True)
subprocess.run(['node','tests/check.mjs'],check=True)
print('VERIFIED web',flush=True)
