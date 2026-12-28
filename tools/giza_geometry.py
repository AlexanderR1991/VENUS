"""Predict a third square from two anchors in a metric SAR image.

All coordinates are pixel centres, complex x + i*y (east, south). The
imaginary axis therefore points down. No inference of height or origin.
"""
from dataclasses import dataclass
import math

import numpy as np
from scipy import ndimage as ndi

# AlexanderR1991/GIZA data/scales.v1.json, plateau (Petrie §§25,66,80,92).
# Rotate the entire layout, taking the historical survey axes as square axes.
AB = complex(-13165.8, 13931.6) / 9068.8
BC = complex(-9450.2, 15170.4) / 9068.8
B_RATIO = 8474.9 / 9068.8
C_RATIO = 4153.6 / 9068.8
SIZES = (48, 64, 88, 120, 160)
ANGLES = tuple(range(0, 90, 10))
LIMIT = .70
# Side normals, 13 positions along each edge, four cross-edge samples.
PROFILE = ((.5 + np.array([-.05, .05, -.15, .15]))
           + 1j * np.linspace(-.28, .28, 13)[:, None])
TAPS = np.array([1, 1j, -1, -1j])[:, None, None] * PROFILE
J, I = np.mgrid[-2:3, -2:3]
OFFSETS = .06 * (I + 1j*J).ravel()


@dataclass(frozen=True)
class Fit:
    a: complex
    b: complex
    a_score: float
    b_score: float
    nominal: int

    @property
    def axis(self):
        return (self.b - self.a) / AB

    @property
    def c(self):
        return self.b + self.axis * BC

    @property
    def mirror(self):
        return self.b + (self.b - self.a) * (BC / AB).conjugate()

    @property
    def value(self):
        return min(self.a_score, self.b_score)


class Raster:
    """Integral mask for complete footprints, including interpolation halos."""

    def __init__(self, grid):
        if grid.ndim != 2:
            raise ValueError('expected a two-dimensional array')
        bad = ~np.isfinite(grid)
        self.dn = np.where(bad, 0, grid).astype(np.float32)
        self.mask = np.pad(bad.cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def valid(self, p, side):
        # Taps reach < .708 L. Gaussian radius <= .06 nominal L, plus
        # bilinear interpolation. Fits are within 8.1% of the nominal side.
        r = .85 * side
        h, w = self.dn.shape
        x0 = np.floor(p.real - r).astype(int)
        x1 = np.ceil(p.real + r).astype(int) + 1
        y0 = np.floor(p.imag - r).astype(int)
        y1 = np.ceil(p.imag + r).astype(int) + 1
        inside = (x0 >= 0) & (y0 >= 0) & (x1 <= w) & (y1 <= h)
        m = self.mask
        x0, x1 = x0.clip(0, w), x1.clip(0, w)
        y0, y1 = y0.clip(0, h), y1.clip(0, h)
        return inside & (m[y1, x1] - m[y1, x0] - m[y0, x1] + m[y0, x0] == 0)

    def smooth(self, nominal):
        return ndi.gaussian_filter(self.dn, .025 * nominal, radius=int(.06 * nominal))


def edge_values(image, centres, axes):
    """Minimum coherent edge contrast, invariant to reversal of each edge.

    A linear ramp cancels in the four-tap difference. The 10 DN regularizer
    prevents a tiny but uniform fluctuation from behaving like a strong edge.
    """
    pts = (np.asarray(centres)[..., None, None, None]
           + np.asarray(axes)[..., None, None, None] * TAPS)
    z = ndi.map_coordinates(image, (pts.imag, pts.real), order=1, prefilter=False)
    d = (3*(z[..., 0] - z[..., 1]) - (z[..., 2] - z[..., 3])) / 2
    sides = abs(d.mean(-1)) / np.sqrt((d*d).mean(-1) + 100)
    return sides.min(-1)


def proposals(raster, smooth, side, deg):
    """Cheap proposal stage. Rotate and decimate to 16 samples per side."""
    h, w = smooth.shape
    axis = np.exp(1j * np.deg2rad(deg)) * (side / 16)
    centre = ((w-1) + 1j*(h-1)) / 2
    ext = (w*abs(axis.real) + h*abs(axis.imag)
           + 1j*(h*abs(axis.real) + w*abs(axis.imag))) / abs(axis)**2
    nx, ny = math.ceil(ext.real), math.ceil(ext.imag)
    origin = centre - axis * ((nx-1) + 1j*(ny-1)) / 2
    grid = ndi.affine_transform(
        smooth, [[axis.real, axis.imag], [-axis.imag, axis.real]],
        offset=(origin.imag, origin.real), output_shape=(ny, nx),
        order=1, prefilter=False)
    # Opposite strips at distances 7 and 9 from each centre.
    strength = np.full_like(grid, np.inf)
    for k in (0, 1):
        a = ndi.uniform_filter1d(grid, 11, axis=1-k)
        for sign in (-1, 1):
            delta = np.roll(a, sign*7, axis=k) - np.roll(a, sign*9, axis=k)
            np.minimum(strength, abs(delta), out=strength)
    # Exclude padding before peak selection. Never use wrapped samples.
    yy, xx = np.nonzero(strength > 0)
    pts = origin + (xx + 1j*yy)*axis
    invalid = ~raster.valid(pts, side)
    strength[yy[invalid], xx[invalid]] = 0
    y, x = np.nonzero((strength == ndi.maximum_filter(strength, 9)) & (strength > 0))
    top = np.argsort(-strength[y, x], kind='stable')[:12]
    return origin + (x[top] + 1j*y[top])*axis


def anchor_pairs(raster, side, angles, peaks=None):
    """Lock A/B using no scores at C or its reflection. Search all turns."""
    ga = raster.smooth(side)
    gb = raster.smooth(side*B_RATIO)
    for deg in angles:
        centres = proposals(raster, ga, side, deg)
        if peaks is not None:
            peaks.extend((p, side, deg) for p in centres)
        if not len(centres):
            continue
        rotations = np.exp(1j * np.deg2rad(deg + np.arange(4)*90))
        shifts = side * (rotations[:, None] * AB + OFFSETS).ravel()
        a = np.repeat(centres, len(shifts))
        b = a + np.tile(shifts, len(centres))
        axis = (b-a) / AB
        length = abs(axis)
        c = b + axis*BC
        mirror = b + (b-a)*(BC/AB).conjugate()
        usable = (raster.valid(a, length) & raster.valid(b, length*B_RATIO)
                  & raster.valid(c, length*C_RATIO) & raster.valid(mirror, length*C_RATIO))
        if not usable.any():
            continue
        a, b, axis = a[usable], b[usable], axis[usable]
        sa = edge_values(ga, a, axis)
        sb = edge_values(gb, b, axis*B_RATIO)
        i = np.minimum(sa, sb).argmax()
        yield Fit(complex(a[i]), complex(b[i]), float(sa[i]), float(sb[i]), side), len(a)


def select(raster, sizes=SIZES, angles=ANGLES, peaks=None):
    best, count = None, 0
    for side in sizes:
        for pair, n in anchor_pairs(raster, side, angles, peaks):
            count += n
            if best is None or pair.value > best.value:
                best = pair
    return best, count


def measure(raster, pair):
    """Score only the locked geometry. Missing observations stay missing."""
    scores = []
    for pos, ratio in ((pair.a, 1.), (pair.b, B_RATIO),
                       (pair.c, C_RATIO), (pair.mirror, C_RATIO)):
        axis = pair.axis * ratio
        if not raster.valid(np.array(pos), abs(axis)):
            scores.append(None)
            continue
        image = raster.smooth(pair.nominal * ratio)
        scores.append(float(edge_values(image, pos, axis)))
    return scores


def verdict(scores):
    def passes(indices):
        vals = [scores[i] for i in indices]
        return None if None in vals else min(vals) >= LIMIT
    return dict(layout=passes((0, 1, 2)), reflected=passes((0, 1, 3)))

# Second, exploratory pass. Position and order are estimated solely from
# the two large anchors, before either small footprint is scored.
FINE = ((.5 + np.array([-.025, .025])) + 1j*np.linspace(-.38, .38, 17)[:, None])
FINE_TAPS = np.array([1, 1j, -1, -1j])[:, None, None] * FINE


def sharpness(image, centres, axes):
    pts = centres[:, None, None, None] + axes[:, None, None, None] * FINE_TAPS
    values = ndi.map_coordinates(image, (pts.imag, pts.real), order=1, prefilter=False)
    contrast = abs((values[..., 0] - values[..., 1]).mean(-1))
    return np.minimum(contrast, 90).mean(-1)


def refine(raster, pair):
    """Refine the two measured centres together. Never move C independently."""
    nominal = pair.nominal
    ga, gb = raster.smooth(nominal), raster.smooth(nominal*B_RATIO)
    best = None
    peak = -1.
    for a0, b0 in ((pair.a, pair.b), (pair.b, pair.a)):
        for step in (.045, .015, .005):
            shifts = nominal*step*(I + 1j*J).ravel()
            a = a0 + np.repeat(shifts, len(shifts))
            b = b0 + np.tile(shifts, len(shifts))
            axis = (b-a) / AB
            length = abs(axis)
            ok = ((abs(length/nominal-1) <= .081) & raster.valid(a, length)
                  & raster.valid(b, length*B_RATIO)
                  & raster.valid(b+axis*BC, length*C_RATIO)
                  & raster.valid(b+(b-a)*(BC/AB).conjugate(), length*C_RATIO))
            if not ok.any():
                break
            a, b, axis = a[ok], b[ok], axis[ok]
            values = sharpness(ga, a, axis) + sharpness(gb, b, axis*B_RATIO)
            i = values.argmax()
            a0, b0 = complex(a[i]), complex(b[i])
            if values[i] > peak:
                peak = values[i]
                best = Fit(a0, b0, float(edge_values(ga, a0, axis[i])),
                           float(edge_values(gb, b0, axis[i]*B_RATIO)), nominal)
    return best if best is not None else pair

# A second proposal route pairs observed local maxima on a finer size ladder.
# Angles are in image coordinates, modulo the four turns of a square.
INTERMEDIATE = (55, 75, 103, 139)


def peak_pairs(raster, peaks):
    for side in INTERMEDIATE:
        smooth = raster.smooth(side)
        for deg in ANGLES:
            peaks.extend((p, side, deg) for p in proposals(raster, smooth, side, deg))
    if not peaks:
        return
    points, widths, angles = (np.array(col) for col in zip(*peaks))
    # At most 9 x 9 x 12 proposals. Pair guards are evaluated before
    # sampling any edge. Length and direction come from the two centres.
    rows = []
    for p, width, angle in peaks:
        axes = (points-p)/AB
        sides = abs(axes)
        keep = (abs(sides/width-1) <= .12) & (abs(sides*B_RATIO/widths-1) <= .12)
        i = np.flatnonzero(keep)
        if not len(i):
            continue
        deg = np.angle(axes[i], deg=True)
        for j in i[(abs((deg-angle+45) % 90 - 45) <= 10)
                   & (abs((deg-angles[i]+45) % 90 - 45) <= 10)]:
            rows.append((p, points[j]))
    if not rows:
        return
    a, b = np.unique(np.array(rows), axis=0).T
    axis = (b-a)/AB
    length = abs(axis)
    usable = (raster.valid(a, length) & raster.valid(b, length*B_RATIO)
              & raster.valid(b+axis*BC, length*C_RATIO)
              & raster.valid(b+(b-a)*(BC/AB).conjugate(), length*C_RATIO))
    sizes = np.array(sorted(SIZES + INTERMEDIATE))
    delta = abs(length[:, None]/sizes - 1)
    closest = delta.argmin(1)
    for k, side in enumerate(sizes):
        sel = usable & (closest == k) & (delta[:, k] <= .081)
        if not sel.any():
            continue
        sa = edge_values(raster.smooth(side), a[sel], axis[sel])
        sb = edge_values(raster.smooth(side*B_RATIO), b[sel], axis[sel]*B_RATIO)
        i = np.minimum(sa, sb).argmax()
        yield Fit(complex(a[sel][i]), complex(b[sel][i]), float(sa[i]), float(sb[i]),
                  int(side)), int(sel.sum())


def solve(raster):
    """Report the original search alongside one exploratory A/B-only fit."""
    peaks = []
    pair, n = select(raster, peaks=peaks)
    extra = list(peak_pairs(raster, peaks))
    nearest = max((item[0] for item in extra), key=lambda p: p.value, default=None)
    revised = max((refine(raster, seed) for seed in (pair, nearest) if seed is not None),
                  key=lambda p: p.value, default=None)
    return pair, n, revised, sum(m for _, m in extra)
