"""Find repeated, perpendicular line families in a local square-pixel radar grid."""
from functools import lru_cache
import math

import cv2 as cv
import numpy as np

from tools.pyramids import complete, prepare, suppress

LIMIT = .65
# Three parallel lines at equal spacing in each direction. Proposal coordinates
# are at half resolution, so pitches of 8..40 mean full spans of 32..160 px.
PITCH = np.arange(8, 41)
ANGLES = range(0, 90, 5)
TAPS = np.linspace(.18, .82, 13, dtype='f')


def _ridges(a):
    """Signed contrast to the weaker flank, rejecting isolated step edges."""
    mean = cv.blur(a, (1, 15))
    d = mean[:, 2:-2]
    first, second = d-mean[:, :-4], d-mean[:, 4:]
    ridge = np.zeros_like(mean)
    ridge[:, 2:-2] = np.maximum(0, np.minimum(first, second)) + np.minimum(0, np.maximum(first, second))
    return ridge


def _pitch(ridge, y, x):
    """Choose one symmetric pair of parallel lines of the central line's sign."""
    sign = np.sign(ridge[y, x])[:, None]
    k = y[:, None]
    a = ridge[k, x[:, None]-PITCH]*sign
    b = ridge[k, x[:, None]+PITCH]*sign
    strength = np.minimum(a, b)
    return strength.max(axis=1), PITCH[strength.argmax(axis=1)]


def _propose(image, angle):
    h, w = image.shape
    transform = cv.getRotationMatrix2D(((w-1)/2, (h-1)/2), angle, .5)
    width, height = np.ceil(abs(transform[:, :2]) @ [w, h]).astype(int)
    transform[:, 2] += [(width-w)/2, (height-h)/2]
    view = cv.warpAffine(image, transform, (width, height))
    xlines, ylines = _ridges(view), _ridges(view.T).T
    joint = np.minimum(abs(xlines), abs(ylines))
    y, x = np.where((joint >= 6) & (joint == cv.dilate(joint, np.ones((5, 5), 'uint8'))))
    if not len(x):
        return
    # Zero padding cannot contribute a positive proposal at unavailable pitches.
    xstrength, dx = _pitch(np.pad(xlines, ((0, 0), (40, 40))), y, x+40)
    ystrength, dy = _pitch(np.pad(ylines.T, ((0, 0), (40, 40))), x, y+40)
    strength = np.minimum(np.minimum(xstrength, ystrength), joint[y, x])
    index = np.flatnonzero(strength >= 5)
    back = cv.invertAffineTransform(transform)
    for i in index:
        cx, cy = back @ [x[i], y[i], 1]
        yield dict(x=round(float(cx), 3), y=round(float(cy), 3),
                   width_px=int(4*dx[i]), height_px=int(4*dy[i]),
                   side_px=int(4*max(dx[i], dy[i])), deg=angle)


@lru_cache(maxsize=len(PITCH)**2)
def _taps(rx, ry):
    along = np.stack((-TAPS, TAPS))
    across = np.arange(-1, 2, dtype='f')[:, None, None, None]
    samples = np.array([0, -4, 4], 'f')[:, None, None]
    u, v = np.broadcast_arrays(across*rx+samples, along*ry)
    p, q = np.broadcast_arrays(along*rx, across*ry+samples)
    u, v = np.stack((u, p)), np.stack((v, q))
    return u, v


def _measure(image, mask, row):
    """Twelve half-lines. Each must stand out consistently against both flanks."""
    x, y = row['x'], row['y']
    rx, ry = row['width_px']/2, row['height_px']/2
    if not complete(mask, x, y, math.hypot(rx, ry)+7):
        return None
    t = math.radians(row['deg'])
    c, s = math.cos(t), math.sin(t)
    # Discard intersections. For each half-line compare its core to two
    # parallel lines four original pixels away. Do not recenter on peaks.
    u, v = _taps(rx, ry)
    coords = [(x+c*u-s*v).reshape(-1, len(TAPS)), (y+s*u+c*v).reshape(-1, len(TAPS))]
    z = cv.remap(image, *coords, cv.INTER_LINEAR).reshape(u.shape)
    delta = z[:, :, :1]-z[:, :, 1:]
    # A family may be dark or bright, but must keep one polarity throughout.
    delta *= np.sign(delta.mean(axis=(1, 2, 3, 4), keepdims=True))
    means = delta.mean(axis=-1)
    contrast = float(means.min())
    support = float((delta.min(axis=2) >= 5).mean(axis=-1).min())
    return dict(score=round(max(0., min(contrast/18, support)), 5),
                min_dn=round(contrast, 3), support=round(support, 5),
                line_dn=round(float(means.mean(axis=(2, 3)).min()), 3))


def _prepare(grid):
    image, mask = prepare(grid)
    return cv.GaussianBlur(image, (5, 5), 1.15), mask


def grid_score(grid, row):
    """Repeat the six-line test in another look at the same pixel coordinates."""
    result = _measure(*_prepare(grid), row)
    return None if result is None else result['score']


def grid_scan(grid):
    """Return accepted 2D geometries, counts and the strongest rejected example."""
    counts = dict(proposals=0, refinements=0, masked_or_border=0, best=None,
                  before_nms=0, retained=0)
    if min(grid.shape) < 60:
        return [], counts
    rows = []
    image, mask = _prepare(grid)
    for angle in ANGLES:
        for row in _propose(image, angle):
            counts['proposals'] += 1
            evidence = _measure(image, mask, row)
            if evidence is None:
                counts['masked_or_border'] += 1
                continue
            row.update(evidence)
            # The coarse 5° lattice can displace the end of a long line by
            # several pixels. Refine promising proposals, never a second look.
            if row['side_px'] >= 72 and row['line_dn'] >= 5:
                initial = row
                for offset in (-2, -1, 1, 2):
                    trial = dict(initial, deg=angle+offset)
                    if trial['deg'] < 0:
                        trial.update(deg=angle+offset+90, width_px=initial['height_px'],
                                     height_px=initial['width_px'])
                    counts['refinements'] += 1
                    trial.update(_measure(image, mask, trial))
                    if trial['score'] > row['score']:
                        row = trial
            if row['score'] >= LIMIT:
                rows.append(row)
            elif counts['best'] is None or row['score'] > counts['best']['score']:
                counts['best'] = row
    kept = suppress(rows, 160)
    counts.update(before_nms=len(rows), retained=len(kept))
    return kept, counts
