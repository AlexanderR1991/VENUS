"""Separate visual follow-up. Test exact coordinates, then look for distinct line pairs."""
import json
import argparse
from pathlib import Path
import numpy as np
import cv2 as cv
from tools.motif_scan import (cleaned, mask, coefficient, library, local, odd, payload, raw_square,
                              point, rounded, rotate_delta, scan)

ROOT=Path(__file__).resolve().parents[1]


def verify_joint(a, b, joint, bank):
    left,ok=cleaned(a)
    right,rvalid=cleaned(b)
    scores=[]
    for i,(px,py) in enumerate(joint['xy']):
        source=bank[i][0]
        dims=tuple(odd(n*joint['scale']) for n in source.shape[::-1])
        t=np.ascontiguousarray(np.rot90(cv.resize(source,dims,interpolation=cv.INTER_LINEAR),
                                       -joint['turn_cw']//90))
        h,w=t.shape
        x,y=px//4-w//2,py//4-h//2
        assert mask(ok,h,w)[y,x]
        l=coefficient(t,left[y:y+h,x:x+w])
        assert abs(l-joint['parts'][i])<0.0001
        r=coefficient(t,right[y:y+h,x:x+w]) if mask(rvalid,h,w)[y,x] else None
        scores.append([l,r])
    return scores


def grid150(a):
    s=cv.resize(np.nan_to_num(a),(768,384),interpolation=cv.INTER_AREA)
    m=cv.resize(np.isfinite(a).astype('f'),(768,384),interpolation=cv.INTER_AREA)
    ok=cv.erode((m==1).astype('uint8'),np.ones((61,61),np.uint8),borderType=cv.BORDER_CONSTANT,borderValue=0)
    return cv.GaussianBlur(s,(7,7),1.),ok


def lines(img,ok,k,kind):
    # 150 m steps. Compare each half of a line with both flanks, using the
    # smallest of all eight differences, so one bright edge alone cannot win.
    def profile(turn,mid,lo,hi):
        theta=turn*np.pi/12
        xp,yp=np.cos(theta),np.sin(theta)
        def avg(offset):
            def sample(t):
                return np.roll(img,(-round(t*yp+offset*xp),-round(t*xp-offset*yp)),axis=(0,1))
            return sum(sample(i) for i in range(lo,hi))/(hi-lo)
        return np.minimum(avg(mid-4),avg(mid+4))-avg(mid)
    if kind=='pair':
        pieces=[profile(k,offset,l,h) for offset in (-6,6) for l,h in [(-8,0),(0,8)]]
    else:
        pieces=[profile(d,0,l,h) for d in (k,k+6) for l,h in [(-11,-3),(4,12)]]
    return np.where(ok,np.minimum.reduce(pieces),-999.)


def synth_test():
    for k in range(4):
        assert rotate_delta((2,0),k)==[(2,0),(0,2),(-2,0),(0,-2)][k]
    a=np.full((99,99),150,dtype='f')
    a[42:45,:]=90
    m=np.ones_like(a)
    assert lines(a,m,0,'pair')[49,49] <= 0
    a[54:57,:]=90
    assert lines(a,m,0,'pair')[49,49] > 45
    m[49,49]=0
    assert lines(a,m,0,'pair')[49,49] < 0
    rng=np.random.default_rng(501)
    a=rng.uniform(100,160,(768,1536)).astype('f')
    a[382,798]=np.nan
    _,ok=grid150(a)
    assert not ok[190,399] and not ok[4,4] and ok[130,340]
    z,integral=cleaned(a)
    assert not mask(integral,11,9)[90,195]
    assert mask(integral,11,9)[110,100]
    print('TESTS OK',flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--export',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    cv.setNumThreads(1)
    synth_test()
    first=json.loads((ROOT/'research/motifs/atlas.json').read_text())
    _,pts,bank=library()
    results={'checks':[], 'geometry':{}, 'examples':{}}
    winners={}
    for name,win,a,b,sha in local():
        old=next(r for r in first['strips'] if r['site']==name)
        if name=='Adivar':
            assert old['joint']==scan((name,win,a,b,sha),pts,bank)['joint']
            scores=verify_joint(a,b,old['joint'],bank)
            results['checks']=scores
            print('ADIVAR',scores,flush=True)
            data=np.vstack([np.nan_to_num(t[86:342,194:658]).round().astype(np.uint8) for t in (a,b)])
            if args.export:
                payload('adivar',data.tobytes())
            np.save(args.output/'adivar.npy',data,allow_pickle=False)
        z,m=grid150(a)
        if b is not None:
            rz,rm=grid150(b)
        results['geometry'][name]={}
        for kind,n in [('pair',12),('cross',6)]:
            top=-999
            for k in range(n):
                vals=lines(z,m,k,kind)
                _,q,_,(x,y)=cv.minMaxLoc(vals)
                if q>top:
                    top=q
                    coord=[2*x+1,2*y+1]
                    entry=dict(xy=coord,lat_lon_e=point(win,*coord),cw_from_east=k*15,contrast=round(q,3))
                    if b is not None and rm[y,x]:
                        entry['right']=round(float(lines(rz,rm,k,kind)[y,x]),3)
            assert top>-999
            results['geometry'][name][kind]=entry
            if top>winners.get(kind,(-999,))[0]:
                winners[kind]=(top,name,raw_square(a,entry['xy'],60))
        print('SITE',name,results['geometry'][name],flush=True)
    for k,(_,name,v) in winners.items():
        results['examples'][k]=name
        np.save(args.output/(k+'.npy'),v,allow_pickle=False)
        if args.export:
            payload(k,v.tobytes())
    answer=json.dumps(results,indent=2,allow_nan=False)+'\n'
    (args.output/'checks.json').write_text(answer)
    if args.export:
        payload('result',answer.encode('ascii'))


if __name__=='__main__':
    main()
