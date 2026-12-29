"""Experimental search for a square with adjacent bright faces in radar intensity.

An additional image hypothesis, not a reconstruction, proof of four distinct
facets, or statement about the illumination or radar geometry.
"""
from functools import lru_cache
import math

import cv2 as cv
import numpy as np

from tools.pyramid_layers import MAX_SIDE, pyramid_scan
from tools.pyramids import U, V, FACES, INTERIOR, prepare, complete, suppress

LIMIT = .65
PEAK = .60
FOUR_FACE_MIN = .75
METRICS = ('score', 'explained', 'edge_min', 'diagonal_min', 'split_dn',
           'corr', 'side_seams')


@lru_cache(maxsize=4)
def templates(side):
    """Unit-norm, zero-mean split squares, antialiased at 4x resolution."""
    w = 2*math.ceil(side*.71)+1
    v, u = (np.indices((4*w, 4*w), dtype='f')+.5)/4 - w/2
    bank = []
    for deg in range(0, 180, 15):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        x, y = u*c+v*s, v*c-u*s
        split = np.sign(x+y) * (np.maximum(abs(x), abs(y)) <= side/2)
        kernel = cv.resize(split, (w, w), interpolation=cv.INTER_AREA)
        kernel -= kernel.mean()
        bank.append((deg, kernel/np.linalg.norm(kernel)))
    return tuple(bank)


def proposals(data):
    h, w = data.shape
    for step in (3, 6, 12):
        if min(h, w) < 10*step:
            break
        a = cv.resize(data[:h//step*step, :w//step*step],
                      (w//step, h//step), interpolation=cv.INTER_AREA)
        for side in (7, 9, 11, 13):
            bank = templates(side)
            size = bank[0][1].shape
            variance = np.maximum(0, cv.blur(a*a, size) - cv.blur(a, size)**2)
            norm = np.sqrt(np.maximum(variance, 7**2)) * size[0]
            best = np.zeros_like(a)
            theta = np.zeros_like(a)
            r = size[0]//2
            pad = cv.copyMakeBorder(a, r, r, r, r, cv.BORDER_REFLECT_101)
            for deg, kernel in bank:
                response = abs(cv.matchTemplate(pad, kernel, cv.TM_CCORR))
                theta[response > best] = deg
                np.maximum(best, response, out=best)
            best /= norm
            peak = cv.dilate(best, np.ones((side//2*2-1,)*2, 'uint8'))
            y, x = np.where((best >= PEAK) & (best == peak))
            for i, j in zip(y, x):
                yield ((float(j)+.5)*step-.5, (float(i)+.5)*step-.5,
                       float(side*step), float(theta[i, j]))


def sample(data, poses, u, v):
    x, y, d, a = np.asarray(poses, dtype='f').T[:, :, None, None]
    c, s = np.cos(np.deg2rad(a))*d/2, np.sin(np.deg2rad(a))*d/2
    xs = (x+c*u-s*v).reshape(-1, u.shape[1])
    ys = (y+s*u+c*v).reshape(-1, u.shape[1])
    return cv.remap(data, xs, ys, cv.INTER_LINEAR).reshape(-1, *u.shape)


def model(shape):
    contrast = np.sign(U+V)*shape
    contrast[abs(U+V) < .001] = 0
    return contrast / np.linalg.norm(contrast)


SQUARE = model(np.maximum(abs(U), abs(V)) <= 1)
CIRCLES = np.stack([model(U*U+V*V <= r*r) for r in (1., 1.1, 1.2)])


def refine(data, poses):
    """Update centres first, then side/angle by local template correlation."""
    v, u = np.mgrid[-9:10, -9:10].astype('f') / 6.5
    k = np.sign(u+v)*(np.maximum(abs(u), abs(v)) <= 1)
    poses = np.asarray(poses, dtype='f')
    a, b = np.mgrid[-1:2, -1:2].reshape(2, 1, 9)
    for position, delta in ((True, 1.), (False, 1.), (True, .52), (False, .52)):
        batch = np.repeat(poses[:, None, :], 9, axis=1)
        if position:
            batch[:, :, 0] += a*batch[:, :, 2]*.052*delta
            batch[:, :, 1] += b*batch[:, :, 2]*.052*delta
        else:
            batch[:, :, 2] = np.clip(batch[:, :, 2]*(1+.085*a*delta), 20, MAX_SIDE)
            batch[:, :, 3] += b*6*delta
        z = sample(data, batch.reshape(-1, 4), u, v)
        response = abs((z*k).sum((1, 2))) / np.maximum(1, z.std((1, 2)))
        poses = batch[np.arange(len(poses)), response.reshape(-1, 9).argmax(1)]
    return poses.tolist()


def measure(data, poses):
    """Score the signed step on all four sides and the two halves of one diagonal."""
    z = sample(data, poses, U, V)
    # Each metric ignores two rows on each side of the stacked patch.
    z = cv.GaussianBlur(z.reshape(-1, 53), (5, 5), 1.15).reshape(z.shape)
    means = np.stack([z[:, a].mean(1, dtype='d') for a in FACES], axis=1)
    polarity = np.sign(means[:, 0]+means[:, 3]-means[:, 1]-means[:, 2])
    variance = z[:, INTERIOR].var(axis=1, dtype='d')
    explained = np.minimum(1., means.var(axis=1)/np.maximum(variance, 1e-8))
    split = np.minimum(means[:, 0]*polarity, means[:, 3]*polarity) - np.maximum(
        means[:, 1]*polarity, means[:, 2]*polarity)
    floor = np.maximum(5, .25*np.sqrt(variance))[:, None]
    edges = []
    for k, sign in enumerate((-1, 1, 1, -1)):
        q = np.rot90(z, k, axes=(1, 2))
        step = q[:, 8:11, 12:41].mean(1) - q[:, 2:4, 12:41].mean(1)
        edges.append((step * polarity[:, None] * sign > floor).mean(1))
    edge = np.min(edges, axis=0)
    seams, side_seams = [], []
    for j in (np.arange(4, 16), -np.arange(4, 16)):
        step = z[:, 26+j+2, 26-j+2] - z[:, 26+j-2, 26-j-2]
        seams.append((step * polarity[:, None] > floor).mean(1))
        # Secondary diagnostic only. Both other half-diagonals must show
        # a locally consistent sign, independent of the bright/dark ordering.
        side = z[:, 26+j+2, 26+j-2] - z[:, 26+j-2, 26+j+2]
        side_seams.append(np.maximum((side > 4).mean(1), (side < -4).mean(1)))
    diagonal = np.min(seams, axis=0)
    weak = np.min(side_seams, axis=0)
    square = abs((z*SQUARE).sum((1, 2)))
    disk = np.maximum.reduce([abs((z*c).sum((1, 2))) for c in CIRCLES])
    corr = square / np.maximum(1., z[:, 2:-2, 2:-2].std((1, 2)) * 49)
    score = np.minimum.reduce([explained, edge, diagonal, split/30, corr*.9])
    score[disk >= square] = 0
    return np.stack((score, explained, edge, diagonal, split, corr, weak), axis=1)


def sidelook_scan(grid):
    grid = np.asarray(grid, dtype='f')
    if grid.ndim != 2 or not grid.size or np.any((grid < 0) | (grid > 255)):
        raise ValueError('Expected a nonempty 2-D DN array in [0,255] or NaN')
    data, mask = prepare(grid)
    peaks = list(proposals(data))
    valid = [p for p in peaks if complete(mask, p[0], p[1], .93*p[2]+2)]
    rows = []
    tested = 0
    for start in range(0, len(valid), 128):
        batch = refine(data, valid[start:start+128])
        batch = [p for p in batch if complete(mask, p[0], p[1], .93*p[2]+2)]
        tested += len(batch)
        if not batch:
            continue
        for (x, y, d, t), values in zip(batch, measure(data, batch)):
            if values[0] >= LIMIT:
                row = dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                           deg=round(t, 3) % 90, split_deg=round(t+135, 3) % 180, via='sidelook')
                for k, v in zip(METRICS, values):
                    row[k] = round(float(v), 5)
                row['four_face'] = bool(values[-1] >= FOUR_FACE_MIN)
                rows.append(row)
    hits = suppress(rows, MAX_SIDE)
    return hits, dict(proposed=len(peaks), tested=tested,
                      masked_or_border=len(peaks)-tested,
                      before_nms=len(rows), retained=len(hits))


def combine(original, extra):
    """Keep the original ordering. Never compare scores from different tests."""
    return original + [r for r in extra if not any(
        math.hypot(r['x']-q['x'], r['y']-q['y']) < .36*max(r['side_px'], q['side_px'])
        for q in original)]


def strict_hits(rows):
    """Keep v1 and require the secondary seams on additional proposals."""
    return [r for r in rows if r['via'] != 'sidelook' or r['four_face']]


def combined_scan(grid, *, strict=True):
    extra, s = sidelook_scan(grid)
    old, p = pyramid_scan(np.asarray(grid, dtype='f'))
    hits = combine(old, extra)
    if strict:
        hits = strict_hits(hits)
    return hits, dict(v1=p, sidelook=s, strict=strict, retained=len(hits))


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Local 2-D .npy. Use NaN for missing observations.')
    parser.add_argument('--combined', action='store_true', help='Retain v1 hits first')
    parser.add_argument('--strict', action=argparse.BooleanOptionalAction, default=True,
                        help='Require both secondary seams (default). --no-strict for diagnosis.')
    args = parser.parse_args()
    cv.setNumThreads(1)
    image = np.load(args.input, allow_pickle=False)
    if args.combined:
        rows, counts = combined_scan(image, strict=args.strict)
    else:
        rows, counts = sidelook_scan(image)
        if args.strict:
            rows = strict_hits(rows)
            counts = dict(sidelook=counts, strict=True, retained=len(rows))
    print(json.dumps(dict(hits=rows, counts=counts), indent=2, allow_nan=False))
