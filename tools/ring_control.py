"""Offline diagnostic on two FMAP looks. Fixed point or explicitly exploratory maximum."""
import argparse
import json

import cv2 as cv
import numpy as np
from scipy.signal import fftconvolve

from tools.survey_grid import LOOKS, ROOT, identity, read
from tools.survey_review import STATUS
from tools.visual_sheets import grid

R = 80
Y, X = np.mgrid[-R:R+1, -R:R+1]
DIST = np.hypot(X, Y)
BAND = (DIST >= 20) & (DIST < R)
THETA = np.arctan2(Y, X)
KERNEL = BAND * np.exp(-2j*THETA)


def gradients(z):
    """Double the gradient angle so opposite contrast has identical orientation."""
    gy, gx = np.gradient(cv.GaussianBlur(z, (0, 0), 2).astype(float))
    return (gx + 1j*gy)**2


def scores(g):
    """Dense response. Reject even partial coverage of the full 161 x 161 support."""
    valid = np.isfinite(g)
    full = cv.erode(valid.astype('uint8'), np.ones(BAND.shape, 'uint8'))[R:-R, R:-R]
    g = np.where(valid, g, 0)
    # Both kernels are even under a half turn. No conjugation is needed.
    num = fftconvolve(g, KERNEL, mode='valid').real
    den = fftconvolve(np.abs(g), BAND.astype(float), mode='valid')
    return np.divide(num, den, out=np.full_like(den, np.nan), where=(full != 0) & (den > 1e-6))


def measure(fields, point=None):
    """Never move a supplied point. Fit one shared maximum only in exploratory mode."""
    a, b = fields
    if a.shape != b.shape:
        raise ValueError('Different look geometry')
    h, w = a.shape
    if min(h, w) <= 2*R:
        return None
    if point is None:
        joint = np.minimum(scores(a), scores(b))
        n = int(np.isfinite(joint).sum())
        if not n:
            return None
        y, x = (int(i)+R for i in np.unravel_index(np.nanargmax(joint), joint.shape))
    else:
        x, y = point
        if not (R <= x < w-R and R <= y < h-R):
            return None
        n = 1

    patches = np.array([g[y-R:y+R+1, x-R:x+R+1] for g in fields])
    if not np.isfinite(patches).all():
        return None
    z = patches[:, BAND]
    radial = (z*KERNEL[BAND]).real
    energy = np.abs(z)
    total = energy.sum(axis=1)
    if np.any(total <= 1e-6):
        return None
    raw = radial.sum(axis=1)/total
    result = dict(x=x, y=y, centers=n, left=round(float(raw[0]), 6),
                  right=round(float(raw[1]), 6), sectors={}, positiveBoth=None)
    for count in (8, 12, 16, 24):
        for turn in (0, .5):
            bins = ((THETA[BAND]*count/(2*np.pi)-turn) % count).astype(int) % count
            num = np.array([np.bincount(bins, v, minlength=count) for v in radial])
            den = np.array([np.bincount(bins, v, minlength=count) for v in energy])
            name = str(count) + ('_rot' if turn else '')
            # A flat sector conveys no orientation. Do not count it as a negative.
            result['sectors'][name] = None
            if (den > 1e-10).all():
                values = num/den
                result['sectors'][name] = round(float(values.mean(axis=1).min()), 6)
                if name == '12':
                    result['positiveBoth'] = int((values > 0).all(axis=0).sum())
    return result


def compare(record, point):
    if any(record['views'][side] is None for side in LOOKS):
        return dict(status='missing_look')
    try:
        fields = [gradients(grid(record, side)) for side in LOOKS]
    except FileNotFoundError:
        return dict(status='missing_cache')
    outcome = measure(fields, point)
    if outcome is None:
        return dict(status='no_support')
    return dict(status='measured', **outcome)


def report(window, point):
    state = read(STATUS)
    results = {}
    for run in state['runs']:
        data = read(ROOT/run['source'])
        if data['method'] != state['method'] or identity(data['records']) != run['digest']:
            raise ValueError('Unexpected review receipt: '+run['source'])
        for record in data['records']:
            key = record['id']
            if window is None or key == window:
                results[key] = dict(source=run['source'], **compare(record, point))
    if not results:
        raise ValueError('Unknown reviewed window: '+str(window))
    return dict(epoch=state['epoch'], mode='explore' if point is None else 'fixed',
                point=point, windows=results,
                limit='Orientation only. No closure, object count or origin inferred.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--id', help='Reviewed window, e.g. LADA-6')
    target.add_argument('--all', action='store_true', help='Every reviewed window, including gaps')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--point', type=int, nargs=2, metavar=('X', 'Y'), help='Fixed metric raster pixel')
    mode.add_argument('--explore', action='store_true', help='Select one joint peak per window')
    args = parser.parse_args()
    if args.all and not args.explore:
        parser.error('A fixed point needs one --id')
    cv.setNumThreads(1)
    try:
        print(json.dumps(report(args.id, args.point), indent=2, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
