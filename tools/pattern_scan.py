"""Inspect a local, projected GeoTIFF crop. Coordinates stay in the source CRS."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
import rasterio

from tools.earth_rings import peaks
from tools.module_rows import scan as rows
from tools.pyramid_layers import LIMIT, verify
from tools.pyramid_refine import scan as squares
from tools.pyramids import prepare


def read_crop(path):
    if not path.is_file():
        raise ValueError('Choose a local GeoTIFF')
    with rasterio.open(path, driver='GTiff') as src:
        t = src.transform
        if not (src.count == 1 and src.crs and src.crs.is_projected and
                src.crs.linear_units_factor[1] == 1 and t.a > 0 and t.e < 0 and
                t.b == t.d == 0 and all(math.isfinite(v) for v in t)):
            raise ValueError('Expected one north-up band in a projected metre CRS')
        if not (64 <= min(src.shape) and max(src.shape) <= 2048):
            raise ValueError('Use a crop with 64–2048 rows and columns')
        if src.scales != (1.,) or src.offsets != (0.,) or np.dtype(src.dtypes[0]).kind not in 'iuf':
            raise ValueError('Convert to unscaled real values before scanning')
        z = src.read(1, masked=True).astype('f').filled(np.nan)
        if not np.isfinite(z).any() or np.isinf(z).any():
            raise ValueError('No valid samples or infinite values')
        return z, src.crs, t


def source(z):
    return dict(valid=int(np.isfinite(z).sum()),
                grid_sha256=hashlib.sha256(z.astype('<f4', copy=False).tobytes()).hexdigest())


def point(t, x, y):
    return [t.c+t.a*(x+.5), t.f+t.e*(y+.5)]


def scan(path, mode, opposite=None):
    if mode not in ('radar', 'relief') or (mode == 'relief' and opposite):
        raise ValueError('Only radar crops support an opposite look')
    z, crs, t = read_crop(path)
    report = dict(mode=mode, shape=z.shape, source=source(z), crs=crs.to_string(),
                  transform=list(t)[:6], unit='m')
    if mode == 'relief':
        report['rings'] = peaks(z, t.a, -t.e)
        for h in report['rings']['hits']:
            h['xy_m'] = point(t, h['col'], h['row'])
        return report
    if not math.isclose(t.a, -t.e, rel_tol=1e-6):
        raise ValueError('Radar requires square cells')
    other = None
    if opposite:
        other, crs2, t2 = read_crop(opposite)
        if (other.shape, crs2, t2) != (z.shape, crs, t):
            raise ValueError('Opposite look must be registered to the same grid')
        report['opposite'] = source(other)
        if np.array_equal(other, z, equal_nan=True):
            raise ValueError('Duplicate imagery is not another look')
    if any(np.nanmin(a) < 0 or np.nanmax(a) > 255 for a in (z, other) if a is not None):
        raise ValueError('Expected radar intensity in [0,255] with gaps marked NoData')
    primary = prepare(z)
    second = prepare(other) if other is not None else None
    old, additions, diagnostic = squares(z)
    report['squares'] = dict(limit=LIMIT, hits=old+additions, diagnostic=diagnostic)
    for h in report['squares']['hits']:
        h['xy_m'] = point(t, h['x'], h['y'])
        h['side_m'] = t.a*h['side_px']
        pose = h['x'], h['y'], h['side_px'], h['deg']
        a = verify(*primary, *pose)
        b = verify(*second, *pose) if second is not None else None
        h['fixed_primary'] = a
        h['fixed_opposite'] = b
        h['both'] = None if a is None or b is None else min(a['score'], b['score']) >= LIMIT
    report['modules'] = rows(z, other)
    for h in report['modules']['hits']:
        h['xy_m'] = [point(t, h['x']+i*h['dx'], h['y']+i*h['dy']) for i in range(4)]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['radar', 'relief'])
    parser.add_argument('input', type=Path)
    parser.add_argument('--opposite', type=Path, help='Registered look for fixed checks only')
    parser.add_argument('--out', type=Path, required=True)
    opt = parser.parse_args()
    if opt.out.exists():
        parser.error('Choose an unused output path')
    cv.setNumThreads(1)
    result = json.dumps(scan(opt.input, opt.mode, opt.opposite), indent=2, allow_nan=False)
    with opt.out.open('x', encoding='utf-8') as out:
        print(result, file=out)


if __name__ == '__main__':
    main()
