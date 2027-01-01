"""Exploratory FMAP texture audit, after the two blind readings.

PYTHONPATH=. python research/survey/B036-056-grain.py
The raw grid is the archived map strip, not the instrument signal.
"""
import json

import numpy as np

from tools import survey_review, visual_sheets
from tools.edge_trial import load_strip
from tools.survey_grid import SURVEY, identity, read
from tools.survey_measure import location

JOB = 'B036-056'
WINDOW = 'V036-057'


def stats(a):
    assert a.size and np.isfinite(a).all() and (a > 0).all()
    z = a.astype('f8')
    dx = np.abs(np.diff(z, axis=1))
    dy = np.abs(np.diff(z, axis=0))
    return dict(shape=list(z.shape), mean=round(float(z.mean()), 3),
                meanAbsDx=round(float(dx.mean()), 3), meanAbsDy=round(float(dy.mean()), 3))


def report():
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    assert batch['job'] == JOB and batch['payload_sha256'] == identity(batch['records'])
    row = next(r for r in batch['records'] if r['id'] == WINDOW)
    source = row['sha256']['Left']
    raw = load_strip(location(WINDOW, 'Left'), dict(window=row['window'], sha256=source))
    metric = visual_sheets.grid(row, 'Left')
    marks = read(SURVEY / (JOB+'-readings.json'))['records']
    pair = next(r for r in marks if r['window'] == WINDOW and r['look'] == 'Left')
    assert pair['statuses'] == ['alarm', 'alarm']
    h, w = metric.shape
    scale = raw.shape[1]/w

    def samples(x, y, radius):
        l, r = x-radius, x+radius+1
        t, b = y-radius, y+radius+1
        assert 0 <= t < b <= h and 0 <= l < r <= w
        # Round edges, measuring the same footprint to half an FMAP column.
        i, j = round(l*scale), round(r*scale)
        return dict(x=x, y=y, rawColsHalfOpen=[i, j], raw=stats(raw[t:b, i:j]),
                    metric=stats(metric[t:b, l:r]))

    def transect(x, y, radius):
        return [samples(x+dx, y, radius) for dx in (-96, 0, 96)]

    # Two 65-pixel marks and a post-hoc 25-pixel profile across the lower edge.
    return dict(job=JOB, window=WINDOW, look='Left', postHoc=True, addedAreaKm2=0,
                sourceSHA256=source, mapShape=list(raw.shape), metricShape=[h, w],
                offsetsPx=[-96, 0, 96], marks=[transect(x, y, 32) for x, y in pair['marks']],
                profile=[transect(pair['marks'][1][0], y, 12) for y in range(379, 740, 24)])


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
