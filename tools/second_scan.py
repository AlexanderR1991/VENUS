"""Exploratory extension of the unchanged historical FMAP direction test."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from tools import survey_directions as base
from tools.direction_details import board, detail
from tools.edge_trial import load_strip
from tools.survey_grid import LOOKS, ROOT, read
from tools.survey_measure import location
from tools.visual_features import descriptor

N = base.N


def width(w):
    return 1536 if abs(w-1536) <= 1 else w


def grids(record):
    result = {}
    for look, sha in record['sha256'].items():
        if sha is None:
            continue
        raw = load_strip(location(record['id'], look), dict(window=record['window'], sha256=sha))
        if record['views'][look] is not None:
            result[look] = base._resize(raw, width(record['shape'][1]))
    return result


def offsets(n, active):
    """Fixed half-stride plus both edges of the usable extent, without padding."""
    if n < N:
        return []
    starts = set(range(0, n-N+1, N//2)) | {n-N}
    indices = np.flatnonzero(active)
    if indices.size and indices[-1]-indices[0]+1 >= N:
        starts.update((int(indices[0]), int(indices[-1])+1-N))
    return sorted(starts)


def windows(grid):
    h, w = grid.shape
    xs = offsets(w, grid.any(axis=0))
    ys = offsets(h, grid.any(axis=1))
    for y in ys:
        # A strip can end at a different column on different rows.
        valid = grid[y:y+N].all(axis=0)
        edges = np.diff(np.r_[False, valid, False].astype(int))
        extra = {s for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1))
                 if b-a >= N for s in (int(a), int(b)-N)}
        for x in sorted(set(xs) | extra):
            yield x, y


def candidate(field):
    """Exclude disallowed bins *before* ranking. Keep both filter and 9/9 gates."""
    c = base._coeff(field, base.OFFSETS)
    scores = np.where(base._passes(c), np.minimum(c[1], c[3])-np.maximum(c[0], c[2]), -1.)
    scores[:, [0, -1]] = -1.
    scores[abs((base.ANGLES+45) % 90 - 45) <= 6] = -1.
    winners = []
    for _ in range(2):
        i, j = np.unravel_index(scores.argmax(), scores.shape)
        if scores[i, j] <= 0:
            return None
        angle = int(base.ANGLES[i])
        winners.append((angle, int(base.STEPS[j]), round(float(scores[i, j]), 4)))
        scores[abs((base.ANGLES-angle+90) % 180-90) < 35] = -1.
    shifts = np.stack([base.OFFSETS[:, :, a//3, d-20] for a, d, _ in winners], axis=-1)
    if not base._passes(base._coeff(field, shifts, True)).all():
        return None
    # Short-circuit only when 9/9 has become impossible.
    for y in (0, 32, 64):
        for x in (0, 32, 64):
            sample = field[y:y+base.SUB, x:x+base.SUB]
            if not base._passes(base._coeff(sample, shifts).round(4)).all():
                return None
    return dict(angles=[a for a, _, _ in winners], km=[round(d*.075, 3) for _, d, _ in winners],
                score=min(s for _, _, s in winners), joint=9)


def describe(field):
    return descriptor(field.astype(np.float32))


@lru_cache(maxsize=1)
def reference():
    """Frozen 7 x 8 original fields. Exclude the current region before ranking."""
    ids, values = [], []
    for site in read(ROOT/'atlas/registered.json'):
        tile = site['tile']
        raw = load_strip(ROOT/'atlas/tiles'/(tile['stem']+'.png'), tile)
        grid = base._resize(raw, 1536)
        for y in (0, N):
            for x in range(0, 1536, N):
                ids.append(site['id'])
                values.append(describe(grid[y:y+N, x:x+N]))
    a = np.array(values)
    scale = a.std(axis=0)
    scale[scale < 1e-6] = np.inf
    return np.array(ids), a/scale, scale


def part(grid, x, y):
    if grid is not None:
        p = grid[y:y+N, x:x+N]
        if p.shape == (N, N) and base._valid(p):
            return p
    return None


def inspect_view(key, grid, other, previous):
    ids, bank, scale = reference()
    controls = bank[ids != key]
    old = {a['field']: a for a in previous['hits']}
    counts = dict(tested=0, valid=0, originalValid=0)
    unusual, hits = None, []
    for x, y in windows(grid):
        counts['tested'] += 1
        field = part(grid, x, y)
        if field is None:
            continue
        counts['valid'] += 1
        original = x % N == 0 and y % N == 0
        counts['originalValid'] += int(original)
        distances = np.linalg.norm(controls-describe(field)/scale, axis=1)
        distance = round(float(np.partition(distances, 4)[4]), 5)
        if unusual is None or distance > unusual['distance']:
            unusual = dict(x=x, y=y, kind='unusual', distance=distance)
        hit = candidate(field)
        if hit is None:
            continue
        reverse = part(other, x, y)
        opposite = base.fixed(reverse, hit) if reverse is not None else None
        label = chr(65+y//N)+str(1+x//N)
        kind = 'recovered' if original else 'offset'
        if original and label in old:
            archived = old.pop(label)
            if any(archived[k] != v for k, v in {**hit, 'opposite': opposite}.items()):
                raise ValueError(f'Original measurement changed: {key} {label}')
            kind = 'baseline'
        hits.append(dict(x=x, y=y, kind=kind, **hit, opposite=opposite))
    if old or counts['originalValid'] != previous['valid']:
        raise ValueError(f'Historical grid coverage changed: {key}')
    if unusual is not None:
        hits.append(unusual)
    for hit in hits:
        x, y = hit['x'], hit['y']
        hit['detail'] = detail(part(grid, x, y), part(other, x, y))
    return dict(**counts, items=hits)


def measure(record):
    cv.setNumThreads(1)
    data = grids(record)
    views = {}
    for i, look in enumerate(LOOKS):
        if look in data:
            views[look] = inspect_view(record['id'], data[look], data.get(LOOKS[1-i]),
                                       record['views'][look]['directions'])
    return dict(id=record['id'], views=views)


def render(record, result, folder):
    data = grids(record)
    folder.mkdir(parents=True, exist_ok=True)
    for i, look in enumerate(LOOKS):
        if look not in data:
            continue
        for item in result['views'][look]['items']:
            x, y = item['x'], item['y']
            own, other = part(data[look], x, y), part(data.get(LOOKS[1-i]), x, y)
            if detail(own, other) != item['detail']:
                raise ValueError('Different input or detail measurement')
            path = folder / f"{record['id']}-{look}-{item['kind']}-{x}-{y}.png"
            board(own, other, item['detail']).save(path)
