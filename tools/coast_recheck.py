"""Follow up all coast-survey squares exceeding two or more thresholds.

Keep each template at the exact position, scale and orientation from FMAP Left.
Re-evaluate against FMAP Right only where the complete filter footprint is valid.
"""
import argparse
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from tools.motif_data import ROOT, header, block, grid, digest
from tools.motif_scan import library, cleaned, mask, coefficient, payload


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--export',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False,parents=True)
    cv.setNumThreads(1)
    survey=json.loads((ROOT/'research/water/survey.json').read_text())
    _,_,bank=library()
    selected=[r for r in survey['rows'] if sum(r['pass'])>=2]
    offsets={k:header(k) for k in ('Left','Right')}
    checks=[]
    for row in selected:
        key=row['tile']
        meta=survey['tiles'][key]
        window=meta['window']
        x,y=[i*256 for i in row['cell']]
        info={'tile':key,'cell':row['cell'],'center':row['center'],'zone':row['310']}
        for side,off in offsets.items():
            raw=block(side,off,*window[:3])
            if side=='Left':
                assert digest(raw)==meta['sha256']
            a=grid(raw)
            img,integral=cleaned(a)
            chip=a[y:y+256,x:x+256]
            checks_here=[]
            for n,(original,X,Y,w,h,k,scale) in enumerate(row['score']):
                # The recorded width and height are after rotation.
                dims=(h,w) if k%2 else (w,h)
                t=cv.resize(bank[n][0],dims,interpolation=cv.INTER_LINEAR)
                t=np.ascontiguousarray(np.rot90(t,-k))
                i,j=X//4-w//2,Y//4-h//2
                assert (h,w)==t.shape and X==4*i+2*w and Y==4*j+2*h
                value=coefficient(t,img[j:j+h,i:i+w]) if mask(integral,h,w)[j,i] else None
                if side=='Left':
                    assert value is not None and abs(original-value)<1e-4
                checks_here.append(value)
            info[side]={'sha256':digest(raw),'valid':int(np.isfinite(chip).sum()),'score':checks_here}
            print('WINDOW',key,side,info[side],flush=True)
            data=np.nan_to_num(chip).round().astype(np.uint8)
            np.save(args.output/(key+side+'.npy'),data,allow_pickle=False)
            if args.export:
                payload(key+side,data.tobytes())
        checks.append(info)
    answer=json.dumps(checks,allow_nan=False)
    print('RECHECK',answer,flush=True)
    (args.output/'recheck.json').write_text(answer+'\n')


if __name__=='__main__':
    main()
