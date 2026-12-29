"""Directional autocorrelation, reproducing patterns.py and stability.py on raw FMAP.

Nine overlapping tests describe sensitivity to the crop, not independent samples.
The reported x/y locate the full field, not an intersection or a terrain feature.
"""
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.fft import dctn, idctn, irfftn, next_fast_len, rfftn
from scipy.ndimage import map_coordinates

N, SUB, MAX_LAG = 384, 320, 160
ANGLES = np.arange(0, 180, 3)
STEPS = np.arange(20, 81)
_a, _d = np.meshgrid(np.deg2rad(ANGLES), STEPS, indexing='ij')
OFFSETS = np.stack([np.stack([f*z for f in (.5, 1, 1.5, 2)])
                    for z in (-_d*np.cos(_a), _d*np.sin(_a))])


@lru_cache(maxsize=4)
def _band(n, alternate):
    # Half-sample reflection (ndimage's default). DCT-II diagonalizes the two
    # separable, finite Gaussian blurs with exactly this boundary convention.
    def response(sigma):
        x = np.arange(-4*sigma, 4*sigma+1)
        k = np.exp(-.5*(x/sigma)**2)
        v = (np.cos(np.pi/n*np.outer(np.arange(n), x)) * (k/k.sum())).sum(1)
        return np.outer(v, v)
    low, high = (3, 18) if alternate else (2, 24)
    return response(low) - response(high)


def _coeff(field, offsets, alternate=False):
    """Sample the linear autocorrelation with a different energy per overlap."""
    n = len(field)
    z = idctn(dctn(field)*_band(n, alternate))
    z -= z.mean()
    # Zero padding through the largest sampled displacement prevents wraparound.
    m = next_fast_len(n + MAX_LAG, real=True)
    spec = rfftn(z, s=(m, m))
    corr = irfftn(spec.real**2 + spec.imag**2, s=(m, m))
    # Integral images replace the two convolutions with an all-ones window.
    acc = np.pad((z*z).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    def samples(y, x):
        def energy(i, j):
            a, b = np.maximum(0, i), np.maximum(0, j)
            c, d = np.minimum(n, n+i), np.minimum(n, n+j)
            return acc[c, d]-acc[c, b]-acc[a, d]+acc[a, b]
        return corr[y, x] / np.sqrt(np.maximum(energy(y, x)*energy(-y, -x), 1e-10))
    if offsets is OFFSETS:
        axis = np.arange(-MAX_LAG, MAX_LAG+1)
        return map_coordinates(samples(axis[:, None], axis), offsets+MAX_LAG, order=1)
    # Just eight lags for a fixed pair. Normalize before bilinear interpolation.
    y, x = np.floor(offsets).astype(int)
    a, b = offsets - [y, x]
    return ((1-a)*((1-b)*samples(y, x) + b*samples(y, x+1)) +
            a*((1-b)*samples(y+1, x) + b*samples(y+1, x+1)))


def _passes(c):
    return (c[0] < 0) & (c[1] > 0) & (c[2] < 0) & (c[3] > 0)


def _joint(field, shifts):
    return sum(bool(_passes(_coeff(field[y:y+SUB, x:x+SUB], shifts).round(4)).all())
               for y in (0, 32, 64) for x in (0, 32, 64))


def pair(field):
    """Return all eligible pairs, even if fewer than nine subfields agree."""
    c = _coeff(field, OFFSETS)
    scores = np.where(_passes(c), np.minimum(c[1], c[3])-np.maximum(c[0], c[2]), -1.)
    winners = []
    for _ in range(2):
        i, j = np.unravel_index(scores.argmax(), scores.shape)
        angle, step = int(ANGLES[i]), int(STEPS[j])
        if scores[i, j] <= 0 or step in (20, 80) or abs((angle+45) % 90 - 45) <= 6:
            return None
        winners.append((angle, step, round(float(scores[i, j]), 4)))
        scores[abs((ANGLES-angle+90) % 180-90) < 35] = -1.
    shifts = np.stack([OFFSETS[:, :, a//3, d-20] for a, d, _ in winners], axis=-1)
    if not _passes(_coeff(field, shifts, True)).all():
        return None
    return dict(angles=[a for a, _, _ in winners], km=[round(d*.075, 3) for _, d, _ in winners],
                score=min(s for _, _, s in winners), joint=_joint(field, shifts))


def fixed(field, hit):
    """No maximum search in this view. Match the rounding in correlate.check."""
    shifts = np.stack([OFFSETS[:, :, a//3, round(km/.075)-20]
                       for a, km in zip(hit['angles'], hit['km'], strict=True)], axis=-1)
    return dict(joint=_joint(field, shifts),
                full=bool(_passes(_coeff(field, shifts).round(4)).all()),
                alternate=bool(_passes(_coeff(field, shifts, True)).all()))


def _resize(raw, width):
    # Match the historical BOX image and the separate nearest-cell zero veto.
    im = Image.fromarray(raw)
    size = (width, len(raw))
    result = np.array(im.resize(size, Image.Resampling.BOX), dtype=float)
    result[np.asarray(im.resize(size, Image.Resampling.NEAREST)) == 0] = 0
    return result


def _valid(field):
    return field.all() and field.std() >= 1


def scan(raw, other, shape):
    """Scan only the first uint8 look. shape is the corrected [height, width]."""
    raw = np.asarray(raw)
    if raw.ndim != 2 or raw.dtype != np.uint8:
        raise ValueError('Expected an unprojected 2D uint8 FMAP raster')
    if other is not None:
        other = np.asarray(other)
        if other.shape != raw.shape or other.dtype != raw.dtype:
            raise ValueError('Expected a registered opposite view')
    h, w = shape
    if (h != len(raw) or not isinstance(w, (int, np.integer)) or w < 0 or
            w > raw.shape[1] or isinstance(w, bool)):
        raise ValueError('Invalid corrected dimensions')
    # Historical 4-column scenes were all mapped to 1536 even when the
    # longitude correction rounds to 1535 or 1537 in the newer products.
    width = 1536 if abs(w-1536) <= 1 else int(w)
    result = dict(fields=int(h//N*(width//N)), valid=0, eligible=0, hits=[])
    if not result['fields'] or not raw.any():
        return result
    grid, reverse = _resize(raw, width), None
    for y in range(0, h-N+1, N):
        for x in range(0, width-N+1, N):
            region = np.s_[y:y+N, x:x+N]
            if not _valid(grid[region]):
                continue
            result['valid'] += 1
            hit = pair(grid[region])
            if not hit:
                continue
            result['eligible'] += 1
            if hit['joint'] != 9:
                continue
            opposite = None
            if other is not None:
                if reverse is None:
                    reverse = _resize(other, width)
                if _valid(reverse[region]):
                    opposite = fixed(reverse[region], hit)
            result['hits'].append(dict(x=float((x+N/2)*w/width-.5), y=y+N/2-.5,
                                       field=chr(65+y//N)+str(1+x//N), **hit, opposite=opposite))
    return result
