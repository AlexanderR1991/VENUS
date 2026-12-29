"""Reproduce the registered north-Tellus survey. Explicit opt-in for downloads."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from tools.edge_trial import bounds, read_json
from tools.pyramid_atlas import ROOT
from tools.pyramid_grid import LIMIT as GRID_LIMIT
from tools.pyramid_layers import LIMIT
from tools.pyramid_pairs import compare
from tools.pyramid_refine_pairs import compare as refined
from tools.pyramid_strip import check_layout, run as seams
from tools.pyramid_survey import CACHE, fetch_band, read_cached
from tools.module_rows import scan as rows

CATALOGUE = ROOT/'research/paired/tellus-north.json'


def analyse(tile):
    cv.setNumThreads(1)
    raw = compare(tile)
    meta = dict(window=tile['window'], **bounds(tile['window']))
    grids = [read_cached(dict(meta, stem=tile['id']+'-'+view, sha256=tile[view]))
             for view in ('Left', 'Right')]
    return dict(id=tile['id'], original=raw, refined=refined(grids, meta),
                modules=rows(*grids), finite_union=int(np.isfinite(grids).any(0).sum()))


def summary(records):
    if len(set(r['id'] for r in records)) != len(records):
        raise ValueError('Duplicated window')
    n = sum(r['finite_union'] for r in records)
    tested = [r['original'][view]['counts']['paired'] for r in records
              for view in ('Left', 'Right')]
    return dict(windows=len(records), valid_pixels=n, area_km2=round(n*.075**2, 2),
                paired_poses=sum(p['tested'] for p in tested),
                paired_pass=sum(p['passed'] for p in tested),
                best_joint=max((p['best']['score'] for p in tested if p['best']), default=None),
                grid_reports=sum(h['kind']=='grid' for r in records for v in ('Left','Right')
                                 for h in r['original'][v]['hits']),
                refined_reports=sum(r['refined']['counts']['refined_reports'] for r in records),
                refined_pass=sum(r['refined']['counts']['refined_passed'] for r in records),
                module_rows=sum(len(r['modules']['hits']) for r in records),
                module_both=sum(bool(row.get('opposite') and row['opposite']['passed'])
                                for r in records for row in r['modules']['hits']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--jobs', type=int, default=1, choices=range(1, 9))
    parser.add_argument('--out', type=Path, required=True, help='Additional analyses')
    parser.add_argument('--baseline-out', type=Path, required=True, help='Standard FMAP report')
    opt = parser.parse_args()
    if opt.out.exists() or opt.baseline_out.exists() or opt.out.resolve() == opt.baseline_out.resolve():
        parser.error('Choose an unused output path')
    tiles = read_json(CATALOGUE)
    check_layout(tiles)
    if [t['window'] for t in tiles] != [[369359+i*2021, 60805, 2021, 768] for i in range(8)]:
        raise ValueError('Unexpected survey extent')
    if opt.download:
        CACHE.mkdir(parents=True, exist_ok=True)
        for side in ('Left', 'Right'):
            fetch_band(side, tiles)
    with ProcessPoolExecutor(max_workers=opt.jobs) as pool:
        records = list(pool.map(analyse, tiles))
    cv.setNumThreads(1)
    standard = dict(group='tellus-north', thresholds=dict(pyramid=LIMIT, grid=GRID_LIMIT),
                    records=[r['original'] for r in records])
    result = dict(method='north-tellus-1', module_method='module-rows-3',
                  summary=summary(records), seams=seams(tiles, CACHE)['records'],
                  records=[{k: v for k, v in r.items() if k != 'original'} for r in records])
    print(result['summary'])
    for path, data in [(opt.baseline_out, standard), (opt.out, result)]:
        with path.open('x') as out:
            print(json.dumps(data, indent=2, allow_nan=False), file=out)


if __name__ == '__main__':
    main()
