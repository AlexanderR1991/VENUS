"""Feste Parallelen der vorab ausgewählten Viererreihen in allen verfügbaren Blicken."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from tools import point_matrix as pm, survey_grid as grid, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B166-280'
TARGET = Path(__file__).with_suffix('.json')
MATRIX = grid.ROOT / 'research/review/runs/matrix' / f'{JOB}.json'


def selected(anchor):
    return (anchor['near']['raw'] == anchor['near']['gauss'] == 4 and
            any(side is not None and min(side) >= 2 for side in anchor['sides']))


def check_row(masks, eligible, anchor):
    # Five parallel lines, including both ends beyond the selected four points.
    x, y = anchor['start']
    dx, dy = anchor['step']
    rows = []
    for j in range(-2, 3):
        points = [(x + i*dx - j*dy, y + i*dy + j*dx) for i in range(-1, 5)]
        values = {}
        for name, mask in masks.items():
            values[name] = ''.join(
                '?' if not (0 <= v < eligible.shape[0] and 0 <= u < eligible.shape[1] and eligible[v, u])
                else '1' if mask[v, u] else '0' for u, v in points)
        rows.append(dict(offset=j, **values))
    return rows


def shifts(step):
    width = max(map(abs, step))
    if not width or any(abs(c) not in (0, width) for c in step):
        raise ValueError('Non-axial, non-diagonal step')
    dx, dy = step
    return [(0, 0)] + [(s*dx//width, s*dy//width)
                       for k in sorted({width//2, (width+1)//2})
                       for s in (-k, k)]


def phases(masks, eligible, anchors):
    rows = []
    h, w = eligible.shape
    for i, anchor in enumerate(anchors):
        x, y = anchor['start']
        dx, dy = anchor['step']
        moves = shifts(anchor['step'])
        for j in (-2, -1, 1, 2):
            points = [[(x+k*dx-j*dy+du, y+k*dy+j*dx+dv) for k in range(4)]
                      for du, dv in moves]
            counts = None
            if all(0 <= u < w and 0 <= v < h and eligible[v,u] for line in points for u,v in line):
                counts = {name:[sum(int(mask[v,u]) for u,v in line) for line in points]
                          for name, mask in masks.items()}
            rows.append(dict(anchor=i, offset=j, counts=counts))
    return rows


def summary(rows):
    valid = [r['counts'] for r in rows if r['counts'] is not None]
    means = {}
    if valid:
        for method in valid[0]:
            counts = [v[method] for v in valid]
            aligned = sum(c[0] for c in counts)/len(valid)
            shifted = sum(sum(c[1:])/(len(c)-1) for c in counts)/len(valid)
            means[method] = dict(aligned=aligned, shifted=shifted, difference=aligned-shifted)
    return dict(lines=len(rows), eligible=len(valid), means=means)


def evaluate(pairs=None):
    batch = grid.read(review.path_for(JOB, review.method()))
    matrix = grid.read(MATRIX)
    if batch['payload_sha256'] != matrix['source'] or matrix['job'] != JOB:
        raise ValueError('Different source')
    tests, comparisons = [], []
    for view in matrix['views']:
        record = next(r for r in batch['records'] if r['id'] == view['window'])
        side = view['look']
        if record['sha256'][side] != view['sha256']:
            raise ValueError('Different look')
        peaks, valid = pm.maxima(visual_sheets.grid(record,side))
        near = {k:ndi.maximum_filter(v,size=3,mode='constant') for k,v in peaks.items()}
        lines = phases(near, valid, view['anchors'])
        comparisons.append(dict(window=view['window'], look=side, lines=lines,
                                summary=summary(lines)))
        subset = [a for a in view['anchors'] if selected(a)]
        if not subset and not view['squares']:
            continue
        for anchor in subset + view['squares']:
            n = len(tests) + 1
            square = 'near' not in anchor
            test = dict(index=n, window=view['window'], look=side, square=square,
                        start=anchor['start'], step=anchor['step'], checks={})
            for k in grid.LOOKS:
                if record['views'][k] is None:
                    test['checks'][k] = None
                    continue
                peaks, eligible = pm.maxima(visual_sheets.grid(record, k))
                near = {key: ndi.maximum_filter(mask, size=3, mode='constant') for key, mask in peaks.items()}
                test['checks'][k] = check_row(near, eligible, anchor)
            tests.append(test)
            if pairs:
                x, y = anchor['start']
                dx, dy = anchor['step']
                u, v = (x+dx-dy, y+dy+dx) if square else (round(x+1.5*dx), round(y+1.5*dy))
                visual_sheets.pair(record, side, u, v).save(pairs / f'parallel-{n:03}.png')
    return dict(job=JOB, matrix=grid.digest(MATRIX.read_bytes()), source=matrix['source'],
                lesson='106-matrix-040', comparisons=comparisons,
                summary=summary([r for c in comparisons for r in c['lines']]),
                offsets={f'{dx},{dy}':[list(o) for o in shifts((dx,dy))] for dx,dy in pm.STEPS},
                phaseKey='Zero-based anchor index in each matrix view. Counts per four positions '
                         'in offsets order. Null excludes the line from both means. Shifted positions '
                         'are averaged within each line before averaging across eligible lines.',
                addedAreaKm2=0, tests=tests, columns=[-1, 0, 1, 2, 3, 4],
                key='i = column, j = offset. Start + i*(dx,dy) + j*(-dy,dx). '
                    '1 = peak within one pixel per axis, 0 = absent, ? = incomplete centre support. '
                    'Null = no look. Squares occupy i,j = 0..2. The same image under different '
                    'filters is not independent evidence.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate(args.pairs)
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if grid.read(TARGET) != result:
        raise ValueError('Different parallel rows')
    print(JOB, len(result['tests']), grid.identity(result))
