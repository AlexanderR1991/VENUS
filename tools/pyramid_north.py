"""Lada North. Paired, predeclared FMAP fields with locked opposite looks."""
import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

from tools.edge_trial import bounds, load_strip, read_json
from tools.motif_data import META, block, digest, header
from tools.pyramid_atlas import ATLAS, ROOT
from tools.pyramid_grid import LIMIT as GRID_LIMIT
from tools.pyramid_injection import inject
from tools.pyramid_layers import LIMIT, pyramid_scan, search
from tools.pyramid_recovery import matches
from tools.pyramid_survey import check, metric
from tools.pyramids import complete, prepare

# This historical series is outside the layers/ and paired/ progress counters.
FOLDER = ROOT/'research/lada-north'
CACHE = ROOT/'cache/lada-north'
X, Y, W, H = 263658, 188689, 2403, 768
N = 16
GROUPS = ('search', 'control', 'known')
LOOKS = ('Left', 'Right')


def fields():
    for i in range(N):
        yield f'LN{i+1:02d}', GROUPS[i % 2], [X+i*W, Y, W, H]


def seam_indices(data):
    """Vertical steps. One same-sign vote per complete 64-row section."""
    h, w = data.shape
    if w < 16 or h < 384:
        return []
    valid, up, down = np.zeros((3, w-15), dtype=int)
    for start in range(0, h-63, 64):
        stripe = np.ascontiguousarray(data[start:start+64].T)
        # One row per possible boundary, 8 columns on each side.
        bands = np.lib.stride_tricks.sliding_window_view(stripe, 8, axis=0)
        if np.isfinite(stripe).all():
            med = np.median(bands, axis=(1, 2))
            delta = med[8:]-med[:-8]
            valid += 1
        else:
            a, b = bands[:-8], bands[8:]
            good = np.isfinite(a) & np.isfinite(b)
            ok = good.sum(axis=(1, 2)) >= 461
            valid += ok
            delta = np.zeros(w-15, dtype=float)
            if ok.any():
                def medians(z):
                    return np.nanmedian(np.where(good[ok], z[ok], np.nan), axis=(1, 2))
                delta[ok] = medians(b)-medians(a)
        up += delta >= 12
        down += delta <= -12
    return (np.flatnonzero((valid >= 6) & (3*np.maximum(up, down) >= 2*valid))+8).tolist()


def mask_seams(grid):
    x, y = seam_indices(grid), seam_indices(grid.T)
    out = grid.copy()
    for i in x:
        out[:, i-4:i+4] = np.nan
    for j in y:
        out[j-4:j+4] = np.nan
    return out, dict(cols=x, rows=y, void=int(np.isnan(grid).sum()),
                     excluded=int((np.isfinite(grid) & np.isnan(out)).sum()))


def new_views(download):
    """Cache two strips, slicing strictly inside each registered rectangle."""
    pinned = FOLDER/'run.json'
    expected = {}
    if pinned.exists():
        expected = {s['id']: s for s in read_json(pinned)['scenes']}
    for look in LOOKS:
        path = CACHE/f'{look}.png'
        if not path.exists():
            if not download:
                raise FileNotFoundError(f'{path} missing. Use --download to read public USGS FMAP.')
            CACHE.mkdir(parents=True, exist_ok=True)
            data = block(look, header(look), X, Y, W*N)
            Image.fromarray(data).save(path)
    bands = {}
    for look in LOOKS:
        with Image.open(CACHE/f'{look}.png') as im:
            if im.mode != 'L' or im.size != (W*N, H):
                raise ValueError(f'Bad strip geometry for {look}')
            bands[look] = np.array(im)
    for key, group, window in fields():
        offset = window[0]-X
        raw = [bands[look][:, offset:offset+W] for look in LOOKS]
        if pinned.exists() and [digest(a) for a in raw] != expected[key]['sha256']:
            raise ValueError(f'Input checksum mismatch for {key}')
        yield key, group, window, *raw


def known_views():
    for site in read_json(ATLAS/'registered.json'):
        if site['id'] not in ('PIA00083', 'PIA00106'):
            continue
        a, b = site['comparison'], site['tile']
        if (a['look'], b['look']) != ('Right', 'Left') or a['window'] != b['window']:
            raise ValueError('Mismatched reverse-search control')
        def read(t):
            return load_strip(ATLAS/'tiles'/(t['stem']+'.png'), t)
        yield site['id'], 'known', a['window'], read(a), read(b)


def sensitivity(grid, number):
    _, mask = prepare(grid)
    result = []
    for amp in (20, 40):
        trial = grid.copy()
        poses = inject(trial, np.random.default_rng(30261200+number), amp)
        valid = [p for p in poses if complete(mask, p[0], p[1], .93*p[2]+2)]
        hits, _ = pyramid_scan(trial)
        found = len(matches(valid, hits))
        result.append(dict(dn=amp, attempted=len(poses), valid=len(valid), matched=found,
                           unmatched=len(hits)-found))
    return result


def assess(key, group, window, first, second):
    tile = dict(window=window, **bounds(window))
    grids = [metric(raw, tile) for raw in (first, second)]
    (primary, a), (other, b) = [mask_seams(g) for g in grids]
    if primary.shape != other.shape:
        raise ValueError('Views are not registered')
    hits, counts = search(primary)
    for hit in hits:
        check(hit, hit['kind'], tile, primary.shape, other)
    for kind in ('pyramid', 'grid'):
        best = counts[kind]['best']
        if best:
            check(best, kind, tile, primary.shape, other)
    record = dict(id=key, group=group, window=window, shape=list(primary.shape),
                  looks=list(LOOKS[::-1] if group == 'known' else LOOKS),
                  sha256=[digest(first), digest(second)], masks=[a, b],
                  opposite_valid=int(np.isfinite(other).sum()), counts=counts, hits=hits)
    if group != 'known':
        record['injections'] = sensitivity(primary, int(key[2:]))
    return record


def summary(records):
    out = {}
    for group in GROUPS:
        items = [r for r in records if r['group'] == group]
        hits = [h for r in items for h in r['hits']]
        row = dict(fields=len(items), valid=sum(r['counts']['valid'] for r in items),
                   tested=sum(r['counts']['pyramid']['tested'] for r in items),
                   proposals=sum(r['counts']['grid']['proposals'] for r in items),
                   hits=len(hits), untestable=sum(h['opposite_score'] is None for h in hits),
                   repeated=sum(h['opposite_score'] is not None and
                                h['opposite_score'] >= (LIMIT if h['kind'] == 'pyramid' else GRID_LIMIT)
                                for h in hits))
        out[group] = row
    return out


def survey(download=False, progress=None):
    if not __debug__:
        raise RuntimeError('Source checks require Python assertions')
    cv.setNumThreads(1)
    records = []
    for series in (known_views(), new_views(download)):
        for args in series:
            rec = assess(*args)
            records.append(rec)
            if progress:
                progress(rec)
    if len(records) != N+2:
        raise ValueError('Incomplete series')
    hits = [dict(scene=r['id'], **hit) for r in records for hit in r['hits']]
    hits.sort(key=lambda hit: (hit['tier'], -hit['score'], hit['scene']))
    return dict(sources={k: {n: META[k][n] for n in ('url', 'etag', 'transform')} for k in LOOKS},
                thresholds=dict(pyramid=LIMIT, grid=GRID_LIMIT),
                summary=summary(records), hits=hits, scenes=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--check', action='store_true')
    choice.add_argument('--out', type=Path)
    opt = parser.parse_args()
    result = survey(opt.download, lambda r: print(r['id'], r['counts']['pyramid']['tested'],
                                                 len(r['hits']), flush=True))
    if opt.check:
        if result != read_json(FOLDER/'run.json'):
            raise SystemExit('Survey differs from the archived result')
    else:
        with opt.out.open('x', encoding='utf8') as f:
            print(json.dumps(result, indent=2, allow_nan=False), file=f)
    print(result['summary'])
