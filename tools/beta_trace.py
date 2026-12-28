"""Fixed prediction and separate exploratory search on the Beta Regio strip.

Run python -m tools.beta_trace > beta-check.json. No network access.
"""
import json

import numpy as np
from scipy import ndimage as ndi

from tools.edge_trial import bounds, load_strip, read_json
from tools.giza_pilot import ROOT, metric_grid

BASE = ROOT / 'research/beta'
SEED = 'PIA00205'
OFFSETS = {'north': (0, -512), 'seed': (0, 0), 'east': (823, 0), 'far': (1646, 384)}
W, H = 768, 512
STEP = .075
BLOCK = 40
SHIFTS = (0, -48, -32, -16, 16, 32, 48)
TAPS = np.r_[-11:-6, -3:4, 7:12]


def prediction():
    line = read_json(ROOT/'site/media/radar/lines.json')[SEED][0]
    a, b = [line['x'+i]*W + 1j*line['y'+i]*H for i in '12']
    if (line['deg'], line['km']) != (113., 10.8) or abs(abs(b-a)-144) > .001:
        raise ValueError('Seed segment changed')
    return a, (b-a)/abs(b-a)


def frames():
    old = next(r for r in read_json(ROOT/'research/compass/windows.json') if r['id'] == SEED)
    assert old['window'] == [149977, 88456, 823, H]
    rows = {r['id']: r for r in read_json(BASE/'windows.json')}
    for key, (x, y) in OFFSETS.items():
        path = ROOT/'site/media/radar'/(SEED+'.png') if key == 'seed' else BASE/(key+'.png')
        row = old if key == 'seed' else rows[key]
        if (row['window'] != [149977+x, 88456+y, 823, H] or row['look'] != 'Left'
                or any(abs(row[k]-v) > 1e-8 for k, v in bounds(row['window']).items())):
            raise ValueError('Unexpected FMAP window: '+key)
        # One tangent-plane approximation for all tiles. Do not recenter on the neighbours.
        grid = metric_grid(load_strip(path, row), old)
        assert grid.shape == (H, W)
        yield key, grid, x*W/823 + 1j*y, row


def clip(a, u, margin=0):
    """Intersection with image, from west to east. Pixel centres are half-integers."""
    if u.real <= 0 or u.imag <= 0:
        raise ValueError('Expected a line towards the southeast')
    start = max((margin-a.real)/u.real, (margin-a.imag)/u.imag)
    stop = min((W-margin-a.real)/u.real, (H-margin-a.imag)/u.imag)
    return start, stop


def segment(a, b):
    return dict(x1=round(float(a.real/W), 8), y1=round(float(a.imag/H), 8),
                x2=round(float(b.real/W), 8), y2=round(float(b.imag/H), 8),
                km=round(float(abs(b-a)*STEP), 3),
                deg=round(float(np.angle(b-a, deg=True)+90), 3))


def contrast(grid, points, unit):
    z = points[..., None] + 1j*unit*TAPS
    values = ndi.map_coordinates(grid, (z.imag-.5, z.real-.5), order=1, cval=np.nan)
    return values[..., 5:12].mean(-1) - (values[..., :5].mean(-1)+values[..., -5:].mean(-1))/2


def fixed(grid, a, u):
    """Matched support. A missing sample anywhere invalidates that entire paired block."""
    edges = [clip(a+1j*u*d, u, .5) for d in (-59, 59)]
    start, stop = max(x[0] for x in edges), min(x[1] for x in edges)
    # Centre each tap in its one-step support interval.
    count = max(0, int((stop-start)//BLOCK))
    pos = a + u*(start+np.arange(count*BLOCK).reshape(count, BLOCK)+.5)
    z = contrast(grid, pos[None, :, :]+1j*u*np.array(SHIFTS)[:, None, None], u)
    valid = np.isfinite(z).all((0, 2))
    keep = (z.mean(2) >= 12) & ((z > 0).mean(2) >= .6) & valid
    tallies = keep.sum(1).tolist()
    n, bright = int(valid.sum()), tallies[0]
    passed = n >= 3 and bright*3 >= n*2 and bright > max(tallies[1:])
    blocks = []
    for i, block in enumerate(pos):
        data = segment(block[0]-.5*u, block[-1]+.5*u)
        if valid[i]:
            data.update(contrast=round(float(z[0, i].mean()), 3),
                        positive=int((z[0, i] > 0).sum()), bright=bool(keep[0, i]))
        else:
            data.update(contrast=None, positive=None, bright=None)
        blocks.append(data)
    return dict(n=n, missing=count-n, bright=bright, controls=tallies[1:],
                passed=passed if n >= 3 else None, blocks=blocks)


def exploratory(grid, a, u):
    """Free nearby search after seeing the first images. No gap filling."""
    # For 40-step chords search the whole transverse profile once, then interpolate
    # the contrast for different chord slopes. The normal is always the seed normal.
    start, stop = clip(a, u)
    width = np.arange(-96, 97)
    along = np.arange(BLOCK) + .5
    slopes = np.arange(-12, 13, 2)
    offsets = (width[:, None, None] + slopes[None, :, None]*(along/BLOCK-.5))
    rows = np.broadcast_to(np.arange(BLOCK), offsets.shape)
    candidates = []
    for t in np.arange(start-BLOCK, stop+BLOCK, BLOCK):
        pos = a + u*(t+along[:, None]+1j*width)
        profile = contrast(grid, pos, u)
        trace = ndi.map_coordinates(profile, (rows, offsets+96), order=1, cval=np.nan)
        means = trace.mean(2)
        accepted = (means >= 22) & ((trace > 8).mean(2) >= .8)
        # A clipped profile can bias the fit to an artificial tilt. Require a
        # fully measurable parallel reference at the same transverse midpoint.
        accepted &= np.isfinite(means[:, len(slopes)//2, None])
        if not accepted.any():
            candidates.append(None)
            continue
        i, j = np.unravel_index(np.where(accepted, means, -np.inf).argmax(), means.shape)
        d, tilt = width[i], slopes[j]/2
        p = a + u*(t+1j*(d-tilt))
        q = a + u*(t+BLOCK+1j*(d+tilt))
        candidates.append((p, q, d, means[i, j]))
    # No isolated peaks. Do not join the ends across rejected blocks.
    output = []
    for i, item in enumerate(candidates):
        if item is None:
            continue
        p, q, d, score = item
        prev = candidates[i-1] if i else None
        nxt = candidates[i+1] if i+1 < len(candidates) else None
        if (prev and abs(prev[1]-p) <= 6.0001) or (nxt and abs(nxt[0]-q) <= 6.0001):
            output.append(dict(**segment(p, q), contrast=round(float(score), 3),
                               offset_km=round(float(d*STEP), 3)))
    return output


def test_window(grid, a, u):
    start, stop = clip(a, u)
    return dict(projection=[segment(a+u*start, a+u*stop)],
                fixed=fixed(grid, a, u), observed=exploratory(grid, a, u))


def seam_peak(grid, key, a, u, depth):
    """Exploratory ridge comparison at the common edge, with the original slope."""
    if key not in ('north', 'seed'):
        raise ValueError('Only the north and seed windows share this boundary')
    dy = (np.arange(depth)+.5) * (-1 if key == 'north' else 1)
    offsets = np.arange(-96, 97)
    crossing = a.real - a.imag*u.real/u.imag
    x = crossing + offsets[None, :] + dy[:, None]*u.real/u.imag
    y = np.broadcast_to(dy[:, None] + (H if key == 'north' else 0), x.shape)
    samples = ndi.map_coordinates(grid, (y-.5, x-.5), order=1, cval=np.nan)
    if not np.isfinite(samples).all():
        return None
    values = np.convolve(samples.mean(0), np.ones(7)/7, mode='valid')
    best = values.argmax()
    steps = int(offsets[3:-3][best])
    return dict(column_steps=steps, x=round(float((crossing+steps)/W), 8),
                brightness=round(float(values[best]), 3),
                predicted_brightness=round(float(values[len(values)//2]), 3))


def run():
    a, u = prediction()
    windows = {}
    seam = {n: dict(rows=n) for n in (3, 6, 9, 12)}
    for key, grid, origin, row in frames():
        if key in ('north', 'seed'):
            for n, report in seam.items():
                report[key] = seam_peak(grid, key, a, u, n)
        windows[key] = dict(window=row['window'], sha256=row['sha256'],
                            **test_window(grid, a-origin, u))
    return dict(seed=SEED, line=1, step_km=STEP, fixed_block_steps=BLOCK,
                controls_steps=list(SHIFTS[1:]), windows=windows, seam=list(seam.values()))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, allow_nan=False))
