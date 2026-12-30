"""Reproduce the two bilingual experiments from measured and simulated DN arrays."""
import argparse
import base64
import json

import numpy as np

from tools import predict as p, virtual_magellan as vm
from tools.lattice_predict import _masks

OUT = p.survey.ATLAS/'forecast.json'
JOB = 'B161-232'
WINDOW = 'V161-236'
MODES = [('giza', 'fresh'), ('giza8', 'fresh'), ('giza8', 'worn'), ('giza8', 'buried')]


def samples(z):
    if not np.isfinite(z).all():
        raise ValueError('Missing coverage')
    return base64.b64encode(np.rint(z).astype('uint8').tobytes()).decode('ascii')


def real():
    receipt = p.read(p.path(JOB, p.method()))
    data = p.read(p.review.path_for(JOB, p.review.method()))
    if receipt['digest'] != p.identity(receipt['views']) or receipt['source'] != p.identity(data['records']):
        raise ValueError('Changed measurement')
    view = next(v for v in receipt['views'] if v['id'] == WINDOW and v['look'] == 'Left')
    meta = next(r for r in data['records'] if r['id'] == WINDOW)
    e = view['lattice']['dark']['examples'][0]
    grids = {k:p.grid(meta, k) for k in p.LOOKS}
    masks = {k:_masks(255.-g.astype('f8')) for k, g in grids.items()}
    origin = np.array([1339,64])
    frames = []
    for look, sign in [('Left',0), ('Left',-1), ('Left',1), ('Right',0)]:
        exact, close, valid = masks[look]
        points = []
        for j in range(3):
            for i in range(3):
                xy = e['start'] + i*np.array(e['step']) + j*np.array(e['row'])
                if j == 2:
                    xy += sign*np.array(e['shift'])
                x,y = xy
                if not valid[y,x]:
                    raise ValueError('Missing point')
                points.append([*(xy-origin).tolist(), bool(close[y,x]), bool(exact[y,x])])
        frames.append(dict(look=look, shift=sign, points=points, hits=sum(r[2] for r in points)))
    expected = [e['matches'], *(sum(e['rows'][:2])+n for n in e['controls']),
                view['opposite']['dark'][0]['same']]
    if expected != [f['hits'] for f in frames] or sum(r[3] for r in frames[0]['points']) != e['exact']:
        raise ValueError('Mismatched positions')
    return dict(job=JOB, id=WINDOW, origin=origin.tolist(), frames=frames,
                dn={k:samples(z[64:96,1339:1403]) for k,z in grids.items()})


def synthetic():
    looks = [('Left',35.), ('Right',25.)]
    return [[samples(z) for z in vm.observations(kind, state, looks, 42)[0]] for kind,state in MODES]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = dict(real=real(), synthetic=synthetic())
    if args.write:
        OUT.write_text(json.dumps(data, separators=(',',':'))+'\n', encoding='utf-8')
    elif p.read(OUT) != data:
        raise ValueError('Published experiment differs')
    print(OUT.relative_to(p.ROOT), [r['hits'] for r in data['real']['frames']])


if __name__ == '__main__':
    main()
