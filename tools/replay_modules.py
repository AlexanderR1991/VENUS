"""Replay module-rows-3 in both directions on the 64 cached FMAP pairs.

Each retained row belongs to its proposing look. The second look is tested
without changing the pose. A missing opposite measurement remains null.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.edge_trial import bounds, read_json
from tools.module_rows import LIMIT, MARGIN, MIN_STD, STEPS, scan
from tools.pyramid_atlas import ROOT
from tools.pyramid_strip import check_layout
from tools.pyramid_survey import read_cached

GROUPS = {'tellus': ('T', 24), 'artemis': ('A', 32), 'tellus-north': ('TN', 8)}
SOURCES = [f'research/paired/{name}.json' for name in GROUPS]
LOOKS = ('Left', 'Right')
REPORT = ROOT/'research/survey/module-replay.json'


def catalogue():
    entries = []
    for group, source in zip(GROUPS, SOURCES, strict=True):
        prefix, n = GROUPS[group]
        tiles = read_json(ROOT/source)
        check_layout(tiles)
        if [t['id'] for t in tiles] != [f'{prefix}{i:02}' for i in range(1, n+1)]:
            raise ValueError('Unexpected IDs or incomplete strip: '+group)
        entries.extend((group, tile) for tile in tiles)
    return entries


def analyse(item):
    cv.setNumThreads(1)
    group, tile = item
    key, win = tile['id'], tile['window']
    meta = dict(window=win, **bounds(win))
    # read_cached verifies original dimensions and the SHA-256 of decoded DN
    # bytes before resampling. Missing source data must abort the run.
    hashes = {view: tile[view] for view in LOOKS}
    left, right = [read_cached(dict(meta, stem=key+'-'+k, sha256=hashes[k]))
                   for k in LOOKS]
    return dict(id=key, group=group, window=win, sha256=hashes, shape=list(left.shape),
                valid_pixels=dict(Left=int(np.isfinite(left).sum()),
                                  Right=int(np.isfinite(right).sum())),
                Left=scan(left, right), Right=scan(right, left))


def summary(records):
    if len({r['id'] for r in records}) != len(records):
        raise ValueError('Duplicate window')
    views = [r[side] for r in records for side in LOOKS]
    counts = {k: sum(v[k] for v in views) for k in
              ('anchors', 'pairs', 'similar_pairs', 'triples', 'incomplete', 'raw_passes')}
    hits = [h for v in views for h in v['hits']]
    return dict(windows=len(records), views=len(views), **counts,
                complete=counts['triples']-counts['incomplete'],
                rejected=sum(len(v['rejected']) for v in views),
                module_rows=len(hits),
                module_both=sum(h['opposite'] is not None and h['opposite']['passed']
                                for h in hits),
                missing_opposite=sum(h['opposite'] is None for h in hits))


def report(jobs=1):
    entries = catalogue()
    if jobs == 1:
        records = list(map(analyse, entries))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            records = list(pool.map(analyse, entries))
    return dict(method='module-rows-3', sources=SOURCES,
                parameters=dict(limit=LIMIT, margin=MARGIN, min_std=MIN_STD,
                                pitch_px=list(STEPS)),
                summary=summary(records), records=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', choices=(1, 2), type=int, default=1)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path, help='Write a new local report')
    mode.add_argument('--check', action='store_true', help='Compare all results')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('Choose an unused path')
    result = report(args.jobs)
    if args.check:
        if result != read_json(REPORT):
            raise SystemExit('Module replay differs from saved report')
    else:
        # One compact line per pair, so diffs remain local to each window.
        encode = lambda obj: json.dumps(obj, separators=(',', ':'), allow_nan=False)
        head = encode({k: v for k, v in result.items() if k != 'records'})
        rows = ',\n'.join(map(encode, result['records']))
        with args.out.open('x', encoding='utf8') as out:
            print(head[:-1]+',"records":[\n'+rows+'\n]}', file=out)
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
