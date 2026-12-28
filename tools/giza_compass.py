"""Compare the ordered Giza layout with two rotated controls on new FMAP windows.

Run python -m tools.giza_compass from the repository root. Only JSON goes to
stdout. The old, freely rotating fits are described separately, never pooled.
"""
import json

import numpy as np

from tools.edge_trial import bounds, load_strip
from tools.giza_geometry import (
    AB, BC, B_RATIO, C_RATIO, INTERMEDIATE, LIMIT, SIZES, Fit, Raster,
    edge_values, proposals,
)
from tools.giza_pilot import ROOT, fixed_result, metric_grid, plant, recovery

IDS = ('PIA00242', 'PIA00218', 'PIA00205', 'PIA00201')
SECTORS = (0, 30, -30)
HALF_WIDTH = 5
NOMINAL = tuple(sorted(SIZES + INTERMEDIATE))
FACTORS = np.arange(940, 1061, 15) / 1000
# Subdivide the side/16 proposal grid into thirds on both axes.
CENTRES = np.array([complex(x, y)/48 for y in (-1, 0, 1) for x in (-1, 0, 1)])


def historical():
    """Count axes, modulo a quarter turn, of previously selected weak pairs."""
    fields = []
    for path in sorted((ROOT/'research/giza-edges').glob('PIA*.json')):
        strip = json.loads(path.read_text(encoding='utf8'))
        fields.extend(f['observed'] for f in strip['fields'] if not f['missing'])
    if len(fields) != 36:
        raise ValueError('Expected the original 36 complete fields')
    counts = []
    for target in SECTORS:
        summary = dict(target_deg=target)
        for stage in ('coarse', 'refined'):
            summary[stage] = sum(
                abs((f[stage]['angle_deg'] - target + 45) % 90 - 45) <= HALF_WIDTH
                for f in fields)
        counts.append(summary)
    return dict(fields=len(fields), period_deg=90, counts=counts)


def select_sector(raster, target, sizes=NOMINAL, offsets=CENTRES):
    """Select by A/B alone. Never swap anchors or add a quarter turn.

    The historical survey frame is treated as cardinal. Positive rotation
    turns clockwise in the local (east, south) image. Test all fixed scales
    at each angle, without continuous optimization or adjustment to C.
    """
    best, count = None, 0
    for side in sizes:
        ga, gb = raster.smooth(side), raster.smooth(side * B_RATIO)
        for deg in range(target - HALF_WIDTH, target + HALF_WIDTH + 1):
            centres = proposals(raster, ga, side, deg)
            if not len(centres):
                continue
            nominal = side * np.exp(1j * np.deg2rad(deg))
            centres = (centres[:, None] + nominal * offsets).ravel()
            a = np.repeat(centres, len(FACTORS))
            axis = nominal * np.tile(FACTORS, len(centres))
            b = a + AB * axis
            length = abs(axis)
            c = b + BC * axis
            mirror = b + (b-a) * (BC/AB).conjugate()
            ok = (raster.valid(a, length) & raster.valid(b, length * B_RATIO)
                  & raster.valid(c, length * C_RATIO) & raster.valid(mirror, length * C_RATIO))
            if not ok.any():
                continue
            a, b, axis = a[ok], b[ok], axis[ok]
            count += len(a)
            sa = edge_values(ga, a, axis)
            sb = edge_values(gb, b, axis * B_RATIO)
            i = np.minimum(sa, sb).argmax()
            fit = Fit(complex(a[i]), complex(b[i]), float(sa[i]), float(sb[i]), side)
            if best is None or fit.value > best.value:
                best = fit
    return best, count


def observe(tile):
    """Read the registered left-look raster and leave missing support open."""
    if tile['look'] != 'Left' or any(
            abs(tile[k]-v) > 1e-8 for k, v in bounds(tile['window']).items()):
        raise ValueError('Unexpected FMAP coordinates or look: ' + tile['id'])
    data = load_strip(ROOT/'site/media/radar'/(tile['id']+'.png'), tile)
    grid = metric_grid(data, tile)
    if grid.shape != (512, 768):
        raise ValueError('Unexpected local grid: ' + tile['id'])
    raster = Raster(grid)
    sectors = []
    for target in SECTORS:
        fit, count = select_sector(raster, target)
        result = fixed_result({'tile': tile}, grid, raster, fit)
        if result is not None:
            result['angle_deg'] %= 360
        sectors.append(dict(target_deg=target, pairs=count, result=result))
    return dict(id=tile['id'], sha256=tile['sha256'], missing=int(np.isnan(grid).sum()),
                sectors=sectors)


def controls():
    """Development examples on one artificial background, no SAR model.

    Compare the original A proposal centres with the fixed 3 by 3 sampling.
    All six smaller nominal sizes are tested at 0 degrees with and without C.
    """
    background = np.random.default_rng(42).integers(100, 151, size=(512, 768)).astype('f')
    trials = []
    for side in NOMINAL[:6]:
        for third in (True, False):
            work, truth = plant(background, side, 0, third=third)
            raster = Raster(work)
            row = dict(side_px=side, third=third)
            for name, offsets in (('initial', np.array([0j])), ('grid', CENTRES)):
                fit, count = select_sector(raster, 0, offsets=offsets)
                row[name] = dict(pairs=count, **recovery(raster, fit, side, truth, third))
            trials.append(row)
    return dict(angle_deg=0, amplitude=85, seed=42, trials=trials)


def report():
    tiles = json.loads((ROOT/'research/compass/windows.json').read_text(encoding='utf8'))
    if sorted(row['id'] for row in tiles) != sorted(IDS):
        raise ValueError('Expected four distinct registered FMAP windows')
    return dict(model='GIZA-FMAP-COMPASS-01', period_deg=360, half_width_deg=HALF_WIDTH,
                angle_step_deg=1, nominal_px=list(NOMINAL), factors=FACTORS.tolist(),
                centre_offsets_per_axis=[-1/48, 0, 1/48],
                threshold=LIMIT, order=['A', 'B', 'C', 'reflected_C'],
                coordinates='lat, lon east deg', windows=[observe(t) for t in tiles],
                synthetic=controls(), exploratory_prior_fields=historical())


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
