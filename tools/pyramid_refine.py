"""Experimental, bounded refinement of rejected FMAP proposals. No atlas writes."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
import PIL

from tools.benchmark_sidelook import render
from tools.pyramid_atlas import ATLAS, ROOT, point, read_tile
from tools.pyramid_layers import LIMIT, MAX_SIDE, measure, metrics, pyramid_scan
from tools.pyramid_recovery import matches
from tools.pyramids import complete, prepare, suppress

SEED_MIN = .40
MIN_PASS = 3
MIN_CENTRES = 2
OFFSET = .04
STRETCH = .075
TURN = 4
RNG_BASE = 927331
REPORT = ROOT / 'research' / 'refine' / 'results.json'
CASES = [('A', 20), ('A', 40), ('B', 40), ('two_tone', 40),
         ('flat', 40), ('split_disk', 40)]


def nearby(x, y, d, angle, mask):
    """Include the original pose once. Never clamp across an invalid boundary."""
    for i, j, k, a in product((0, -1, 1), repeat=4):
        side = d * (1 + STRETCH*k)
        cx, cy = x + d*OFFSET*i, y + d*OFFSET*j
        if 20 <= side <= MAX_SIDE and complete(mask, cx, cy, .93*side+2):
            yield cx, cy, side, angle + TURN*a


def refine_seed(seed, data, mask):
    """Explore a single preselected neighbourhood. No ground truth in this test."""
    poses = list(nearby(*seed['pose'], mask))
    if not poses:
        return None
    values = measure(data, poses)
    passed = np.flatnonzero(values[:, 0] >= LIMIT)
    centres = len({poses[i][:2] for i in passed})
    best = int(values[:, 0].argmax())
    x, y, d, t = poses[best]
    return dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                deg=round(t, 3) % 90, via='refine', **metrics(values[best]),
                seed=[round(float(v), 5) for v in seed['pose']],
                seed_score=round(float(seed['score']), 5),
                tested=len(poses), passed=len(passed), centres=centres,
                stable=len(passed) >= MIN_PASS and centres >= MIN_CENTRES)


def distinct(row, existing):
    return not any(math.hypot(row['x']-q['x'], row['y']-q['y']) <
                   .36*max(row['side_px'], q['side_px']) for q in existing)


def scan(grid):
    """Return original detections, additions only, and diagnostics."""
    z = np.asarray(grid, dtype='f')
    if z.ndim != 2 or not z.size or np.any((z < 0) | (z > 255)):
        raise ValueError('Expected non-empty 2-D DN array, 0 to 255 or NaN')
    seeds = []

    def observe(poses, values):
        for i in np.flatnonzero((values[:, 0] >= SEED_MIN) & (values[:, 0] < LIMIT)):
            x, y, d, t, _ = poses[i]
            seeds.append(dict(x=x, y=y, side_px=d, score=float(values[i, 0]),
                              pose=(x, y, d, t)))

    baseline, counts = pyramid_scan(z, observe=observe)
    data, mask = prepare(z)
    selected = suppress([s for s in seeds if distinct(s, baseline)], MAX_SIDE)
    checked = [refine_seed(s, data, mask) for s in selected]
    checked = [r for r in checked if r is not None]
    additions = suppress([r for r in checked if r['stable'] and distinct(r, baseline)],
                         MAX_SIDE)
    return baseline, additions, dict(
        proposals=counts['tested'], seeds=len(seeds), neighbourhoods=len(checked),
        poses=sum(r['tested'] for r in checked),
        single_pass=sum(r['passed'] > 0 for r in checked),
        stable=sum(r['stable'] for r in checked),
        best=max(checked, key=lambda r: r['score'], default=None))


def positions(index):
    rng = np.random.default_rng(RNG_BASE + index)
    return [(cx + int(rng.integers(-32, 33)), cy + int(rng.integers(-25, 26)),
             2*int(rng.integers(16, 53)), float(rng.uniform(0, 90)))
            for cy in (161, 384, 607) for cx in (224, 586, 948, 1310)]


def evaluate(grid, truth, tile=None):
    before, extra, info = scan(grid)
    a, b = matches(truth, before), matches(truth, before + extra)
    counts = dict(inserted=len(truth), baseline=len(a), refined=len(b),
                  gained=len(b-a), lost=len(a-b), unmatched_before=len(before)-len(a),
                  unmatched_after=len(before)+len(extra)-len(b))
    counts.update({k: v for k, v in info.items() if k != 'best'})
    if tile is None:
        return counts
    best = info['best']
    if best:
        best.update(point(best, tile, grid.shape))
    return counts, dict(baseline=before, additions=extra, best=best)


def run_tile(pair):
    cv.setNumThreads(1)
    i, site = pair
    tile = site['tile']
    grid = read_tile(tile)
    counts, raw = evaluate(grid, [], tile)
    tests = {'unaltered': counts}
    truth = positions(i)
    for x, y, _, _ in truth:
        patch = grid[y-106:y+107, x-106:x+107]
        if patch.shape != (213, 213) or not np.isfinite(patch).all():
            raise ValueError('Unexpected missing data at a fixed trial location')
    for kind, amplitude in CASES:
        tests[f'{kind}_{amplitude}'] = evaluate(
            render(grid, truth, amplitude, kind), truth)
    return dict(id=site['id'], sha256=tile['sha256'], seed=RNG_BASE+i,
                unaltered=raw, counts=tests)


def report(jobs):
    sites = json.loads((ATLAS/'registered.json').read_text(encoding='utf-8'))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        tiles = list(pool.map(run_tile, enumerate(sites)))
    totals = {}
    for tile in tiles:
        for case, stats in tile['counts'].items():
            totals.setdefault(case, Counter()).update(stats)
    return dict(method='refine-v1-experiment', seed_min=SEED_MIN, limit=LIMIT,
                offset=OFFSET, stretch=STRETCH, turn=TURN, min_pass=MIN_PASS,
                min_centres=MIN_CENTRES, numpy=np.__version__, opencv=cv.__version__,
                pillow=PIL.__version__, totals=totals, tiles=tiles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1, choices=range(1, 8))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--out', type=Path, help='Create new benchmark JSON')
    mode.add_argument('--check', action='store_true', help='Check all per-site counts')
    mode.add_argument('--input', type=Path, help='Scan a local 2-D .npy. Use NaN for gaps.')
    args = parser.parse_args()
    if args.input:
        cv.setNumThreads(1)
        old, new, info = scan(np.load(args.input, allow_pickle=False))
        print(json.dumps(dict(baseline=old, additions=new, diagnostics=info),
                         indent=2, allow_nan=False))
        return
    if args.out and args.out.exists():
        parser.error('Choose a new output file')
    result = report(args.jobs)
    if args.check:
        ref = json.loads(REPORT.read_text(encoding='utf-8'))
        def summary(data):
            return [(t['id'], t['sha256'], t['seed'], t['counts']) for t in data['tiles']]
        if summary(ref) != summary(result) or ref['totals'] != result['totals']:
            raise SystemExit('Mismatch in per-site counts or totals')
        print('All tile counts and totals agree.')
    if args.out:
        with args.out.open('x', encoding='utf-8') as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(json.dumps(result['totals'], indent=2))


if __name__ == '__main__':
    main()
