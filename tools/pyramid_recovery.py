"""Paired sensitivity check on the original pilot backgrounds and placements."""
from collections import Counter
import json
import math

import cv2 as cv
import numpy as np

from tools.pyramid_atlas import ATLAS, read_tile
from tools.pyramid_injection import inject
from tools.pyramid_layers import pyramid_scan
from tools.pyramid_grid import grid_scan
from tools.pyramids import array_scan


def matches(truth, rows):
    remaining = list(truth)
    for p in rows:
        for x, y, d, t in remaining:
            if (math.hypot(p['x']-x, p['y']-y) <= .15*d
                    and abs(p['side_px']/d-1) <= .2 and abs((p['deg']-t+45)%90-45) <= 10):
                remaining.remove((x, y, d, t))
                break
    return set(truth) - set(remaining)


def compare():
    cv.setNumThreads(1)
    sites = json.loads((ATLAS/'registered.json').read_text())
    for amplitude in (80, 40, 20):
        counts = Counter()
        for i, site in enumerate(sites):
            grid = read_tile(site['tile'])
            truth = inject(grid, np.random.default_rng(749021+i), amplitude)
            old, _ = array_scan(grid, 'radar')
            new, _ = pyramid_scan(grid)
            a, b = matches(truth, old), matches(truth, new)
            counts.update(trials=len(truth), pilot=len(a), layered=len(b), gained=len(b-a),
                          lost=len(a-b), pilot_extra=len(old)-len(a), layered_extra=len(new)-len(b))
        yield dict(amplitude=amplitude, **counts)


def grid_trials():
    """Four rotated six-line grids per real background. Also test isolated crosses."""
    cv.setNumThreads(1)
    sites = json.loads((ATLAS/'registered.json').read_text())
    y, x = np.mgrid[-128:128, -128:128]
    for amplitude, cross in ((80, False), (40, False), (80, True)):
        counts = Counter(trials=0, recovered=0, extra=0)
        for i, site in enumerate(sites):
            grid = read_tile(site['tile'])
            for k, dx in enumerate([20, 32, 48, 62]):
                patch = grid[240:496, 40+335*k:296+335*k]
                if not np.isfinite(patch).all():
                    counts['skipped'] += 1
                    continue
                a = (7 + 11*i + 19*k) % 90
                t = np.deg2rad(a)
                u, v = x*np.cos(t)+y*np.sin(t), y*np.cos(t)-x*np.sin(t)
                dy = dx+6
                p = abs(u) if cross else np.minimum(abs(u), abs(abs(u)-dx))
                q = abs(v) if cross else np.minimum(abs(v), abs(abs(v)-dy))
                lines = np.maximum(np.exp(-.5*(p/1.35)**2)*(abs(v) <= dy),
                                   np.exp(-.5*(q/1.35)**2)*(abs(u) <= dx))
                z = np.clip(patch + (-1)**(i+k)*amplitude*lines, 1, 255)
                rows, _ = grid_scan(z.astype('f'))
                counts['trials'] += 1
                found = not cross and any(
                    math.hypot(r['x']-128, r['y']-128) <= 3
                    and abs((r['deg']-a+45)%90-45) <= 5
                    and all(abs(m-n) <= 4 for m, n in zip(
                        sorted((r['width_px'], r['height_px'])), (2*dx, 2*dy)))
                    for r in rows)
                counts['recovered'] += int(found)
                counts['extra'] += len(rows)-int(found)
        yield dict(amplitude=amplitude, pattern='cross' if cross else 'grid', **counts)


if __name__ == '__main__':
    print(json.dumps(dict(pyramid=list(compare()), grid=list(grid_trials())), indent=2))
