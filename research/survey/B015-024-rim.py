"""Exploratory edge test for the native GTDR points in V015-025.

Run after the water analysis and a verified local FMAP and StereoLook replay.
Output coordinates are zero-based. Only side-sharing raster cells count.
"""
from collections import Counter
import json
import math
import runpy

import numpy as np

from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.pyramids import square_pixels
from tools.radar_reading import native_heights
from tools.survey_stereo import stereo_extent, stereo_tiles, stereolook

JOB = 'B015-024'
TARGET = 'V015-025'
prior = runpy.run_path(str(g.SURVEY / 'B036-056-water.py'))
MOVES = dict(north=(-1, 0), east=(0, 1), south=(1, 0), west=(0, -1))


def components(points):
    sizes = []
    left = set(points)
    while left:
        todo, size = [left.pop()], 0
        while todo:
            i, j = todo.pop()
            size += 1
            for di, dj in MOVES.values():
                k = i+di, j+dj
                if k in left:
                    left.remove(k)
                    todo.append(k)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def rim(terrain, bounds, level):
    z, rows, cols = prior['cells'](terrain, bounds)
    rows, cols = rows.tolist(), cols.tolist()
    dry = {(rows[i], cols[j]) for i, j in np.argwhere((z != -32768) & (z >= level))}
    boundary = {}
    for name, (di, dj) in MOVES.items():
        outside = sorted((i+di, j+dj) for i, j in dry
                         if i+di not in rows or j+dj not in cols)
        boundary[name] = [[i, j, int(terrain[i, j])] for i, j in outside]
    return dict(levelM=level, dry=len(dry), components=components(dry),
                outside=boundary, dryNeighbours={k: sum(z >= level for i, j, z in seq)
                                                for k, seq in boundary.items()})


def report():
    water_path = g.SURVEY / (JOB+'-water.json')
    water = g.read(water_path)
    assert water['job'] == JOB and water['boundary']['window'] == TARGET
    native = native_heights()
    bounds = next(w['boundsDeg'] for w in water['windows'] if w['id'] == TARGET)
    x0, y0, dx, dy = prior['coordinates'](bounds, native.shape)
    levels = [water[m]['700'] for m in ['nativeLevelM', 'comparisonLevelM']]
    boundary = [rim(native, bounds, level) for level in levels]
    tiles = g.windows(JOB)
    stereo = stereolook(JOB, stereo_extent(tiles), False)
    batch = g.read(review.path_for(JOB, review.method()))
    assert batch['job'] == JOB and batch['payload_sha256'] == g.identity(batch['records'])
    record = next(r for r in batch['records'] if r['id'] == TARGET)
    h, w = record['shape']
    raw = next(a for t, a in zip(tiles, stereo_tiles(stereo, tiles), strict=True) if t['id'] == TARGET)
    rasters = {side: visual_sheets.grid(record, side) for side in g.LOOKS}
    rasters['StereoLook'] = square_pixels(raw, w)
    rows = []
    counts = Counter({k: 0 for k in rasters})
    for i, j, height in water['boundary']['dryRowColHeightM']:
        assert native[i, j] == height >= levels[0]
        x = math.floor(((j-x0) % native.shape[1])*w/dx)
        y = math.floor((i-y0)*h/dy)
        assert 0 <= x < w and 0 <= y < h
        valid = [k for k, a in rasters.items() if np.isfinite(a[y, x])]
        counts.update(valid)
        rows.append([i, j, height, x, y, valid])
    assert len(rows) == boundary[0]['dry']
    return dict(job=JOB, window=TARGET, postHoc=True, gelM=700, addedAreaKm2=0,
                waterSHA256=g.digest(water_path.read_bytes()), source=batch['payload_sha256'],
                stereoSHA256=g.digest(stereo.tobytes()), boundary=boundary,
                columns=['row', 'column', 'heightM', 'x', 'y', 'validLooks'],
                rows=rows, validAtCentres=counts)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
