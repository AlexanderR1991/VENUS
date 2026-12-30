"""Exploratory cross sections of the fork in V151-245. No alignment fit or area credit."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from tools import survey_grid as g, survey_review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B151-240'
TARGET = g.SURVEY / (JOB+'-fork.json')
X0, X1 = 1000, 1120
ROWS = (175, 195, 215, 235)
MARK = (1053, 212)
SHIFTS = (0, -16, 16, -32, 32)
LEVELS = (10, 15, 20)
PAD = 56


def section(grid, y):
    part = grid[y-4:y+5, X0-PAD:X1+PAD+1]
    if part.shape != (9, X1-X0+1+2*PAD) or not np.isfinite(part).all():
        raise ValueError('Incomplete profile')
    return gaussian_filter1d(part.mean(axis=0, dtype=float), 1.25)


def extrema(values, shift, minimum):
    result = {}
    for kind, sign in [('high', 1), ('low', -1)]:
        indices = find_peaks(sign*values, prominence=minimum, distance=5)[0]
        xs = indices + X0-PAD
        result[kind] = xs[(xs >= X0+shift) & (xs <= X1+shift)].tolist()
    return result


def compare(first, other, shift, level):
    # A given polarity has at least five columns between peaks. Within a polarity
    # pair, two columns tolerance therefore gives at most one match per peak.
    a = extrema(first, 0, level)
    b = extrema(other, shift, level)
    pairs = dict(same=[], inverted=[])
    for ka, xs in a.items():
        for kb, ys in b.items():
            label = 'same' if ka == kb else 'inverted'
            pairs[label].extend([ka, x, kb, y] for x in xs for y in ys if abs(y-shift-x) <= 2)
    return dict(Left=a, Right=b, **pairs)


def profile(grids, y):
    left, right = (section(z, y) for z in grids)
    span = X1-X0+1
    a = left[PAD:PAD+span]
    comparisons = []
    for dx in SHIFTS:
        b = right[PAD+dx:PAD+dx+span]
        corr = np.corrcoef(a, b)[0, 1] if a.std() and b.std() else None
        comparisons.append(dict(dx=dx, correlation=round(float(corr), 6) if corr is not None else None,
                                peaks={str(t): compare(left, right, dx, t) for t in LEVELS}))
    return dict(y=y, Left=np.round(a, 4).tolist(), Right=np.round(right[PAD:PAD+span], 4).tolist(),
                comparisons=comparisons)


def evaluate():
    batch = g.read(survey_review.path_for(JOB, survey_review.method()))
    if batch['job'] != JOB or g.identity(batch['records']) != batch['payload_sha256']:
        raise ValueError('Different source')
    row, = [r for r in batch['records'] if r['id'] == 'V151-245']
    if (row['window'] != g.windows(JOB)[5]['window'] or row['shape'] != [768, 1536]
            or not row['sha256']['Left'].startswith('2f8894e9')):
        raise ValueError('Registration changed')
    grids = [visual_sheets.grid(row, side) for side in ('Left', 'Right')]
    profiles = [profile(grids, y) for y in ROWS]
    counts = []
    for i, dx in enumerate(SHIFTS):
        matches = [p['comparisons'][i] for p in profiles]
        sums = {str(t): {k: sum(len(m['peaks'][str(t)][k]) for m in matches)
                         for k in ('same', 'inverted')} for t in LEVELS}
        counts.append(dict(dx=dx, peaks=sums))
    return dict(job=JOB, window=row['id'], addedAreaKm2=0, exploratory=True,
                source=batch['payload_sha256'], sha256=row['sha256'],
                method=g.digest(Path(__file__).read_bytes().replace(b'\r\n', b'\n')),
                markXY=list(MARK), originXY=[903, 62], pitchM=75, xInclusive=[X0, X1], pad=PAD,
                meanRows=9, sigmaColumns=1.25, minSpacingColumns=5, toleranceColumns=2,
                profiles=profiles, counts=counts, extraAtMark=profile(grids, MARK[1]),
                limits=['Four parallel profiles selected after viewing. The mark overlaps row 215 and is excluded from counts.',
                        'Pearson correlation of 121 smoothed samples. Only displayed profiles are rounded.',
                        'Peak prominence in DN on the padded profile. Positions are original x coordinates.',
                        'Shift dx samples Right at x+dx. Peak pairs can repeat across shifts or thresholds.',
                        'The profile shape depends on viewing geometry. No physical height or origin is inferred.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    result = evaluate()
    if write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed fork comparison')
    print(JOB, g.identity(result), result['counts'])
