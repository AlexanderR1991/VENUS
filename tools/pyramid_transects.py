"""Fixed FMAP strips. Keep v1, seams, experimental hits and injections separate."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import cv2 as cv
from PIL import Image

from tools.benchmark_sidelook import evaluate, render
from tools.edge_trial import bounds, read_json
from tools.motif_data import block, digest, header
from tools.pyramid_atlas import point
from tools.pyramid_layers import verify
from tools.pyramid_pairs import compare, GRID_LIMIT, LIMIT
from tools.pyramid_sidelook import (combine, FOUR_FACE_MIN, LIMIT as SIDE_LIMIT,
                                    measure, sidelook_scan, strict_hits)
from tools.pyramid_strip import run as seams
from tools.pyramid_survey import CACHE, read_cached
from tools.pyramids import complete, prepare
from tools.sidelook_transfer import positions

# Separate archive. The live area ledger discovers every *-run.json below paired/.
FOLDER = Path(__file__).resolve().parents[1] / 'research' / 'transects'
BANDS = {'north10': ('N10-', 347986, 103113, 1562, 914200),
         'equator': ('EQ-', 7426, 117899, 1536, 914300)}
FOLLOWUP = {
    'north20': ('N20-', 462868, 89736, 1635, 914400),
    'south25': ('S25-', 176538, 153102, 1695, 914500),
    'north50': ('N50-', 72409, 47492, 2390, 914600),
    'south45': ('S45-', 313535, 181264, 2172, 914700),
}
STRIPS = {**BANDS, **FOLLOWUP}
LOOKS = ('Left', 'Right')


def series_folder(group):
    return 'four-strips' if group in FOLLOWUP else 'two-strips'


def layout(group):
    prefix, x, y, width, _ = STRIPS[group]
    return [dict(id=f'{prefix}{i+1:02}', window=[x+i*width, y, width, 768])
            for i in range(16)]


def acquire(group):
    tiles = layout(group)
    x, y, w, _ = tiles[0]['window']
    registered = FOLDER / (group+'.json')
    expected = read_json(registered) if registered.exists() else None
    CACHE.mkdir(parents=True, exist_ok=True)
    for look in LOOKS:
        band = block(look, header(look), x, y, w*len(tiles))
        for i, tile in enumerate(tiles):
            raw = band[:, i*w:(i+1)*w]
            tile[look] = digest(raw)
            if expected is not None and tile[look] != expected[i][look]:
                raise ValueError(f'Raw data changed: {tile["id"]} {look}')
            path = CACHE / f'{tile["id"]}-{look}.png'
            if not path.exists():
                Image.fromarray(raw).save(path)
    if expected is not None and expected != tiles:
        raise ValueError('Unexpected strip layout')
    return tiles


def fixed_pose(hit):
    # A square alone is periodic over 90 degrees, its split over 180.
    return hit['x'], hit['y'], hit['side_px'], (hit['split_deg']-135) % 180


def experiment(grid, other, original, meta):
    extra, counts = sidelook_scan(grid)
    base = [p for p in original if p['kind'] == 'pyramid']
    added = combine(base, extra)[len(base):]
    rows = strict_hits(added)
    data, mask = prepare(other)
    for hit in added:
        hit.update(point(hit, meta, grid.shape))
        x, y, d, angle = fixed_pose(hit)
        hit['opposite'] = None
        if complete(mask, x, y, .93*d+2):
            values = measure(data, [(x, y, d, angle)])[0]
            hit['opposite'] = dict(score=round(float(values[0]), 5),
                                   side_seams=round(float(values[-1]), 5),
                                   passed=bool(values[0] >= SIDE_LIMIT and
                                               values[-1] >= FOUR_FACE_MIN))
    return dict(counts=counts, additional=len(added), strict=rows,
                rejected=[r for r in added if not r['four_face']])


def controls(grid, seed):
    regular, dropped = positions(grid, seed)
    small = [(x, y, 20+i % 4, angle) for i, (x, y, _, angle) in enumerate(regular)]
    out = dict(seed=seed, dropped=dropped)
    for label, poses in (('regular', regular), ('small', small)):
        out[label] = {kind: dict(evaluate(render(grid, poses, 40, kind), poses))
                      for kind in ('A', 'B', 'two_tone')}
    return out


def evaluate_pair(args):
    tile, seed = args
    record = compare(tile)
    key, win = tile['id'], tile['window']
    meta = dict(window=win, **bounds(win))
    grids = [read_cached(dict(meta, stem=f'{key}-{k}', sha256=tile[k])) for k in LOOKS]
    extra = dict(id=key)
    for i, look in enumerate(LOOKS):
        extra[look] = experiment(grids[i], grids[1-i], record[look]['hits'], meta)
    if seed is not None:
        extra['controls'] = controls(grids[0], seed)
    return record, extra


def offset_scores(grids, pose):
    """Both looks shift together. Use the archived (rounded) pose, never refit."""
    prepared = [prepare(g) for g in grids]

    def sample(dx, dy):
        scores = []
        for data, mask in prepared:
            result = verify(data, mask, pose['x']+dx, pose['y']+dy, pose['side_px'], pose['deg'])
            scores.append(None if result is None else result['score'])
        return dict(dx=dx, dy=dy, left=scores[0], right=scores[1],
                    score=None if None in scores else min(scores))

    return dict(local=[sample(x, y) for y in range(-2, 3) for x in range(-2, 3)],
                surroundings=[sample(x, y) for step in (80, 160)
                              for y in (-step, 0, step) for x in (-step, 0, step) if x or y])


def strongest(rows):
    return max(((r['id'], look, p) for r in rows for look in LOOKS
                if (p := r[look]['counts']['paired']['best'])),
               key=lambda item: item[2]['score'], default=None)


def neighbourhoods(tiles, records):
    """Diagnose the strongest common pose and all single-view pyramid hits."""
    peak = strongest(records)
    targets = [('pair', *peak)] if peak else []
    targets.extend(('single', r['id'], k, p) for r in records for k in LOOKS
                   for p in r[k]['hits'] if p['kind'] == 'pyramid')
    by_id = {t['id']: t for t in tiles}
    rows = []
    for selection, key, look, pose in targets:
        tile = by_id[key]
        meta = dict(window=tile['window'], **bounds(tile['window']))
        grids = [read_cached(dict(meta, stem=f'{key}-{k}', sha256=tile[k])) for k in LOOKS]
        rows.append(dict(id=key, look=look, selection=selection, pose=pose,
                         **offset_scores(grids, pose)))
    return rows


def survey(group, download=False, jobs=1):
    cv.setNumThreads(1)
    tiles = acquire(group) if download else read_json(FOLDER / (group+'.json'))
    if [dict(id=t['id'], window=t['window']) for t in tiles] != layout(group):
        raise ValueError('Unexpected input')
    seed = STRIPS[group][-1]
    inputs = [(t, seed+i if i in (2, 6, 10, 14) else None)
              for i, t in enumerate(tiles, 1)]
    records, extras = [], []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for record, extra in pool.map(evaluate_pair, inputs):
            records.append(record)
            extras.append(extra)
    edges = seams(tiles, CACHE)
    folder = series_folder(group)+'/'
    result = {
        group+'.json': tiles,
        group+'-run.json': dict(group=group, thresholds=dict(pyramid=LIMIT, grid=GRID_LIMIT),
                                 records=records),
        folder+group+'-extra.json': dict(group=group, threshold=SIDE_LIMIT,
                                        secondary=FOUR_FACE_MIN, records=extras),
        folder+group+'-seams.json': edges,
    }
    if group in FOLLOWUP:
        result[folder+group+'-offsets.json'] = neighbourhoods(tiles, records)
    return result


def compare_result(actual, expected, path):
    """Stop at the first discrepancy and identify the precise field for review."""
    if isinstance(actual, dict) and isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f'{path}: different keys {actual.keys() ^ expected.keys()}')
        for key in actual:
            compare_result(actual[key], expected[key], f'{path}.{key}')
    elif isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f'{path}: {len(actual)} rows, expected {len(expected)}')
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare_result(a, b, f'{path}[{i}]')
    elif actual != expected or isinstance(actual, bool) != isinstance(expected, bool):
        raise ValueError(f'{path}: got {actual!r}, expected {expected!r}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', choices=STRIPS)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--out', type=Path, help='New files below this directory, otherwise compare')
    args = parser.parse_args()
    for name, result in survey(args.group, args.download, args.jobs).items():
        if args.out:
            path = args.out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf8') as out:
                print(json.dumps(result, indent=2, allow_nan=False), file=out)
        else:
            compare_result(result, read_json(FOLDER / name), name)
        print('OK', name)
