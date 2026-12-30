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

job='B192-104'
folder=vr.CACHE/grid.identity(vr.method())[:16]/job
base=grid.receipt(job,grid.version())
numeric=sr.path_for(job,sr.method())
second=sl.path(job,sl.method())
visual=vr.path(job,vr.method())
extra=grid.ROOT/'field'
os.environ['PYTHONPATH']=str(grid.ROOT)
assert base.exists() and numeric.exists() and second.exists(), "missing initial measurement cache"
shutil.copyfile(extra/'notes.tsv',folder/'notes.tsv')
part=int(sys.argv[1])
plates=sorted((folder/'second-look').rglob('*.png'))
print('VERIFIED cached plates',len(plates))
if part==5:
    command('tools.point_matrix','--id',job)
    sr.restore(api.batches(api.products()[0])['B186-024'],True)
    result=subprocess.check_output([sys.executable,str(extra/(job+'-alignment.py'))])
    emit("alignment1.json",result)
    print("VERIFIED control sample")
    sys.exit(0)
if part:
    from PIL import Image
    import numpy as np
    for board in plates[part-1::4]:
        im=Image.open(board).convert('RGB')
        arr=np.array(im,dtype=np.uint32)
        rgb=arr[:,:,0]*65536+arr[:,:,1]*256+arr[:,:,2]
        pal,idx=np.unique(rgb.ravel(),return_inverse=True)
        if len(pal)>256:
            emit(board.name,board.read_bytes())
            continue
        fitted=Image.fromarray(idx.astype('uint8').reshape(rgb.shape))
        fitted.putpalette([int(k>>shift)&255 for k in pal for shift in (16,8,0)])
        out=io.BytesIO()
        fitted.save(out,format='PNG')
        assert Image.open(io.BytesIO(out.getvalue())).convert('RGB').tobytes()==im.tobytes()
        emit(board.name,out.getvalue())
    sys.exit(0)
other=extra/'comparison'
other.mkdir(exist_ok=True)
notes=vr.notes_file(extra/'notes2.tsv')
vr.check_notes(notes,[k for k,_,_ in vr.entries(grid.read(numeric))])
rows=api.batches(api.products()[0])[job]
doc=vr.measure(rows,grid.read(numeric),notes,other)
emit('diag2.json',json.dumps(doc,ensure_ascii=False).encode())
for board in sorted(other.glob('*.png')):
    emit('two-'+board.name,board.read_bytes())
print('VERIFIED comparison')