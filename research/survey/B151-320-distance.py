"""Transfer the two preselected V233 pairs to every B151-320 standard field.

Run with PYTHONPATH=. after the blind passes. Use --write once, then run
without it to check against the same cached strips and source receipts.
"""
import argparse
from itertools import combinations
import runpy

import numpy as np

from tools import second_look as sl, second_scan, survey, survey_controls as sc
from tools import survey_directions as dr, survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B151-320'
PLAN = g.SURVEY/(JOB+'-plan.md')
OUTPUT = g.SURVEY/(JOB+'-distance.json')
DISTANCE = runpy.run_path(str(g.SURVEY/'B187-296-distance.py'))
TRANSFER = runpy.run_path(str(g.SURVEY/'B187-296-check.py'))
KINDS = ('baseline', 'recovered', 'offset')


def references():
    """Each previous check verifies the historical source and its chosen lags."""
    first, a = DISTANCE['references']()
    second, b = TRANSFER['references']()
    fixed = {a['window']: first[DISTANCE['PRIMARY']],
             b['window']: dict(second[TRANSFER['PRIMARY']], lagPx=[79, 66])}
    if any([round(n*.075, 3) for n in spec['lagPx']] != spec['km'] for spec in fixed.values()):
        raise ValueError('Different pixel lags')
    return fixed, {a['window']: a, b['window']: b}


def reverse_counts(values):
    """One result per passing source view. A passing pair contributes twice."""
    valid = [v for v in values if v is not None]
    strict = sum(map(sc.repeat, valid))
    return dict(missingOpposite=len(values)-len(valid), failedOpposite=len(valid)-strict,
                strictOpposite=strict)


def summary(fields, key):
    opposites = []
    for row in fields:
        for i, side in enumerate(g.LOOKS):
            view = row['views'][side]
            if view is not None and sc.repeat(view[key]):
                other = row['views'][g.LOOKS[1-i]]
                opposites.append(None if other is None else other[key])
    return dict(DISTANCE['summarise'](fields, key), **reverse_counts(opposites))


def local_counts(records):
    """Count free choices separately, including shared pixels and missing reverses."""
    counts = dict(tested=0, valid=0, standardValid=0, texture=0, directionPairs=0,
                  overlappingPairs=0, **dict.fromkeys(KINDS, 0))
    opposites = []
    for row in records:
        for view in row['views'].values():
            counts['tested'] += view['tested']
            counts['valid'] += view['valid']
            counts['standardValid'] += view['originalValid']
            items = [i for i in view['items'] if i['kind'] in KINDS]
            counts['texture'] += len(view['items'])-len(items)
            for hit in items:
                counts[hit['kind']] += 1
                opposites.append(hit['opposite'])
            for a, b in combinations(items, 2):
                counts['directionPairs'] += 1
                counts['overlappingPairs'] += int(all(abs(a[k]-b[k]) < dr.N for k in ('x', 'y')))
    return dict(counts, **reverse_counts(opposites))


def cross(row, images):
    """After inspection, exchange fixed templates between local hits in one view."""
    for side, view in row['views'].items():
        hits = [item for item in view['items'] if item['kind'] in KINDS]
        for a, b in combinations(hits, 2):
            shared = [max(0, dr.N-abs(a[k]-b[k])) for k in ('x', 'y')]
            trials = []
            for source, target in ((a, b), (b, a)):
                own = second_scan.part(images[side], source['x'], source['y'])
                other = second_scan.part(images[side], target['x'], target['y'])
                trials.append(dict(origin=[source['x'], source['y']], angles=source['angles'],
                                   km=source['km'], own=dr.fixed(own, source), other=dr.fixed(other, source)))
            yield dict(window=row['id'], look=side, sharedXY=shared, trials=trials)


def fields(row, images, templates):
    """Use only the original nonoverlapping grid. Keep each missing side as null."""
    h, w = row['shape']
    width = second_scan.width(w)
    block = []
    for y in range(0, h-dr.N+1, dr.N):
        for x in range(0, width-dr.N+1, dr.N):
            views, cells = {}, {}
            for look in g.LOOKS:
                grid = images.get(look)
                patch = None if grid is None else grid[y:y+dr.N, x:x+dr.N]
                cells[look] = 0 if patch is None else int(np.count_nonzero(patch))
                views[look] = DISTANCE['measure'](patch, templates)
            label = chr(65+y//dr.N)+str(1+x//dr.N)
            block.append(dict(id=row['id'], field=label, validPixels=cells, views=views))
    for side, view in row['views'].items():
        valid = sum(f['views'][side] is not None for f in block)
        if (valid != (view['directions']['valid'] if view else 0)
                or (view and len(block) != view['directions']['fields'])):
            raise ValueError(f"Different field coverage in {row['id']} {side}")
    return block


def calculate():
    templates, origins = references()
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    second = g.read(sl.path(JOB, sl.method()))
    sl.validate(second, data, sl.method())
    records, pairs = [], []
    for row, more in zip(data['records'], second['records'], strict=True):
        images = second_scan.grids(row)
        records.extend(fields(row, images, templates))
        pairs.extend(cross(more, images))
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=path.relative_to(g.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], second=second['digest'], references=origins,
                templates=templates, cropOriginsXY=[list(p) for p in DISTANCE['CROPS']], cropSize=dr.SUB,
                records=records, summary={k: summary(records, k) for k in templates},
                local=local_counts(second['records']), cross=dict(exploratory=True, pairs=pairs),
                addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create a new receipt. Default checks the saved one.')
    args = parser.parse_args()
    result = calculate()
    if args.write:
        publish_local(result, OUTPUT)
    elif result != g.read(OUTPUT):
        raise SystemExit('Different fixed tests or local results')
    print(JOB, g.identity(result))
