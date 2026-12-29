"""Look for four translated, textured modules. Only the first three propose a row."""
import argparse
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.crossings import windows
from tools.edge_trial import load_strip
from tools.pyramid_atlas import read_tile
from tools.pyramids import square_pixels

# Radius 9 for the descriptor plus the Gaussian support (4 pixels).
BORDER = 13
LIMIT, MARGIN, MIN_STD = .82, .18, 6.
STEPS = (32, 48, 64, 80)
DY, DX = np.mgrid[-9:10:3, -9:10:3].reshape(2, -1)


def translations():
    for length in STEPS:
        for degrees in range(0, 360, 15):
            theta = math.radians(degrees)
            yield round(length*math.cos(theta)), round(length*math.sin(theta))


def prepare(grid):
    z = np.asarray(grid, dtype='f')
    if z.ndim != 2 or min(z.shape) <= 2*BORDER or np.any((z < 0) | (z > 255)):
        raise ValueError('Expected 2D radar values in [0,255] or NaN')
    valid = np.isfinite(z)
    a = cv.GaussianBlur(np.where(valid, z, 0), (9, 9), 1.6)
    kernel = np.ones((2*BORDER+1,)*2, np.uint8)
    safe = cv.erode(valid.astype(np.uint8), kernel, borderType=cv.BORDER_CONSTANT,
                    borderValue=0)
    return a, safe


def available(data, x, y):
    _, mask = data
    h, w = mask.shape
    return ((x >= 0) & (x < w) & (y >= 0) & (y < h) &
            (mask[y.clip(0, h-1), x.clip(0, w-1)] > 0))


def patches(data, x, y):
    a = data[0][y[:, None]+DY, x[:, None]+DX]
    a -= a.mean(1, keepdims=True)
    norm = np.linalg.norm(a, axis=1)
    return a / np.maximum(norm[:, None], 1e-5), norm >= MIN_STD * math.sqrt(DX.size)


def dot(a, b):
    return np.clip((a*b).sum(-1), -1, 1)


def assess(data, x, y, dx, dy):
    """Fixed pose including off-axis controls. Missing pixels are never negatives."""
    distance = math.hypot(dx, dy)
    if not distance:
        raise ValueError('Zero pitch')
    ox, oy = round(-dy*28/distance), round(dx*28/distance)
    coords = [(x+i*dx, y+i*dy) for i in range(4)]
    end = coords[-1]
    coords += [(end[0]+s*ox, end[1]+s*oy) for s in (-1, 1)]
    # Interleaved controls reject a continuous ridge that repeats at every shift.
    coords += [(round(x+t*dx), round(y+t*dy)) for t in (.5, 1.5, 2.5)]
    # A reverse proposal must not let us evade a failed check at one end.
    coords += [(x+s*ox, y+s*oy) for s in (-1, 1)]
    xx, yy = np.asarray(coords, dtype=int).T
    if not available(data, xx, yy).all():
        return None
    d, textured = patches(data, xx, yy)
    c = d[:3] @ d.T
    triple = min(c[0, 1], c[0, 2], c[1, 2])
    held = c[:, 3].min()
    control = c[:, 4:6].max()
    reverse = d[1:4] @ d.T
    start, start_control = reverse[:, 0].min(), reverse[:, 9:11].max()
    gap = max(c[:, 6:9].max(), reverse[:, 6:9].max())
    # Do not let a single straight stripe masquerade as a repeated module.
    a = d[:4].reshape(4, 7, 7)
    gx, gy = np.diff(a, axis=2)[:, :-1], np.diff(a, axis=1)[:, :, :-1]
    tensor = np.stack((gx, gy), axis=1).reshape(4, 2, -1)
    eigen = np.linalg.eigvalsh(tensor @ tensor.transpose(0, 2, 1))
    fraction = (eigen[:, 0] / np.maximum(1e-6, eigen.sum(1))).min()
    ok = (textured[:4].all() and triple >= LIMIT and held >= LIMIT and
          held-control >= MARGIN and start-start_control >= MARGIN and fraction >= .08)
    return dict(x=int(x), y=int(y), dx=int(dx), dy=int(dy),
                first_three=round(float(triple), 5), fourth=round(float(held), 5),
                start=round(float(start), 5), start_control=round(float(start_control), 5),
                control=round(float(control), 5), two_axis=round(float(fraction), 5),
                gap=round(float(gap), 5), before_gap=bool(ok),
                passed=bool(ok and min(held, start)-gap >= MARGIN))


def same_row(p, q):
    def xy(r, i):
        return r['x']+i*r['dx'], r['y']+i*r['dy']
    return any(max(math.dist(xy(p, 0), xy(q, j)), math.dist(xy(p, 3), xy(q, 3-j))) <= 18
               for j in (0, 3))


def scan(grid, opposite=None):
    if opposite is not None and np.shape(grid) != np.shape(opposite):
        raise ValueError('Opposite look must use the same local grid')
    data = prepare(grid)
    other = prepare(opposite) if opposite is not None else None
    keys = cv.goodFeaturesToTrack(data[0], 3500, .003, 9, mask=data[1], blockSize=7)
    stats = dict(anchors=0, pairs=0, similar_pairs=0, triples=0, incomplete=0,
                 raw_passes=0, hits=[], rejected=[], best_triple=None)
    if keys is None:
        return stats
    xx, yy = np.rint(keys.reshape(-1, 2)).astype(int).T
    first, ok = patches(data, xx, yy)
    xx, yy, first = xx[ok], yy[ok], first[ok]
    stats['anchors'] = len(xx)
    hypotheses = []
    for dx, dy in translations():
        k = np.flatnonzero(available(data, xx+dx, yy+dy) &
                           available(data, xx+2*dx, yy+2*dy))
        stats['pairs'] += len(k)
        second, ok = patches(data, xx[k]+dx, yy[k]+dy)
        take = ok & (dot(first[k], second) >= LIMIT)
        k, second = k[take], second[take]
        stats['similar_pairs'] += len(k)
        if not len(k):
            continue
        third, ok = patches(data, xx[k]+2*dx, yy[k]+2*dy)
        keep = ok & (dot(first[k], third) >= LIMIT) & (dot(second, third) >= LIMIT)
        for i in k[keep]:
            stats['triples'] += 1
            r = assess(data, xx[i], yy[i], dx, dy)
            if r is None:
                stats['incomplete'] += 1
                continue
            if other is not None:
                r['opposite'] = assess(other, xx[i], yy[i], dx, dy)
            hypotheses.append(r)
    hypotheses.sort(key=lambda r: -r['first_three'])
    if hypotheses:
        stats['best_triple'] = hypotheses[0]
    for r in hypotheses:
        if not r['passed']:
            if r['before_gap'] and not any(same_row(r, q) for q in stats['rejected']):
                stats['rejected'].append(r)
            continue
        stats['raw_passes'] += 1
        if not any(same_row(r, q) for q in stats['hits']):
            stats['hits'].append(r)
    return stats


def inject(grid, start, step, count=4, amplitude=60, shifted=False):
    """A notched courtyard. Does not model physical backscatter."""
    z = grid.copy()
    yy, xx = np.mgrid[-12:13, -12:13]
    wall = np.maximum(abs(xx), abs(yy))
    motif = np.where((wall >= 5) & (wall <= 8) & ~((xx > 0) & (abs(yy) < 3)),
                     1., np.where(wall < 5, -.8, 0))
    for k in range(count):
        x, y = (start[i]+k*step[i] for i in (0, 1))
        if shifted and k == 3:
            x += round(-step[1]*28/math.hypot(*step))
            y += round(step[0]*28/math.hypot(*step))
        part = z[y-12:y+13, x-12:x+13]
        part[:] = np.clip(part+amplitude*motif, 1, 255)
    return z


def trial(grid, i):
    roi = grid[64:320, 64:384]
    measurements = []
    for angle_index in range(3):
        dx, dy = list(translations())[24+(i+angle_index*4) % 12]
        start = (160-round(1.5*dx), 128-round(1.5*dy))
        target = dict(x=start[0], y=start[1], dx=dx, dy=dy)
        if not np.isfinite(roi).all():
            continue
        stats = {}
        for case, n, shifted in [('four', 4, False), ('three', 3, False), ('offset', 4, True)]:
            run = scan(inject(roi, start, (dx, dy), n, shifted=shifted))
            stats[case] = dict(found=any(same_row(target, p) for p in run['hits']),
                               reports=len(run['hits']))
        measurements.append(dict(target=target, **stats))
    return measurements


def report():
    cv.setNumThreads(1)
    original, trials = [], []
    for i, (name, path, tile, right) in enumerate(windows()):
        raw = load_strip(path, tile)
        width = round(raw.shape[1]*math.cos(math.radians((tile['north']+tile['south'])/2)))
        z = square_pixels(raw, width)
        if right and right['window'] != tile['window']:
            raise ValueError('Mismatched reverse window')
        run = scan(z, read_tile(right) if right else None)
        original.append(dict(id=name, sha256=tile['sha256'], reverse=right is not None, **run))
        trials.extend(dict(id=name, **r) for r in trial(z, i))
    counts = {k: sum(s[k] for s in original)
              for k in ('pairs', 'similar_pairs', 'triples', 'incomplete', 'raw_passes')}
    counts['rejected'] = sum(len(s['rejected']) for s in original)
    counts['rows'] = sum(len(s['hits']) for s in original)
    recovery = {c: dict(matched=sum(t[c]['found'] for t in trials),
                        reports=sum(t[c]['reports'] for t in trials))
                for c in ('four', 'three', 'offset')}
    return dict(method='module-rows-3', limit=LIMIT, margin=MARGIN, pitch_px=STEPS,
                total=counts, controls=dict(n=len(trials), **recovery),
                windows=original, trials=trials)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Choose a new report file')
    result = report()
    print(result['total'], result['controls'])
    with args.out.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
