"""Post-hoc check of two speckled strips at frozen second-reading positions.

Run from the repository root with the verified FMAP cache:
PYTHONPATH=. python research/survey/B245-024-stripes.py
"""
import json

import numpy as np

from tools import survey_review, terrain_predict, visual_sheets
from tools.survey_grid import LOOKS, SURVEY, identity, read

JOB = 'B245-024'
MARKS = {'V245-026': 'f7d711e6', 'V245-028': 'f8ca3b69'}
OFFSETS = (-96, 0, 96)


def patch(grid, x, y):
    """Report adjacent-column and adjacent-row differences in unsmoothed metric DN."""
    a = grid[y-32:y+33, x-32:x+33].astype('f8')
    assert a.shape == (65, 65)
    valid = int(np.isfinite(a).sum())
    result = dict(valid=valid, pairsPerAxis=65*64, meanAbsDx=None, meanAbsDy=None)
    if valid == a.size:
        result.update(meanAbsDx=round(float(np.abs(np.diff(a, axis=1)).mean()), 3),
                      meanAbsDy=round(float(np.abs(np.diff(a, axis=0)).mean()), 3))
    return result


def report():
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    second = read(SURVEY / (JOB + '-second.json'))
    assert batch['job'] == second['job'] == JOB
    assert second['surveyDigest'] == batch['payload_sha256'] == identity(batch['records'])
    assert second['digest'] == identity(second['records'])
    rows = {r['id']: r for r in batch['records']}
    views = {r['id']: r['views'] for r in second['records']}
    records = []
    for key, code in MARKS.items():
        row, view = rows[key], views[key]['Left']
        mark = view['observation']
        assert view['sha256'][:8] == code and mark['status'] == 'alarm'
        h, w = row['shape']
        x, y = round(mark['x']*(w-1)/1000), round(mark['y']*(h-1)/1000)
        looks = {}
        for side in LOOKS:
            assert views[key][side]['sha256'] == row['sha256'][side]
            grid = visual_sheets.grid(row, side)
            assert grid.shape == (h, w)
            looks[side] = dict(source=row['sha256'][side], missingPixels=int(np.isnan(grid).sum()),
                               fullViewStrips=terrain_predict.scan(grid)['strips'],
                               patches=[patch(grid, x+dx, y) for dx in OFFSETS])
        records.append(dict(window=key, code=code, centre=[x, y], looks=looks))
    return dict(job=JOB, postHoc=True, addedAreaKm2=0, source=batch['payload_sha256'],
                secondReading=second['digest'], markLook='Left', size=65, offsetsX=OFFSETS,
                units='DN', records=records)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
