"""Audit displayed examples at the original and both control positions after seal."""
import argparse
from pathlib import Path
import numpy as np

from tools import predict as p, survey_grid as g, lattice_predict as lattice
from tools.predict_panel import samples
from tools.survey_worker import publish_local

JOB = 'B166-280'
TARGET = p.survey.ATLAS / f'{JOB}-grids.json'


def example(z, masks, item):
    exact, close, valid = masks
    origin = np.array(item['start'])+item['step']+item['row']-16
    u, v = map(int, origin)
    crop = z[v:v+32,u:u+32]
    if crop.shape != (32,32):
        raise ValueError('Example too close to the edge')
    trials = []
    for sign in (0,-1,1):
        points = []
        for j in range(3):
            for i in range(3):
                xy = item['start'] + i*np.array(item['step']) + j*np.array(item['row'])
                if j == 2:
                    xy += sign*np.array(item['shift'])
                x,y = xy
                if not valid[y,x] or not np.all((xy-origin>=0) & (xy-origin<32)):
                    raise ValueError('Incomplete example')
                # 2 = exact registered peak, 1 = close, 0 = miss
                points.append([*(xy-origin).tolist(),int(exact[y,x])+int(close[y,x])])
        trials.append(points)
    counts = [sum(bool(v) for x,y,v in row) for row in trials]
    if (counts != [item['matches'], *(sum(item['rows'][:2])+n for n in item['controls'])]
            or sum(v==2 for x,y,v in trials[0]) != item['exact']):
        raise ValueError('Forecast and pixels disagree')
    return dict(origin=origin.tolist(),dn=samples(crop),trials=trials)


def replay():
    receipt = p.read(p.path(JOB,p.method()))
    data = p.read(p.review.path_for(JOB,p.review.method()))
    if receipt['digest'] != g.identity(receipt['views']) or receipt['source'] != g.identity(data['records']):
        raise ValueError('Different source')
    fields = {}
    for view in receipt['views']:
        if view['look'] != 'Left' or view['lattice']['bright']['examples']:
            raise ValueError('Revisit display scope')
        items = view['lattice']['dark']['examples']
        if not items:
            continue
        meta, = [r for r in data['records'] if r['id']==view['id']]
        z = p.grid(meta, 'Left').astype('f8')
        masks = lattice._masks(255.-z)
        fields[view['id']] = [example(z,masks,item) for item in items]
    return dict(source=receipt['digest'], fields=fields,
                key='Left look. All displayed dark examples, 32x32 rounded DN, pixel origin. '
                    'Trial order: predicted, negative, positive. 0 absent, 1 nearby, 2 exact.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    result = replay()
    if args.write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different samples')
    print(JOB,g.identity(result))
