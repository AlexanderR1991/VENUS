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
print('Processor',next(line for line in Path('/proc/cpuinfo').read_text().splitlines() if 'model name' in line),flush=True)
rows=api.batches(api.products()[0])[job]
trial=extra/'trial'
trial.mkdir(exist_ok=True)
obs=vr.measure(rows,grid.read(numeric),vr.notes_file(folder/'notes.tsv'),trial)
def delta(p,q,key=''):
    if isinstance(p,list):
        for i,(l,r) in enumerate(zip(p,q,strict=True)):
            delta(l,r,key+'/'+str(i))
    elif isinstance(p,dict):
        for k in p:
            delta(p[k],q[k],key+'/'+k)
    elif p!=q:
        print('DELTA',key,p,q,flush=True)
delta(grid.read(folder/'diagnostics.json'),obs)
previous=grid.read(folder/'diagnostics.json')
for old, fresh in zip(previous,obs,strict=True):
    for k in old['views']:
        for tag in ('unusual','maxwell'):
            # Check every change against the first run before full remeasurement.
            a=old['views'][k]['texture'][tag]['distance']
            b=fresh['views'][k]['texture'][tag]['distance']
            assert abs(a-b)<0.000021
            old['views'][k]['texture'][tag]['distance']=b
assert previous==obs
for img in trial.glob('*.png'):
    assert img.read_bytes()==(folder/img.name).read_bytes()
print('VERIFIED original pairs and diagnostic cross-check')
print(command('tools.visual_review','focus','--id',job))
assert grid.read(folder/'diagnostics.json')==obs
assert (folder/'notes.tsv').read_bytes()==(extra/'notes.tsv').read_bytes()
shutil.copyfile(extra/'follow.tsv',folder/'follow.tsv')
print(command('tools.visual_review','seal','--id',job,'--reader','OpenAI Codex · KI-Erstlesung und Bildvergleich'))
print(command('tools.visual_review','replay','--id',job))
for key in vr.notes_file(folder/'follow.tsv',True):
    evidence(vr.PREVIEWS/vr.preview_name(key,vr.method()))
evidence(visual)
from tools import predict
for flag in ('--save','--check'):
    print(command('tools.predict','--id',job,flag))
evidence(predict.path(job,predict.method()))
command('tools.point_matrix','--id',job)
command('tools.point_matrix','--id',job,'--check')
matrix=grid.ROOT/'research/review/runs/matrix'/(job+'.json')
assert grid.read(matrix)==grid.read(folder/'point-matrix.json')
evidence(matrix)
network=grid.SURVEY/(job+'-network.json')
network.write_text(command('tools.network_trial','--id',job))
evidence(network)
script=extra/(job+'-four.py')
result=subprocess.check_output([sys.executable,str(script)])
emit('fourcheck.json',result)
nested=grid.SURVEY/(job+'-nested.json')
nested.write_text(command('tools.nested_edges','--id',job))
assert grid.read(nested)==grid.read(folder/'nested-edges.json')
evidence(nested)
for suffix in ('alignment','gaps','stripe'):
    emit(suffix+'.json',subprocess.check_output([sys.executable,str(extra/(job+'-'+suffix+'.py'))]))
print('VERIFIED matrix comparison, synthetic translation and gap control')
assert json.loads(command('tools.survey','next'))['action']=='stage'
command('tools.survey','stage')
todo=json.loads(command('tools.atlas_priority','--pending'))
print('PENDING',len(todo))
emit('pending.json',json.dumps(todo).encode())
from tools import planet_context, visual_sheets
ctx=json.loads(planet_context.build())
points=[r for k in ('visual','finding') for r in ctx[k] if k+':'+r['id'] in todo]
emit('newpoints.json',json.dumps(points).encode())
emit('summary.json', json.dumps(api.products()[1]['standardArea']).encode())
emit('newquestions.json',json.dumps([json.loads(s) for s in (grid.ROOT/'research/review/questions.jsonl').read_text().splitlines() if job in s]).encode())
print('VERIFIED stage')
from tools import visual_sheets
prior_paths=vr.CACHE,vr.RUNS,vr.PREVIEWS
vr.CACHE=extra/'comparison'
vr.RUNS=vr.CACHE/'runs'
vr.PREVIEWS=vr.CACHE/'pairs'
other=vr.CACHE/grid.identity(vr.method())[:16]/job
other.mkdir(parents=True,exist_ok=True)
shutil.copyfile(extra/'notes2.tsv',other/'notes.tsv')
rows=api.batches(api.products()[0])[job]
vr.process('focus',job,rows,None,False)
shutil.copyfile(extra/'follow2.tsv',other/'follow.tsv')
vr.process('seal',job,rows,'OpenAI Codex · getrennte KI-Zweitlesung, Nachprüfung durch Hauptleser',False)
vr.process('replay',job,rows,None,False)
archive=grid.SURVEY/(job+'-second.json')
shutil.copyfile(vr.path(job,vr.method()),archive)
evidence(archive)
for code in vr.notes_file(other/'follow.tsv',True):
    dest=grid.SURVEY/job/(code+'.svg')
    dest.parent.mkdir(exist_ok=True)
    shutil.copyfile(vr.PREVIEWS/vr.preview_name(code,vr.method()),dest)
    evidence(dest)
vr.CACHE,vr.RUNS,vr.PREVIEWS=prior_paths
rows=api.batches(api.products()[0])[job]
recs=grid.read(numeric)['records']
def crop(rec,side,x,y,key):
    pic=visual_sheets.pair(rec,side,round(x),round(y))
    buf=io.BytesIO()
    pic.save(buf,format="PNG")
    emit(key+'.png',buf.getvalue())
for p in points:
    if 'family' not in p:
        continue
    rec=next(r for r in recs if r['id']==p['window'])
    row=next(r for r in rows if r['id']==p['window'])
    h,w=row['shape']
    b=row['boundsDeg']
    x=(p['lon']-b['west'])%360*w/(b['east']-b['west'])-.5
    y=(b['north']-p['lat'])*h/(b['north']-b['south'])-.5
    crop(rec,p['look'],x,y,p['id'])
from tools.planet_context import template_poses
proposals=[]
for rec,record in zip(recs,grid.read(base)['records'],strict=True):
    for marker, viewside, pose in template_poses(rec['id'], {k:record['standard'][k] for k,v in rec['views'].items() if v}):
        if pose is not None:
            proposals.append((pose['score'],rec['id'],viewside,pose))
if proposals:
    score,win,viewside,pose=max(proposals,key=lambda t:t[0])
    emit('peak.json',json.dumps([win,viewside,pose]).encode())
    crop(next(r for r in recs if r['id']==win),viewside,pose['x'],pose['y'],'peak')
refine = max([(r['views'][k]['shapes']['refineBest']['score'],r['id'],k,r['views'][k]['shapes']['refineBest']) for r in recs for k,v in r['views'].items() if v and v['shapes']['refineBest']],default=None)
if refine:
    _,win,k,pose=refine
    emit('refine.json',json.dumps(refine).encode())
    crop(next(r for r in recs if r['id']==win),k,pose['x'],pose['y'],'refine')
example=json.loads(result)['example']
if example:
    x,y=example['origin']
    crop(next(r for r in recs if r['id']==example['window']),example['look'],x+24,y+24,'sample')
if all(v['views']['Right'] is None for v in recs):
    print(command('tools.survey_stereo',job,'--download','--write'))
    print(command('tools.survey_stereo',job))
    evidence(grid.SURVEY/(job+'-stereo.json'))
print('VERIFIED measurements and comparisons')
