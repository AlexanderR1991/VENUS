"""Exploratory registration sensitivity test, separate from the fixed-grid survey.

Run with PYTHONPATH=. after restoring B260-160. Estimate a single translation
on FIVE surrounding 300 px squares, never on the central test square itself.
The 48 px gap exceeds the search margin of 16 px and the ridge filter radius.
"""
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import maximum_filter
from tools import network_trial as nt, visual_sheets, survey_review as review
from tools.survey_grid import LOOKS, digest, read


def measure():
    detail = read(Path(__file__).with_name('B260-160-detail.json'))
    assert detail['method'] == digest(nt.MODULE.read_bytes())
    raw = read(review.path_for(detail['job'], review.method()))
    record = next(v for v in raw['records'] if v['id'] == detail['window'])
    assert record['sha256'] == detail['source']
    a, b = [visual_sheets.grid(record,k).astype('f') for k in LOOKS]
    assert np.isfinite(a).all() and np.isfinite(b).all()
    cv.setNumThreads(1)
    x0, y0 = [v-150 for v in detail['centreXY']]
    shifts = []
    for dx,dy in [(-348,0),(348,0),(-348,348),(0,348),(348,348)]:
        x,y = x0+dx, y0+dy
        crop = a[y:y+300,x:x+300]
        ref = b[y-8:y+308,x-16:x+316]
        assert crop.shape == (300,300) and ref.shape == (316,332)
        # Discrete maximum of normalized zero-mean cross-correlation.
        surface = cv.matchTemplate(ref, crop, cv.TM_CCOEFF_NORMED)
        r,c = np.unravel_index(surface.argmax(),surface.shape)
        shifts.append([int(c)-16,int(r)-8])
    sx,sy = map(int,np.median(shifts,axis=0))
    left,right = [nt.trace(im) for im in (a,b)]
    out = {}
    for key in ('pixels','nodes'):
        masks = []
        for g in (left,right):
            m = np.zeros(a.shape, bool)
            m.flat[g['bright'][key]+g['dark'][key]] = True
            masks.append(m)
        for side,source,target,sign in [('Left',*masks,1),('Right',*masks[::-1],-1)]:
            y,x = np.where(source[y0:y0+300,x0:x0+300])
            near = maximum_filter(target,size=5,mode='constant')
            assert x0-abs(sx)-16>=8 and x0+300+abs(sx)+16<=near.shape[1]-8
            assert y0-abs(sy)>=8 and y0+300+abs(sy)<=near.shape[0]-8
            vals = [int(near[y+y0+sign*sy,x+x0+sign*sx+d].sum()) for d in (0,-16,16)]
            assert int(near[y+y0,x+x0].sum()) == detail['results'][side][key]['hits'][0]
            out.setdefault(side,{})[key] = dict(total=len(x), hits=vals)
    return dict(job=detail['job'],window=detail['window'],neighbourShiftsXY=shifts,
                medianXY=[sx,sy],additionalDx=[0,-16,16],results=out)


if __name__ == '__main__':
    result = measure()
    print(json.dumps(result, indent=2))
    expected = Path(__file__).with_suffix('.json')
    if expected.exists() and read(expected) != result:
        raise ValueError('Different registration result')
