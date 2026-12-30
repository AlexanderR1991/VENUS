"""Check a fixed 27-pixel lag at the gazetteer centre and seven translated controls.

PYTHONPATH=. python research/survey/B199-128-spacing.py [--write]
Requires sealed survey records and the verified FMAP cache.
"""
import argparse
import json
from pathlib import Path
import math

import numpy as np
from scipy.ndimage import gaussian_filter

from tools.survey_grid import LOOKS, read
from tools import survey_review, visual_review
from tools.visual_sheets import grid

JOB = 'B199-128'
TARGET = 'V199-132'
LAGS = (20, 27, 34)
AZIMUTHS = tuple(range(0, 180, 15))


def check(patch):
    if patch.shape != (384, 384) or not np.isfinite(patch).all():
        return None
    data = patch.astype(float)
    band = gaussian_filter(data, 1.5, truncate=3) - gaussian_filter(data, 8, truncate=3)
    a = band[60:-60, 60:-60].ravel()
    if a.std() == 0:
        return None
    results = []
    for deg in AZIMUTHS:
        phi = math.radians(deg)
        values = []
        for lag in LAGS:
            dx = round(math.cos(phi)*lag)
            dy = round(math.sin(phi)*lag)
            b = band[60+dy:324+dy, 60+dx:324+dx].ravel()
            if b.std() == 0:
                return None
            values.append(round(float(np.corrcoef(a, b)[0, 1]), 6))
        results.append(dict(deg=deg, r=values, excess=round(values[1]-max(values[0],values[2]),6)))
    return results


def report():
    batch = read(survey_review.path_for(JOB, survey_review.method()))
    seal = read(visual_review.path(JOB, visual_review.method()))
    if seal['surveyDigest'] != batch['payload_sha256']:
        raise ValueError('Not the visually reviewed batch')
    records = batch['records']
    target = next(r for r in records if r['id']==TARGET)
    from tools.edge_trial import bounds as box
    bounds = box(target['window'])
    h, w = target['shape']
    x = round((-20.6-bounds['west'])*w/(bounds['east']-bounds['west'])-.5)
    y = round((bounds['north']+24.8)*h/(bounds['north']-bounds['south'])-.5)
    assert 192<=x<=w-192 and 192<=y<=h-192
    views = []
    for rec in records:
        for look in LOOKS:
            stats = None
            if rec['views'][look] is not None:
                z = grid(rec, look)
                stats = check(z[y-192:y+192, x-192:x+192])
            views.append(dict(window=rec['id'], look=look, sha256=rec['sha256'][look], angles=stats))
    return dict(job=JOB, target=TARGET, centreXY=[x,y], lagsPx=LAGS,
                degreesClockwiseFromEast=AZIMUTHS, views=views)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write', action='store_true')
    out = Path(__file__).with_suffix('.json')
    result = json.dumps(report(), allow_nan=False, separators=(',', ':'))+'\n'
    if p.parse_args().write:
        with out.open('x', encoding='utf8') as f:
            f.write(result)
    if out.read_text(encoding='utf8') != result:
        raise ValueError('Changed spacing measurement')
    print('Verified', out.name)
