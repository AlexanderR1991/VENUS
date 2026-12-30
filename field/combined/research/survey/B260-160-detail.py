"""Exploratory fixed location in V260-167, centred on the first Left note.

PYTHONPATH=. python research/survey/B260-160-detail.py [--write] [--pair NAME.png]
Use a sealed visual record and the matching cached Magellan rasters.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter
from tools import network_trial as nt, visual_review, visual_sheets, survey_review
from tools.survey_grid import LOOKS, digest, read

JOB, TILE = 'B260-160', 'V260-167'


def run(pair):
    sealed = read(visual_review.path(JOB, visual_review.method()))
    raw = read(survey_review.path_for(JOB, survey_review.method()))
    assert sealed['surveyDigest'] == raw['payload_sha256']
    row = next(r for r in raw['records'] if r['id'] == TILE)
    note = next(r for r in sealed['records'] if r['id'] == TILE)['views']['Left']['observation']
    h,w = row['shape']
    cx,cy = round(note['x']*(w-1)/1000), round(note['y']*(h-1)/1000)
    x0,y0 = cx-150,cy-150
    assert x0 >= 24 and y0 >= 8 and x0+300+24 <= w and y0+300+8 <= h
    if pair:
        visual_sheets.pair(row, 'Left', cx, cy).save(pair)
    rasters = {k:visual_sheets.grid(row,k) for k in LOOKS}
    assert all(np.isfinite(a).all() for a in rasters.values())
    results = {k:nt.trace(a) for k,a in rasters.items()}
    offsets = (0,-16,16)
    counts = {}
    for key in ('pixels','nodes'):
        sets = {}
        for k,r in results.items():
            mask = np.zeros((h,w), bool)
            mask.flat[r['bright'][key]+r['dark'][key]] = True
            sets[k] = mask
        for source,target in (LOOKS,LOOKS[::-1]):
            y,x = np.where(sets[source][y0:y0+300,x0:x0+300])
            near = maximum_filter(sets[target], size=5, mode='constant')
            vals = [int(near[y+y0,x+x0+d].sum()) for d in offsets]
            counts.setdefault(source,{})[key] = dict(total=len(x), hits=vals)
    return dict(job=JOB, window=TILE, source=row['sha256'], method=digest(nt.MODULE.read_bytes()),
                centreXY=[cx,cy], size=300, tolerancePx=2, dx=offsets, results=counts)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    p.add_argument('--pair')
    args=p.parse_args()
    out = Path(__file__).with_suffix('.json')
    result = run(args.pair)
    if args.write:
        with out.open('x',encoding='utf-8') as f:
            f.write(json.dumps(result, indent=2)+'\n')
    if read(out) != json.loads(json.dumps(result)):
        raise ValueError('Different detail')
    print('Verified',out.name)
