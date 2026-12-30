"""Lesson 095. Signed single-axis and paired lag changes in each registered view.

Use PYTHONPATH=. after the blind passes. --layout prints the source fields and
overlaps before transfer. --write saves the first result. No flag checks it.
"""
import argparse
from itertools import combinations
import json
from math import dist
import runpy

from tools import second_look as sl, second_scan as scan, survey, survey_controls as sc
from tools import survey_directions as dr, survey_grid as g, survey_review as review
from tools.direction_details import SIZE
from tools.survey_worker import publish_local

JOB = 'B180-048'
TARGET = g.SURVEY/(JOB+'-cross.json')
PLAN = g.SURVEY/(JOB+'-plan.md')
PREVIOUS = runpy.run_path(str(g.SURVEY/'B161-232-cross.py'))
DISTANCE = runpy.run_path(str(g.SURVEY/'B187-296-distance.py'))
MODES = ('first', 'firstMirror', 'second', 'secondMirror', 'distancesOnly', 'mirror', 'anglesOnly', 'both')


def sources():
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    details = g.read(sl.path(JOB, sl.method()))
    sl.validate(details, numeric, sl.method())
    return numeric, details


def layout(rows):
    """Sort each angle with its own spacing. Keep hits from the two looks apart."""
    fields, pairs = [], []
    for row in rows:
        for look, view in row['views'].items():
            start = len(fields)
            for hit in view['items']:
                if hit['kind'] == 'unusual':
                    continue
                entry = PREVIOUS['probe'](hit)
                fields.append(dict(window=row['id'], look=look, **entry,
                                   lagPx=[round(v/.075) for v in entry['km']]))
            for i, j in combinations(range(start, len(fields)), 2):
                a, b = fields[i], fields[j]
                pixels = PREVIOUS['intersection'](a['field'], b['field'], dr.N)
                shared = PREVIOUS['intersection'](a['patch'], b['patch'], SIZE)
                pairs.append(dict(a=i, b=j, centrePx=round(dist(a['field'], b['field']), 8),
                                  fieldPixels=pixels, fieldFraction=round(pixels/dr.N**2, 8),
                                  detailPixels=shared))
    return dict(fields=fields, pairs=pairs)


def variants(source, target):
    """The sign is source minus target. Mirror reflects about the target."""
    x, y = target['lagPx']
    u, v = source['lagPx']
    dx, dy = u-x, v-y
    local, imported = target['angles'], source['angles']
    tests = {}
    for key, angles, lags in (
            ('first', local, [u, y]), ('firstMirror', local, [x-dx, y]),
            ('second', local, [x, v]), ('secondMirror', local, [x, y-dy]),
            ('distancesOnly', local, [u, v]), ('mirror', local, [x-dx, y-dy]),
            ('anglesOnly', imported, [x, y]), ('both', imported, [u, v])):
        status = 'tested'
        if not all(21 <= lag <= 79 for lag in lags):
            status = 'outside'
        elif angles == local and lags == [x, y]:
            status = 'unchanged'
        tests[key] = dict(angles=angles, lagPx=lags, status=status)
    return dict(deltaPx=[dx, dy], changed=int(dx != 0)+int(dy != 0), tests=tests)


def transfer(field, source, target):
    plan = variants(source, target)
    active = {k: v for k, v in plan['tests'].items() if v['status'] == 'tested'}
    values = DISTANCE['measure'](field, active) if active else {}
    if values is None:
        raise ValueError('Missing target field')
    for key, spec in plan['tests'].items():
        spec['result'] = values.get(key)
    return plan


def evaluate(rows, geometry):
    fields, pairs = geometry['fields'], geometry['pairs']
    results = [{} for _ in pairs]
    for row in rows:
        grids = scan.grids(row)
        for i, target in enumerate(fields):
            if row['id'] != target['window']:
                continue
            field = scan.part(grids[target['look']], *target['field'])
            if field is None or not sc.repeat(dr.fixed(field, target)):
                raise ValueError('Local hit did not reproduce')
            for n, pair in enumerate(pairs):
                if i == pair['a']:
                    results[n]['bInA'] = transfer(field, fields[pair['b']], target)
                if i == pair['b']:
                    results[n]['aInB'] = transfer(field, fields[pair['a']], target)
    return results


def stats(trials):
    valid = [q['result'] for q in trials if q['status'] == 'tested']
    return dict(unchanged=sum(t['status'] == 'unchanged' for t in trials),
                outside=sum(t['status'] == 'outside' for t in trials),
                tested=len(valid), strict=sum(map(sc.repeat, valid)),
                joint0to9=[sum(v['joint'] == n for v in valid) for n in range(10)])


def summary(pairs, results):
    def group(indices):
        rows = [results[i][key] for i in indices for key in ('aInB', 'bInA')]
        return dict(pairs=len(indices), changed0to2=[sum(r['changed'] == n for r in rows) for n in range(3)],
                    **{mode: stats([r['tests'][mode] for r in rows]) for mode in MODES})

    def split(key):
        return [dict(pixels=value, **group([i for i, p in enumerate(pairs) if p[key] == value]))
                for value in sorted({p[key] for p in pairs})]

    return dict(all=group(range(len(pairs))), byField=split('fieldPixels'), byDetail=split('detailPixels'))


def calculate(layout_only=False):
    numeric, details = sources()
    geometry = layout(details['records'])
    doc = dict(job=JOB, lesson='095-transfer-237', source=numeric['payload_sha256'],
               second=details['digest'], plan=g.digest(PLAN.read_bytes()), geometry=geometry,
               geometrySHA256=g.identity(geometry))
    if layout_only:
        return doc
    results = evaluate(numeric['records'], geometry)
    return dict(**doc, results=results, summary=summary(geometry['pairs'], results),
                cropOriginsXY=[list(p) for p in DISTANCE['CROPS']], cropSize=dr.SUB, addedAreaKm2=0,
                basis='Pair indices refer to fields in this look. aInB tests on B. Increasing azimuth '
                      'from north. A zero change or an out-of-range lag has no test score. When only '
                      'one lag changes the combined trial repeats the single-axis trial. Fields and '
                      'crops can share pixels. Counts are dependent.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--layout', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate(args.layout)
    if args.layout:
        print(json.dumps(result))
    else:
        if args.write:
            publish_local(result, TARGET)
        elif result != g.read(TARGET):
            raise SystemExit('Different field transfers')
        print(JOB, result['geometrySHA256'], g.identity(result))
