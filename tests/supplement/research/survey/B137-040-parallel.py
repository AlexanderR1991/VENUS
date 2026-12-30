"""Feste Parallelen der vorab ausgewählten Viererreihen in allen verfügbaren Blicken."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from tools import point_matrix as pm, survey_grid as grid, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B137-040'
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


def evaluate(pairs=None):
    batch = grid.read(review.path_for(JOB, review.method()))
    matrix = grid.read(MATRIX)
    if batch['payload_sha256'] != matrix['source'] or matrix['job'] != JOB:
        raise ValueError('Different source')
    tests = []
    for view in matrix['views']:
        record = next(r for r in batch['records'] if r['id'] == view['window'])
        side = view['look']
        if record['sha256'][side] != view['sha256']:
            raise ValueError('Different look')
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
