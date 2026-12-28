"""Run the locked Giza geometry test on the seven registered FMAP windows."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from tools.giza_geometry import (
    AB, BC, B_RATIO, C_RATIO, SIZES, INTERMEDIATE, ANGLES, LIMIT, Raster, measure, solve, verdict,
)

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / 'atlas'
# Varied orientation, size and contrast polarity. Some are between grid steps.
TRIALS = ((48, 0), (68, 17), (88, 30), (116, 44), (64, 60), (92, 78), (120, 90))


def metric(tile):
    with Image.open(ATLAS/'tiles'/(tile['stem']+'.png')) as im:
        data = np.asarray(im)
    if (data.dtype != np.uint8 or list(data.shape[::-1]) != tile['window'][2:]
            or hashlib.sha256(data.tobytes()).hexdigest() != tile['sha256']):
        raise ValueError('FMAP bytes differ: ' + tile['stem'])
    return metric_grid(data, tile)


def metric_grid(data, tile):
    """Average a verified 8-bit strip or subwindow to local metric spacing."""
    mid = (tile['north'] + tile['south']) / 2
    width = round(data.shape[1] * np.cos(np.deg2rad(mid)))
    # Exact horizontal box averages on the local metric grid, including a
    # conservative veto for any overlap with a zero-valued source pixel.
    edges = np.linspace(0, data.shape[1], width+1)
    left = np.floor(edges[:-1]).astype(int)
    right = np.ceil(edges[1:]).astype(int)
    missing = np.pad((data == 0).cumsum(1), ((0, 0), (1, 0)))
    cdf = np.pad(data.cumsum(1, dtype=float), ((0, 0), (1, 0)))
    values = cdf[:, left] + data[:, left]*(edges[:-1]-left)
    grid = np.diff(np.column_stack((values, cdf[:, -1])), axis=1) / np.diff(edges)
    grid[missing[:, right] != missing[:, left]] = np.nan
    return grid.astype('f')


def readings(s, fit):
    scores = measure(s, fit)
    return dict(scores=[round(v, 5) if v is not None else None for v in scores],
                **verdict(scores))


def location(p, tile, shape):
    h, w = shape
    lat = tile['north'] - (p.imag+.5)/h * (tile['north']-tile['south'])
    lon = tile['west'] + (p.real+.5)/w * (tile['east']-tile['west'])
    return [round(lat, 6), round(lon % 360, 6)]


def fixed_result(site, z, primary, fit):
    if fit is None:
        return None
    tile = site['tile']
    points = [fit.a, fit.b, fit.c, fit.mirror]
    result = dict(nominal_px=fit.nominal, side_a_km=round(abs(fit.axis)*.075, 4),
                  angle_deg=round(float(np.angle(fit.axis, deg=True)) % 360, 4),
                  centres=[location(p, tile, z.shape) for p in points],
                  first=readings(primary, fit), opposite=None)
    if 'comparison' in site:
        t = site['comparison']
        if (t['look'] == tile['look']
                or any(tile[k] != t[k] for k in ('window', 'north', 'south', 'west', 'east'))):
            raise ValueError('Opposite look must use the same footprint')
        result['opposite'] = readings(Raster(metric(t)), fit)
    return result


def observe(site, z):
    primary = Raster(z)
    fit, count, revised, additional = solve(primary)
    return dict(id=site['id'], name=site['name'], pairs=count, extra_pairs=additional,
                result=fixed_result(site, z, primary, fit),
                refined=fixed_result(site, z, primary, revised))


def plant(z, side, deg, third=True, polarity=1, amplitude=85, offset=0j):
    """Flat bright/dark test patches. Keep holes and the real terrain texture."""
    h, w = z.shape
    axis = side * np.exp(1j*np.deg2rad(deg))
    a = (w-1+1j*(h-1))/2 - (AB+BC)*axis/2 + offset
    b = a + AB*axis
    c = b + BC*axis
    work = z.copy()
    for pos, ratio, sign in ((a, 1, 1), (b, B_RATIO, -1), (c, C_RATIO, 1))[:3 if third else 2]:
        radius = int(side*ratio*.72)+2
        x, y = round(pos.real), round(pos.imag)
        win = np.s_[y-radius:y+radius+1, x-radius:x+radius+1]
        yy, xx = np.mgrid[win]
        local = (xx + 1j*yy - pos) / (axis * ratio)
        inside = np.maximum(abs(local.real), abs(local.imag)) <= .5
        work[win][inside] += polarity * sign * amplitude
    return np.clip(work, 1, 255), (a, b, c)


def recovery(raster, fit, side, truth, third):
    if fit is None:
        return dict(pair_recovered=False, full_recovered=False if third else None, measurement=None)
    error = [abs(p-q)/side for p, q in zip((fit.a, fit.b, fit.c), truth)]
    result = readings(raster, fit)
    pair_ok = bool(max(error[:2]) <= .15 and fit.value >= LIMIT)
    return dict(pair_recovered=pair_ok, full_recovered=bool(
        third and pair_ok and error[2] <= .15*C_RATIO and result['layout']) if third else None,
        error_a_units=[round(float(v), 4) for v in error], measurement=result)


def injection(z, index, third, fresh=False, amplitude=85, seed=632411):
    side, deg = TRIALS[index]
    offset = 0j
    if fresh:
        rng = np.random.default_rng(seed + index)
        side, deg = int(rng.integers(52, 109)), float(rng.uniform(0, 360))
        offset = complex(int(rng.integers(-215, 216)), int(rng.integers(-33, 34)))
    work, truth = plant(z, side, deg, third, (-1)**index, amplitude, offset)
    raster = Raster(work)
    fit, _, revised, _ = solve(raster)
    return dict(side_px=side, deg=round(deg, 6), amplitude=amplitude,
                offset=[offset.real, offset.imag],
                coarse=recovery(raster, fit, side, truth, third),
                refined=recovery(raster, revised, side, truth, third))


def pilot():
    sites = json.loads((ATLAS/'registered.json').read_text(encoding='utf8'))
    if len(sites) != len(TRIALS):
        raise ValueError('Expected seven study regions')
    records = []
    for i, site in enumerate(sites):
        z = metric(site['tile'])
        rec = observe(site, z)
        rec['trial'] = dict(abc=injection(z, i, True), ab_only=injection(z, i, False),
                            fresh=injection(z, i, True, True),
                            fresh_ab=injection(z, i, False, True),
                            fresh_weak=injection(z, i, True, True, 40),
                            validation=injection(z, i, True, True, seed=903179),
                            validation_ab=injection(z, i, False, True, seed=903179))
        print('GIZA_SITE', json.dumps(rec, allow_nan=False, separators=(',', ':')), flush=True)
        records.append(rec)
    return dict(model='GIZA-FMAP-01', nominal_px=list(SIZES),
                intermediate_px=list(INTERMEDIATE), angles=list(ANGLES),
                threshold=LIMIT, order=['A', 'B', 'C', 'reflected_C'],
                coordinates='lat, lon east deg', sites=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--check', type=Path)
    args = parser.parse_args()
    report = pilot()
    if args.check and json.loads(args.check.read_text(encoding='utf8')) != report:
        raise SystemExit('Mismatch with recorded Giza pilot')
    if args.out:
        args.out.write_text(json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False)+'\n',
                            encoding='utf8')
