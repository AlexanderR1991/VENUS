"""Transfer every stable direction pair to every other hit in its own look.

Exploratory follow-up after the anonymous reading. Only the probe is transplanted.
The old 384-pixel fields and the locations of all 48-pixel details stay fixed.
"""
import argparse
from itertools import combinations
from pathlib import Path
import cv2 as cv
import numpy as np
from tools import second_look as sl, second_scan as scan, survey_directions as directions
from tools import survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B205-232'
TARGET = Path(__file__).with_suffix('.json')


def intersection(a, b, size):
    return max(0, size - abs(a[0]-b[0])) * max(0, size - abs(a[1]-b[1]))


def probe(hit):
    d = hit['detail']
    return dict(field=[hit['x'], hit['y']], patch=[hit['x']+d['x'], hit['y']+d['y']],
                angles=hit['angles'], km=hit['km'], score=d['score'])


def evaluate():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    details = g.read(sl.path(JOB, sl.method()))
    sl.validate(details, numeric, sl.method())
    pairs, coverage = [], []
    for row, record in zip(numeric['records'], details['records'], strict=True):
        grids = scan.grids(row)
        for side, view in record['views'].items():
            data = grids[side]
            other = grids['Left' if side == 'Right' else 'Right']
            hits = [h for h in view['items'] if h['kind'] != 'unusual']
            patches = {}
            for h in hits:
                x, y = probe(h)['patch']
                patch = data[y:y+48,x:x+48]
                assert patch.shape == (48,48) and patch.all()
                opposite = other[y:y+48,x:x+48]
                patches[x,y] = dict(start=[x,y], validReverse=int(np.count_nonzero(opposite)),
                                    sourceSHA256=g.digest(patch.astype('<f8').tobytes()))
                local = directions.fixed(scan.part(data,h['x'],h['y']), h)
                assert local == dict(joint=9, full=True, alternate=True)
            coverage.append(dict(window=row['id'], look=side, hits=len(hits), patches=list(patches.values())))
            for a,b in combinations(hits,2):
                first, second = probe(a),probe(b)
                pixels = intersection(first['field'],second['field'],384)
                shared = intersection(first['patch'],second['patch'],48)
                pairs.append(dict(window=row['id'],look=side,a=first,b=second,
                                  fieldPixels=pixels, detailPixels=shared,
                                  aInB=directions.fixed(scan.part(data,*second['field']),a),
                                  bInA=directions.fixed(scan.part(data,*first['field']),b)))
    groups = []
    for count in sorted({p['fieldPixels'] for p in pairs}):
        rows = [p for p in pairs if p['fieldPixels']==count]
        values = [p[k] for p in rows for k in ('aInB','bInA')]
        groups.append(dict(overlap=count/(384*384), pairs=len(rows),
                           bothFiltersAndNine=sum(v['joint']==9 and v['full'] and v['alternate'] for v in values),
                           joint=sorted(v['joint'] for v in values)))
    return dict(job=JOB,exploratory=True,source=numeric['payload_sha256'],
                second=g.identity(details['records']),addedAreaKm2=0,groups=groups,
                coverage=coverage,pairs=pairs,
                limits='Ordered transfers share terrain and selected fields. Detail visibility alone '
                       'does not provide an opposite comparison over the full field.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    result=evaluate()
    if args.write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Different fixed field transfers')
    print(JOB,g.identity(result),result['groups'])
