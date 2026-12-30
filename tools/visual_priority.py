"""Read-only, stratified FMAP recommendations. Never claim jobs or fetch imagery."""
import argparse
from collections import Counter, defaultdict
import math
from contextlib import closing
import json
import sqlite3
import time

import numpy as np
from PIL import Image

from tools import predict_plan, survey

VERSION = 'visual-priority-v1'
PLANET = 'planet-priority-v1'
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


def sectors(transform):
    """Assign each complete grid job by its centre, within the FMAP latitude range."""
    band = survey.extent([0, 0, 1, survey.HEIGHT], transform)
    south, north = (math.sin(math.radians(band[k])) for k in ('south', 'north'))
    for job, _ in survey.jobs():
        tiles = survey.windows(job)
        x, y, _, h = tiles[0]['window']
        box = [x, y, sum(t['window'][2] for t in tiles), h]
        edges = survey.extent(box, transform)
        lat = (edges['north']+edges['south'])/2
        lon = ((edges['west']+edges['east'])/2 + 180) % 360 - 180
        i = int(6*(math.sin(math.radians(lat))-south)/(north-south))
        j = int((lon+180)/45)
        yield job, (i, j), box, [round(lat, 5), round(lon, 5)]


def planet_rank(rows, capacity, complete, count, offset, points=None):
    """Spread consecutive jobs without changing the registered grid or its areas."""
    predict = points is not None
    periods = predict_plan.CYCLE if predict else tuple(cycle())
    version = predict_plan.VERSION if predict else PLANET
    fallback = 'world' if predict else 'control'
    pools = {g: defaultdict(list) for g in periods}
    for r in rows:
        key, region = r['job'], r['sector']
        if predict:
            candidates = predict_plan.candidates(r, points)
        else:
            candidates = ((g, 0 if g == 'control' else -r[g]*r['samples'], r)
                          for g in WEIGHTS if g == 'control' or r[g] > 0)
        for g, score, row in candidates:
            order = survey.digest((version+'/'+g+'/'+key).encode())
            pools[g][region].append((score, order, key, row))
    for pool in pools.values():
        for queue in pool.values():
            queue.sort(reverse=True)
    seen, used, picks = set(), Counter(complete), []
    for i in range(min(count, len(rows))):
        target = periods[(offset+i) % len(periods)]
        # Never strand the last jobs just because an indicator has no support.
        for group in dict.fromkeys((target, fallback)):
            choices = []
            for sector, queue in pools[group].items():
                while queue and queue[-1][2] in seen:
                    queue.pop()
                if queue:
                    ratio = used[sector]/capacity[sector]
                    if predict and group in ('control', 'follow'):
                        ratio = 0
                    choices.append((ratio, *queue[-1]))
            if choices:
                break
        _, _, _, key, row = min(choices)
        region = row['sector']
        picks.append(dict(row, group=group, target=target,
                          sectorBefore=used[region], sectorJobs=capacity[region]))
        used[region] += 1
        seen.add(key)
    return picks


def planet_plan(keys, done, z, levels, count, offset, predict=False):
    transform = survey.read(ROOT/'atlas/sources.json')['Left']['transform']
    layout = {key: (region, box, centre) for key, region, box, centre in sectors(transform)}
    capacity = Counter(v[0] for v in layout.values())
    complete = Counter(layout[k][0] for k in done if k in layout)
    legacy = [r['window'] for r in done.get('legacy', [])]
    # The canonical ledger excludes intersecting legacy rectangles from its area sum.
    # A previous image never completes a new grid job by itself.
    rows = features(keys, [], z, levels)
    overlaps = 0
    for row in rows:
        region, box, centre = layout[row['job']]
        conflict = any(survey.overlaps(box, rect) for rect in legacy)
        row.update(sector=region, centreDeg=centre, legacyOverlap=conflict)
        overlaps += conflict
    points = predict_plan.targets(done) if predict else None
    context = dict(followRadiusKm=predict_plan.LIMIT_KM, references=sorted(points),
                   priorityDigest=survey.identity(points)) if predict else {}
    return dict(available=len(rows), withLegacyOverlap=overlaps, **context,
                sectors=len(capacity), sectorsStarted=len(complete),
                picks=planet_rank(rows, capacity, complete, count, offset, points))


def recommend(count=20, slot=0, workers=1, exclude=(), planet=False, predict=False):
    if not 1 <= count <= 1000:
        raise ValueError('Expected 1..1000 recommendations')
    for key in exclude:
        if key != 'legacy':
            survey.windows(key)
    files, state = survey.products()
    done = survey.batches(files)
    blocked = leases(survey.LOCKS, time.time()) | set(exclude)
    first = next(survey.queue(files, slot, workers), None)
    planet = planet or predict
    method = predict_plan.VERSION if predict else PLANET if planet else VERSION
    info = dict(method=method, epoch=state['epoch'], slot=slot, workers=workers, reserved=False)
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
    if planet:
        plan = planet_plan(keys, done, terrain, levels, count, offset, predict)
        if plan['picks']:
            job = plan['picks'][0]['job']
            plan['run'] = survey.assignment(job, done, survey.version(), slot, workers)['run']
    else:
        rows = features(keys, [r['window'] for r in done.get('legacy', [])], terrain, levels)
        plan = dict(available=len(rows), picks=rank(rows, count, offset))
    picks = plan['picks']
    return dict(info, action='recommend', job=picks[0]['job'] if picks else None,
                offset=offset, weightsPer20=Counter(predict_plan.CYCLE*2) if predict else WEIGHTS,
                requested=count,
                gtdrSha256=survey.digest(TERRAIN.read_bytes()),
                scenariosSha256=survey.digest(SCENARIOS.read_bytes()), levelsM=levels, **plan)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predict', action='store_true',
                        help='Planet-wide plan with published follow-ups and blind controls.')
    parser.add_argument('--planet', action='store_true',
                        help='Balance coverage in 48 equal-area regions, including legacy overlap jobs.')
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
