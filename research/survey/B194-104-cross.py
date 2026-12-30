"""B194-104, lessons 084 and 088. Reciprocal tests in each single view.

With PYTHONPATH=. use --layout to inspect the pre-transfer geometry, then
--write to save a new result. No flag checks the receipt against cached FMAP.
"""
import argparse
from itertools import combinations
import json
import math
import runpy

from tools import second_look as sl, second_scan, survey, survey_controls as sc
from tools import survey_directions as dr, survey_grid as g, survey_review as review
from tools.direction_details import SIZE
from tools.survey_worker import publish_local

JOB = 'B194-104'
PLAN = g.SURVEY/(JOB+'-plan.md')
OUTPUT = g.SURVEY/(JOB+'-cross.json')
DISTANCE = runpy.run_path(str(g.SURVEY/'B187-296-distance.py'))
MODES = ('anglesOnly', 'distancesOnly', 'both')


def probe(hit):
    return dict(field=[hit['x'], hit['y']], kind=hit['kind'],
                patch=[hit[k]+hit['detail'][k] for k in ('x', 'y')],
                angles=hit['angles'], km=hit['km'])


def shared(a, b, size):
    return math.prod(max(0, size-abs(x-y)) for x, y in zip(a, b, strict=True))


def layout(rows):
    """All placements and unordered pairs before accessing any image data."""
    fields, pairs = [], []
    for row in rows:
        for look, view in row['views'].items():
            start = len(fields)
            for hit in view['items']:
                if hit['kind'] != 'unusual':
                    fields.append(dict(window=row['id'], look=look, **probe(hit)))
            for i, j in combinations(range(start, len(fields)), 2):
                a, b = fields[i], fields[j]
                distance = math.dist(a['field'], b['field'])
                pairs.append(dict(a=i, b=j, centreDistancePx=round(distance, 8),
                                  centreDistanceKm=round(.075*distance, 8),
                                  fieldPixels=shared(a['field'], b['field'], dr.N),
                                  detailPixels=shared(a['patch'], b['patch'], SIZE)))
    return dict(fieldSize=dr.N, detailSize=SIZE, fields=fields, pairs=pairs)


def variants(source, target):
    """Use recorded order, including for the hybrids. No angle rematching."""
    def spec(angles, km):
        lags = [round(v/.075) for v in km]
        if [round(n*.075, 3) for n in lags] != km:
            raise ValueError('Nonintegral survey lags')
        return dict(angles=angles, lagPx=lags)
    return dict(anglesOnly=spec(source['angles'], target['km']),
                distancesOnly=spec(target['angles'], source['km']),
                both=spec(source['angles'], source['km']))


def transfers(rows, geometry):
    fields = geometry['fields']
    pairs = geometry['pairs']
    results = [{} for _ in pairs]
    for row in rows:
        images = second_scan.grids(row)
        for i, target in enumerate(fields):
            if target['window'] != row['id']:
                continue
            patch = second_scan.part(images[target['look']], *target['field'])
            if patch is None or not sc.repeat(dr.fixed(patch, target)):
                raise ValueError('Local direction pair did not reproduce')
            for n, pair in enumerate(pairs):
                if i == pair['a']:
                    key, source = 'bInA', fields[pair['b']]
                elif i == pair['b']:
                    key, source = 'aInB', fields[pair['a']]
                else:
                    continue
                results[n][key] = DISTANCE['measure'](patch, variants(source, target))
    return results


def counts(values):
    return dict(full=sum(v['full'] for v in values), alternate=sum(v['alternate'] for v in values),
                bothFilters=sum(v['full'] and v['alternate'] for v in values),
                strict=sum(map(sc.repeat, values)),
                joint0to9=[sum(v['joint'] == n for v in values) for n in range(10)])


def summary(pairs, results):
    def group(indices):
        rows = [results[i][key] for i in indices for key in ('aInB', 'bInA')]
        return dict(pairs=len(indices), transfers=len(rows),
                    **{mode: counts([row[mode] for row in rows]) for mode in MODES})

    def split(key, size):
        return [dict(pixels=v, fraction=v/size**2,
                     **group([i for i, pair in enumerate(pairs) if pair[key] == v]))
                for v in sorted({p[key] for p in pairs})]

    return dict(all=group(range(len(pairs))), byField=split('fieldPixels', dr.N),
                byDetail=split('detailPixels', SIZE))


def calculate(layout_only=False):
    data = g.read(review.path_for(JOB, review.method()))
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    second = g.read(sl.path(JOB, sl.method()))
    sl.validate(second, data, sl.method())
    geometry = layout(second['records'])
    doc = dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=data['payload_sha256'],
               second=second['digest'], geometry=geometry, geometrySHA256=g.identity(geometry))
    if layout_only:
        return doc
    results = transfers(data['records'], geometry)
    return dict(**doc, cropOriginsXY=[list(p) for p in DISTANCE['CROPS']], cropSize=dr.SUB,
                results=results, summary=summary(geometry['pairs'], results), addedAreaKm2=0,
                basis='Each result corresponds to the pair at the same index. Field and patch '
                      'coordinates are upper left corners. aInB tests on B, bInA on A. '
                      'Overlapping crops and repeated fields are dependent.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--layout', action='store_true', help='Print geometry only, before transfers.')
    mode.add_argument('--write', action='store_true', help='Save the first full calculation.')
    args = parser.parse_args()
    result = calculate(args.layout)
    if args.layout:
        print(json.dumps(result))
    else:
        if args.write:
            publish_local(result, OUTPUT)
        elif result != g.read(OUTPUT):
            raise SystemExit('Different geometry or transfers')
        print(JOB, result['geometrySHA256'], g.identity(result))
