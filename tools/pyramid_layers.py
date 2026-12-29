"""Complementary 2-D radar searches. Geometry only, no inference of height or origin."""
from collections import Counter
from itertools import islice

import cv2 as cv
import numpy as np

from tools.pyramids import FACES, INTERIOR, U, V, complete, levels, outlines, prepare, suppress

LIMIT = .65
MAX_SIDE = 160


def lobes(image, radius):
    """Two orthogonal angular filters steer a four-lobed pattern to any angle.

    Normalise projections by the local centred energy. The two basis functions
    change sign on rotation by 90 degrees, so no search over polarity is needed.
    """
    y, x = np.mgrid[-radius:radius+1, -radius:radius+1]
    rr = x*x + y*y
    disk = ((rr > 0) & (rr <= radius**2)).astype('f')

    def correlate(kernel):
        return cv.filter2D(image, -1, kernel.astype('f'))

    def project(component):
        k = component * disk / np.maximum(rr, 1)
        return correlate(k / np.linalg.norm(k))

    a, b = project(x*x-y*y), project(2*x*y)
    energy = cv.filter2D(image*image, -1, disk) - correlate(disk)**2 / disk.sum()
    # Ignore tiny variations even if they have the right angular profile.
    power = (a*a+b*b) / np.maximum(energy, 8**2 * disk.sum())
    peak = cv.dilate(power, np.ones((radius+2,)*2, 'uint8'))
    iy, ix = np.where((power >= .6**2) & (power == peak))
    angle = np.rad2deg(np.arctan2(b[iy, ix], a[iy, ix])) / 2 % 90
    return zip(ix.tolist(), iy.tolist(), angle.tolist())


def proposals(image, counts):
    """Contour or interior first. Both routes use the same final verifier."""
    for step in levels(MAX_SIDE):
        if min(image.shape) < 20:
            break
        for x, y, d, t in outlines(image):
            if 20 <= step*d <= MAX_SIDE:
                counts['contours'] += 1
                yield (x+.5)*step-.5, (y+.5)*step-.5, d*step, t, 'outline'
        h, w = image.shape
        image = cv.resize(image[:h//2*2, :w//2*2], (w//2, h//2), interpolation=cv.INTER_AREA)
        for radius, sides in [(5, (20, 23, 26)), (7, (29, 33, 37, 40))]:
            if step*sides[0] > MAX_SIDE:
                continue
            for x, y, t in lobes(image, radius):
                counts['centres'] += 1
                for d in sides:
                    if step*d <= MAX_SIDE:
                        yield (x+.5)*2*step-.5, (y+.5)*2*step-.5, d*step, t, 'interior'


def measure(data, poses):
    """Sample complete poses in batches. The unused border rows
    separate the 5x5 Gaussian supports even when multiple patches are stacked.
    """
    x, y, d, t = np.asarray(poses, dtype='f').T[:, :, None, None]
    c, s = np.cos(np.deg2rad(t))*d/2, np.sin(np.deg2rad(t))*d/2
    xs = (x+c*U-s*V).reshape(-1, U.shape[1])
    ys = (y+s*U+c*V).reshape(-1, U.shape[1])
    z = cv.remap(data, xs, ys, cv.INTER_LINEAR)
    z = cv.GaussianBlur(z, (5, 5), 1.15).reshape(-1, *U.shape)
    variance = z[:, INTERIOR].var(axis=1, dtype=np.float64)
    means = np.array([z[:, a].mean(axis=1, dtype=np.float64) for a in FACES])
    explained = np.minimum(1, means.var(axis=0)/np.maximum(variance, 1e-8))
    adjacent = abs(means-np.roll(means, 1, axis=0)).min(axis=0)
    floor = np.maximum(6, .27*np.sqrt(variance))[:, None]
    # Compare both sides of each shared diagonal away from the apex and corners.
    j = np.arange(6, 16)
    edges, seams = [], []
    for k in range(4):
        q = np.rot90(z, k, axes=(1, 2))
        step = q[:, 8:11, 12:41].mean(1) - q[:, 2:4, 12:41].mean(1)
        edges.append(np.maximum((step > floor).mean(1), (-step > floor).mean(1)))
        seam = q[:, 26+j+2, 26+j-2] - q[:, 26+j-2, 26+j+2]
        sign = np.sign(means[k]-means[k-1])[:, None]
        seams.append((seam*sign > floor).mean(1))
    edge, diagonal = np.min(edges, axis=0), np.min(seams, axis=0)
    score = np.minimum.reduce([explained, edge, diagonal, adjacent / 20])
    return np.array([score, explained, edge, diagonal, adjacent]).T


def metrics(values):
    return {k: round(float(v), 5) for k, v in zip(
        ('score', 'explained', 'edge_min', 'diagonal_min', 'adjacent_dn'), values)}


def verify(data, mask, x, y, side, deg):
    """Repeat the same test at a fixed location in another view."""
    if not complete(mask, x, y, .93*side+2):
        return None
    return metrics(measure(data, [(x, y, side, deg)])[0])


def pyramid_scan(grid, *, observe=None):
    """Optionally compare complete poses before thresholding and suppression."""
    data, mask = prepare(grid)
    counts = Counter(contours=0, centres=0, tested=0, masked_or_border=0)
    hits, best = [], None
    stream = proposals(data, counts)
    while batch := list(islice(stream, 128)):
        valid = [p for p in batch if complete(mask, p[0], p[1], .93*p[2]+2)]
        counts['masked_or_border'] += len(batch)-len(valid)
        counts['tested'] += len(valid)
        if not valid:
            continue
        scores = measure(data, [p[:4] for p in valid])
        if observe is not None:
            observe(valid, scores)
        for (x, y, d, t, path), values in zip(valid, scores):
            if values[0] < LIMIT and best and values[0] <= best['score']:
                continue
            row = dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                       deg=round(t, 3) % 90, via=path, **metrics(values))
            if row['score'] >= LIMIT:
                hits.append(row)
            else:
                best = row
    kept = suppress(hits, MAX_SIDE)
    return kept, dict(counts, before_nms=len(hits), retained=len(kept), best=best)


def ranked(pyramids, grids):
    """A stronger grid score can never displace a pyramid."""
    return [dict(row, tier=i, kind=kind)
            for i, (kind, rows) in enumerate([('pyramid', pyramids), ('grid', grids)], 1)
            for row in sorted(rows, key=lambda p: (-p['score'], p['y'], p['x']))]


def search(grid, *, observe=None):
    from tools.pyramid_grid import grid_scan
    if grid.ndim != 2 or not grid.size:
        raise ValueError('Expected a nonempty two-dimensional radar image')
    grid = np.asarray(grid, dtype='f')
    valid = np.isfinite(grid)
    if np.any(valid & ((grid < 0) | (grid > 255))):
        raise ValueError('Expected 8-bit intensities or missing values')
    pyramids, p = pyramid_scan(grid, observe=observe)
    grids, g = grid_scan(grid)
    return ranked(pyramids, grids), dict(pixels=grid.size, valid=int(valid.sum()),
                                        pyramid=p, grid=g)
