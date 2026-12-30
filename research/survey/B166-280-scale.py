"""Lesson 105. Record centre stability before opening the individual crops."""
import argparse
import math
from pathlib import Path

import cv2 as cv
import numpy as np

from tools import pyramid_refine as ref, survey_grid as g, survey_review as review, visual_sheets
from tools.pyramid_layers import verify
from tools.survey_worker import publish_local

JOB = 'B166-280'
DEST = Path(__file__).with_suffix('.json')


def describe(trials):
    """Use evaluation order for ties. Never take a second pose at the first centre."""
    if not trials:
        return None
    best = max(trials, key=lambda p:p[4])
    second = max((p for p in trials if p[:2] != best[:2]), key=lambda p:p[4], default=None)
    passing = [p for p in trials if p[4] >= ref.LIMIT]
    centres = len({tuple(p[:2]) for p in passing})
    return dict(best=best, otherCentre=second,
                distanceM=75*math.dist(best[:2],second[:2]) if second else None,
                difference=best[4]-second[4] if second else None, passed=len(passing),
                centres=centres, stable=len(passing)>=ref.MIN_PASS and centres>=ref.MIN_CENTRES)


def measure(z, row, top):
    seeds = []

    def collect(poses, values):
        for i in np.flatnonzero((values[:,0] >= ref.SEED_MIN) & (values[:,0] < ref.LIMIT)):
            x,y,d,t = poses[i][:4]
            seeds.append(dict(x=x,y=y,side_px=d,score=float(values[i,0]),pose=(x,y,d,t)))

    baseline, counts = ref.pyramid_scan(z, observe=collect)
    data, mask = ref.prepare(z)
    results, recorded = [], []
    for seed in ref.suppress([s for s in seeds if ref.distinct(s,baseline)], ref.MAX_SIDE):
        poses = list(ref.nearby(*seed['pose'], mask))
        if not poses:
            continue
        scores = ref.measure(data, poses)[:,0]
        trials = [list(map(float,p))+[float(s)] for p,s in zip(poses,scores,strict=True)]
        result = describe(trials)
        results.append(result)
        if result['passed'] or (top and result['best']==top['selected']):
            recorded.append(dict(seed=list(map(float,seed['pose']))+[seed['score']],
                                 trials=trials, **result))
    best = max(results,key=lambda r:round(r['best'][4],5),default=None)
    if (best and best['best']) != row.get('selected'):
        raise ValueError('Different maximum')
    return dict(window=row['window'],look=row['look'],proposals=counts['tested'],
                neighbourhoods=len(results), singlePass=sum(r['passed']>0 for r in results),
                stable=sum(r['stable'] for r in results), cases=recorded)


def evaluate():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    refinement = g.read(g.SURVEY / f'{JOB}-refine.json')
    if numeric['payload_sha256'] != refinement['source']:
        raise ValueError('Different source')
    checks = []
    top = refinement['strongest']
    records = {r['id']:r for r in numeric['records']}
    for row in refinement['records']:
        z = np.asarray(visual_sheets.grid(records[row['window']], row['look']), dtype='f')
        selected = top and (top['window'],top['look']) == (row['window'],row['look'])
        result = measure(z, row, top if selected else None)
        _, additions, stats = ref.scan(z)
        if (stats['poses']!=row['tested'] or stats['single_pass']!=result['singlePass']
                or stats['stable']!=result['stable'] or stats['neighbourhoods']!=result['neighbourhoods']):
            raise ValueError('Changed local search')
        checks.append(dict(result,poses=stats['poses'],additional=len(additions)))
    # All selected centres are now fixed. Keep missing opposite data explicit.
    for row in checks:
        if not row['cases']:
            continue
        other = 'Right' if row['look']=='Left' else 'Left'
        record = records[row['window']]
        control = ref.prepare(visual_sheets.grid(record,other)) if record['views'][other] else None
        for case in row['cases']:
            case['opposite'] = [dict(pose=p,check=verify(*control,*p[:4]) if control else None)
                                for p in case['trials'] if p[4]>=ref.LIMIT or p==case['best']]
    return dict(job=JOB, lesson='105-stability-041', source=numeric['payload_sha256'],
                plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()), checks=checks,
                addedAreaKm2=0,threshold=ref.LIMIT,required=[ref.MIN_PASS,ref.MIN_CENTRES],
                strongest=top,columns=refinement['columns'],
                limit='All passing neighbourhoods and the registered maximum. Reused pixels. '
                      'Nominal 75 m spacing. Null means missing or insufficient support.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not DEST.exists():
        publish_local(result, DEST)
    if g.read(DEST) != result:
        raise ValueError('Changed neighbourhood test')
    print(JOB, g.identity(result))
