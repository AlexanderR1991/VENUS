"""Replay only the original 28 georeferenced primary views from layers/run.json.

All decoded input hashes are checked before searching. A reverse view can
only score fixed poses. The 20 atlas module scans already live in
research/structure/modules.json. Only LADA gets a new module search here.
No network reads. Populate cache/layers via tools.pyramid_survey if needed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from tools import module_rows as modules, pyramid_refine as refine
from tools.edge_trial import read_json
from tools.pyramid_atlas import ROOT, point
from tools.pyramid_refine_pairs import confirmed, fixed
from tools.pyramid_survey import check, metric, scenes

SOURCE = 'research/layers/run.json'
ATLAS_MODULES = 'research/structure/modules.json'
REPORT = ROOT/'research/survey/single-replay.json'


def manifest():
    rows = [r for r in read_json(ROOT/SOURCE)['scenes'] if r['window'] is not None]
    atlas = read_json(ROOT/ATLAS_MODULES)['windows']
    if (len(atlas) != 20 or len({r['id'] for r in rows}) != 28
            or len({tuple(r['window']) for r in rows}) != 28
            or [r['group'] for r in rows] != ['atlas']*20 + ['lada']*8
            or [r['id'] for r in rows[20:]] != [f'LADA-{i}' for i in range(1, 9)]
            or [(r['id'], r['sha256']) for r in rows[:20]] !=
               [(r['id'], r['sha256']) for r in atlas]):
        raise ValueError('Expected the original 20 atlas and eight LADA windows')
    return rows


def inputs():
    # scenes uses load_strip/read_tile to hash raw pixels before resampling.
    items = (item for group in ('atlas', 'lada') for item in scenes(group))
    verified = []
    for ref, (key, tile, raw, right, other) in zip(manifest(), items, strict=True):
        grid = metric(raw, tile)
        record = dict(id=key, group=ref['group'], window=tile['window'], shape=list(grid.shape),
                      sha256=tile['sha256'], opposite_sha256=right and right['sha256'])
        valid = int(np.isfinite(grid).sum())
        if (any(ref[k] != v for k, v in record.items()) or tile.get('look', 'Left') != 'Left'
                or valid != ref['counts']['valid'] or (right is None) != (other is None)
                or (other is not None and other.shape != grid.shape)):
            raise ValueError('Changed window, pixels or look: '+key)
        verified.append((dict(**record, valid_pixels=valid), grid, tile, other))
    return verified


def analyse(item):
    record, grid, tile, other = item
    old, additions, counts = refine.scan(grid)
    best = counts.pop('best')
    if best is not None:
        best = best.copy()  # May also appear in additions.
        # Diagnostic maximum, including rejected proposals. Never a report by itself.
        check(best, 'pyramid', tile, grid.shape, other)
    hits = old + additions
    if other is None:
        reports = [dict(**h, **point(h, tile, grid.shape), primary=h['score'],
                        opposite=None, joint=None) for h in hits]
    else:
        reports = fixed(hits, grid, other, tile)
    counts.update(baseline_reports=len(old), refined_reports=len(hits),
                  refined_passed=len(confirmed(reports)))
    return dict(**record, refined=dict(counts=counts, best=best, reports=reports),
                modules=modules.scan(grid, other) if record['group'] == 'lada' else None)


def summary(records):
    if len({r['id'] for r in records}) != len(records):
        raise ValueError('Duplicate window')
    if any((r['modules'] is not None) != (r['group'] == 'lada') for r in records):
        raise ValueError('Expected new module measurements only on LADA')
    counts = [r['refined']['counts'] for r in records]
    views = [r['modules'] for r in records if r['modules'] is not None]
    hits = [h for v in views for h in v['hits']]
    totals = {k: sum(c[k] for c in counts) for k in (
        'proposals', 'seeds', 'neighbourhoods', 'poses', 'single_pass', 'stable',
        'baseline_reports', 'refined_reports', 'refined_passed')}
    totals.update({k: sum(v[k] for v in views) for k in (
        'anchors', 'pairs', 'similar_pairs', 'triples', 'incomplete', 'raw_passes')})
    return dict(windows=len(records), views=len(records),
                opposite_available=sum(r['opposite_sha256'] is not None for r in records),
                module_views=len(views), **totals, complete=totals['triples']-totals['incomplete'],
                rejected=sum(len(v['rejected']) for v in views), module_rows=len(hits),
                module_both=sum(bool(h['opposite'] and h['opposite']['passed']) for h in hits))


def report(jobs=1):
    cv.setNumThreads(1)
    verified = inputs()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        records = list(pool.map(analyse, verified))
    return dict(method='refine-v1-single', module_method='module-rows-3',
                source=SOURCE, excluded_atlas_modules=ATLAS_MODULES,
                primary='Left', opposite='Right: fixed poses only',
                parameters=dict(limit=refine.LIMIT, seed_min=refine.SEED_MIN, offset=refine.OFFSET,
                                stretch=refine.STRETCH, turn=refine.TURN, min_pass=refine.MIN_PASS,
                                min_centres=refine.MIN_CENTRES, module_limit=modules.LIMIT,
                                margin=modules.MARGIN, min_std=modules.MIN_STD,
                                pitch_px=list(modules.STEPS)),
                summary=summary(records), records=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', choices=(1, 2), type=int, default=1)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path, help='Write a new local report')
    mode.add_argument('--check', action='store_true', help='Compare all measurements')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('Choose an unused path')
    result = report(args.jobs)
    if args.check:
        if result != read_json(REPORT):
            raise SystemExit('Single-view replay differs from saved report')
    else:
        def encode(obj):
            return json.dumps(obj, separators=(',', ':'), allow_nan=False)
        head = encode({k: v for k, v in result.items() if k != 'records'})
        rows = ',\n'.join(map(encode, result['records']))
        with args.out.open('x', encoding='utf8') as out:
            print(head[:-1]+',"records":[\n'+rows+'\n]}', file=out)
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
