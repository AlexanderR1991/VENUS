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
folder.mkdir(parents=True, exist_ok=True)
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
command('tools.visual_review','focus','--id',job)
os.environ['PYTHONPATH']=str(grid.ROOT)
shutil.copyfile(extra/'follow.tsv',folder/'follow.tsv')
assert (folder/'first.json').read_bytes()==(extra/'first.json').read_bytes()
assert grid.read(folder/'diagnostics.json')==grid.read(extra/'diagnostics.json')
print(command('tools.visual_review','seal','--id',job,'--reader','Codex · anonyme Bildlesung und Detailprüfung'))
print(command('tools.visual_review','replay','--id',job))
evidence(visual)
for r in grid.read(visual)['records']:
    for v in r['views'].values():
        if 'followUp' in v:
            evidence(vr.PREVIEWS/vr.preview_name(v['sha256'][:8],vr.method()))
for args in ([],['--check']): print(command('tools.point_matrix','--id',job,*args))
for arg in ('--save','--check'):print(command('tools.predict','--id',job,arg))
for group in ('matrix','predict'):
    for path in (grid.ROOT/'research/review/runs'/group).glob(job+'*.json'): evidence(path)
print('VERIFIED visual, matrix, predict')
print(command('tools.survey','stage')[:250])
todo=json.loads(command('tools.atlas_priority','--pending'))
emit('pending.json',json.dumps(todo).encode())
from tools import planet_context
ctx=json.loads(planet_context.build())
emit('newpoints.json',json.dumps([r for k in ('visual','finding') for r in ctx[k] if k+':'+r['id'] in todo]).encode())
emit('summary.json',json.dumps(api.products()[1]['standardArea']).encode())
shutil.copyfile(extra/'coverage.json', grid.SURVEY/(job+'-selection.json'))
network=grid.SURVEY/(job+'-network.json')
network.write_text(command('tools.network_trial','--id',job),encoding='utf-8')
evidence(network)
assert network.read_text()==command('tools.network_trial','--id',job)
print('VERIFIED network')
script=grid.SURVEY/(job+'-transfer.py')
shutil.copyfile(extra/script.name,script)
for args in (['--write'],[]):
    subprocess.run([sys.executable,str(script)]+args,check=True)
evidence(script.with_suffix('.json'))
print('VERIFIED transfer')
script=grid.SURVEY/(job+'-detail.py')
shutil.copyfile(extra/script.name,script)
for args in (['--write','--pair','plot.png'],[]):
    subprocess.run([sys.executable,str(script)]+args,check=True)
evidence(script.with_suffix('.json'))
emit('plot.png',Path('plot.png').read_bytes())
from tools import network_trial as nt, visual_sheets
from tools.edge_trial import bounds
r=grid.read(numeric)['records'][7]
assert r['id']=='V260-167'
cx,cy=grid.read(script.with_suffix('.json'))['centreXY']
def crop(a):
    w=r['shape'][1]
    return [[i%w-cx+150,i//w-cy+150] for i in a if cx-150<=i%w<cx+150 and cy-150<=i//w<cy+150]
tracks={}
for k in grid.LOOKS:
    graph=nt.trace(visual_sheets.grid(r,k))
    tracks[k]={t:crop(graph['bright'][t]+graph['dark'][t]) for t in ('pixels','nodes')}
emit('coordinates.json',json.dumps(tracks).encode())
for p in ctx['finding']:
    if 'finding:'+p['id'] not in todo:continue
    rec=next(t for t in grid.read(numeric)['records'] if t['id']==p['window'])
    box=bounds(rec['window'])
    h,w=rec['shape']
    x=round(((p['lon']-box['west'])%360)/(box['east']-box['west'])*w-.5)
    y=round((box['north']-p['lat'])/(box['north']-box['south'])*h-.5)
    name=p['id']+'.png'
    visual_sheets.pair(rec,p['look'],x,y).save(name)
    emit(name,Path(name).read_bytes())
print('VERIFIED details and pending')
