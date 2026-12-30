"""Predict row four on both sides of each filter-stable anchor from the sealed point matrix."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from tools import point_matrix, survey_grid as g, survey_review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B151-240'
TARGET = g.SURVEY / (JOB+'-rows.json')
MATRIX = g.ROOT / 'research/review/runs/matrix' / (JOB+'.json')
ARMS = ('fixed', 'minus', 'plus')


def half_step(step):
    """Round half pixels away from zero, including the negative diagonal."""
    return np.sign(step) * ((np.abs(step) + 1) // 2)


def side_counts(anchor, sign, valid, near, exact):
    dx, dy = anchor['step']
    base = anchor['start'] + np.arange(4)[:, None] * [dx, dy]
    per_step = sign * np.array([-dy, dx])
    rows = base + np.arange(4)[:, None, None] * per_step
    shift = half_step(anchor['step'])
    all_rows = np.concatenate((rows, [rows[3]-shift, rows[3]+shift]))
    x, y = all_rows.transpose(2, 0, 1)
    if (all_rows < 0).any() or (all_rows >= valid.shape[::-1]).any() or not valid[y, x].all():
        return None
    counts = near[y, x].sum(axis=1).tolist()
    if counts[1:3] != anchor['sides'][int(sign > 0)]:
        raise ValueError('Different parallel counts')
    result = dict(parallels=counts[1:3])
    if min(result['parallels']) >= 2:
        result['fourth'] = dict(zip(ARMS, counts[3:], strict=True))
        result['exact'] = dict(zip(ARMS, exact[y[3:], x[3:]].sum(axis=1).tolist(), strict=True))
    return result


def trials(grid, view):
    masks, inside = point_matrix.maxima(grid)
    # Every candidate centre in each 3 × 3 tolerance box must have valid filter support.
    valid = ndi.minimum_filter(inside, size=3, mode='constant')
    near = {k: ndi.maximum_filter(m, size=3, mode='constant') for k, m in masks.items()}
    anchors = view['anchors']
    expected = [(p, [dx, dy]) for dx, dy in point_matrix.STEPS
                for p in point_matrix.starts(masks['mean3'], dx, dy, 4).tolist()]
    if expected != [(a['start'], a['step']) for a in anchors]:
        raise ValueError('Different anchors')
    cases = []
    for i, a in enumerate(anchors):
        x, y = (a['start'] + np.arange(4)[:, None] * a['step']).T
        if {k: int(m[y, x].sum()) for k, m in near.items()} != a['near']:
            raise ValueError('Different filter support')
        if min(a['near'].values()) < 4:
            continue
        sides = [side_counts(a, s, valid, near['mean3'], masks['mean3']) for s in (-1, 1)]
        cases.append(dict(index=i, start=a['start'], step=a['step'],
                          shift=half_step(a['step']).tolist(), sides=sides))
    valid_sides = [s for c in cases for s in c['sides'] if s is not None]
    forecasts = [s['fourth'] for s in valid_sides if 'fourth' in s]
    counts = dict(anchors=len(anchors), stable=len(cases), validSides=len(valid_sides),
                  missingSides=2*len(cases)-len(valid_sides), forecasts=len(forecasts),
                  **{k: sum(f[k] >= 2 for f in forecasts) for k in ARMS})
    return dict(window=view['window'], look=view['look'], sha256=view['sha256'],
                counts=counts, cases=cases)


def evaluate():
    matrix = g.read(MATRIX)
    batch = g.read(survey_review.path_for(JOB, survey_review.method()))
    if (matrix['job'] != JOB or batch['job'] != JOB or matrix['source'] != batch['payload_sha256']
            or matrix['source'] != g.identity(batch['records'])
            or matrix['method'] != g.digest(Path(point_matrix.__file__).read_bytes().replace(b'\r\n', b'\n'))):
        raise ValueError('Different input')
    sources = [(r, side) for r in batch['records'] for side in g.LOOKS if r['views'][side] is not None]
    results = []
    for (record, side), view in zip(sources, matrix['views'], strict=True):
        if (record['id'], side, record['sha256'][side]) != (view['window'], view['look'], view['sha256']):
            raise ValueError('Different view')
        results.append(trials(visual_sheets.grid(record, side), view))
    return dict(job=JOB, lesson='130-north-104', addedAreaKm2=0, source=matrix['source'],
                matrix=g.identity(matrix), plan=g.digest((g.SURVEY/(JOB+'-plan.md')).read_bytes()),
                views=results, limits=[
                    'Both sides in matrix order. Null excludes any incomplete tolerance box in all six rows.',
                    'Rows two and three each need at least two nearby mean3 peaks to predict the fourth.',
                    'Fixed and two along-row half-step controls require at least two near mean3 peaks.',
                    'Counts use one pixel tolerance per axis. Filters, opposite sides and controls can share pixels.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    result = evaluate()
    if write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed fourth-row result')
    for row in result['views']:
        print(row['window'], row['look'], row['counts'])
