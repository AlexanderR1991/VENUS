"""Fixed follow-up on six disjoint FMAP strips and two opposite looks. Offline."""
import argparse
from collections import Counter
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.benchmark_sidelook import evaluate, render
from tools.edge_trial import sources, bounds, read_json, load_strip
from tools.pyramid_atlas import ATLAS, ROOT, read_tile
from tools.pyramids import square_pixels

OUTPUT = ROOT / 'research' / 'sidelook' / 'transfer.json'
SEED = 392611
PATTERNS = ('A', 'B', 'two_tone')


def disjoint(a, b):
    x, y, w, h = a
    u, v, s, t = b
    return x+w <= u or u+s <= x or y+h <= v or v+t <= y


def inputs():
    sites = read_json(ATLAS/'registered.json')
    used = [s['tile']['window'] for s in sites]
    for name, path, tile in sources():
        if not all(disjoint(tile['window'], old) for old in used):
            raise ValueError(f'Overlapping follow-up: {name}')
        used.append(tile['window'])
        t = bounds(tile['window'])
        dn = load_strip(path, tile)
        width = round(dn.shape[1]*np.cos(np.radians(.5*(t['north']+t['south']))))
        yield 'strips', name, tile, square_pixels(dn, width)
    for site in sites:
        tile = site.get('comparison')
        if tile:
            if tile['window'] != site['tile']['window'] or tile['look'] == site['tile']['look']:
                raise ValueError('Expected opposite look at the same place')
            yield 'reverse', tile['stem'], tile, read_tile(tile)


def positions(grid, seed):
    # Fixed lattice, jittered away from the border. Never replace a rejected site.
    rng = np.random.default_rng(seed)
    anchors = []
    dropped = 0
    if grid.shape[0] not in (384, 768) or abs(grid.shape[1]-1536) > 2:
        raise ValueError('Unexpected trial grid')
    rows = (192,) if grid.shape[0] == 384 else (140, 384, 628)
    for cy in rows:
        for cx in (192, 576, 960, 1344):
            x = cx + int(rng.integers(-48, 49))
            y = cy + int(rng.integers(-20, 21))
            side, angle = 2*int(rng.integers(16, 53)), rng.uniform(0, 90)
            if np.isfinite(grid[y-102:y+103, x-102:x+103]).all():
                anchors.append((x, y, side, angle))
            else:
                dropped += 1
    return anchors, dropped


def report():
    cv.setNumThreads(1)
    records, totals = [], {}
    for i, (group, name, tile, grid) in enumerate(inputs()):
        poses, dropped = positions(grid, SEED+i)
        trials = {'unaltered': evaluate(grid, [])}
        for kind in PATTERNS:
            trials[kind] = evaluate(render(grid, poses, 40, kind), poses)
        for key, counts in trials.items():
            totals.setdefault(group, {}).setdefault(key, Counter()).update(counts)
        records.append(dict(id=name, group=group, sha256=tile['sha256'], window=tile['window'],
                            seed=SEED+i, dropped=dropped, counts=trials))
    return dict(method='sidelook-transfer-v1', amplitude=40, totals=totals, tiles=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = report()
    if args.check:
        if result != read_json(OUTPUT):
            raise SystemExit('Mismatch in the follow-up trial')
    else:
        with args.out.open('x', encoding='utf-8') as f:
            print(json.dumps(result, indent=2, allow_nan=False), file=f)
    for group, values in result['totals'].items():
        for key, counts in values.items():
            print(group, key, counts['inserted'], counts['v1'], counts['combined'],
                  counts['combined_strict'], 'other', counts['combined_strict_unmatched'])
