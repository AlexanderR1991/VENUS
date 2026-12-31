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
from tools import atlas_priority,image_catalogue,view_previews,focus_overlap
assert base.exists() and numeric.exists() and second.exists()
assert not json.loads(command('tools.survey','next')).get('action') in ('resume','second-look')
part=int(sys.argv[1])
shutil.copytree(extra/'deliver',grid.ROOT,dirs_exist_ok=True)
assert grid.read(visual)['reader'].startswith('OpenAI Codex')
if part==0:
    print(command('tools.visual_review','replay','--id',job))
    focus_overlap.check(job,True)
    result=subprocess.check_output([sys.executable,str(grid.SURVEY/(job+'-four.py'))])
    assert result==(grid.SURVEY/(job+'-four.json')).read_bytes()
    assert json.loads(command('tools.nested_edges','--id',job))==grid.read(grid.SURVEY/(job+'-nested.json'))
    for check in ('alignment','gaps','stripe'):
        assert subprocess.check_output([sys.executable,str(grid.SURVEY/(job+'-'+check+'.py'))])==(grid.SURVEY/(job+'-'+check+'.json')).read_bytes()
    assert subprocess.check_output(['node',str(grid.SURVEY/(job+'-four.mjs'))])==(grid.SURVEY/(job+'-four.svg')).read_bytes()
    from xml.etree import ElementTree
    ElementTree.parse(grid.SURVEY/(job+'-four.svg'))
    print('VERIFIED replays, matrix, graphic and fourth row')
catalogue=grid.read(image_catalogue.OUTPUT)
old_index=grid.read(image_catalogue.INDEX)
previous=grid.read(atlas_priority.OUTPUT)
seen=set((grid.ROOT/'research/review/runs/priorities').glob('*.json'))
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',todo,flush=True)
assert todo=={}
print('BEFORE',command('tools.survey','next')[:210],flush=True)
command('tools.survey','build')
command('tools.survey','check')
files,state=api.products()
groups=api.batches(files)
files.update(sr.index(groups))
files.update(sl.index(groups))
paths=set(files) | {grid.ROOT/'site/media/radar'/p for p in ['footprints.json','context.json','scan-progress.json','priorities.json','gallery.json']}
paths.add(image_catalogue.INDEX)
paths.update(set((grid.ROOT/'research/review/runs/priorities').glob('*.json')) - seen)
after=grid.read(image_catalogue.OUTPUT)
index=grid.read(image_catalogue.INDEX)
new=grid.read(atlas_priority.OUTPUT)
for rec in grid.read(numeric)['records']:
    for side, v in rec['views'].items():
        if v:
            paths.add(view_previews.path(rec['sha256'][side]))
assert index['oldestFirst']==old_index['oldestFirst']+[job]
n=len(vr.entries(grid.read(numeric)))
rows=after['rows'][:n]
assert {r['id'] for r in rows}=={rec['sha256'][side][:16] for _,rec,side in vr.entries(grid.read(numeric))}
assert all(r['job']==job and 'second' in r for r in rows)
assert [r['id'] for r in after['rows'][n:]] == [r['id'] for r in catalogue['rows']]
assert all((r['window'],r['side']) == next((rec['id'],side) for _,rec,side in vr.entries(grid.read(numeric)) if rec['sha256'][side][:16]==r['id']) for r in rows)
print("VERIFIED prior changes",[k for k,v in previous['records'].items() if v!=new['records'].get(k)],flush=True)
blue=new['records']['visual:7c262083']
assert blue['grade']=='blue' and blue['automaticGrade']=='green' and blue['evidence']['reverse']=='missing'
assert next(r for r in after['rows'] if r['id']=='7c262083c1af71c7')['grade']=='blue'
choice=json.loads(command('tools.visual_priority','--predict','--count','1'))
assert 'V192-110' in choice['references']
print("VERIFIED reference",choice['references'],choice['available'],choice['sectorsStarted'])
print('VERIFIED atlas plus gallery',index['views'],index['oldestFirst'][-2:],len(new['records']),flush=True)
print(command('tools.survey','next')[:330],flush=True)
print('RESULT',state['standardArea'],flush=True)
manifest={file.relative_to(grid.ROOT).as_posix():grid.digest(file.read_bytes()) for file in sorted(paths)}
print('VERIFIED manifest',grid.identity(manifest),len(paths))
for file in sorted(paths):
    if (file.relative_to(grid.ROOT).parts[0]=='site') == (part==1):
        evidence(file)
print('VERIFIED export',len(paths),flush=True)
subprocess.run([sys.executable,'tools/compose_atlas.py'],check=True)
subprocess.run(['node','tests/check.mjs'],check=True)
