"""Compare three fixed Maxwell radar textures with matched-scale search maxima.

The numbers describe image similarity only. No classification of surface origin.
"""
import argparse
import base64
import itertools
import json
from pathlib import Path
import zlib

import cv2 as cv
import numpy as np

from tools.motif_data import ATLAS, fresh, local, point, read

BOXES = ((979,154,66,83), (922,247,169,123), (1023,473,47,38))
SCALES = (.8, 1., 1.2)
ORDERS = list(itertools.permutations(range(3)))
STEP = 4
SEED = 260328
MARGIN = 13
N = 20


def cleaned(raw):
    """0.3 km cells. Subtract the broad background. No filled hole enters the search."""
    valid = np.isfinite(raw)
    small = cv.resize(np.nan_to_num(raw),(384,192),interpolation=cv.INTER_AREA)
    sm = cv.resize(valid.astype('f'),(384,192),interpolation=cv.INTER_AREA)
    good = cv.erode((sm==1).astype('uint8'),np.ones((27,27),np.uint8),
                    borderType=cv.BORDER_CONSTANT,borderValue=0)
    return (cv.GaussianBlur(small,(7,7),.7)-cv.GaussianBlur(small,(27,27),4),
            cv.integral(1-good,sdepth=cv.CV_32S))


def mask(integral,h,w):
    return (integral[h:,w:]+integral[:-h,:-w] == integral[h:,:-w]+integral[:-h,w:])


def rotate_delta(p,k):
    x,y=map(int,p)
    for _ in range(k):
        x,y=-y,x
    return x,y


def odd(n):
    return 2*int(n//2)+1


def rounded(x):
    return None if x < -1.01 or not np.isfinite(x) else round(float(x),6)


def alternative_locations():
    rng=np.random.default_rng(SEED)
    return [(x+int(rng.integers(-7,8)), y+int(rng.integers(-7,8)))
            for x in (100,300,500,700) for y in (95,239,383,527,671)]


def library():
    t=next(t['tile'] for t in ATLAS if t['id']=='PIA00149')
    raw=read(t)
    band,_=cleaned(raw)
    controls=alternative_locations()
    pts,bank=[],[]
    for x,y,w,h in BOXES:
        size=(odd(w/STEP),odd(h/STEP))
        cut=[]
        for i,(cx,cy) in enumerate([(x+w/2,y+h/2),*controls]):
            ix,iy=int(cx//STEP), int(cy//STEP)
            if i==0:
                pts.append((ix,iy))
            a,b=ix-size[0]//2,iy-size[1]//2
            assert np.isfinite(raw[b*STEP:(b+size[1])*STEP,a*STEP:(a+size[0])*STEP]).all()
            cut.append(band[b:b+size[1],a:a+size[0]].copy())
        bank.append(cut)
    return raw,np.asarray(pts),bank


def centered(z,dx,dy):
    """Return scores at (x+dx,y+dy) on the grid of possible anchor points, no wrap."""
    a=np.full_like(z,-2.)
    h,w=z.shape
    a[max(0,-dy):min(h,h-dy),max(0,-dx):min(w,w-dx)] = z[max(0,dy):min(h,h+dy),max(0,dx):min(w,w+dx)]
    return a


def coefficient(a,b):
    if b is None or a.shape!=b.shape or not np.isfinite(b).all():
        return None
    return rounded(cv.matchTemplate(b,a,cv.TM_CCOEFF_NORMED)[0,0])


def checks(t,s):
    h,w=t.shape
    yy,xx=max(1,round(.1*h)),max(1,round(.1*w))
    def soft(a):
        return cv.GaussianBlur(a,(7,7),1.)
    return [coefficient(soft(t),soft(s)),coefficient(t[yy:-yy,xx:-xx],s[yy:-yy,xx:-xx])]


def record(loc,win):
    x,y,h,w,k,scale=loc
    return dict(xy=[x,y],lat_lon_e=point(win,x,y),km=[round(w*.3,2),round(h*.3,2)],
                turn_cw=k*90,scale=scale)


def scan(scene,pts,bank):
    name,win,raw,other,sha=scene
    z,m=cleaned(raw)
    rz,rm=cleaned(other) if other is not None else (None,None)
    report=dict(site=name,window=win,sha256=sha,valid=int(np.isfinite(raw).sum()),
                other_valid=int(np.isfinite(other).sum()) if other is not None else None)
    scores=np.full((3,N+1),-2.)
    picks=[None]*3
    joint=np.full(6,-2.)
    combo=None
    npos=[0]*3
    nall=[0]*6
    avail={}
    for scale,k in itertools.product(SCALES,range(4)):
        maps=[]
        for i,group in enumerate(bank):
            dims=tuple(odd(a*scale) for a in group[0].shape[::-1])
            for j,source in enumerate(group):
                t=np.ascontiguousarray(np.rot90(cv.resize(source,dims,interpolation=cv.INTER_LINEAR),-k))
                h,w=t.shape
                if (h,w) not in avail:
                    avail[h,w]=mask(m,h,w)
                ok=avail[h,w]
                if not ok.any():
                    if j==0:
                        maps.append(np.full_like(z,-2))
                    break
                corr=cv.matchTemplate(z,t,cv.TM_CCOEFF_NORMED)
                corr[~ok]=-2.
                _,peak,_,(x,y)=cv.minMaxLoc(corr)
                if j==0:
                    npos[i]+=int(ok.sum())
                    full=np.full_like(z,-2.)
                    full[h//2:h//2+corr.shape[0],w//2:w//2+corr.shape[1]]=corr
                    maps.append(full)
                if peak<=scores[i,j]:
                    continue
                scores[i,j]=peak
                if j==0:
                    hit=record(((x+w/2)*STEP,(y+h/2)*STEP,h,w,k,scale),win)
                    hit.update(ncc=rounded(peak),sensitivity=checks(t,z[y:y+h,x:x+w]),
                               right=None)
                    if rz is not None and mask(rm,h,w)[y,x]:
                        hit['right']=coefficient(t,rz[y:y+h,x:x+w])
                    picks[i]=hit
        # The same transformation for the entire arrangement. Controls permute the
        # positions of the three patches only. Score limited by the weakest match.
        delta=[rotate_delta(np.rint(p).astype(int),k) for p in (pts-pts[1])*scale]
        aligned=[[centered(a,*d) for d in delta] for a in maps]
        for j,order in enumerate(ORDERS):
            abc=[aligned[i][o] for i,o in enumerate(order)]
            weak=np.minimum.reduce(abc)
            nall[j]+=int((weak>-1.1).sum())
            _,peak,_,(x,y)=cv.minMaxLoc(weak)
            if peak>joint[j]:
                joint[j]=peak
                if j==0:
                    combo=dict(weak=rounded(peak),scale=scale,turn_cw=k*90,
                               parts=[rounded(a[y,x]) for a in abc],
                               xy=[[(x+dx)*4+2,(y+dy)*4+2] for dx,dy in delta])
                    combo['lat_lon_e']=[point(win,*p) for p in combo['xy']]
    for obj,row in zip(picks,scores):
        if obj:
            obj['controls_equal_or_better']=int((row[1:]>=row[0]).sum())
    report.update(best=picks,npos=npos,maxima=[[rounded(v) for v in row] for row in scores],
                  joint=combo,joint_max=[rounded(v) for v in joint],joint_n=nall)
    return report


def payload(key,values):
    enc=base64.b64encode(zlib.compress(values,6)).decode()
    for i in range(0,len(enc),3400):
        print('DATA_'+key, enc[i:i+3400])


def raw_square(raw,xy,r):
    x,y=map(int,xy)
    a=raw[y-r:y+r,x-r:x+r]
    assert a.shape==(2*r,2*r)
    return np.nan_to_num(a).round().astype(np.uint8)


def panel_arrays(report,raw,other):
    for i,a in enumerate(report['best']):
        if a is None:
            continue
        r=min(int(min(*a['xy'],1536-a['xy'][0],768-a['xy'][1])),[70,126,56][i])
        yield i, r, raw_square(raw,a['xy'],r), raw_square(other,a['xy'],r) if a['right'] is not None else None


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--fresh',action='store_true',help='download three narrow strips, including the opposite look for Lavinia')
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--export',action='store_true',help='emit the numerical record and selected samples')
    args=parser.parse_args()
    args.directory.mkdir(exist_ok=False,parents=True)
    cv.setNumThreads(1)
    src,pts,bank=library()
    records=[]
    leaders={}
    best_joint=-2
    for scene in (fresh() if args.fresh else local()):
        name,win,raw,other,sha=scene
        entry=scan(scene,pts,bank)
        records.append(entry)
        print('SCENE',name,entry['valid'],[s and s['ncc'] for s in entry['best']],entry['joint_max'],flush=True)
        for i,r,a,b in panel_arrays(entry,raw,other):
            rec=entry['best'][i]
            for group,score in [('max',rec['ncc']),('right',min(rec['right'],rec['ncc']) if b is not None else -2)]:
                key=group+str(i)
                if score>leaders.get(key,(-2,))[0]:
                    leaders[key]=(score,name,a,b)
        joint=entry['joint']
        if joint and joint['weak']>best_joint:
            best_joint=joint['weak']
            q=joint['xy']
            coords=np.array(q)
            low=np.maximum(coords.min(axis=0)-112,0)
            high=np.minimum(coords.max(axis=0)+112,[1536,768])
            combo=(name,raw[low[1]:high[1],low[0]:high[0]].copy(),low.tolist())
    output=dict(controls=alternative_locations(),source_xy=(pts*4+2).tolist(),strips=records,examples={})
    for key,(_,name,a,b) in leaders.items():
        data=np.vstack((a,b)) if b is not None else a
        output['examples'][key]=[name,list(data.shape)]
        np.save(args.directory/(key+'.npy'),data,allow_pickle=False)
        if args.export:
            payload(key,data.tobytes())
    if best_joint>-2:
        name,chip,low=combo
        output['examples']['joint']=[name,list(chip.shape),low]
        data=np.nan_to_num(chip).round().astype(np.uint8)
        np.save(args.directory/'joint.npy',data,allow_pickle=False)
        if args.export:
            payload('joint',data.tobytes())
    answer=json.dumps(output,indent=2,allow_nan=False)+'\n'
    (args.directory/'results.json').write_text(answer)
    if args.export:
        payload('result',answer.encode('ascii'))


if __name__=='__main__':
    main()
