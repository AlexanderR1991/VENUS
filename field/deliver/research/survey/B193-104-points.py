"""Follow the post-selected V193-104 pattern one row farther without refitting it."""
import json
import numpy as np
from scipy import ndimage as ndi

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import ROOT, read

JOB = 'B193-104'
matrix = read(ROOT / 'research/review/runs/matrix' / (JOB + '.json'))
batch = read(survey_review.path_for(JOB, survey_review.method()))
assert matrix['source'] == batch['payload_sha256']
record = batch['records'][0]
view = matrix['views'][0]
assert record['id'] == view['window'] == 'V193-104' and view['look'] == 'Left'
assert view['sha256'] == record['sha256']['Left']
anchor = next(a for a in view['anchors'] if a['start'] == [759, 547] and a['step'] == [-5, 5])
z = visual_sheets.grid(record, 'Left')
masks, inside = point_matrix.maxima(z)
mean = ndi.uniform_filter(np.where(np.isfinite(z), z, 0).astype('f8'), 3)


def sample(i, j):
    x, y = 759 - 5*j + 5*i, 547 + 5*j + 5*i
    box = np.s_[y-1:y+2, x-1:x+2]
    assert inside[box].all()
    near = {k: bool(m[box].any()) for k, m in masks.items()}
    return dict(x=x, y=y, exact=bool(masks['mean3'][y, x]), near=near, allThree=all(near.values()))


rows = [[sample(i, j) for j in range(4)] for i in range(-2, 4)]
counts = [[sum(p['exact'] for p in row), sum(p['near']['mean3'] for p in row),
           sum(p['allThree'] for p in row)] for row in rows]
assert [counts[3][1], counts[4][1]] == anchor['sides'][0]
assert [counts[1][1], counts[0][1]] == anchor['sides'][1]
assert counts[2:] == [[4, 4, 4], [0, 4, 2], [1, 3, 2], [0, 1, 0]]
# One shared display range. Only the plotted values are rounded and clipped.
cut = np.s_[539:585, 736:782]
assert np.isfinite(z[cut]).all()
lo, hi = np.percentile(z[cut], [1, 99])


def display(arr):
    return np.clip(np.rint(18 + (arr[cut] - lo) * 230 / (hi - lo)), 18, 248).astype('uint8').tolist()


print(json.dumps(dict(window=record['id'], look='Left', source=view['sha256'], addedAreaKm2=0,
                      exploratory=True, origin=[736, 539], rowIndices=list(range(-2, 4)),
                      columns=['exactMean3', 'nearMean3', 'nearAllThree'], counts=counts, rows=rows,
                      rangeDN=[float(lo), float(hi)], raw=display(z), mean3=display(mean))))
