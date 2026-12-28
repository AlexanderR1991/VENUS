from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.signal import fftconvolve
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

