"""Exploratory point patterns after blind review. Never assigns a colour or area."""
import argparse
import json

import numpy as np
from scipy import ndimage as ndi

from tools.survey_grid import ROOT, digest, read
from tools.visual_sheets import grid

STEPS = ((0, 5), (0, 6), (0, 7), (5, 0), (6, 0), (7, 0),
         (4, 4), (5, 5), (-4, 4), (-5, 5))


def maxima(data):
    """Strict eight-neighbour peaks above a local background for each filter."""
    valid = np.isfinite(data)
    # Radius 14 for the local mean plus five for the widest filter.
    inside = ndi.minimum_filter(valid, size=39, mode='constant', cval=0)
    a = np.where(valid, data, 0.).astype('f8')
    ring = np.ones((3, 3), bool)
    ring[1, 1] = False
    result = {}
    for name, z in [('raw', a), ('mean3', ndi.uniform_filter(a, 3)),
                    ('gauss', ndi.gaussian_filter(a, 1.2, radius=5))]:
        result[name] = (inside & (z > ndi.maximum_filter(z, footprint=ring)) &
                        (z > ndi.uniform_filter(z, 29)))
    return result, inside


def starts(mask, dx, dy, n):
    """Return all exact runs in the image. Never wrap across an image edge."""
    h, w = mask.shape
    x0, y0 = max(0, -(n-1)*dx), max(0, -(n-1)*dy)
    w, h = w-abs(dx)*(n-1), h-abs(dy)*(n-1)
    if w <= 0 or h <= 0:
        return np.empty((0, 2), dtype=int)
    hits = np.ones((h, w), bool)
    for i in range(n):
        x, y = x0+i*dx, y0+i*dy
        hits &= mask[y:y+h, x:x+w]
    return np.argwhere(hits)[:, ::-1] + [x0, y0]


def scan(data):
    masks, inside = maxima(data)
    near = {k: ndi.maximum_filter(m, size=3, mode='constant') for k, m in masks.items()}
    runs, grids, counts = [], [], {}
    for dx, dy in STEPS:
        label = f'{dx},{dy}'
        exact = {name: starts(mask, dx, dy, 4) for name, mask in masks.items()}
        counts[label] = {k: len(v) for k, v in exact.items()}
        # Three fully occupied parallel triplets. One canonical orientation per square.
        if dx > 0 and dy >= 0:
            triplets = np.zeros_like(inside)
            q = starts(masks['mean3'], dx, dy, 3)
            triplets[q[:, 1], q[:, 0]] = True
            for x, y in starts(triplets, -dy, dx, 3).tolist():
                grids.append(dict(start=[x, y], step=[dx, dy]))
        # Keep incomplete patterns too. No refitting in control images.
        for x, y in exact['mean3'].tolist():
            xs = x + np.arange(4)*dx
            ys = y + np.arange(4)*dy
            support = {k: int(m[ys, xs].sum()) for k, m in near.items()}
            sides = []
            for sign in (-1, 1):
                u = xs + sign*np.array([[1], [2]])*(-dy)
                v = ys + sign*np.array([[1], [2]])*dx
                if not inside[v, u].all():
                    sides.append(None)
                    continue
                sides.append([int(r.sum()) for r in near['mean3'][v, u]])
            runs.append(dict(start=[x, y], step=[dx, dy], near=support, sides=sides))
    return dict(eligibleCentres=int(inside.sum()), counts=counts, squares=grids, anchors=runs)


def report(batch):
    views = []
    for record in batch['records']:
        for side, view in record['views'].items():
            if view is None:
                continue
            views.append(dict(window=record['id'], look=side, sha256=record['sha256'][side],
                              **scan(grid(record, side))))
    return dict(schema='venus-point-matrix-v1', job=batch['job'],
                method=digest((ROOT/'tools/point_matrix.py').read_bytes().replace(b'\r\n', b'\n')),
                source=batch['payload_sha256'], addedAreaKm2=0, views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    from tools.survey_review import method, path_for
    from tools.survey_grid import windows, identity
    windows(args.id)
    data = read(path_for(args.id, method()))
    if data['job'] != args.id or identity(data['records']) != data['payload_sha256']:
        raise ValueError('Mismatched batch')
    result = report(data)
    target = ROOT/'research/review/runs/matrix'/f'{args.id}.json'
    if args.check:
        if read(target) != result:
            raise ValueError('Changed point patterns')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x', encoding='utf-8') as f:
            f.write(json.dumps(result, separators=(',', ':'))+'\n')
    print(target.relative_to(ROOT), 'views', len(result['views']))


if __name__ == '__main__':
    main()
