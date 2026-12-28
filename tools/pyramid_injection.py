"""Known signals superposed on real terrain. No modification of the atlas."""
from collections import Counter
import json
import math
import cv2 as cv
import numpy as np

from tools.pyramid_atlas import ATLAS, read_tile
from tools.pyramids import array_scan


def inject(z, rng, amplitude):
    truth = []
    for cy in (140, 384, 628):
        for cx in (173,535,922,1322):
            x, y = cx+int(rng.integers(-23,24)), cy+int(rng.integers(-15,16))
            r = int(rng.integers(16, 57))
            angle = rng.uniform(0,90)
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            j, i = np.mgrid[-81:82,-81:82]
            u, v = i*c+j*s, j*c-i*s
            # Alternating lighter and darker faces. Retain the original texture.
            dn = np.select([u>abs(v),v>=abs(u),-u>abs(v)],[1.,-.66,.73],default=-1.)
            z[y-81:y+82,x-81:x+82] += amplitude*dn*(np.maximum(abs(u),abs(v))<=r)
            truth.append((x,y,2*r,angle))
    np.clip(z,1,255,out=z)
    return truth


def trial(z, scale, seed):
    work = z.copy()
    truth = inject(work, np.random.default_rng(seed),scale)
    rows, counts = array_scan(work, 'radar')
    result = Counter(trials=len(truth), recovered=0, unmatched=0,
                     proposals=counts.get('proposals',0))
    for p in rows:
        for x,y,d,t in truth:
            if (math.hypot(p['x']-x,p['y']-y) <= .15*d
                    and abs(p['side_px']/d-1) <= .2 and abs((p['deg']-t+45)%90-45) <= 10):
                result['recovered'] += 1
                truth.remove((x,y,d,t))
                break
        else:
            result['unmatched'] += 1
    return result


def recover():
    cv.setNumThreads(1)
    records = []
    sites = json.loads((ATLAS/'registered.json').read_text())
    # Fresh positions and angles after development on seeds 81563..81569.
    for amplitude in (80,40,20):
        result = Counter()
        for i, source in enumerate(sites):
            result.update(trial(read_tile(source['tile']),amplitude,749021+i))
        print('INJECT', amplitude, dict(result))
        records.append(dict(amplitude=amplitude, **result))
    return records


if __name__ == '__main__':
    recover()
