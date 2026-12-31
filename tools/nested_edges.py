"""Nested edge directions on metric FMAP windows, after blind reading only."""
import argparse
from itertools import combinations, product
import json
import math

import cv2 as cv
import numpy as np
from scipy.spatial import cKDTree

from tools.survey_grid import LOOKS, ROOT, digest, identity, read
from tools.visual_sheets import grid

SIN, COS = math.sin(math.radians(9)), math.cos(math.radians(9))
MIN_SUPPORT = .60
LIMIT = 5


def segments(image):
    """Use actual endpoints. No gap filling or extrapolation."""
    smooth = cv.GaussianBlur(np.nan_to_num(image), (5, 5), 1.1)
    raw = cv.createLineSegmentDetector(cv.LSD_REFINE_STD).detect(
        np.clip(smooth, 0, 255).astype('uint8'))[0]
    if raw is None:
        return np.empty((0, 2, 2))
    lines = raw.reshape(-1, 2, 2).astype(float)
    lengths = np.linalg.norm(lines[:, 1] - lines[:, 0], axis=1)
    return lines[(lengths >= 12) & (lengths <= 512)]


def frames(lines, lengths, axes):
    """A spine and two arms facing the same way, with two bounded corner gaps."""
    ends = cKDTree(lines.reshape(-1, 2))
    for i in np.flatnonzero((lengths >= 42) & (lengths <= 320)):
        h, axis = lengths[i], axes[i]
        tolerance = min(12., max(5., .12*h))
        neighbours = ends.query_ball_point(lines[i], tolerance, return_sorted=True)
        arms = [[], []]
        for side, near in enumerate(neighbours):
            for k in near:
                j, rev = divmod(k, 2)
                if .32*h <= lengths[j] <= 1.6*h and abs(axes[j] @ axis) <= SIN:
                    arms[side].append((j, axes[j] * (1-2*rev)))
        for (j, a), (k, b) in product(*arms):
            if j != k and a @ b >= COS:
                u = np.array([-axis[1], axis[0]])
                if u @ a < 0:
                    u = -u
                # A search extent, never an inferred fourth edge.
                size = np.array([max(lengths[j], lengths[k]), h])
                yield (int(i), j, k), np.column_stack((u, axis)), size


def neighbours(inner, lines):
    """Index lines meeting the tips of each inner segment, once per frame."""
    nearby = cKDTree(lines[inner].reshape(-1, 2))
    hits = nearby.query_ball_point(lines[inner], 5., return_sorted=True)
    return {i: {inner[k//2] for tip in group for k in tip} for i, group in zip(inner, hits)}


def proposals(lines):
    if len(lines) < 5:
        return
    delta = lines[:, 1] - lines[:, 0]
    lengths = np.linalg.norm(delta, axis=1)
    axes = delta / lengths[:, None]
    centres = cKDTree(lines.mean(axis=1))
    for outer, basis, size in frames(lines, lengths, axes):
        origin = lines[outer[0], 0]
        centre = origin + basis @ (size/2)
        near = centres.query_ball_point(centre, np.linalg.norm(size)/2, return_sorted=True)
        # Both endpoints inside. A ridge crossing the frame cannot be an inner edge.
        xy = (lines[near] - origin) @ basis
        margin = max(6., .09*min(size))
        inside = ((xy >= margin) & (xy <= size-margin)).all(axis=(1, 2))
        inner = [int(j) for j in np.asarray(near, dtype=int)[inside]
                 if j not in outer and np.max(np.abs(axes[j] @ basis)) >= COS]
        if len(inner) < 2:
            continue
        adjacent = neighbours(inner, lines)
        for a, b in combinations(inner, 2):
            if abs(axes[a] @ axes[b]) < COS:
                continue
            along = int(np.argmax(np.abs(axes[a] @ basis)))
            short, long = sorted((lengths[a], lengths[b]))
            if short < .10*size[along] or not .14*size[along] <= long <= .64*size[along]:
                continue
            p, q = (lines[[a, b]] - origin) @ basis
            lo = max(p[:, along].min(), q[:, along].min())
            hi = min(p[:, along].max(), q[:, along].max())
            if hi-lo < .4*min(lengths[a], lengths[b]):
                continue
            separation = abs((p-q).mean(axis=0)[1-along])
            if not max(9., .12*size[1-along]) <= separation <= .60*size[1-along]:
                continue
            # A weak crossbar must never hide an otherwise supported pair.
            pair = outer + (a, b)
            yield centre, size, lines[list(pair)]
            for j in sorted(adjacent[a] & adjacent[b]):
                if max(abs(axes[a] @ axes[j]), abs(axes[b] @ axes[j])) > SIN:
                    continue
                ends = lines[j]
                close_a = np.linalg.norm(lines[a, :, None] - ends, axis=2).min(axis=0) <= 5
                close_b = np.linalg.norm(lines[b, :, None] - ends, axis=2).min(axis=0) <= 5
                if any(close_a & close_b[::-1]):
                    yield centre, size, lines[list(pair + (j,))]


def angles(edges):
    """Undirected orientation clockwise from image +x. Collapse quarter-turns only for alignment."""
    delta = edges[:, 1] - edges[:, 0]
    degrees = np.rad2deg(np.arctan2(delta[:, 1], delta[:, 0])) % 180
    relative = abs((degrees[3:] - degrees[0] + 45) % 90 - 45)
    return dict(angleDeg=(degrees.round(2) % 180).tolist(), innerDeviationDeg=relative.round(2).tolist())


def samples(lines):
    tangent = lines[:, 1] - lines[:, 0]
    lengths = np.linalg.norm(tangent, axis=1)
    unit = tangent / lengths[:, None]
    n = max(12, math.ceil(lengths.max()/2))
    points = lines[:, :1] + tangent[:, None]*np.linspace(.08, .92, n)[None, :, None]
    across = unit[:, ::-1] * [-1., 1.]
    return np.stack((points + 2.5*across[:, None], points - 2.5*across[:, None])).astype('f')


def support(image, taps, bounds, offset=(0, 0)):
    """Each edge needs consistent polarity along its length. Reversal is allowed."""
    if image is None:
        return None
    dx, dy = offset
    x0, y0, x1, y1 = bounds + [dx, dy, dx, dy]
    h, w = image.shape
    if x0 < 0 or y0 < 0 or x1 > w or y1 > h or not np.isfinite(image[y0:y1, x0:x1]).all():
        return None
    coords = taps.reshape(-1, taps.shape[2], 2) + np.array(offset, 'f')
    first, second = np.split(cv.remap(image, coords, None, cv.INTER_LINEAR), 2)
    diff = first - second
    return np.maximum((diff >= 8).mean(axis=1), (diff <= -8).mean(axis=1))


def scan(data, opposite=None):
    """Select by the first look alone. Never refit for a shifted or opposite test."""
    if opposite is not None and opposite.shape != data.shape:
        raise ValueError('Mismatched reverse extent')
    data = np.asarray(data, dtype='f')
    opposite = None if opposite is None else np.asarray(opposite, dtype='f')
    lines = segments(data)
    ranked = []
    tested = 0
    for centre, size, edges in proposals(lines):
        tested += 1
        bounds = np.r_[np.floor(edges.min(axis=(0, 1)))-5,
                       np.ceil(edges.max(axis=(0, 1)))+6].astype(int)
        scores = support(data, samples(edges), bounds)
        if scores is None or min(scores) < MIN_SUPPORT:
            continue
        rank = (len(edges), min(scores), scores.mean(), min(size))
        ranked.append((rank, centre, size, bounds, edges, scores))
    kept, hits = [], []
    for _, centre, size, bounds, edges, scores in sorted(ranked, key=lambda x: x[0], reverse=True):
        if any(np.linalg.norm(centre-c) < .35*min(min(size), s) for c, s in kept):
            continue
        kept.append((centre, min(size)))
        taps = samples(edges)
        step = int(max(bounds[2:] - bounds[:2]))
        controls = []
        for offset in ((step, 0), (-step, 0), (0, step), (0, -step)):
            other = support(data, taps, bounds, offset)
            weakest = None if other is None else round(float(min(other)), 3)
            controls.append(dict(offset=list(offset), weakest=weakest))
        reverse = support(opposite, taps, bounds)
        hits.append(dict(**angles(edges), kind='innerU' if len(edges) == 6 else 'parallelOnly',
                         centre=centre.round(2).tolist(), size=size.round(2).tolist(),
                         segments=edges.round(3).tolist(), support=scores.round(3).tolist(),
                         controls=controls, opposite=None if reverse is None else reverse.round(3).tolist()))
        if len(hits) == LIMIT:
            break
    return dict(lines=len(lines), tested=tested, supported=len(ranked), candidates=hits)


def method():
    modules = ['tools/nested_edges.py', 'tools/visual_sheets.py', 'tools/pyramids.py',
               'tools/edge_trial.py', 'requirements.txt', 'requirements-scan.txt']
    return dict(schema='venus-nested-edges-v1', inputs={
        p: digest((ROOT/p).read_bytes().replace(b'\r\n', b'\n')) for p in modules})


def report(batch, pilot=False):
    """Call only after a frozen reading or validation of a sealed review."""
    if identity(batch['records']) != batch['payload_sha256']:
        raise ValueError('Changed measurement source')
    spec = method()
    registered = {s['id'] for s in read(ROOT/'atlas/registered.json')} if pilot else None
    views = []
    cv.setNumThreads(1)
    for row in batch['records']:
        if pilot and row['id'] not in registered:
            continue
        grids = {k: grid(row, k) for k in LOOKS if row['views'][k] is not None}
        for look, z in grids.items():
            if list(z.shape) != row['shape'] or int(np.isfinite(z).sum()) != row['views'][look]['valid']:
                raise ValueError('Different extent or coverage')
        for look, other in (LOOKS, LOOKS[::-1]):
            if look not in grids or (pilot and look != 'Left'):
                continue
            views.append(dict(id=row['id'], look=look, sha256=row['sha256'][look],
                              otherSha256=row['sha256'][other], **scan(grids[look], grids.get(other))))
    if pilot and (batch['job'] != 'legacy' or {v['id'] for v in views} != registered):
        raise ValueError('Incomplete registered panel')
    if method() != spec:
        raise ValueError('Method changed during scan')
    return dict(job=batch['job'], pilot=pilot, source=batch['payload_sha256'], method=spec,
                addedAreaKm2=0, views=views, digest=identity(views))


def replay(job, pilot=False):
    """Read only sealed batches from local rasters. Never download or modify records."""
    from tools import survey, survey_review as review, visual_review as visual
    rows = survey.batches(survey.products()[0])[job]
    numeric = review.method()
    batch = read(review.path_for(job, numeric))
    review.validate(batch, job, rows, numeric)
    spec = visual.method()
    visual.validate(read(visual.path(job, spec)), rows, batch, spec)
    return report(batch, pilot)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--pilot', action='store_true', help='Seven registered Left views, offline')
    source.add_argument('--id', help='Sealed survey with local FMAP rasters')
    args = parser.parse_args()
    print(json.dumps(replay(args.id or 'legacy', args.pilot), indent=2, allow_nan=False))
