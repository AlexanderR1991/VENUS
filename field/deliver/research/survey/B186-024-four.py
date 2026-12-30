"""One fixed follow-up to B193-104. No changes to the detectors or map grades."""
import json
import numpy as np
from scipy import ndimage as ndi

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import ROOT, read, identity

JOB = 'B186-024'
SOURCE = ROOT / 'research/review/runs/matrix' / (JOB + '.json')


def half(value):
    return (1 if value >= 0 else -1) * ((abs(value) + 1) // 2)


def probe(anchor, masks, inside):
    x, y = anchor['start']
    dx, dy = anchor['step']
    height, width = inside.shape
    valid = True

    def row(i, offset=0):
        nonlocal valid
        cells = []
        for j in range(4):
            u = x + j*dx - i*dy + offset*half(dx)
            v = y + j*dy + i*dx + offset*half(dy)
            box = np.s_[v-1:v+2, u-1:u+2]
            if not (1 <= u < width-1 and 1 <= v < height-1 and inside[box].all()):
                valid = False
                return None
            near = [bool(m[box].any()) for m in masks.values()]
            cells.append([bool(masks['mean3'][v, u]), bool(masks['mean3'][box].any()), all(near)])
        return np.sum(cells, axis=0).tolist()

    seed = row(0)
    sides = []
    for side in (-1, 1):
        parallels = [row(i*side) for i in (1, 2, 3)]
        controls = [row(3*side, offset) for offset in (-1, 1)]
        sides.append(dict(side=side, parallels=parallels, controls=controls))
    if not valid:
        return None
    assert seed[:2] == [4, 4]
    assert anchor['sides'] == [[r[1] for r in s['parallels'][:2]] for s in sides]
    stable = anchor['near']['raw'] == anchor['near']['gauss'] == 4
    assert (seed[2] == 4) == stable
    return dict(seed=seed, stable=stable, sides=sides)


def totals(rows):
    counts = [[s['parallels'][2], *s['controls']] for s in rows]
    return dict(sides=len(rows), slots=4*len(rows),
                mean3=[sum(c[k][1] for c in counts) for k in range(3)],
                allThree=[sum(c[k][2] for c in counts) for k in range(3)],
                atLeastTwo=[sum(c[k][1] >= 2 for c in counts) for k in range(3)])


def summarize(records, look):
    part = [r for r in records if r['look'] == look]
    eligible = [r for r in part if r['result']]
    all_sides = [s for r in eligible for s in r['result']['sides']]
    stable = [s for r in eligible if r['result']['stable'] for s in r['result']['sides']]
    extended = [s for s in stable if min(v[1] for v in s['parallels'][:2]) >= 2]
    stats = totals(all_sides)
    actual, minus, plus = stats['mean3']
    return dict(anchors=len(part), excluded=len(part)-len(eligible), eligible=len(eligible),
                stableEligible=len(stable)//2, allSides=stats, stable=totals(stable),
                twoNeighbours=totals(extended),
                beatsBoth=bool(actual > max(minus, plus)) if eligible else None)


def example(records, scenes):
    # The selection key never sees any data from row four or the controls.
    candidates = []
    for r in records:
        if not r['result'] or not r['result']['stable']:
            continue
        for s in r['result']['sides']:
            score = sum(v[1] for v in s['parallels'][:2])
            candidates.append((-score, r['window'], r['look'], r['start'], r['step'], s['side']))
    if not candidates:
        return None
    _, window, look, start, step, side = min(candidates)
    z = visual_sheets.grid(scenes[window], look)
    masks, inside = point_matrix.maxima(z)
    smoothed = ndi.uniform_filter(np.where(np.isfinite(z), z, 0).astype('f8'), 3)
    x, y = start
    dx, dy = step
    points = []
    for i in range(4):
        for j in range(4):
            u, v = x + j*dx - i*side*dy, y + j*dy + i*side*dx
            box = np.s_[v-1:v+2, u-1:u+2]
            assert inside[box].all()
            points.append(dict(x=u, y=v, exact=bool(masks['mean3'][v, u]),
                               near={k:bool(m[box].any()) for k,m in masks.items()}))
    ox = round(sum(p['x'] for p in points) / 16) - 24
    oy = round(sum(p['y'] for p in points) / 16) - 24
    cut = np.s_[oy:oy+48, ox:ox+48]
    assert z[cut].shape == (48, 48) and np.isfinite(z[cut]).all()
    lo, hi = np.percentile(z[cut], [1, 99])

    def display(a):
        return np.clip(np.rint(18 + (a[cut]-lo)*230/max(hi-lo, 1)), 18, 248).astype('uint8').tolist()

    return dict(window=window, look=look, start=start, step=step, side=side,
                points=points, origin=[ox, oy], rangeDN=[float(lo), float(hi)],
                raw=display(z), mean3=display(smoothed))


def report():
    matrix = read(SOURCE)
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    assert matrix['source'] == batch['payload_sha256'] == identity(batch['records'])
    assert matrix['job'] == batch['job'] == JOB
    scenes = {r['id']:r for r in batch['records']}
    rows = []
    for view in matrix['views']:
        record, look = scenes[view['window']], view['look']
        assert view['sha256'] == record['sha256'][look]
        z = visual_sheets.grid(record, look)
        masks, inside = point_matrix.maxima(z)
        assert int(inside.sum()) == view['eligibleCentres']
        for a in view['anchors']:
            rows.append(dict(window=view['window'], look=look, start=a['start'], step=a['step'],
                             result=probe(a, masks, inside)))
    looks = sorted({v['look'] for v in matrix['views']})
    return dict(job=JOB, source=matrix['source'], addedAreaKm2=0, columns=['exactMean3','nearMean3','nearAllThree'],
                summaryOrder=['fixed','minusHalf','plusHalf'], summary={k:summarize(rows,k) for k in looks},
                records=rows, example=example(rows, scenes))


if __name__ == '__main__':
    print(json.dumps(report(), separators=(',', ':'), allow_nan=False))
