"""Fixed-look transfer of the frozen local refinement on cached FMAP pairs."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import cv2 as cv
import numpy as np
import PIL

from tools.benchmark_sidelook import render
from tools.edge_trial import bounds, read_json
from tools.pyramid_atlas import ROOT, point
from tools.pyramid_layers import LIMIT, verify
from tools.pyramid_recovery import matches
from tools.pyramid_refine import (MIN_CENTRES, MIN_PASS, OFFSET, SEED_MIN,
                                  STRETCH, TURN, scan)
from tools.pyramid_survey import read_cached
from tools.pyramids import prepare

BANDS = ('tellus', 'artemis')
LOOKS = ('Left', 'Right')
SEED = 427107
REPORT = ROOT/'research/refine/paired.json'


def target(left, right, seed):
    """Use only the joint validity mask. Select at most one position per pair."""
    if left.shape != right.shape or left.ndim != 2:
        raise ValueError('Different grid sizes or dimensionality')
    h, w = left.shape
    if min(h, w) <= 212:
        return None
    rng = np.random.default_rng(seed)
    for _ in range(16):
        x, y = int(rng.integers(106, w-106)), int(rng.integers(106, h-106))
        patch = np.s_[y-106:y+107, x-106:x+107]
        if all(np.isfinite(g[patch]).all() for g in (left, right)):
            return x, y, 2*int(rng.integers(16, 53)), float(rng.uniform(0, 90))
    return None


def confirmed(records):
    return [r for r in records if r['joint'] is not None and r['joint'] >= LIMIT]


def fixed(hits, primary, other, tile):
    """Recheck the identical recorded pose in both views, with no second fit."""
    if primary.shape != other.shape:
        raise ValueError('Different grid sizes')
    if not hits:
        return []
    p, q = prepare(primary), prepare(other)
    records = []
    for r in hits:
        pose = r['x'], r['y'], r['side_px'], r['deg']
        a, b = verify(*p, *pose), verify(*q, *pose)
        joint = None if a is None or b is None else min(a['score'], b['score'])
        records.append(dict(x=r['x'], y=r['y'], side_px=r['side_px'], deg=r['deg'],
                            via=r['via'], score=r['score'], **point(r, tile, primary.shape),
                            primary=None if a is None else a['score'],
                            opposite=None if b is None else b['score'], joint=joint))
    return records


def compare(grids, tile, truth=None):
    if truth is not None:
        grids = [render(g, [truth], 20, 'A') for g in grids]
    records, counts = {}, Counter()
    for i, look in enumerate(LOOKS):
        old, extra, info = scan(grids[i])
        counts.update({k: v for k, v in info.items() if k != 'best'})
        records[look] = fixed(old + extra, grids[i], grids[1-i], tile)
        counts['missing'] += sum(r['joint'] is None for r in records[look])
    for key in ('baseline', 'refined'):
        sets = [[r for r in records[k] if key == 'refined' or r['via'] != 'refine']
                for k in LOOKS]
        rows = sets[0] + sets[1]
        pair = confirmed(rows)
        counts[key+'_reports'] = len(rows)
        counts[key+'_passed'] = len(pair)
        if truth is not None:
            hits = [bool(matches([truth], group)) for group in sets]
            counts[key+'_looks'] = sum(hits)
            counts[key+'_both_detected'] = int(all(hits))
            counts[key+'_either'] = int(any(hits))
            counts[key+'_fixed'] = len(matches([truth], pair))
            counts[key+'_unmatched'] = len(rows) - sum(hits)
        else:
            counts[key+'_windows'] = int(bool(rows))
            counts[key+'_fixed'] = int(bool(pair))
    return dict(counts=counts, reports=records)


def run_tile(pair):
    cv.setNumThreads(1)
    i, row = pair
    meta = dict(window=row['window'], **bounds(row['window']))
    grids = [read_cached(dict(meta, stem=row['id']+'-'+k, sha256=row[k])) for k in LOOKS]
    pose = target(*grids, SEED+i)
    return dict(id=row['id'], seed=SEED+i, target=list(pose) if pose else None,
                original=compare(grids, meta),
                injected=None if pose is None else compare(grids, meta, pose))


def totals(rows):
    result = {}
    for case in ('original', 'injected'):
        counts = Counter(windows=0)
        for row in rows:
            if row[case] is not None:
                counts.update(row[case]['counts'])
                counts['windows'] += 1
        result[case] = counts
    return result


def report(jobs):
    groups = {name: read_json(ROOT/'research/paired'/(name+'.json')) for name in BANDS}
    items = groups['tellus'] + groups['artemis']
    expected = [f'{p}{i:02}' for p, n in [('T', 24), ('A', 32)] for i in range(1, n+1)]
    if [r['id'] for r in items] != expected:
        raise ValueError('Expected 24 Tellus and 32 Artemis windows in order')
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = list(pool.map(run_tile, enumerate(items), chunksize=1))
    return dict(method='refine-v1-paired', seed_min=SEED_MIN, limit=LIMIT,
                offset=OFFSET, stretch=STRETCH, turn=TURN, min_pass=MIN_PASS,
                min_centres=MIN_CENTRES, numpy=np.__version__, opencv=cv.__version__,
                pillow=PIL.__version__, pattern='A', amplitude=20,
                totals=totals(rows), tellus=totals(rows[:24]), artemis=totals(rows[24:]),
                records=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1, choices=range(1, 9))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--out', type=Path, help='Create new benchmark JSON')
    mode.add_argument('--check', action='store_true', help='Compare all rows and counts')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('Choose a new output file')
    result = report(args.jobs)
    if args.check:
        ref = read_json(REPORT)
        for key in ('records', 'totals', 'tellus', 'artemis'):
            if result[key] != ref[key]:
                raise SystemExit('Mismatch: '+key)
        print('All rows and counts agree.')
    if args.out:
        with args.out.open('x', encoding='utf8') as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(json.dumps(result['totals'], indent=2))


if __name__ == '__main__':
    main()
