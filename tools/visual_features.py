"""Descriptive texture, relief, coverage and spatial controls. No acceptance threshold."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from tools.survey_grid import ROOT, LOOKS, read
from tools.visual_sheets import grid


@lru_cache(maxsize=1)
def terrain():
    rgb = cv.imread(str(ROOT/'atlas/gtdr.png'), cv.IMREAD_COLOR).astype(np.int32)
    if rgb.shape != (1024, 2048, 3):
        raise ValueError('Different topography grid')
    return np.where(rgb[:, :, 0] == 0, -32768, rgb[:, :, 2]*256+rgb[:, :, 1]-4000)


def height(lat, lon):
    return terrain()[np.clip(np.floor(1024*(.5-lat/180)).astype(int), 0, 1023),
                     np.floor(2048*(1.5+lon/360)).astype(int) % 2048]


@lru_cache(maxsize=1)
def levels():
    return {str(s['gel']): s['level'] for s in read(ROOT/'research/water/scenarios.json')['scenarios']
            if s['gel'] in (100, 310, 500)}


def coverage(row, grids):
    h, w = row['shape']
    b = row['boundsDeg']
    union = np.zeros((h, w), bool)
    joint = np.ones_like(union) if len(grids) == 2 else np.zeros_like(union)
    for k, g in grids.items():
        if row['views'][k]['state'] != 'fixed_only':
            union |= np.isfinite(g)
        joint &= np.isfinite(g)
    if int(union.sum()) != row['validUnion']:
        raise ValueError('Different pixel union '+row['id'])
    if row['shared'] is None:
        joint[:] = False
    if int(joint.sum()) != (row['shared'] or 0):
        raise ValueError('Different shared pixels '+row['id'])
    lat = b['north']-(np.arange(h)+.5)/h*(b['north']-b['south'])
    lon = b['west']+(np.arange(w)+.5)/w*(b['east']-b['west'])
    alt = height(lat[:, None], lon[None, :])[union]
    mix = {k: int((alt >= z).sum()) for k, z in levels().items()}

    def mask(values):
        part = cv.resize(values.astype('f'), (24, 12), interpolation=cv.INTER_AREA)
        return ''.join('0' if v == 0 else '2' if v >= .999999 else '1' for v in part.ravel())
    return dict(valid=int(union.sum()), shared=int(joint.sum()), land=mix,
                unknown=int((alt == -32768).sum()), mask=mask(union), paired=mask(joint))


def descriptor(p):
    blur = cv.GaussianBlur(p, (9, 9), 1.8)
    gx, gy = (cv.Sobel(blur, cv.CV_32F, i, 1-i) for i in [1, 0])
    mag = cv.magnitude(gx, gy)
    edges = cv.Canny(np.clip(blur, 0, 255).astype('uint8'), 18, 38)
    # No truncation. A cap of 500 saturated every reference patch.
    corners = cv.goodFeaturesToTrack(blur, 0, .03, 9)
    bins = np.histogram(np.arctan2(gy, gx) % np.pi, 8, range=(0, np.pi), weights=mag)[0]
    return np.round([p.mean(), p.std(), blur.std(), mag.mean(), mag.std(),
                     np.mean(edges > 0), 0 if corners is None else len(corners),
                     *(bins / max(1., bins.sum()))], 5).tolist()


def fields(g):
    h, w = g.shape
    def offsets(n):
        return sorted(set(range(0, n-383, 384)) | {n-384}) if n >= 384 else []
    for y in offsets(h):
        for x in offsets(w):
            p = g[y:y+384, x:x+384]
            if np.isfinite(p).all():
                yield x, y, descriptor(p)

@lru_cache(maxsize=1)
def reference():
    from tools.survey_measure import atlas_paths
    # Tracked FMAP windows from the first review. No extra downloads.
    base = read(ROOT/'research/review/runs/legacy-3361b4008074b2fa.json')
    keys, values = [], []
    for r in base['records']:
        for k in LOOKS:
            if r['views'][k] and (r['id'], k) in atlas_paths():
                for x, y, v in fields(grid(r, k)):
                    keys.append((r['id'], k, x, y))
                    values.append(v)
    data = np.array(values)
    scale = data.std(axis=0)
    # A constant reference component carries no calibrated distance.
    scale[scale < 1e-6] = np.inf
    return keys, data/scale, scale, keys.index(('PIA00149', 'Left', 768, 0))


def texture(key, g):
    keys, bank, scale, a3 = reference()
    rare = match = None
    other = np.array([r[0] != key for r in keys])
    n = 0
    for x, y, vector in fields(g):
        n += 1
        dist = np.linalg.norm(bank-vector/scale, axis=1)
        if key != 'PIA00149' and (not match or dist[a3] < match['distance']):
            match = dict(x=x, y=y, distance=round(float(dist[a3]), 5))
        dist[~other] = np.inf
        index = int(np.argmin(dist))
        d5 = float(np.partition(dist, 4)[4])
        if not rare or d5 > rare['distance']:
            rare = dict(x=x, y=y, distance=round(d5, 5), nearest=list(keys[index]),
                        edgeFraction=vector[5], corners=int(vector[6]))
    return dict(patches=n, unusual=rare, maxwell=match)


def comparisons(own, other, x, y):
    """Fixed local correlation. Missing values and anticorrelation stay distinct."""
    h, w = own.shape
    radius = 32

    def valid(g, u, v):
        if g is None or min(u, v, w-u-1, h-v-1) < radius:
            return None
        a = g[v-radius:v+radius+1, u-radius:u+radius+1]
        if not np.isfinite(a).all() or a.std() < .001:
            return None
        return cv.GaussianBlur(a, (9, 9), 1.8)
    a = valid(own, x, y)

    def corr(g, u, v):
        z = valid(g, u, v)
        if a is None or z is None or min(a.std(), z.std()) < .0001:
            return None
        return round(float(np.corrcoef(a.ravel(), z.ravel())[0, 1]), 5)
    offsets = [(x+dx, y+dy) for dx in [-96, 0, 96] for dy in [-96, 0, 96] if dx or dy]
    return dict(centreValid=bool(np.isfinite(own[y, x])),
                opposite=corr(other, x, y), controls=[corr(own, u, v) for u, v in offsets],
                offsetOpposite=[corr(other, u, v) for u, v in offsets])


def evaluate(row, record, notes):
    from tools.visual_review import coordinates
    cv.setNumThreads(1)
    grids = {k: grid(record, k) for k in LOOKS if record['views'][k]}
    result = {}
    for k, g in grids.items():
        note = notes[record['sha256'][k][:8]]
        x, y, lat, lon = coordinates(row, note)
        alt = int(height(lat, lon))
        result[k] = dict(texture=texture(row['id'], g), heightM=None if alt == -32768 else alt,
                         check=comparisons(g, grids.get('Right' if k == 'Left' else 'Left'), x, y))
    return dict(id=row['id'], footprint=coverage(row, grids), views=result)
