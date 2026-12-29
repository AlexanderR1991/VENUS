"""One reproducible multi-channel replay of original FMAP DN. No network or edits."""
from functools import lru_cache

import cv2 as cv
import numpy as np
from tools import survey_contours, survey_directions, survey_shapes
from tools.crossings import windows
from tools.edge_trial import bounds, load_strip
from tools.pyramid_survey import ATLAS, CACHE, metric
from tools.survey_grid import LOOKS


@lru_cache(maxsize=1)
def atlas_paths():
    paths = {}
    for key, path, _, other in windows():
        paths[key, 'Left'] = path
        if other:
            paths[key, 'Right'] = ATLAS/'tiles'/(other['stem']+'.png')
    return paths


def location(key, look):
    return atlas_paths().get((key, look), CACHE/f'{key}-{look}.png')


def measure(row):
    cv.setNumThreads(1)
    raw, grids, results = {}, {}, {}
    key, window = row['id'], row['window']
    for side in LOOKS:
        v = row['views'][side]
        if v['sha256'] is None:
            continue
        meta = dict(window=window, sha256=v['sha256'], **bounds(window))
        raw[side] = load_strip(location(key, side), meta)
        grid = metric(raw[side], meta)
        n = int(np.isfinite(grid).sum())
        if list(grid.shape) != row['shape'] or n != v.get('valid', n):
            raise ValueError(f'Projection or coverage changed for {key} {side}')
        if n:
            grids[side] = grid
    for i, side in enumerate(LOOKS):
        if side not in grids:
            results[side] = None
            continue
        reverse = LOOKS[1-i]
        grid, other = grids[side], grids.get(reverse)
        results[side] = dict(
            valid=int(np.isfinite(grid).sum()),
            directions=survey_directions.scan(raw[side], raw[reverse] if other is not None else None,
                                              row['shape']),
            contours=survey_contours.scan(grid, other),
            shapes=survey_shapes.scan(grid, other))
    return results
