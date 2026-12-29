"""Exploratory radar contrasts, not a classifier or a detection threshold.

At each resolution use complete 27 x 27 blocks of averaged pixels. Test a
centre every three blocks, with nominal radius eight blocks. Scores map a
positive effective contrast d (digital numbers) to d/(d+20). Rank only within
a family. Neither the score nor its repeat is a probability. The reverse look
and up to eight local controls use the exact same scale, angles and polarity.
"""
import cv2 as cv
import numpy as np


METHOD = "survey-contours-v1"
FACTORS = (2, 4, 8)
BORDER = 13
RADIUS = 8
STEP = 3
FAMILIES = ("arc", "dark", "junction")
# Angles increase clockwise from image right. Integer offsets are deliberate.
THETA = np.arange(16) * np.pi/8
U, V = np.cos(THETA), np.sin(THETA)


def _check(a):
    a = np.asarray(a, dtype=np.float32)
    if a.ndim != 2 or not a.size or np.any((a < 0) | (a > 255)):
        raise ValueError("Expected 2D radar intensities in [0,255] or NaN")
    return a


def _reduce(z, factor):
    # Crop incomplete blocks only at bottom/right. Test every original pixel
    # in the footprint for missingness, even outside the directional samples.
    h, w = np.array(z.shape) // factor
    raw = z[:h*factor, :w*factor]
    missing = np.isnan(raw)
    a = cv.resize(np.where(missing, 0, raw), (int(w), int(h)), interpolation=cv.INTER_AREA)
    gaps = cv.resize(missing.astype('f'), (int(w), int(h)), interpolation=cv.INTER_AREA)
    gaps = cv.dilate(gaps, np.ones((2*BORDER+1, 2*BORDER+1), 'B'))
    return a, gaps == 0


def _ring(a, x, y, distance, across=0):
    dx = np.rint(distance*U - across*V).astype(int)
    dy = np.rint(distance*V + across*U).astype(int)
    return a[y + dy[:, None], x + dx[:, None]]


def _responses(a, x, y):
    """Yield family, effective contrast array, parameters. One value per centre."""
    inner, mid, outer = (_ring(a, x, y, r) for r in (5, RADIUS, 11))
    # A dim, uniform interior with a brighter surround. Use the third
    # lowest of 16 samples to reject a lone bright flank on a dark slope.
    mean = cv.blur(a, (9, 9))[y, x]
    variance = cv.blur(a*a, (9, 9))[y, x] - mean*mean
    contrast = np.partition(outer, 2, axis=0)[2] - mean
    smooth = 8 / (8 + np.sqrt(np.maximum(variance, 0)))
    yield "dark", contrast*smooth, {}

    # Each half-ring samples eight sectors. Require support in at least
    # seven. A rim must stand above/below both flanks. A step must exceed
    # contrasts measured on either side, scaled to the same radial span.
    flank = np.maximum(abs(inner-_ring(a, x, y, 3)), abs(outer-_ring(a, x, y, 13)))
    for sign in (1, -1):
        for kind, response in (
                ("rim", np.minimum(sign*(mid-inner), sign*(mid-outer))),
                ("edge", sign*(inner-outer) - 3*flank)):
            for start in range(0, 16, 4):
                part = response[(np.arange(8)+start) % 16]
                yield "arc", np.partition(part, 1, axis=0)[1], dict(
                    kind=kind, sign=sign, start_deg=start*22.5)

    # A line arm must have contrast of the same sign against both lateral
    # flanks at three distances and reach the common centre. Use only the
    # weaker of the two arms. Opposite directions (straight lines) excluded.
    arms = [None, None]
    for distance in (3, 5, RADIUS):
        axial = mid if distance == RADIUS else inner if distance == 5 else _ring(a, x, y, 3)
        left = _ring(a, x, y, distance, -2)
        right = _ring(a, x, y, distance, 2)
        for k, sign in enumerate((1, -1)):
            value = np.minimum(sign*(axial-left), sign*(axial-right))
            if arms[k] is None:
                arms[k] = np.minimum(value, sign*(a[y, x] - .5*(left+right)))
            else:
                np.minimum(arms[k], value, out=arms[k])
    for arm, sign in zip(arms, (1, -1)):
        for turn in range(2, 7):
            for start in range(16):
                yield "junction", np.minimum(arm[start], arm[(start+turn) % 16]), dict(
                    sign=sign, start_deg=start*22.5, opening_deg=turn*22.5)


def _score(d):
    d = max(0., float(d))
    return round(d/(d+20), 6)


def _fixed(data, centres, shifts, poses):
    """The selected pose is never re-optimised on a comparison grid."""
    a, valid = data
    x, y = (centres[:, None, :] + shifts).reshape(-1, 2).T
    keep = ((x >= BORDER) & (x < a.shape[1]-BORDER) &
            (y >= BORDER) & (y < a.shape[0]-BORDER))
    indices = np.flatnonzero(keep)
    indices = indices[valid[y[indices], x[indices]]]
    if not len(indices):
        return {}
    measured = {}
    for family, values, pose in _responses(a, x[indices], y[indices]):
        if family not in poses:
            continue
        i, params = poses[family]
        if pose == params:
            measured[family] = [_score(d) for d in values[indices // len(shifts) == i]]
    return measured


def scan(grid, other=None):
    """One best positive response per family. No response -> best=None.

    tested counts valid centre/scale pairs, not all orientation hypotheses.
    x and y are zero-based pixel centres in the input grid. Positive sign
    means bright ridge, bright interior or bright arms. Local controls shift
    each pose by two radii along the axes and diagonals, without wrapping.
    """
    z = _check(grid)
    if other is not None:
        other = _check(other)
        if other.shape != z.shape:
            raise ValueError("The opposite view must have the same registered shape")
    tested, winners = 0, {}
    grids = {}
    for factor in FACTORS:
        if min(z.shape) < (2*BORDER+1)*factor:
            continue
        a, valid = grids[factor] = _reduce(z, factor)
        y, x = np.where(valid[BORDER:-BORDER:STEP, BORDER:-BORDER:STEP])
        if not len(x):
            continue
        x, y = x*STEP+BORDER, y*STEP+BORDER
        tested += len(x)
        for family, response, params in _responses(a, x, y):
            i = int(response.argmax())
            d = float(response[i])
            if d > max(1e-4, winners.get(family, (0,))[0]):
                winners[family] = d, factor, int(x[i]), int(y[i]), params

    result = {family: dict(tested=tested, best=None) for family in FAMILIES}
    for factor in sorted({p[1] for p in winners.values()}):
        group = [(k, p) for k, p in winners.items() if p[1] == factor]
        centres = np.array([p[2:4] for _, p in group], dtype=int)
        shifts = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j])
        poses = {name: (i, p[-1]) for i, (name, p) in enumerate(group)}
        local = _fixed(grids[factor], centres, shifts*2*RADIUS, poses)
        reverse = {}
        if other is not None:
            reverse = _fixed(_reduce(other, factor), centres, [(0, 0)], poses)
        for family, (d, _, x, y, params) in group:
            controls_here = local.get(family, [])
            result[family]["best"] = dict(
                x=(x+.5)*factor-.5, y=(y+.5)*factor-.5, radius_px=RADIUS*factor,
                score=_score(d), opposite=next(iter(reverse.get(family, [])), None),
                controls=len(controls_here), control_max=max(controls_here, default=None), **params)
    return result
