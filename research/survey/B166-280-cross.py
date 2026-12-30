"""Repeat the B137-040 stable-field exchanges with the same masks and controls.

With PYTHONPATH=. use --write once, then omit it to check against cached FMAP.
"""
import argparse
from itertools import combinations
from math import dist
import runpy

import numpy as np

from tools import second_look as sl, second_scan as scan, survey, survey_controls as sc
from tools import survey_directions as dr, survey_grid as g, survey_review as review
from tools.direction_details import SIZE
from tools.survey_worker import publish_local

JOB = 'B166-280'
TARGET = g.SURVEY/(JOB+'-cross.json')
PLAN = g.SURVEY/(JOB+'-plan.md')
PREVIOUS = runpy.run_path(str(g.SURVEY/'B137-040-cross.py'))
MODES = ('anglesOnly', 'distancesOnly', 'mirror', 'both')


def sources():
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    details = g.read(sl.path(JOB, sl.method()))
    sl.validate(details, numeric, sl.method())
    return numeric, details


def probes(view):
    return [PREVIOUS['probe'](item) for item in view['items'] if item['kind'] != 'unusual']


def geometry(a, b):
    pixels = PREVIOUS['intersection'](a['field'], b['field'], dr.N)
    shared = PREVIOUS['intersection'](a['patch'], b['patch'], SIZE)
    return dict(a=a, b=b, centrePx=round(dist(a['field'], b['field']), 6),
                fieldPixels=pixels, fieldFraction=round(pixels/dr.N**2, 8), detailPixels=shared)


def passed(test):
    return test is not None and sc.repeat(test)


def summary(pairs):
    groups = []
    for same in (True, False):
        group = [p for p in pairs if (p['detailPixels'] == SIZE**2) == same]
        stats = {}
        for mode in MODES:
            values = [p[k][mode] for p in group for k in ('aInB', 'bInA')]
            valid = [v for v in values if v is not None]
            stats[mode] = dict(joint=sorted(v['joint'] for v in valid), outside=len(values)-len(valid),
                               passed=sum(map(passed, valid)),
                               reciprocal=sum(passed(p['aInB'][mode]) and passed(p['bInA'][mode])
                                              for p in group))
        groups.append(dict(identicalDetails=same, pairs=len(group), tests=stats))
    return groups


def evaluate():
    numeric, details = sources()
    pairs, coverage = [], []
    for row, record in zip(numeric['records'], details['records'], strict=True):
        grids = scan.grids(row)
        for side, view in record['views'].items():
            data = grids[side]
            other = grids.get('Left' if side == 'Right' else 'Right')
            hits = probes(view)
            patches = {}
            for hit in hits:
                x, y = hit['patch']
                patch = data[y:y+SIZE, x:x+SIZE]
                if patch.shape != (SIZE, SIZE) or not patch.all():
                    raise ValueError('Missing source pixels')
                count = int(np.count_nonzero(other[y:y+SIZE, x:x+SIZE])) if other is not None else None
                patches[x, y] = dict(start=[x, y], validReverse=count,
                                     sourceSHA256=g.digest(patch.astype('<f8').tobytes()))
                if not passed(dr.fixed(scan.part(data, *hit['field']), hit)):
                    raise ValueError('Changed local baseline')
            coverage.append(dict(window=row['id'], look=side, hits=len(hits), patches=list(patches.values())))
            for a, b in combinations(hits, 2):
                info = geometry(a, b)
                pairs.append(dict(window=row['id'], look=side, **info,
                                  aInB=PREVIOUS['transfer'](data, a, b),
                                  bInA=PREVIOUS['transfer'](data, b, a)))
    return dict(job=JOB, reference='B137-040-cross.py', plan=g.digest(PLAN.read_bytes()),
                source=numeric['payload_sha256'], second=details['digest'], addedAreaKm2=0,
                groups=summary(pairs), coverage=coverage, pairs=pairs,
                limits='Directions sorted by azimuth. Mirror changes target spacings in the '
                       'opposite direction and stays null outside 21..79 px. Overlapping tests '
                       'and reused source or target fields are dependent.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write:
        publish_local(result, TARGET)
    elif result != g.read(TARGET):
        raise SystemExit('Different stable field exchanges')
    print(JOB, g.identity(result))
