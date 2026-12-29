"""Bidirectional Magellan search. Opposite looks are evaluated without refitting."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.edge_trial import bounds, read_json
from tools.pyramid_atlas import ROOT, point
from tools.pyramid_layers import LIMIT, measure, metrics, search
from tools.pyramid_grid import LIMIT as GRID_LIMIT
from tools.pyramid_survey import CACHE, check, fetch_band, photo, read_cached
from tools.pyramids import complete, prepare

FOLDER = ROOT/'research/paired'


class FixedLook:
    """Compare every valid pyramid proposal with the same pose in the second image."""

    def __init__(self, other):
        self.data, self.mask = prepare(other)
        self.tested = self.missing = self.passed = 0
        self.best = None

    def __call__(self, batch, primary):
        available = [i for i, (x, y, d, _, _) in enumerate(batch)
                     if complete(self.mask, x, y, .93*d+2)]
        self.missing += len(batch)-len(available)
        if not available:
            return
        self.tested += len(available)
        secondary = measure(self.data, [batch[i][:4] for i in available])
        joint = np.minimum(primary[available, 0], secondary[:, 0]).round(5)
        self.passed += int(np.count_nonzero(joint >= LIMIT))
        j = int(joint.argmax())
        if self.best is None or joint[j] > self.best['score']:
            i = available[j]
            x, y, d, t, path = batch[i]
            self.best = dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                             deg=round(t, 3) % 90, via=path, score=float(joint[j]),
                             primary=metrics(primary[i]), opposite=metrics(secondary[j]))


def direction(a, b, tile):
    if a.shape != b.shape:
        raise ValueError('Different grid sizes')
    paired = FixedLook(b)
    hits, counts = search(a, observe=paired)
    for row in hits:
        check(row, row['kind'], tile, a.shape, b)
    for kind in ('pyramid', 'grid'):
        best = counts[kind]['best']
        if best:
            check(best, kind, tile, a.shape, b)
    if paired.best:
        paired.best.update(point(paired.best, tile, a.shape))
    counts['paired'] = dict(tested=paired.tested, missing=paired.missing,
                            passed=paired.passed, best=paired.best)
    return dict(hits=hits, counts=counts)


def compare(tile):
    cv.setNumThreads(1)
    key, win = tile['id'], tile['window']
    meta = dict(window=win, **bounds(win))
    left, right = [read_cached(dict(meta, stem=key+'-'+side, sha256=tile[side]))
                   for side in ('Left', 'Right')]
    valid = int(np.count_nonzero(np.isfinite(left) & np.isfinite(right)))
    return dict(id=key, shape=list(left.shape), shared_pixels=valid,
                Left=direction(left, right, meta), Right=direction(right, left, meta))


def photographs(download):
    cv.setNumThreads(1)
    records = []
    for meta in read_json(FOLDER/'nasa.json'):
        data = photo(meta, download)
        hits, counts = search(data)
        records.append(dict(id=meta['id'], shape=list(data.shape), hits=hits, counts=counts))
    return records


def run(group, download=False, jobs=1):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
    if group == 'nasa':
        return photographs(download)
    tiles = read_json(FOLDER/(group+'.json'))
    if download:
        for look in ('Left', 'Right'):
            fetch_band(look, tiles)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(compare, tiles))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', choices=['tellus', 'artemis', 'north10', 'equator',
                                         'north20', 'south25', 'north50', 'south45', 'nasa'])
    parser.add_argument('--download', action='store_true', help='Fetch missing files into cache/layers')
    parser.add_argument('--jobs', type=int, default=1, help='Parallel FMAP pairs')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('jobs must be positive')
    if args.out.exists():
        parser.error('Choose a new output file')
    result = run(args.group, args.download, args.jobs)
    report = dict(group=args.group, thresholds=dict(pyramid=LIMIT, grid=GRID_LIMIT),
                  records=result)
    with args.out.open('x', encoding='utf8') as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
