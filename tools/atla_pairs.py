"""VENUS run 02. Fixed Atla profiles, matched controls and locked opposite looks."""
import argparse
from collections import Counter
import json

import numpy as np

from tools.atla_bars import BARS
from tools.crossings import MEDIA, ORDER, ROOT, windows

REPORT = ROOT/'research/atla-pairs/results.json'
MAP = MEDIA/'atla-pairs.json'
SOURCE = 'PIA00201'
LIMIT = 12
BORDER = 72
# Short bar relative to the long one, in corrected pixels (east, south).
SHIFTS = [(x, y) for x in (-48, -24, 0, 24, 48)
          for y in (-72, -54, 0, 18, 36) if x or y]


def to_metric(z):
    return complex((z.real+.5)*768/778-.5, z.imag)


# Keep the fractional sample phase of the manual observation at every location.
RAW = tuple(tuple(to_metric(z) for z in bar) for bar in BARS)
MID = sum(a+b for a, b in RAW)/4
ANCHOR = complex(round(MID.real), round(MID.imag))
PHASE = MID - ANCHOR
LONG, SHORT = [tuple(z-ANCHOR for z in bar) for bar in RAW]


def reflect(point):
    a, b = LONG
    return a + (b-a)*((point-a)/(b-a)).conjugate()


MIRROR = tuple(map(reflect, SHORT))


def taps(bar, side, inset=.2):
    a, b = bar
    n = 1j*(b-a)/abs(b-a)
    return (a + np.linspace(inset, 1-inset, 19)[:, None]*(b-a)
            + n*(side+np.arange(-1, 2))).ravel()


def stencil(bar, side, inset=.2):
    """Sparse bilinear weights for one mean profile, relative to an integer anchor."""
    weights = Counter()
    z = taps(bar, side, inset)
    for p in z:
        x, y = int(np.floor(p.real)), int(np.floor(p.imag))
        fx, fy = p.real-x, p.imag-y
        for dx, wx in ((0, 1-fx), (1, fx)):
            for dy, wy in ((0, 1-fy), (1, fy)):
                weights[y+dy, x+dx] += wx*wy/len(z)
    return weights


def response(spectrum, shape, bar):
    """Compare with each flank separately. Only the interior is ever scored."""
    centre = stencil(bar, 0)
    sides = []
    for side in (-5, 5):
        kernel = np.zeros(shape)
        weights = centre.copy()
        weights.subtract(stencil(bar, side))
        for (dy, dx), value in weights.items():
            kernel[dy, dx] = value
        diff = np.fft.irfft2(spectrum * np.fft.rfft2(kernel).conj(), s=shape, axes=(0, 1))
        sides.append(np.rint(1000*diff).astype(np.int32))
    return np.maximum(0, np.minimum(*sides))


def eligible(grid):
    """All hypotheses share a fully observed square. No seam or zero fill can count."""
    size = 2*BORDER+1
    if min(grid.shape) < size:
        raise ValueError('Window too small for the displaced controls')
    bad = ~np.isfinite(grid) | (grid <= 0)
    area = np.pad(bad, ((1, 0), (1, 0))).cumsum(0, dtype='i4').cumsum(1, dtype='i4')
    count = area[size:, size:] - area[:-size, size:] - area[size:, :-size] + area[:-size, :-size]
    ok = count == 0
    if not ok.any():
        raise ValueError('No eligible translation')
    return ok


def direct(grid, anchor, second=SHORT, inset=.2):
    """Evaluate one fixed prediction without a search, e.g. in the opposite look."""
    y, x = int(anchor.imag), int(anchor.real)
    b = BORDER
    patch = grid[y-b:y+b+1, x-b:x+b+1]
    if patch.shape != (2*b+1,)*2 or not (np.isfinite(patch) & (patch > 0)).all():
        return None
    def mean(bar, side):
        return sum(float(grid[y+j, x+i])*weight for (j, i), weight in stencil(bar, side, inset).items())
    return max(0., round(float(min(mean(bar, 0)-mean(bar, side)
                                   for bar in (LONG, second) for side in (-5, 5))), 3))


def sensitivity(grid, anchor):
    """Post-hoc diagnostics. Never change rank, grade or position with these."""
    return dict(fullSpan=direct(grid, anchor, inset=0.),
                onePixel={key: direct(grid, anchor+d) for key, d in
                          [('N', -1j), ('E', 1), ('S', 1j), ('W', -1)]})


def colour(hit):
    ahead = hit['score'] > hit['mirror'] and not hit['exceed']
    if hit['score'] >= LIMIT:
        return 'blue' if ahead else 'green'
    return 'white' if ahead else 'gray'


def search(grid):
    """Re-maximise the entire valid scene for the mirror and each relative shift."""
    ok = eligible(grid)
    h, w = ok.shape
    b = BORDER
    # NumPy 1.x promotes float32 FFT inputs to double, 2.x can retain
    # single precision. Use double on both before rounding to 0.001.
    freq = np.fft.rfft2(np.where(np.isfinite(grid), grid, 0.).astype(np.float64))
    long = response(freq, grid.shape, LONG)[b:b+h, b:b+w]
    short = response(freq, grid.shape, SHORT)
    mirrored = response(freq, grid.shape, MIRROR)
    long[~ok] = -1

    def best(other, x=0, y=0):
        pair = np.minimum(long, other[b+y:b+y+h, b+x:b+x+w])
        j, i = np.unravel_index(pair.argmax(), pair.shape)
        return int(pair[j, i])/1000, complex(i+b, j+b)

    score, point = best(short)
    mirror, mirror_at = best(mirrored)
    values = []
    for x, y in SHIFTS:
        value, where = best(short, x, y)
        moved = tuple(z+complex(x, y) for z in SHORT)
        if value != direct(grid, where, moved):
            raise ValueError(f'Shifted profile mismatch at {where}, offset {(x, y)}')
        values.append(value)
    if score != direct(grid, point) or mirror != direct(grid, mirror_at, MIRROR):
        raise ValueError('Fast and direct profile measurements disagree')
    return point, dict(score=score, mirror=mirror, shifts=values,
                       mirrorAnchor=[int(mirror_at.real), int(mirror_at.imag)],
                       exceed=sum(v >= score for v in values), anchors=int(ok.sum()))


def lines(anchor, shape):
    h, w = shape
    result = []
    for a, b in (LONG, SHORT):
        u, v = anchor+a, anchor+b
        result.append(dict(x1=(u.real+.5)/w, y1=(u.imag+.5)/h,
                           x2=(v.real+.5)/w, y2=(v.imag+.5)/h,
                           km=round(abs(b-a)*.075, 3),
                           deg=round(float(np.degrees(np.angle(b-a))+90) % 180, 2)))
    return result


def summarize(details):
    rows = list(details.values())
    return dict(windows=len(rows), anchors=sum(r['anchors'] for r in rows),
                original=sum(r['score'] >= LIMIT for r in rows),
                mirror=sum(r['mirror'] >= LIMIT for r in rows),
                shifts=[sum(r['shifts'][j] >= LIMIT for r in rows) for j in range(len(SHIFTS))],
                ahead=sum(r['score'] > max(r['mirror'], *r['shifts']) for r in rows),
                above_and_ahead=sum(r['score'] >= LIMIT and r['score'] > max(r['mirror'], *r['shifts'])
                                     for r in rows))


def run():
    from tools.edge_trial import bounds, load_strip, read_json
    from tools.giza_pilot import location, metric_grid
    catalog = {r['id']: r for r in read_json(MEDIA/'crossings.json')['sites']}
    results, details = [], {}
    for key, path, tile, right in windows():
        if tile['look'] != 'Left' or any(abs(tile[k]-v) > 1e-8 for k, v in bounds(tile['window']).items()):
            raise ValueError('Bad geometry: ' + key)
        grid = metric_grid(load_strip(path, tile), tile)
        h, w = grid.shape
        previous = catalog[key]
        if (w, h) != (previous['width'], previous['height']):
            raise ValueError('Wrong display grid')
        if key == SOURCE:
            reference = dict(id=key, sha256=tile['sha256'], fixed=direct(grid, ANCHOR),
                             mirror=direct(grid, ANCHOR, MIRROR))
            continue
        anchor, hit = search(grid)
        mid = anchor + PHASE
        lat, lon = location(mid, tile, grid.shape)
        row = dict(id='PAIR-'+key, **{k: previous[k] for k in ('name_de', 'name_en', 'image')},
                   grade=colour(hit), lat=float(lat), lon=float(lon),
                   width=w, height=h, x=(mid.real+.5)/w, y=(mid.imag+.5)/h, bars=lines(anchor, grid.shape),
                   score=hit['score'], passed=hit['score'] >= LIMIT, mirror=hit['mirror'], exceed=hit['exceed'])
        hit.update(anchor=[int(anchor.real), int(anchor.imag)], source=path.relative_to(ROOT).as_posix(),
                   sha256=tile['sha256'], window=tile['window'], grade=row['grade'],
                   sensitivity=sensitivity(grid, anchor))
        row.update(hit['sensitivity'])
        if right:
            if right['look'] != 'Right' or any(right[k] != tile[k] for k in
                    ('window', 'west', 'east', 'north', 'south')):
                raise ValueError('Unregistered second look')
            other = path.with_name(right['stem']+'.png')
            row['rightImage'] = previous['rightImage']
            row['rightScore'] = direct(metric_grid(load_strip(other, right), right), anchor)
            hit.update(rightSHA256=right['sha256'], rightScore=row['rightScore'])
        details[key] = hit
        results.append(row)
        print(key, row['grade'], hit['score'], hit['mirror'], hit['exceed'], row.get('rightScore', ''), flush=True)
    if set(details) != set(catalog)-{SOURCE} or len(results) != 19:
        raise ValueError('Expected exactly 19 transfer windows')
    results.sort(key=lambda r: (ORDER.index(r['grade']), -r['score'], r['id']))
    report = dict(threshold=LIMIT, border=BORDER, shifts_xy=SHIFTS, reference=reference,
                  summary=summarize(details), windows=details)
    print(reference, report['summary'])
    return dict(threshold=LIMIT, controls=len(SHIFTS), sites=results), report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, obj in zip((MAP, REPORT), run()):
        data = json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n'
        if args.write:
            path.write_text(data, encoding='utf8')
        elif path.read_text(encoding='utf8') != data:
            raise SystemExit('Mismatch: '+str(path))
