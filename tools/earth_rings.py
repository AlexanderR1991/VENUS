"""Exploratory relief ranking independent of square templates, after inspecting Egypt."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from tools.earth_blind import DX, DY, compare, landmarks, load_giza
from tools.earth_sites import SITES, SHIFT, read_tile, spacing, window

LIMIT_M = 10
RINGS = ((120, 180), (210, 270))


def peaks(grid, dx, dy):
    """At least seven of eight sectors must fall away, at both scales."""
    z = np.asarray(grid, float)
    if (z.ndim != 2 or not np.isfinite(z).all() or
            not all(math.isfinite(v) and 1 <= v <= 40 for v in (dx, dy))):
        raise ValueError('Expected complete elevations at 1–40 m spacing')
    rx, ry = math.ceil(270/dx), math.ceil(270/dy)
    if min(z.shape[0]-2*ry, z.shape[1]-2*rx) <= 0:
        raise ValueError('Incomplete neighbourhood')
    y, x = np.mgrid[-ry:ry+1, -rx:rx+1]
    d = np.hypot(y*dy, x*dx)
    group = (np.floor(np.arctan2(y*dy, x*dx)*4/math.pi+.5).astype(int)) % 8
    masks = [np.where((d >= low) & (d <= high) & (group == k))
             for low, high in RINGS for k in range(8)]
    smooth = ndi.gaussian_filter(z, (20/dy, 20/dx), truncate=2)
    maximum = ndi.maximum_filter(smooth, size=5)
    candidates = []
    # Exclude flat areas once, before extracting expensive per-peak sectors.
    low = ndi.minimum_filter(z, size=(2*ry+1, 2*rx+1))
    possible = (smooth == maximum) & (smooth-low >= LIMIT_M)
    for i, j in zip(*np.where(possible[ry:-ry, rx:-rx])):
        patch = z[i:i+2*ry+1, j:j+2*rx+1]
        height = smooth[i+ry, j+rx]
        drops = np.array([height - np.median(patch[index]) for index in masks])
        support = np.sort(drops.reshape(2, 8), axis=1)[:, 1]
        if min(support) >= LIMIT_M:
            candidates.append(dict(col=int(j+rx), row=int(i+ry),
                                   fall_m=[round(float(m), 2) for m in support]))
    hits = []
    for p in sorted(candidates, key=lambda a: -min(a['fall_m'])):
        if all(math.hypot((q['col']-p['col'])*dx, (q['row']-p['row'])*dy) >= 180
               for q in hits):
            hits.append(p)
    return dict(hits=hits, spacing_m=[dx, dy],
                centres_km2=round((z.shape[0]-2*ry)*(z.shape[1]-2*rx)*dx*dy/1e6, 4))


def evaluate(z, dx, dy, locations):
    ranking = peaks(z, dx, dy)
    ranking['within_60m'] = compare(ranking, locations)
    return ranking


def run(cache):
    cfg = SITES['dahshur']
    dem, digest = read_tile(cfg['tile'], cache)
    dx, dy = spacing(cfg['center'][0])
    giza, source = load_giza()
    result = dict(method='two-rings-v1', exploratory=True, radii_m=RINGS,
                  threshold_m=LIMIT_M, giza_sha256=source, hgt_sha256=digest,
                  giza=evaluate(giza, DX, DY, landmarks()))
    for key, shift in [('dahshur', 0), ('west', -SHIFT), ('east', SHIFT)]:
        z, lat, lon = window(dem, cfg, shift)
        ref = [(name, ((b-lon)*3600+shift)*dx, (lat-a)*3600*dy)
               for name, (a, b) in cfg['markers'].items()]
        result[key] = evaluate(z, dx, dy, ref)
    # First transfer after freezing the two radii, all thresholds and the scoring.
    area = dict(cfg, center=(29.87, 31.22))
    dx, dy = spacing(area['center'][0])
    for key, shift in [('saqqara', 0), ('saqqara_west', -SHIFT), ('saqqara_east', SHIFT)]:
        z, lat, lon = window(dem, area, shift)
        ref = [('Djoser', ((31.21657-lon)*3600+shift)*dx, (lat-29.87122)*3600*dy)]
        result[key] = evaluate(z, dx, dy, ref)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache'/'venus-skadi')
    print(json.dumps(run(parser.parse_args().cache), indent=2, allow_nan=False))
