"""Exploratory 3×3 point forecasts in the metric FMAP grid.

Reports describe overlapping hypotheses on one image, never independent objects.
Use after blind notes. No reclassification, area credit or change to point_matrix.
"""
import numpy as np
from scipy import ndimage as ndi

from tools.point_matrix import maxima


# A canonical first step in [0°,90°), second step rotated by about +90°.
# Both lengths are 5..8 px. cos² <= 1/32 allows up to 10.2° of skew.
_VECTORS = tuple((x, y) for x in range(-8, 9) for y in range(-8, 9)
                 if 25 <= x*x + y*y <= 64)
BANK = {(x, y): tuple((u, v) for u, v in _VECTORS
                       if x*v > y*u and 32*(x*u + y*v)**2 <= (x*x+y*y)*(u*u+v*v))
        for x, y in _VECTORS if x > 0 and y >= 0}
# With a triplet centred at p, all lookups lie within 2*8 + 8 + 4 px.
_PAD = 28


def _count(mask, p, step):
    return mask[p-step].astype(np.uint8) + mask[p] + mask[p+step]


def _masks(data):
    masks, inside = maxima(data)
    # First locate strict mean3 peaks confirmed within ±1 per axis by *both*
    # other filters. A forecast may miss such a peak by ±1 per axis in turn.
    def near(mask):
        return ndi.maximum_filter(mask, size=3, mode='constant')

    peaks = masks['mean3'] & near(masks['raw']) & near(masks['gauss'])
    valid = ndi.minimum_filter(inside, size=5, mode='constant')
    return peaks, near(peaks), valid


def _polarity(data):
    width = data.shape[1] + 2*_PAD
    exact, close, eligible = (np.pad(mask, _PAD).ravel() for mask in _masks(data))
    indices = np.flatnonzero(exact)
    report = dict(eligibleCentres=int(eligible.sum()), predictions=0, complete=0,
                  eight=0, controls=[0, 0], examples=[])
    shortlist = []
    for (dx, dy), rows in BANK.items():
        step = dx + width*dy
        sx, sy = (dx+1)//2, (dy+1)//2
        shift = sx + width*sy
        anchors = indices[exact[indices-step] & exact[indices+step]]
        if not anchors.size:
            continue
        for ux, uy in rows:
            row = ux + width*uy
            # One exact triplet in either of the first two rows. If both are
            # exact use only the first anchor. The third row is never a seed.
            prev = anchors - row
            p = np.concatenate((anchors, prev[_count(exact, prev, step) != 3]))
            first = _count(close, p, step) + _count(close, p+row, step)
            p = p[first >= 5]
            if not p.size:
                continue
            # Demand the same full coverage for target and shifted controls.
            ok = np.ones(p.size, bool)
            for offset in (0, row, 2*row, 2*row-shift, 2*row+shift):
                ok &= _count(eligible, p+offset, step) == 3
            p = p[ok]
            if not p.size:
                continue
            report['predictions'] += int(p.size)
            a, b = _count(close, p, step), _count(close, p+row, step)
            c = _count(close, p+2*row, step)
            controls = [_count(close, p+2*row+s, step) for s in (-shift, shift)]
            for i, count in enumerate(controls):
                report['controls'][i] += int(np.count_nonzero(a+b+count >= 8))
            total = a+b+c
            report['complete'] += int(np.count_nonzero(total == 9))
            report['eight'] += int(np.count_nonzero(total == 8))
            keep = np.flatnonzero(total >= 8)
            if not keep.size:
                continue
            aligned = sum(_count(exact, p+t, step) for t in (0, row, 2*row))
            # Only presentation is ranked. Counts above include every pose.
            rank = 10*total[keep] + aligned[keep]
            for i in keep[np.argsort(-rank.astype(int), kind='stable')[:3]]:
                y, x = divmod(int(p[i]), width)
                shortlist.append(dict(
                    start=[x-_PAD-dx, y-_PAD-dy], step=[dx, dy], row=[ux, uy],
                    shift=[sx, sy], rows=[int(r[i]) for r in (a, b, c)],
                    matches=int(total[i]), exact=int(aligned[i]),
                    controls=[int(r[i]) for r in controls]))

    # Do not fill the display with slight variants of the same centre.
    centres = []
    for item in sorted(shortlist, key=lambda a: (-a['matches'], -a['exact'])):
        centre = np.add(item['start'], item['step']) + item['row']
        if any(np.max(abs(centre-c)) <= 2 for c in centres):
            continue
        report['examples'].append(item)
        centres.append(centre)
        if len(centres) == 3:
            break
    return report


def _grid(data):
    z = np.asarray(data, dtype=np.float64)
    if z.ndim != 2 or not z.size or np.any((z < 0) | (z > 255)):
        raise ValueError('Expected a nonempty 2-D FMAP grid, 0..255 or NaN')
    return z


def scan(data):
    """Count predictions and their ±half-step controls. NaN marks missing data.

    'eight' and 'complete' count 8/9 and 9/9 respectively. Each control count
    uses >=8/9, with only the final row shifted. Example counts under 'rows'
    and 'controls' are out of three. All vectors are (x,y) in image pixels.
    """
    z = _grid(data)
    return dict(schema='venus-lattice-predict-v1', shape=list(z.shape),
                patterns=sum(map(len, BANK.values())), bright=_polarity(z),
                dark=_polarity(255.-z))


def recheck(data, lattice):
    """Sample each example's fixed 3×3 in an already registered opposite look.

    Return counts out of nine, in example order. Missing support at any target
    returns None for that example. No shifting, pose search or polarity choice.
    The caller must establish that both images cover the same ground.
    """
    sides = ('bright', 'dark')
    result = {k: [None]*len(lattice[k]['examples']) for k in sides}
    if data is None:
        return result
    z = _grid(data)
    if list(z.shape) != lattice['shape']:
        raise ValueError('Opposite look uses a different metric grid')
    if not any(result.values()):
        return result
    _, bright, valid = _masks(z)
    _, dark, _ = _masks(255.-z)
    for k, same, inverse in [('bright', bright, dark), ('dark', dark, bright)]:
        for i, item in enumerate(lattice[k]['examples']):
            x, y = item['start']
            dx, dy = item['step']
            ux, uy = item['row']
            a = np.arange(3)
            xs = x + a*dx + a[:, None]*ux
            ys = y + a*dy + a[:, None]*uy
            if (xs.min() < 0 or ys.min() < 0 or xs.max() >= z.shape[1]
                    or ys.max() >= z.shape[0] or not valid[ys, xs].all()):
                continue
            result[k][i] = dict(same=int(same[ys, xs].sum()),
                                inverted=int(inverse[ys, xs].sum()))
    return result
