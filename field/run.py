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

from tools import survey_worker as w, visual_priority as vp
from tools.edge_trial import bounds
from concurrent.futures import ThreadPoolExecutor
import numpy as np
nxt=json.loads(command('tools.survey','next'))
assert nxt.get('job') and not nxt.get('action'),nxt
command('tools.survey','check')
print("VERIFIED next and check",nxt['job'])
plan=json.loads(command('tools.visual_priority','--predict','--count','1'))
print('VERIFIED global proposal',plan['job'])
done=api.batches(api.products()[0])
z,levels=vp.load_terrain()
candidates={}
for key,n in grid.jobs():
    if key in done or n!=8 or int(key[1:4]) not in (*range(40,56,2),*range(257,267)):continue
    tiles=grid.windows(key)
    x,y,a,h=tiles[0]['window']
    width=sum(t['window'][2] for t in tiles)
    if any(api.overlaps((x,y,width,h),r['window']) for r in done['legacy']):continue
    b=bounds([x,y,width,h])
    lat=(b['north']+b['south'])/2
    lon=(b['west']+b['east'])/2
    if not ((54<=lat<=62 and 151<=lon<=169 and b['east']<179) or
            (abs(lat+60.5)<1.2 and b['west']<=-11.2<b['east']) or
            (abs(lat+58)<1 and b['west']<=160<b['east'])):continue
    f=vp.features([key],[],z,levels)[0]
    candidates[key]=dict(x=x,y=y,width=width,lat=lat,lon=lon,bounds=b,terrain=f)
for look in grid.LOOKS:
    head=w.header(look)
    meta=w.META[look]
    def get(row):
        key,j=row
        v=candidates[key]
        raw,tag=w.subset(meta['url'],head[v['y']+j]+v['x'],v['width'],meta['etag'])
        assert len(raw)==v['width'] and tag==meta['etag']
        return [float((t!=0).mean()) for t in np.array_split(np.frombuffer(raw,'u1'),8)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        data=list(pool.map(get,[(k,j) for k in candidates for j in (96,384,672)]))
    for k,samples in zip(candidates,np.array(data).reshape(-1,3,8)):
        candidates[k][look]=samples.mean(axis=0).round(4).tolist()
emit('coverage.json',json.dumps(candidates).encode())
print('VERIFIED mask only',len(candidates))
