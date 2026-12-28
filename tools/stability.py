"""Follow-up checks, fixed primary shifts from the first exploratory search."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.signal import fftconvolve
root=Path('research')
rows=json.loads((root/'results.json').read_text())
ref=json.loads(Path('atlas/registered.json').read_text())
step=0.075

def read(t):
    fp=Path('atlas/tiles')/(t['stem']+'.png')
    return np.array(Image.open(fp).resize((1536,768),Image.Resampling.BOX),float)

def coeff(z,angle,dist,mode='standard'):
    sigma=(2,24) if mode=='standard' else (3,18)
    f=gaussian_filter(z,sigma[0])-gaussian_filter(z,sigma[1])
    f-=f.mean()
    c=fftconvolve(f,f[::-1,::-1],mode='full')
    e=fftconvolve(f*f,np.ones_like(f),mode='full')
    c/=np.sqrt(np.maximum(e*e[::-1,::-1],1e-10))
    a=np.deg2rad(angle)
    s=np.array([.5,1,1.5,2])*dist/step
    return map_coordinates(c,[z.shape[0]-1-s*np.cos(a),z.shape[1]-1+s*np.sin(a)],order=1)

def passed(c):
    return bool(c[0]<0 and c[1]>0 and c[2]<0 and c[3]>0)

def check(z,p):
    a,d=p['angle'],p['km']
    r=coeff(z,a,d)
    # 24 km fields inside the original one at 9 slightly different centers.
    crops=[coeff(z[y:y+320,x:x+320],a,d) for y in (0,32,64) for x in (0,32,64)]
    return dict(full=r.round(4).tolist(),subfields=sum(map(passed,crops)),
        subfield_r=np.round(crops,4).tolist(),alternate=coeff(z,a,d,'alt').round(4).tolist(),
        alternate_passed=passed(coeff(z,a,d,'alt')))

records=[]
for s in ref:
    left=read(s['tile'])
    other=read(s['comparison']) if s.get('comparison') else None
    for v in rows:
        if v['region']!=s['name'] or not v.get('primary'):continue
        region=v['id'][-2:]
        y='AB'.index(region[0])*384
        x=(int(region[1])-1)*384
        def part(data):return data[y:y+384,x:x+384]
        record={'id':v['id'],'left':check(part(left),v['primary'])}
        if v.get('other_available'):
            record['right']=check(part(other),v['primary'])
        records.append(record)
        if region=='A1' or 'right' in record:
            print('CHECK',v['id'],record['left']['subfields'],record.get('right',{}).get('subfields'))
(root/'stability.json').write_text(json.dumps(records,indent=2)+'\n')
# How often does a displaced contrast on an idealized single boundary suffice?
# This is a geometric control, not a reconstruction of Venus.
y,x=np.indices((384,384))
signals=[]
for a in range(0,180,3):
    for offset in [-64,0,64]:
        edge=100.+60.*((x-192)*np.sin(np.deg2rad(a))-(y-192)*np.cos(np.deg2rad(a))>offset)
        r=coeff(edge,57,5.7)
        if passed(r):signals.append([a,offset,*r.round(4)])
print('CHECK single edge control',len(signals))
(root/'edge-control.json').write_text(json.dumps(dict(trials=180,passes=signals),indent=2)+'\n')
