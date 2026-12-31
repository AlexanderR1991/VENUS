"""Paired fourth rows with translation estimated entirely outside the test area.

No shift is selected using the peaks or controls. Missing masks remain missing.
Run with PYTHONPATH=. after restoring the input strips listed in the report.
"""
import json
import runpy
import cv2 as cv
import numpy as np

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import ROOT, identity, read

JOB = 'B192-104'
CONTROL = 'B186-024'
prior = runpy.run_path(str(ROOT / 'research/survey/B186-024-four.py'))
cv.setNumThreads(1)


def shift(a, b, x, y):
    """Integer translation of a into b, using eight 128 px neighbourhoods."""
    h, w = a.shape
    assert b.shape == (h, w)
    offsets = []
    for dy in (-224, 0, 224):
        for dx in (-224, 0, 224):
            if dx == dy == 0:
                continue
            u, v = x + dx, y + dy
            if u < 80 or v < 72 or u+80 > w or v+72 > h:
                continue
            p = a[v-64:v+64, u-64:u+64]
            q = b[v-72:v+72, u-80:u+80]
            if not (np.isfinite(p).all() and np.isfinite(q).all() and np.ptp(p) and np.ptp(q)):
                continue
            score = cv.matchTemplate(q, p, cv.TM_CCOEFF_NORMED)
            i, j = np.unravel_index(score.argmax(), score.shape)
            offsets.append([dx, dy, int(j)-16, int(i)-8])
    median = None
    support = 0
    if len(offsets) >= 3:
        s = np.asarray(offsets)[:, 2:]
        median = np.rint(np.median(s, axis=0)).astype(int).tolist()
        support = int((np.abs(s-median) <= 3).all(axis=1).sum())
    return dict(blocks=offsets, median=median, support=support)


def transfer(a, offset, peaks, valid):
    if offset is None:
        return None
    x, y = [u+d for u, d in zip(a['start'], offset, strict=True)]
    dx, dy = a['step']
    h, w = valid.shape

    def count(i, halfstep=0):
        hits = 0
        for j in range(4):
            u = x+j*dx-i*dy + halfstep*prior['half'](dx)
            v = y+j*dy+i*dx + halfstep*prior['half'](dy)
            if not (1 <= u < w-1 and 1 <= v < h-1):
                return None
            box = np.s_[v-1:v+2, u-1:u+2]
            if not valid[box].all():
                return None
            hits += int(peaks[box].any())
        return hits

    groups = [[count(0)]]
    for side in (-1, 1):
        groups += [[count(side), count(2*side)], [count(3*side, t) for t in (0,-1,1)]]
    if any(None in row for row in groups):
        return None
    return dict(seed=groups[0][0], neighbours=groups[1::2], fourth=groups[2::2])


def self_test():
    a = np.random.default_rng(42).standard_normal((672,672)).astype('f')
    b = np.roll(a, (-5,11), axis=(0,1))
    a[220:452,220:452] = np.nan
    test = shift(a,b,336,336)
    assert test['median'] == [11,-5] and test['support'] == 8
    assert shift(a, b*0, 336,336)['median'] is None
    assert shift(a, np.full_like(b,np.nan),336,336)['median'] is None
    v = np.ones((100,100),bool)
    p = np.zeros_like(v)
    sample = dict(start=[32,40], step=[5,0])
    p[35,43:59:5] = True
    assert transfer(sample,[11,-5],p,v)['seed'] == 4
    assert transfer(sample,[0,0],p,v)['seed'] == 0
    v[20,43] = False
    assert transfer(sample,[11,-5],p,v) is None
    assert transfer(sample,[-50,0],p,v) is None


def summary(rows):
    comparable = [r for r in rows if r['fixed'] and r['adjusted']]

    def count(items, key):
        results = [r[key] for r in items]
        return dict(seedFour=sum(v['seed']==4 for v in results),
                    seedHits=sum(v['seed'] for v in results),
                    fourth=[sum(s[j] for v in results for s in v['fourth']) for j in range(3)])

    def matched(items):
        f, a = count(items,'fixed'), count(items,'adjusted')
        m, l, r = a['fourth']
        return dict(rows=len(items), slots=8*len(items), fixed=f, adjusted=a,
                    meetsBoth=(a['seedFour'] > f['seedFour'] and m > max(l,r)) if items else None)

    return dict(eligible=len(rows), fixedValid=sum(r['fixed'] is not None for r in rows),
                enoughBlocks=sum(r['shift']['median'] is not None for r in rows),
                matched=matched(comparable),
                coherent=matched([r for r in comparable if r['shift']['support'] >= 3]))


def report(job):
    source = read(ROOT / 'research/review/runs/matrix' / (job+'.json'))
    data = read(survey_review.path_for(job,survey_review.method()))
    assert source['source'] == data['payload_sha256'] == identity(data['records'])
    records = {r['id']:r for r in data['records']}
    rows, absent = [], []
    for v in source['views']:
        rec = records[v['window']]
        look = v['look']
        other = 'Right' if look == 'Left' else 'Left'
        assert v['sha256'] == rec['sha256'][look]
        if not rec['views'][other]:
            absent.append([rec['id'],look])
            continue
        a, b = [visual_sheets.grid(rec,k).astype('f') for k in (look,other)]
        masks, inside = point_matrix.maxima(a)
        opposite, good = point_matrix.maxima(b)
        for anchor in v['anchors']:
            if not prior['probe'](anchor,masks,inside):
                continue
            d = shift(a,b,*anchor['start'])
            rows.append(dict(window=rec['id'],look=look,start=anchor['start'],step=anchor['step'],
                             shift=d, fixed=transfer(anchor,[0,0],opposite['mean3'],good),
                             adjusted=transfer(anchor,d['median'],opposite['mean3'],good)))
    return dict(job=job,source=source['source'],missing=absent,rows=rows,
                summary={k:summary([r for r in rows if r['look']==k]) for k in ('Left','Right')})


if __name__ == '__main__':
    self_test()
    survey = report(JOB)
    control = report(CONTROL) if survey['missing'] else None
    print(json.dumps(dict(survey=survey, control=control, addedAreaKm2=0,
                          fourthOrder=['fixed','minusHalf','plusHalf'],
                          blockColumns=['centreDx','centreDy','shiftX','shiftY']),
                     separators=(',', ':'), allow_nan=False))
