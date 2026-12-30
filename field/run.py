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
part=int(os.environ['PART'])
if not part:
 for f in ('first.json','diagnostics.json','follow.tsv','point-matrix.json','prediction.json'):
    emit(f,(folder/f).read_bytes())
 for n in sorted(folder.glob('????????.png')):
    emit(n.name,n.read_bytes())
import numpy as np
from PIL import Image
def compress(plate):
    # Use a palette only when it preserves every pixel of the source board.
    im=Image.open(plate).convert('RGB')
    colors=im.getcolors(256)
    if not colors:return plate.read_bytes()
    source=im.tobytes()
    arr=np.array(im,dtype=np.uint32)
    rgb=arr[:,:,0]*65536+arr[:,:,1]*256+arr[:,:,2]
    pal,idx=np.unique(rgb.ravel(),return_inverse=True)
    fitted=Image.fromarray(idx.astype('uint8').reshape(rgb.shape))
    fitted.putpalette([int(k>>shift)&255 for k in pal for shift in (16,8,0)])
    out=io.BytesIO()
    fitted.save(out,format='PNG',optimize=True)
    assert Image.open(io.BytesIO(out.getvalue())).convert('RGB').tobytes()==source
    return out.getvalue()
plates=sorted((folder/'second-look').rglob('*.png'))

if not part:emit('plates.json',json.dumps([n.name for n in plates]).encode())
for n in (plates[part-1::3] if part else []):
    emit(n.name,compress(n))
print('VERIFIED boards',len(plates),flush=True)
