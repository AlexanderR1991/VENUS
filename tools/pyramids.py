"""Streaming square-pyramid hypotheses. A radar hit is never a height measurement."""
from collections import Counter, defaultdict
from functools import lru_cache
import math

import cv2 as cv
import numpy as np


def levels(max_side):
    if not 20 <= max_side <= 1024:
        raise ValueError("max_side must be in [20, 1024] pixels")
    step = 1
    while step * 20 <= max_side:
        yield step
        step *= 2


def square_pixels(dn, width):
    """Average DN to local metric spacing. Any contribution from a hole vetoes a pixel."""
    size = (width, dn.shape[0])
    void = cv.resize((dn == 0).astype('f'), size, interpolation=cv.INTER_AREA) > 0
    data = cv.resize(dn.astype('f'), size, interpolation=cv.INTER_AREA)
    data[void] = np.nan
    return data


def prepare(grid):
    ok = np.isfinite(grid)
    integral = cv.integral((~ok).astype('uint8'), sdepth=cv.CV_32S)
    return np.where(ok, grid, 0).astype('f'), integral


def complete(mask, x, y, radius):
    left, top = math.floor(x-radius), math.floor(y-radius)
    right, bottom = math.ceil(x+radius)+1, math.ceil(y+radius)+1
    if left < 0 or top < 0 or right >= mask.shape[1] or bottom >= mask.shape[0]:
        return False
    return (mask[bottom, right] - mask[bottom, left]
            - mask[top, right] + mask[top, left]) == 0


# SAR: closed contour followed by fixed-location edge and facet checks. Face
# brightness can invert or change under another look. No height is inferred.
V, U = np.mgrid[-1.3:1.3:53j, -1.3:1.3:53j].astype('f')
FACES = [(v > np.abs(u)+.08) & (v < .85)
         for u, v in ((U,V), (V,-U), (-U,-V), (-V,U))]
INTERIOR = np.logical_or.reduce(FACES)


def face_score(image, mask, x, y, side, angle):
    if not complete(mask, x, y, .93*side+2):
        return None
    t = math.radians(angle)
    c, s = math.cos(t)*side/2, math.sin(t)*side/2
    z = cv.remap(image, x+c*U-s*V, y+s*U+c*V, cv.INTER_LINEAR)
    # Average locally at the scale of the object before comparing faces.
    z = cv.GaussianBlur(z, (5,5), 1.15)
    inner = z[INTERIOR]
    variance = float(inner.var())
    if variance <= 1e-8:
        return 0.
    # Require approximately uniform faces with differences between neighbours.
    means = np.array([z[a].mean() for a in FACES])
    explained = float(means.var()) / variance
    contrast = np.sqrt(variance)
    if np.min(np.abs(means-np.roll(means, 1))) < .25*contrast:
        return 0.
    # Sample strips on either side of all four predicted edges.
    support = []
    for k in range(4):
        q = np.rot90(z, k)
        step = q[8:11, 12:41].mean(0)-q[1:4, 12:41].mean(0)
        support.append(max(np.mean(step > .27*contrast), np.mean(step < -.27*contrast)))
    return round(float(min(1., explained, min(support))), 5)


def outlines(a):
    smooth = cv.GaussianBlur(a, (5, 5), 1.15)
    # Fixed DN thresholds keep the same contour independent of the tile histogram.
    img = np.clip(smooth, 0, 255).astype('uint8')
    yield from quadrilaterals(cv.Canny(img, 32, 70, L2gradient=True))
    # Inner ridges can split a closed outline into triangles. Propose the
    # footprint from both signs of local contrast as an independent route.
    residual = smooth - cv.blur(smooth, (65, 65))
    local = cv.blur(abs(residual), (3,3))
    for threshold in (9, 21):
        yield from quadrilaterals((local > threshold).astype('uint8'))


def quadrilaterals(edge):
    edge = cv.morphologyEx(edge, cv.MORPH_CLOSE, np.ones((3, 3), 'uint8'))
    for contour in cv.findContours(edge, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)[0]:
        area = cv.contourArea(contour)
        if not 260 <= area <= 2200:
            continue
        perimeter = cv.arcLength(contour, True)
        if not 62 <= perimeter <= 225:
            continue
        quad = cv.approxPolyDP(contour, .044*perimeter, True)
        if len(quad) != 4 or not cv.isContourConvex(quad):
            continue
        (x, y), (w, h), angle = cv.minAreaRect(quad)
        if min(w, h) < .83*max(w, h) or not .8*w*h <= area <= 1.28*w*h:
            continue
        if cv.contourArea(quad) < .83*w*h:
            continue
        yield x, y, (w+h)/2, angle % 90


# DEM: project out constant and planar slopes from BOTH observations and
# templates. Compare on identical pixel support, allowing each model its own size.
# The field must include the foot and undisturbed surroundings. Otherwise a
# crop of the apex fits many base sizes exactly after the offset is removed.
PAD = 30
Y, X = np.mgrid[-PAD:PAD+1, -PAD:PAD+1].reshape(2, -1).astype('f')
DY, DX = Y.astype(int), X.astype(int)
PLANE = np.stack((np.ones_like(X), X, Y))
PLANE /= np.linalg.norm(PLANE, axis=1, keepdims=True)


def detrend(a):
    return a - (a @ PLANE.T) @ PLANE


@lru_cache(maxsize=1)
def bank():
    grids, params = [], []
    for r in range(10, 21):
        for deg in range(0, 90, 5):
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            dist = np.maximum(abs(c*X+s*Y), abs(c*Y-s*X))
            grids.append(np.maximum(0, 1-dist/r))
            params.append((2*r, deg))
    radial = np.hypot(X, Y)
    for r in np.arange(8, 25.1, .5):
        grids.append(np.maximum(0, 1-radial/r))
        grids.append(np.exp(-2*(radial/r)**2))
    b = detrend(np.array(grids, dtype='f'))
    norm = np.linalg.norm(b, axis=1)
    return (b/norm[:, None]).T.copy(), norm, params


def peaks(a, counts):
    # Propose compact local highs in compiled box/morphological filters.
    # Use relative relief so an arbitrary elevation datum has no effect.
    if min(a.shape) < 2*PAD+1:
        return
    a = a - a.mean()
    inner = cv.blur(a, (3, 3))
    mid = cv.blur(a, (33, 33))
    var = np.maximum(cv.blur(a*a, (33,33))-mid*mid, 0)
    high = (inner == cv.dilate(inner, np.ones((17,17), 'uint8')))
    high &= (inner-mid) > 1.6*np.sqrt(var) + 1e-5
    y, x = np.where(high[PAD:-PAD,PAD:-PAD])
    x, y = x+PAD, y+PAD
    keep = np.ones(len(x), bool)
    for dx, dy in ((10,0), (-10,0), (0,10), (0,-10)):
        keep &= (inner[y,x]-inner[y+dy,x+dx]) > .45*(inner[y,x]-mid[y,x])
    counts['highs'] += len(x)
    x, y = x[keep], y[keep]
    counts['fits'] += len(x)
    if not len(x):
        return
    models, norm, params = bank()
    for start in range(0, len(x), 256):
        cx, cy = x[start:start+256], y[start:start+256]
        patch = a[cy[:,None]+DY, cx[:,None]+DX]
        z = detrend(patch)
        strength = z @ models
        corr = np.maximum(0, strength) / np.maximum(np.linalg.norm(z, axis=1)[:,None], 1e-8)
        best = corr[:, :len(params)].argmax(axis=1)
        fit = np.minimum(corr[np.arange(len(cx)), best]**2, 1)
        alternative = np.minimum(corr[:, len(params):].max(axis=1)**2, 1)
        for i in np.flatnonzero((fit >= .90) & (fit-alternative >= .014)):
            side, angle = params[best[i]]
            yield (int(cx[i]), int(cy[i]), side, angle,
                   dict(score=round(float(fit[i]), 5),
                        round_r2=round(float(alternative[i]), 5),
                        relief=round(float(strength[i,best[i]]/norm[best[i]]), 5)))


def scan_tile(grid, kind, max_side, counts):
    a, mask = prepare(grid)
    for step in levels(max_side):
        if min(a.shape) < 20:
            break
        counts['level_px'] += a.size
        forms = ((x,y,d,t,None) for x,y,d,t in outlines(a)) if kind == 'radar' else peaks(a, counts)
        for x, y, d, angle, measures in forms:
            side = d*step
            if not 20 <= side <= max_side:
                continue
            x, y = (x+.5)*step-.5, (y+.5)*step-.5
            counts['proposals'] += 1
            if kind == 'radar':
                score = face_score(grid, mask, x, y, side, angle)
                if score is not None and score < .65:
                    continue
                if score is not None:
                    measures = dict(score=score)
            elif not complete(mask, x, y, (PAD+.5)*step):
                measures = None
            if measures is None:
                counts['masked_or_border'] += 1
                continue
            yield dict(x=x, y=y, side_px=side, deg=angle, **measures)
        h, w = a.shape
        if step*40 <= max_side:
            a = cv.resize(a[:h//2*2,:w//2*2], (w//2, h//2), interpolation=cv.INTER_AREA)


def suppress(rows, max_side):
    """Spatially indexed nonmaximum suppression, including across tile boundaries."""
    bins = defaultdict(list)
    kept = []
    for p in sorted(rows, key=lambda r: (-r['score'], r['y'], r['x'])):
        i, j = int(p['x']//max_side), int(p['y']//max_side)
        if any(math.hypot(p['x']-q['x'], p['y']-q['y']) < .36*max(p['side_px'],q['side_px'])
               for a in (i-1,i,i+1) for b in (j-1,j,j+1) for q in bins.get((a,b), ())):
            continue
        bins[i,j].append(p)
        kept.append(p)
    return kept


def scan(read, shape, kind, max_side=160, tile=2048):
    """read(x, y, width, height) returns a local metric array with NaN for voids."""
    if kind not in ('radar','dem'):
        raise ValueError('kind must be radar or dem')
    align = max(levels(max_side))
    if tile < 64 or tile % align:
        raise ValueError('tile must be >=64 and aligned with the largest scale')
    # Keep whole filter footprints and the same sampling phase across windows.
    halo = (PAD+2)*align if kind == 'dem' else math.ceil(max_side/align+36)*align
    h, w = shape
    if min(h,tile+2*halo)*min(w,tile+2*halo) > 24_000_000:
        raise ValueError('Reduce max_side or tile size to bound window memory')
    rows, counts = [], Counter()
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            l, t = max(0,x-halo), max(0,y-halo)
            r, b = min(x+tile+halo,w), min(y+tile+halo,h)
            grid = read(l,t,r-l,b-t)
            if grid.shape != (b-t,r-l):
                raise ValueError('invalid window dimensions')
            core = grid[y-t:y-t+min(tile,h-y), x-l:x-l+min(tile,w-x)]
            counts['tiles'] += 1
            counts['pixels'] += core.size
            counts['valid'] += int(np.isfinite(core).sum())
            if not np.isfinite(core).any():
                continue
            for hit in scan_tile(grid,kind,max_side,counts):
                # Quantize only floating-point roundoff from translated contours.
                hit['x'] = round(hit['x']+l, 3)
                hit['y'] = round(hit['y']+t, 3)
                hit['side_px'] = round(hit['side_px'], 3)
                hit['deg'] = round(hit['deg'], 3) % 90
                if x <= hit['x'] < x+tile and y <= hit['y'] < y+tile:
                    rows.append(hit)
    kept = suppress(rows, max_side)
    counts['before_nms'] = len(rows)
    counts['retained'] = len(kept)
    return kept, dict(counts)


def array_scan(array, kind, **kw):
    return scan(lambda x,y,w,h: array[y:y+h, x:x+w], array.shape, kind, **kw)
