"""Repeat the locked north scan on the three Beta extensions.

Search the east-west reflection of the entire template separately, without
changing the threshold or refitting after seeing the third site. The original
PIA00205 window supplies the frame of reference, never additional candidates.
"""
import json

import numpy as np

from tools.edge_trial import bounds, load_strip, read_json
from tools.giza_compass import FACTORS, HALF_WIDTH, NOMINAL, SECTORS, select_sector
from tools.giza_geometry import LIMIT, Raster
from tools.giza_pilot import ROOT, fixed_result, metric_grid

BASE = ROOT / 'research/beta'
OFFSETS = {'north': (0, -512), 'east': (823, 0), 'far': (1646, 384)}


def grid_for(tile):
    seed, = [s for s in read_json(ROOT/'research/compass/windows.json')
             if s['id'] == 'PIA00205']
    x, y, w, h = seed['window']
    dx, dy = OFFSETS[tile['id']]
    if (tile['look'] != 'Left' or tile['window'] != [x+dx, y+dy, w, h]
            or any(abs(tile[k]-v) > 1e-8 for k, v in bounds(tile['window']).items())):
        raise ValueError('Unexpected FMAP footprint or look: ' + tile['id'])
    dn = load_strip(BASE/(tile['id']+'.png'), tile)
    return metric_grid(dn, tile)


def sector(grid, tile, target, flipped, sizes=NOMINAL):
    """Express both searches in true east/south coordinates.

    Reflection across a north-south line reverses rotation. Swapping the
    bounds when georeferencing also maps the pixel-centre offsets back.
    """
    if flipped:
        grid = grid[:, ::-1]
        tile = {**tile, 'west': tile['east'], 'east': tile['west']}
    raster = Raster(grid)
    fit, pairs = select_sector(raster, -target if flipped else target, sizes)
    result = fixed_result({'tile': tile}, grid, raster, fit)
    if result is not None:
        # Clockwise offset of the square edges from the cardinal frame.
        deg = result['angle_deg']
        result['angle_deg'] = round(((-deg if flipped else deg) + 180) % 360 - 180, 4)
    return dict(target_deg=target, flipped=flipped, pairs=pairs, result=result)


def observe(tile):
    grid = grid_for(tile)
    trials = [sector(grid, tile, target, flipped)
              for target in SECTORS for flipped in (False, True)]
    return dict(id=tile['id'], sha256=tile['sha256'], metric_shape=list(grid.shape),
                missing=int(np.isnan(grid).sum()), sectors=trials)


def report():
    tiles = read_json(BASE/'windows.json')
    if sorted(row['id'] for row in tiles) != sorted(OFFSETS):
        raise ValueError('Expected the three extensions of PIA00205')
    lookup = {row['id']: row for row in tiles}
    return dict(model='GIZA-FMAP-COMPASS-01', seed_excluded='PIA00205',
                flipped='Entire layout reflected east-west before rotation',
                half_width_deg=HALF_WIDTH, angle_step_deg=1,
                nominal_px=list(NOMINAL), factors=FACTORS.tolist(),
                threshold=LIMIT, order=['A', 'B', 'C', 'reflected_C'],
                coordinates='lat, lon east deg',
                windows=[observe(lookup[key]) for key in OFFSETS])


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
