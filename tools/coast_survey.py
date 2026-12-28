"""Additional fixed-size survey centered on hypothetical coasts, no site classification."""
import argparse
import json
import math
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from tools.motif_data import ROOT, META, DEG, header, block, grid, local, point, digest
from tools.motif_scan import cleaned, library, odd, payload

STEP=256
LEVELS=(100,310,500)
TILES=8


def terrain():
    with Image.open(ROOT/'atlas/gtdr.png') as im:
        p=np.asarray(im).astype(np.int32)
    assert p.shape==(1024,2048,3)
    z=p[:,:,0]*256+p[:,:,1]-4000
    z[p[:,:,2]==0]=-32768
    return z


def xyz(lat,lon):
    f,l=np.deg2rad(lat),np.deg2rad(lon)
    return 6051*np.stack([np.cos(f)*np.cos(l),np.cos(f)*np.sin(l),np.sin(f)],axis=-1)


def tree(mask):
    y,x=np.nonzero(mask)
    return cKDTree(xyz(90-(y+.5)*180/1024, (x+.5)*360/2048-180))


def samples(name,win,raw,bank,export=False):
    """Nonoverlapping 19.2 km squares. No score uses a pixel outside its square."""
    band,_=cleaned(raw)
    for y in range(0,768,STEP):
        for x in range(0,1536,STEP):
            if not np.isfinite(raw[y:y+STEP,x:x+STEP]).all():
                continue
            z=band[y//4+13:(y+STEP)//4-13,x//4+13:(x+STEP)//4-13]
            scores=[]
            for group in bank:
                src=group[0]
                best=(-2,)
                for scale in (.8,1.,1.2):
                    dims=tuple(odd(a*scale) for a in src.shape[::-1])
                    normal=cv.resize(src,dims,interpolation=cv.INTER_LINEAR)
                    for k in range(4):
                        t=np.ascontiguousarray(np.rot90(normal,-k))
                        h,w=t.shape
                        if h>z.shape[0] or w>z.shape[1]:
                            continue
                        _,q,_,(xx,yy)=cv.minMaxLoc(cv.matchTemplate(z,t,cv.TM_CCOEFF_NORMED))
                        if q>best[0]:
                            best=(q,xx,yy,w,h,k,scale)
                q,xx,yy,w,h,k,scale=best
                scores.append([round(q,6),int(x+4*(13+xx+w/2)),int(y+4*(13+yy+h/2)),w,h,k,scale])
            pos=point(win,x+STEP/2,y+STEP/2)
            yield dict(tile=name,cell=[x//STEP,y//STEP],center=pos,score=scores)


def generate(facts):
    offs=header('Left')
    dx,_,x0,_,dy,y0=META['Left']['transform'][:6]
    for j,p in enumerate(facts['sites'],1):
        lat,lon=p['lat'],p['lon']
        width=round(1536/math.cos(math.radians(lat)))
        x=round((((lon+180)%360-180)*DEG-x0)/dx)-width*(TILES//2)+width//12
        y=round((lat*DEG-y0)/dy)-384
        print('BAND',j,lat,lon,x,y,width,flush=True)
        a=block('Left',offs,x,y,TILES*width)
        for col in range(TILES):
            data=a[:,col*width:(col+1)*width]
            yield f'{j}-{col+1}',[x+col*width,y,width,768],grid(data),digest(data)


def classify(z,records,facts):
    pos=np.array([r['center'] for r in records])
    y=((90-pos[:,0])*1024/180).astype(int)
    x=(((pos[:,1]+180)%360)*2048/360).astype(int)
    loc=xyz(90-(y+.5)*180/1024,(x+.5)*360/2048-180)
    valid=tree(z==-32768).query(loc)[0]>75
    alt=z[y,x]
    share=np.cos(np.deg2rad(90-(np.arange(1024)+.5)*180/1024))[:,None]
    for g in LEVELS:
        h=next(a['level'] for a in facts['scenarios'] if a['gel']==g)
        ok=z!=-32768
        gel=np.sum(np.where(ok,np.maximum(0,h-z),0)*share)/np.sum(ok*share)
        assert abs(gel-g)<.001
        dist=tree(ok&(z<h)).query(loc)[0]
        for j,r in enumerate(records):
            r['alt']=int(alt[j])
            r[str(g)]='gap' if not valid[j] else 'water' if alt[j]<h else 'coast' if dist[j]<=30 else 'inland' if dist[j]>75 else 'buffer'
    return records


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--export',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False,parents=True)
    cv.setNumThreads(1)
    facts=json.loads((ROOT/'research/water/scenarios.json').read_text())
    z=terrain()
    assert sum((z!=-32768).sum(axis=1))==facts['cells']
    for p in facts['sites']:
        assert z[p['y'],p['x']]==p['alt']
    _,_,bank=library()
    base=[]
    for name,win,a,_,_ in local():
        base.extend(samples(name,win,a,bank))
    thresholds=np.quantile([[s[0] for s in r['score']] for r in base],.9,axis=0)
    print('THRESHOLDS',len(base),thresholds,flush=True)
    tiles={}
    fresh=[]
    grids={}
    for name,win,a,sha in generate(facts):
        tiles[name]=dict(window=win,sha256=sha)
        grids[name]=a
        fresh.extend(samples(name,win,a,bank))
    classify(z,fresh,facts)
    counts={}
    for row in fresh:
        row['pass']=[s[0]>=float(q) for s,q in zip(row['score'],thresholds)]
    for gel in LEVELS:
        counts[str(gel)]={}
        for group in ['all','1','2','3']:
            bucket={}
            for typ in ['coast','inland','water','buffer','gap']:
                rows=[r for r in fresh if r[str(gel)]==typ and (group=='all' or r['tile'].startswith(group+'-'))]
                bucket[typ]=[len(rows),sum(any(r['pass']) for r in rows),*[sum(r['pass'][i] for r in rows) for i in range(3)]]
            counts[str(gel)][group]=bucket
        print('COUNTS',gel,counts[str(gel)]['all'],flush=True)
    examples={}
    for group in ('coast','inland'):
        picks=[r for r in fresh if r['310']==group]
        if not picks:
            continue
        for i in range(3):
            r=max(picks,key=lambda a:a['score'][i][0])
            name=r['tile']
            key=group+str(i)
            x,y=[t*STEP for t in r['cell']]
            chip=grids[name][y:y+STEP,x:x+STEP]
            data=chip.round().astype(np.uint8)
            small=r['score'][i]
            examples[key]=dict(tile=name,cell=r['cell'],score=small,center=r['center'],
                               match=point(tiles[name]['window'],small[1],small[2]))
            np.save(args.output/(key+'.npy'),data,allow_pickle=False)
            if args.export:
                payload(key,data.tobytes())
    answer=json.dumps(dict(base_n=len(base),thresholds=thresholds.tolist(),tiles=tiles,
                           counts=counts,examples=examples,rows=fresh),separators=(',',':'),allow_nan=False)
    (args.output/'survey.json').write_text(answer+'\n')
    if args.export:
        payload('survey',answer.encode('ascii'))


if __name__=='__main__':
    main()
