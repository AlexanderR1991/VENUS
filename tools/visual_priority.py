"""Read-only, stratified FMAP recommendations. Never claim jobs or fetch imagery."""
import argparse
from contextlib import closing
import json
import sqlite3
import time

import numpy as np
from PIL import Image

from tools import survey

VERSION = 'visual-priority-v1'
ROOT = survey.ROOT
TERRAIN = ROOT/'atlas/gtdr.png'
SCENARIOS = ROOT/'research/water/scenarios.json'
WEIGHTS = dict(coast=7, dry=6, relief=3, control=4)


def leases(path, now):
    """Snapshot only. The official worker must still acquire the actual lease."""
    if not path.exists():
        return set()
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        return {key.split('/')[-1] for key, in db.execute(
            'SELECT slot FROM leases WHERE expiry > ?', (now,))}


def cycle():
    counts = dict.fromkeys(WEIGHTS, 0)
    for i in range(1, 21):
        name = max(WEIGHTS, key=lambda k: i*WEIGHTS[k]-20*counts[k])
        counts[name] += 1
        yield name


def rank(rows, count, offset):
    """Reserve blind controls first. Do not silently substitute another stratum."""
    periods = tuple(cycle())
    plan = [periods[(offset+i) % 20] for i in range(min(len(rows), max(20, count)))]
    chosen, used = {}, set()
    for name in ('control', 'coast', 'dry', 'relief'):
        pool = (row for row in rows if row['job'] not in used and
                (name == 'control' or row[name] > 0))
        order = sorted(pool, key=lambda r: (0 if name == 'control' else -r[name]*r['samples'],
                                            survey.digest((VERSION+'/'+name+'/'+r['job']).encode())))
        for i, row in zip((i for i, k in enumerate(plan) if k == name), order):
            used.add(row['job'])
            chosen[i] = dict(group=name, **row)
    return [chosen[i] for i in sorted(chosen)][:count]


def load_terrain():
    with Image.open(TERRAIN) as im:
        rgb = np.asarray(im)
        if rgb.shape != (1024, 2048, 3):
            raise ValueError('Unexpected GTDR grid')
        z = rgb[:, :, 0].astype('i4')*256+rgb[:, :, 1]-4000
        z[rgb[:, :, 2] == 0] = -32768
    facts = survey.read(SCENARIOS)
    if np.count_nonzero(z != -32768) != facts['cells']:
        raise ValueError('GTDR coverage differs from model')
    return z, {s['gel']: s['level'] for s in facts['scenarios'] if s['level'] is not None}


def indicators(z, levels, y, x):
    """Four neighbours at roughly the GTDR north-south spacing. Longitude wraps."""
    lat = np.deg2rad(90-(y+.5)*180/len(z))
    step = np.rint(1/np.cos(lat)).astype(int)
    a = z[y, x]
    lo, hi = a.copy(), a.copy()
    for v in (z[y-1, x], z[y+1, x], z[y, (x-step) % z.shape[1]], z[y, (x+step) % z.shape[1]]):
        np.minimum(lo, v, out=lo)
        np.maximum(hi, v, out=hi)
    ok = lo != -32768
    span = hi-lo
    coast = np.zeros_like(ok)
    for gel in (100, 310, 500):
        h = levels[gel]
        coast |= (lo < h) & (a >= h)
    return dict(valid=ok, coast=np.where(ok & coast, 200/(200+span), 0.),
                dry=ok & (a >= levels[700]), relief=ok & (span >= 500))


def features(keys, legacy, terrain, levels):
    """Three by three equally spaced probes within each local FMAP window."""
    jobs, boxes, owners = [], [], []
    for key in keys:
        tiles = [t['window'] for t in survey.windows(key)]
        x, y, _, h = tiles[0]
        bounds = x, y, sum(t[2] for t in tiles), h
        if any(survey.overlaps(bounds, old) for old in legacy):
            continue
        owners.extend([len(jobs)]*len(tiles))
        boxes.extend(tiles)
        jobs.append(key)
    if not boxes:
        return []
    x, y, w, h = np.asarray(boxes).T[:, :, None]
    dx, rx, west, ry, dy, north = survey.read(ROOT/'atlas/sources.json')['Left']['transform'][:6]
    if (dx, rx, ry, dy) != (75, 0, 0, -75):
        raise ValueError('Unexpected FMAP grid')
    f = (np.arange(3)+.5)/3
    lon = np.rad2deg((west+dx*(x+w*np.tile(f, 3)))/6051000)
    lat = np.rad2deg((north+dy*(y+h*np.repeat(f, 3)))/6051000)
    col = ((lon+180) % 360 * (2048/360)).astype(int)
    row = ((90-lat)*(1024/180)).astype(int)
    if row.min() < 1 or row.max() >= 1023:
        raise ValueError('Sample outside GTDR coverage')
    values = indicators(terrain, levels, row, col)
    n = np.bincount(owners)*9
    means = {k: (np.bincount(owners, weights=v.sum(axis=1))/n).round(6).tolist()
             for k, v in values.items()}
    return [dict(job=job, samples=int(n[i]), **{k: v[i] for k, v in means.items()})
            for i, job in enumerate(jobs)]


def recommend(count=20, slot=0, workers=1, exclude=()):
    if not 1 <= count <= 1000:
        raise ValueError('Expected 1..1000 recommendations')
    for key in exclude:
        if key != 'legacy':
            survey.windows(key)
    files, state = survey.products()
    done = survey.batches(files)
    blocked = leases(survey.LOCKS, time.time()) | set(exclude)
    first = next(survey.queue(files, slot, workers), None)
    info = dict(method=VERSION, epoch=state['epoch'], slot=slot, workers=workers, reserved=False)
    if first in done:
        return dict(info, action='blocked' if first in blocked else 'resume',
                    job=None if first in blocked else first, picks=[])
    if handoff := survey.export_task(files, state, done):
        return dict(info, **handoff, picks=[])
    # Include archived versions, even if they no longer count in the current epoch.
    archived = {survey.read(p)['job'] for p in (survey.SURVEY/'runs').glob('*.json')}
    keys = list(survey.next_jobs(set(done) | archived | blocked, slot, workers))
    offset = sum(key in done for key in survey.next_jobs({}, slot, workers)) % 20
    terrain, levels = load_terrain()
    rows = features(keys, [r['window'] for r in done.get('legacy', [])], terrain, levels)
    picks = rank(rows, count, offset)
    return dict(info, action='recommend', job=picks[0]['job'] if picks else None,
                offset=offset, available=len(rows), weightsPer20=WEIGHTS, requested=count,
                gtdrSha256=survey.digest(TERRAIN.read_bytes()),
                scenariosSha256=survey.digest(SCENARIOS.read_bytes()), levelsM=levels, picks=picks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=20)
    parser.add_argument('--slot', type=int, default=0)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--exclude', action='append', default=[], metavar='JOB',
                        help='Also skip an externally assigned job. Repeatable.')
    args = parser.parse_args()
    try:
        print(json.dumps(recommend(**vars(args)), indent=2, allow_nan=False))
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
