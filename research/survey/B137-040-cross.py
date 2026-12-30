"""Paired transfers in fixed stable fields. See the accompanying pre-reading plan."""
import argparse
from itertools import combinations
from math import hypot
from pathlib import Path
import cv2 as cv
import numpy as np
from tools import second_look as sl, second_scan as scan, survey_directions as directions
from tools import survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B137-040'
TARGET = Path(__file__).with_suffix('.json')


def intersection(a, b, size):
    return max(0, size - abs(a[0]-b[0])) * max(0, size - abs(a[1]-b[1]))


def probe(hit):
    d = hit['detail']
    axes = sorted(zip(hit['angles'], hit['km'], strict=True))
    return dict(field=[hit['x'], hit['y']], patch=[hit['x']+d['x'], hit['y']+d['y']],
                angles=[a for a, _ in axes], km=[k for _, k in axes], kind=hit['kind'],
                opposite=hit['opposite'])


def transfer(data, source, target):
    field = scan.part(data, *target['field'])
    def test(angles, km):
        return directions.fixed(field, dict(angles=angles, km=km))
    original = [round(k/.075) for k in target['km']]
    imported = [round(k/.075) for k in source['km']]
    delta = [i-o for i,o in zip(imported, original, strict=True)]
    mirrored = [o-d for o,d in zip(original, delta, strict=True)]
    mirror = None
    if all(21 <= d <= 79 for d in mirrored):
        mirror = test(target['angles'], [round(d*.075,3) for d in mirrored])
    return dict(deltaPx=delta, changed=sum(d!=0 for d in delta),
                mirrorPx=mirrored, mirror=mirror, anglesOnly=test(source['angles'], target['km']),
                distancesOnly=test(target['angles'], source['km']),
                both=test(source['angles'], source['km']))


def passes(test):
    return test['joint'] == 9 and test['full'] and test['alternate']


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
            other = grids.get('Left' if side == 'Right' else 'Right')
            hits = [probe(h) for h in view['items'] if h['kind'] != 'unusual']
            patches = {}
            for h in hits:
                x, y = h['patch']
                patch = data[y:y+48, x:x+48]
                if patch.shape != (48,48) or not patch.all():
                    raise ValueError('Missing source pixels')
                count = int(np.count_nonzero(other[y:y+48, x:x+48])) if other is not None else None
                patches[x,y] = dict(start=[x,y], validReverse=count,
                                    sourceSHA256=g.digest(patch.astype('<f8').tobytes()))
                if not passes(directions.fixed(scan.part(data, *h['field']), h)):
                    raise ValueError('Changed local baseline')
            coverage.append(dict(window=row['id'], look=side, hits=len(hits), patches=list(patches.values())))
            for a,b in combinations(hits,2):
                pixels = intersection(a['field'], b['field'], 384)
                shared = intersection(a['patch'], b['patch'], 48)
                centre = hypot(*(i-j for i,j in zip(a['field'], b['field'], strict=True)))
                pairs.append(dict(window=row['id'], look=side, a=a, b=b, centrePx=round(centre,6),
                                  fieldPixels=pixels, fieldFraction=round(pixels/384**2,8),
                                  detailPixels=shared, aInB=transfer(data,a,b), bInA=transfer(data,b,a)))
    groups = []
    for same in (True, False):
        group = [p for p in pairs if (p['detailPixels']==48**2)==same]
        stats = {}
        for mode in ('anglesOnly','distancesOnly','both'):
            values = [p[k][mode] for p in group for k in ('aInB','bInA')]
            stats[mode] = dict(joint=sorted(v['joint'] for v in values), passed=sum(map(passes, values)),
                               reciprocal=sum(passes(p['aInB'][mode]) and passes(p['bInA'][mode]) for p in group))
        groups.append(dict(identicalDetails=same, pairs=len(group), tests=stats))
    return dict(job=JOB, lesson='093-transfer-104', source=numeric['payload_sha256'],
                second=g.identity(details['records']), addedAreaKm2=0, groups=groups,
                coverage=coverage, pairs=pairs,
                limits='Directions sorted by azimuth. Fixed combinations may share a parameter. '
                       'Mirror = twice the target spacing minus the source. Null outside 21..79 px.  No independent confirmation.')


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
