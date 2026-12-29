"""Batch search in local, north-up, metric single-band rasters. One JSON line per scene."""
import os
# One compute thread per file worker. Avoid oversubscribing large archive runs.
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(var, '1')

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import time

import cv2 as cv
import numpy as np
import rasterio
from rasterio.windows import Window

from tools.pyramids import scan


def giza_profile(relief_m, side_m):
    """Compare fitted relief to historical ideal forms, once per fit.

    Reference heights and sides in inches, GIZA 07 data/scales.v1.json.
    Residuals are signed differences in H/L, not significance scores.
    """
    refs = dict(Cheops=5776/9068.8, Chephren=5664/8474.9, Mykerinos=2564/4153.6)
    ratio = relief_m / side_m
    return dict(height_over_side=ratio, slope_deg=math.degrees(math.atan(2*ratio)),
                delta={name: ratio-target for name, target in refs.items()})


def giza_scene(grid, transform):
    """One locked prediction per scene. Keep negative diagnostic scores."""
    from tools.giza_geometry import (
        B_RATIO, C_RATIO, LIMIT, Raster, measure as scores_at, solve, verdict,
    )
    raster = Raster(grid)
    pair, n, revised, additional = solve(raster)
    counts = dict(pixels=grid.size, valid=int(np.isfinite(grid).sum()), pairs=n, extra_pairs=additional)
    report = dict(threshold=LIMIT, coarse=None, refined=None)
    for name, fit in (('coarse', pair), ('refined', revised)):
        if fit is None:
            continue
        scores = scores_at(raster, fit)
        marks = {}
        for label, p, k, value in zip(('A', 'B', 'C', 'reflected_C'),
                                     (fit.a, fit.b, fit.c, fit.mirror),
                                     (1, B_RATIO, C_RATIO, C_RATIO), scores):
            x = transform.c + (p.real+.5)*transform.a
            y = transform.f + (p.imag+.5)*transform.e
            marks[label] = dict(x=p.real, y=p.imag, easting_m=x, northing_m=y,
                                side_m=abs(fit.axis)*k*transform.a, score=value)
        report[name] = dict(points=marks, angle_deg=float(np.angle(fit.axis, deg=True)) % 360,
                            **verdict(scores))
    # Keep the predeclared single test separate from the exploratory refinement.
    hits = [report['coarse']] if pair and report['coarse']['layout'] else []
    return hits, counts, report


def measure(path, kind, tile=2048, max_side=160, nodata=None):
    """Use finite heights in the DEM's vertical units or 8-bit backscatter DN."""
    cv.setNumThreads(1)
    start = time.perf_counter()
    reads = 0
    with rasterio.open(path) as src:
        t = src.transform
        if not (src.crs and src.crs.is_projected and src.crs.linear_units_factor[1] == 1
                and t.b == t.d == 0 and t.a > 0 and math.isclose(t.a,-t.e,rel_tol=1e-5)):
            raise ValueError('Reproject to north-up square metre grid first')
        if src.count != 1 or (kind in ('radar', 'giza', 'layered') and src.dtypes[0] != 'uint8'):
            raise ValueError('Expected a single band, radar in 8-bit DN')
        if np.issubdtype(np.dtype(src.dtypes[0]), np.complexfloating):
            raise ValueError('Convert complex samples to real measurements first')
        # Map units in a simple cylindrical raster stretch east-west at high
        # latitude. The bundled atlas corrects this separately in read_tile().
        proj = src.crs.to_dict()
        if proj.get('proj') == 'eqc':
            raise ValueError('Use atlas mode or reproject equirectangular data locally')

        scale, offset = src.scales[0], src.offsets[0]
        if not math.isfinite(scale) or not math.isfinite(offset) or scale == 0:
            raise ValueError('Invalid band calibration')

        def read(x,y,w,h):
            nonlocal reads
            values = src.read(1,window=Window(x,y,w,h),masked=True)
            if nodata is not None:
                values = np.ma.masked_where(values.data == nodata, values)
            if kind == 'dem':
                values = values.astype('float64') * scale + offset
            data = values.astype('float32').filled(np.nan)
            reads += w*h
            return data

        extra = {}
        if kind == 'giza':
            if max_side != 160 or max(src.shape) > tile or tile > 4096:
                raise ValueError('Giza uses one scene per file, max-side 160 and '
                                 'both dimensions <= tile <= 4096')
            rows, counts, report = giza_scene(read(0, 0, src.width, src.height), t)
            extra['giza'] = report
        else:
            if kind == 'layered':
                from tools.pyramid_layers import search
                if max_side != 160 or max(src.shape) > tile or tile > 4096:
                    raise ValueError('Layered search uses a full scene with max-side 160 and '
                                     'both dimensions <= tile <= 4096')
                rows, counts = search(read(0, 0, src.width, src.height))
            else:
                rows, counts = scan(read, src.shape, kind, max_side, tile)
            for p in rows:
                x = t.c+(p['x']+.5)*t.a
                y = t.f+(p['y']+.5)*t.e
                p.update(easting_m=x, northing_m=y, side_m=p['side_px']*t.a)
                unit = (src.units[0] or '').strip().lower()
                if kind == 'dem' and unit in {'m', 'metre', 'meter', 'metres', 'meters'}:
                    p['giza_profile'] = giza_profile(p['relief'], p['side_m'])
        return dict(path=str(path), kind=kind, driver=src.driver, crs=src.crs.to_wkt(),
                    transform=list(t), shape=list(src.shape), scale=src.scales[0],
                    offset=src.offsets[0], units=src.units[0], nodata=str(src.nodata),
                    extra_nodata=nodata, tile_px=tile, max_side_px=max_side, counts=counts,
                    read_px=reads, seconds=round(time.perf_counter()-start,4), hits=rows, **extra)


def process(task):
    path, kind, tile, limit, missing = task
    try:
        return measure(path,kind,tile,limit,missing)
    except (ValueError, OSError, rasterio.errors.RasterioError) as err:
        return dict(path=str(path), error=str(err))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='+',type=Path)
    parser.add_argument('--kind', required=True, choices=['layered','radar','dem','giza'])
    parser.add_argument('--tile', type=int, default=2048)
    parser.add_argument('--max-side', type=int, default=160)
    parser.add_argument('--nodata', type=float, help='Additional invalid value, e.g. 0 for FMAP')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--out', type=Path, required=True)
    opt = parser.parse_args()
    if opt.jobs < 1 or opt.tile < 64 or not 20 <= opt.max_side <= 1024:
        parser.error('jobs >= 1, tile >= 64 and 20 <= max-side <= 1024 required')
    if opt.nodata is not None and not math.isfinite(opt.nodata):
        parser.error('Nonfinite samples are always masked')
    if any(not p.is_file() for p in opt.paths):
        parser.error('Supply local raster files')
    tasks = [(p,opt.kind,opt.tile,opt.max_side,opt.nodata) for p in opt.paths]
    failed = 0
    with opt.out.open('x',encoding='utf8') as output:
        with ProcessPoolExecutor(max_workers=opt.jobs) as pool:
            for row in pool.map(process,tasks):
                failed += int('error' in row)
                print(json.dumps(row,allow_nan=False),file=output,flush=True)
                print(row['path'],row.get('error',row.get('counts')),flush=True)
    if failed:
        raise SystemExit(f'{failed} inputs failed, see output for details')


if __name__ == '__main__':
    main()
