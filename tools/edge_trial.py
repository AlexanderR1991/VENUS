"""Spatial follow-up to the frozen Giza scan. No network or data writes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from tools.giza_geometry import C_RATIO, LIMIT, PROFILE, Raster, edge_values, solve
from tools.giza_pilot import ROOT, location, metric_grid, plant

RESEARCH = ROOT / 'research'
D = 6051000 * np.pi/180
NORMALS = np.array([1, 1j, -1, -1j])
# Inside the edge, then the two extensions. The central taps are identical
# to giza_geometry.edge_values. The same test applies to the mirror point.
LINES = NORMALS[:, None, None, None] * (
    PROFILE + 1j*np.array([0, -.93, .93])[:, None, None])


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def sources():
    ew = read_json(RESEARCH/'east-west/results.json')
    for row in ew['strips']:
        yield (row['file'][:-4], RESEARCH/'east-west'/row['file'], row)
    for row in read_json(RESEARCH/'holdout.json'):
        name = row['target']+'-external'
        yield (name, RESEARCH/(name+'.png'), row)


def bounds(window):
    x, y, w, h = window
    transform = read_json(ROOT/'atlas/sources.json')['Left']['transform']
    dx, rx, lon, ry, dy, lat = transform[:6]
    if (dx, rx, ry, dy) != (75, 0, 0, -75):
        raise ValueError('Unexpected FMAP grid')
    return dict(north=(lat+y*dy)/D, south=(lat+(y+h)*dy)/D,
                west=(lon+x*dx)/D, east=(lon+(x+w)*dx)/D)


def load_strip(path, row):
    with Image.open(path) as im:
        dn = np.array(im)
    if (dn.dtype != np.uint8 or list(dn.shape[::-1]) != row['window'][2:]
            or hashlib.sha256(dn.tobytes()).hexdigest() != row['sha256']):
        raise ValueError('Wrong strip geometry or checksum: '+str(path))
    return dn


def panels(dn, row):
    x, y, w, h = row['window']
    if w < 4 or h not in (384, 768) or dn.shape != (h, w):
        raise ValueError('Expected four columns of atlas fields')
    for j in range(h//384):
        for i in range(4):
            part = dn[j*384:(j+1)*384, i*w//4:(i+1)*w//4]
            window = [x+i*w//4, y+j*384, part.shape[1], 384]
            yield 'AB'[j]+str(i+1), part, bounds(window)


def line_test(raster, image, centre, axis):
    if not raster.valid(np.array(centre), abs(axis)):
        return None
    cover = bool(raster.valid(np.array(centre), abs(axis)*1.52/.85))
    # Do not evaluate the outer parts at all if the halo is incomplete.
    pts = centre + axis*(LINES if cover else LINES[:, :1])
    v = ndi.map_coordinates(image, (pts.imag, pts.real), order=1, prefilter=False)
    d = (3*(v[..., 0]-v[..., 1]) - (v[..., 2]-v[..., 3])) / 2
    strength = abs(d.mean(-1))/np.sqrt((d*d).mean(-1) + 100)
    central = strength[:, 0]
    if not np.isclose(central.min(), edge_values(image, centre, axis), atol=1e-6):
        raise AssertionError('The central profile changed')
    count = int((central >= LIMIT).sum())
    ends = strength[:, 1:].max(1) if cover else None
    closed = int(((central >= LIMIT) & (ends < LIMIT)).sum()) if cover else None
    return dict(edges=[round(float(t), 5) for t in central],
                beyond=[round(float(t), 5) for t in ends] if cover else None,
                supported=count, bounded=closed)


def decisions(anchors, sides):
    if sides is None:
        return None
    return dict(strict=anchors and sides['supported'] == 4,
                open3=anchors and sides['supported'] >= 3,
                bounded3=(anchors and sides['bounded'] >= 3)
                if sides['bounded'] is not None else None)


def inspect(raster, fit, tile):
    if fit is None:
        return None
    axis = fit.axis*C_RATIO
    image = raster.smooth(fit.nominal*C_RATIO)
    result = dict(pair=[round(fit.a_score, 5), round(fit.b_score, 5)],
                  pair_pass=fit.value >= LIMIT, side_a_km=round(abs(fit.axis)*.075, 5),
                  angle_deg=round(float(np.angle(fit.axis, deg=True)) % 360, 5),
                  centres=[location(p, tile, raster.dn.shape)
                           for p in (fit.a, fit.b, fit.c, fit.mirror)])
    for name, pos in (('c', fit.c), ('mirror', fit.mirror)):
        line = line_test(raster, image, pos, axis)
        if line is None:
            raise AssertionError('Invalid prediction despite pair eligibility')
        result[name] = dict(**line, **decisions(result['pair_pass'], line))
    return result


def observe(grid, tile):
    raster = Raster(grid)
    coarse, n, refined, m = solve(raster)
    return dict(pairs=n, additional=m, coarse=inspect(raster, coarse, tile),
                refined=inspect(raster, refined, tile))


def patch(ab, centre, axis, polarity, side_index, mode):
    """Keep A and B fixed. Fade a side to the untouched background over 32%."""
    if mode == 'absent':
        return ab
    y, x = np.indices(ab.shape)
    u = (x + 1j*y - centre)/axis/NORMALS[side_index]
    a, b = u.real, u.imag
    dist = np.maximum(abs(a), abs(b))
    amplitude = (dist <= .5).astype(float)
    if mode in ('one', 'two'):
        amplitude *= np.clip((.5-a)/.32, 0, 1)
        if mode == 'two':
            amplitude *= np.clip((.5-b)/.32, 0, 1)
    elif mode == 'network':
        # Same four lines around the central cell, continuing past its corners.
        amplitude = np.where((abs(a) <= .5) == (abs(b) <= .5), 1., -1.) * (dist <= 1.55)
    elif mode != 'intact':
        raise ValueError(mode)
    return np.clip(ab + 85*polarity*amplitude, 1, 255).astype('f')


def accuracy(fit, truth, side):
    if fit is None:
        return False, False
    a, b, c = truth
    pair = bool(fit.value >= LIMIT and max(abs(fit.a-a), abs(fit.b-b)) <= .15*side)
    return pair, bool(pair and abs(fit.c-c) <= .15*side*C_RATIO)


def trial_outcome(grid, fit, truth, side):
    if fit is None:
        return None
    pair, located = accuracy(fit, truth, side)
    raster = Raster(grid)
    smoothed = raster.smooth(fit.nominal*C_RATIO)
    result = dict(pair_found=pair, located=located)
    for name, pos in (('c', fit.c), ('mirror', fit.mirror)):
        result[name] = decisions(fit.value >= LIMIT,
                                 line_test(raster, smoothed, pos, fit.axis*C_RATIO))
    return result


def trial(grid, index):
    rng = np.random.default_rng(481230 + index)
    side, angle = int(rng.integers(48, 61)), float(rng.uniform(0, 360))
    offset = complex(int(rng.integers(-4, 5)), int(rng.integers(-4, 5)))
    sign = (-1)**index
    ab, truth = plant(grid, side, angle, False, sign, 85, offset)
    axis = side*C_RATIO*np.exp(1j*np.deg2rad(angle))
    locked = solve(Raster(ab))[2]
    result = dict(seed=481230+index, side=side, deg=round(angle, 6), fade=index % 4)
    for mode in ('absent', 'intact', 'one', 'two', 'network'):
        work = patch(ab, truth[2], axis, sign, index % 4, mode)
        result[mode] = trial_outcome(work, locked, truth, side)
        if mode == 'one':
            # Verify the faded side at the true coordinates, separately from
            # prediction error, then repeat the complete search from scratch.
            r = Raster(work)
            probe = line_test(r, r.smooth(side*C_RATIO), truth[2], axis)
            result['at_truth'] = probe['edges']
            result['rerun'] = trial_outcome(work, solve(r)[2], truth, side)
    return result

def run(which):
    start = 0
    for i, (name, path, row) in enumerate(sources()):
        if i != which:
            start += sum(p['missing'] == 0 for p in row['panels'])
            continue
        dn = load_strip(path, row)
        tile = bounds(row['window'])
        record = dict(strip=name, source_sha256=row['sha256'], window=row['window'],
                      whole=observe(metric_grid(dn, tile), tile), fields=[])
        for j, (field, part, sub) in enumerate(panels(dn, row)):
            missing = int((part == 0).sum())
            if missing != row['panels'][j]['missing']:
                raise ValueError('Mask differs from source record')
            cell = dict(field=field, missing=missing)
            if not missing:
                grid = metric_grid(part, sub)
                cell['observed'] = observe(grid, sub)
                cell['trial'] = trial(grid, start)
                start += 1
            record['fields'].append(cell)
        return record
    raise ValueError('Unknown strip')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strip', type=int, choices=range(6))
    parser.add_argument('--check', action='store_true')
    opt = parser.parse_args()
    for i in range(6) if opt.strip is None else [opt.strip]:
        rec = run(i)
        print('STRIP', json.dumps({k: v for k, v in rec.items() if k != 'fields'},
                                  allow_nan=False, separators=(',', ':')))
        for item in rec['fields']:
            print('FIELD', json.dumps(item, allow_nan=False, separators=(',', ':')))
        if opt.check:
            expected = read_json(RESEARCH/'giza-edges'/(rec['strip']+'.json'))
            if expected != rec:
                raise SystemExit('Mismatch in ' + rec['strip'])
