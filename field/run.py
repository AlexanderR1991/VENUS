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

from tools import atlas_priority as ap, image_catalogue as ic
key='visual:bd9a5b18'
old=grid.read(ap.OUTPUT)['records']
gallery=grid.read(ic.OUTPUT)
index=grid.read(ic.INDEX)
assert old[key]['grade']=='green'
shutil.copyfile('field/targeted.json','research/review/targeted.json')
assert not json.loads(command('tools.atlas_priority','--pending'))
command('tools.survey','build')
command('tools.survey','check')
new=grid.read(ap.OUTPUT)['records']
fresh=grid.read(ic.OUTPUT)
changes=[k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)]
assert changes==[key] and new[key]['grade']=='blue'
assert new['visual:7c262083']['grade']=='blue'
assert new[key]['automaticGrade']==old[key]['grade'] and new[key]['automaticReason']==old[key]['reason']
assert all(new[key][k]==v for k,v in old[key].items() if k not in ('grade','reason'))
assert len(gallery['rows'])==len(fresh['rows'])==550
for a,b in zip(gallery['rows'],fresh['rows']):
    assert (dict(a,grade='blue') if a['id']=='bd9a5b1896ae34ff' else a)==b
    if b['window']=='V151-244':
        print('VERIFIED',b['id'],b['window'],b['side'],b['grade'])
assert grid.read(ic.INDEX)['oldestFirst']==index['oldestFirst']
choice=json.loads(command('tools.visual_priority','--predict','--count','1'))
assert {'V192-110','V151-244'}.issubset(choice['references'])
print("VERIFIED references",choice['references'])
changes=subprocess.check_output(['git','ls-files','-mo','--exclude-standard','--','research','site'],text=True).splitlines()
print('VERIFIED changes',changes,flush=True)
files=[grid.ROOT/p for p in changes if not p.endswith('targeted.json')]
assert len(files)==4
before=[f.read_bytes() for f in files]
command('tools.survey','build')
assert before==[f.read_bytes() for f in files]
print("VERIFIED stable export, opposite look, remaining priorities and gallery")
for f in files: evidence(f)
