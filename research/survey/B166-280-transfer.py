"""Lesson 107. Move every stable template in four directions, in its own look.

Run with PYTHONPATH=. after the blind passes. --layout lists all origins before
any exchange. Use --write once, then omit it to verify the cached strips.
"""
import argparse
from collections import defaultdict
import json
import runpy

from tools import second_scan as scan, survey_controls as sc, survey_directions as dr, survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B166-280'
TARGET = g.SURVEY/(JOB+'-transfer.json')
CROSS = runpy.run_path(str(g.SURVEY/(JOB+'-cross.py')))
DISTANCE = runpy.run_path(str(g.SURVEY/'B187-296-distance.py'))
STEPS = tuple(range(48, 385, 48))
DIRECTIONS = {'east': [1, 0], 'west': [-1, 0], 'south': [0, 1], 'north': [0, -1]}


def layout(rows):
    origins = [dict(window=row['id'], look=look, **hit)
               for row in rows for look in g.LOOKS if look in row['views']
               for hit in CROSS['probes'](row['views'][look])]
    return dict(origins=origins, stepsPx=list(STEPS), directions=DIRECTIONS, fieldSize=dr.N)


def measure(grid, x, y, templates):
    """Batch all requests for the same crop, without changing angles or lags."""
    if x < 0 or y < 0 or x+dr.N > grid.shape[1] or y+dr.N > grid.shape[0]:
        return 'edge', None
    patch = grid[y:y+dr.N, x:x+dr.N]
    if not patch.all():
        return 'gap', None
    if not dr._valid(patch):
        return 'flat', None
    return 'complete', DISTANCE['measure'](patch, templates)


def sequence(steps):
    """Only a measured failure starts an interruption. Flag any missing prefix."""
    failed = returned = missing = None
    for sample in steps:
        d = sample['distancePx']
        if sample['strict'] is None:
            if missing is None:
                missing = d
        elif not sample['strict']:
            if failed is None:
                failed = d
        elif failed is not None and returned is None:
            returned = d
    return dict(firstFailurePx=failed, firstReturnPx=returned, firstUnavailablePx=missing,
                completeToReturn=None if returned is None else missing is None or missing > returned)


def view_results(grid, origins):
    requests = defaultdict(set)
    templates = []
    for i, origin in enumerate(origins):
        templates.append(dict(angles=origin['angles'], lagPx=[round(v/.075) for v in origin['km']]))
        x, y = origin['field']
        requests[x, y].add(i)
        for u, v in DIRECTIONS.values():
            for d in STEPS:
                requests[x+d*u, y+d*v].add(i)
    samples = {}
    for (x, y), indices in requests.items():
        state, values = measure(grid, x, y, {i: templates[i] for i in indices})
        for i in indices:
            value = None if values is None else values[i]
            samples[i, x, y] = dict(field=[x, y], state=state, result=value,
                                    strict=None if value is None else sc.repeat(value))
    for i, origin in enumerate(origins):
        x, y = origin['field']
        start = samples[i, x, y]
        if not start['strict']:
            raise ValueError('Different starting hit')
        rays = {}
        for direction, (u, v) in DIRECTIONS.items():
            steps = [dict(distancePx=d, **samples[i, x+d*u, y+d*v]) for d in STEPS]
            rays[direction] = dict(**sequence(steps), steps=steps)
        yield dict(origin=start, rays=rays)


def evaluate(rows, geometry):
    results = []
    for row in rows:
        images = scan.grids(row)
        for side in g.LOOKS:
            origins = [o for o in geometry['origins'] if (o['window'], o['look']) == (row['id'], side)]
            if origins:
                results.extend(view_results(images[side], origins))
    if len(results) != len(geometry['origins']):
        raise ValueError('Different number of templates')
    return results


def counts(values):
    return dict(total=len(values), available=sum(v['state'] == 'complete' for v in values),
                edge=sum(v['state'] == 'edge' for v in values), gap=sum(v['state'] == 'gap' for v in values),
                flat=sum(v['state'] == 'flat' for v in values),
                strict=sum(v['strict'] is True for v in values), failed=sum(v['strict'] is False for v in values))


def summary(results):
    rays = [ray for result in results for ray in result['rays'].values()]
    by_distance = []
    for i, d in enumerate(STEPS):
        observations = [ray['steps'][i] for ray in rays]
        by_distance.append(dict(distancePx=d, km=round(d*.075, 3), sharedPixels=dr.N*(dr.N-d),
                                sharedFraction=(dr.N-d)/dr.N, **counts(observations),
                                firstFailure=sum(ray['firstFailurePx'] == d for ray in rays),
                                firstReturn=sum(ray['firstReturnPx'] == d for ray in rays),
                                firstUnavailable=sum(ray['firstUnavailablePx'] == d for ray in rays)))
    return dict(origins=counts([r['origin'] for r in results]), rays=len(rays), byDistance=by_distance,
                overlap=counts([step for ray in rays for step in ray['steps'][:-1]]),
                disjoint=counts([ray['steps'][-1] for ray in rays]),
                returnsWithCompletePrefix=sum(ray['completeToReturn'] is True for ray in rays),
                returnsWithIncompletePrefix=sum(ray['completeToReturn'] is False for ray in rays))


def calculate(layout_only=False):
    numeric, details = CROSS['sources']()
    geometry = layout(details['records'])
    doc = dict(job=JOB, lesson='107-transfer-042', plan=g.digest(CROSS['PLAN'].read_bytes()),
               source=numeric['payload_sha256'], second=details['digest'],
               geometry=geometry, geometrySHA256=g.identity(geometry))
    if layout_only:
        return doc
    results = evaluate(numeric['records'], geometry)
    return dict(**doc, results=results, summary=summary(results), addedAreaKm2=0,
                cropOriginsXY=[list(p) for p in DISTANCE['CROPS']], cropSize=dr.SUB,
                basis='One result per template in origin order. Zero displacement counted once. '
                      'Four directions of motion along the raster axes, no wrap. '
                      'First return means the first strict pass after an observed failure. Gaps '
                      'and boundaries count separately. Overlap is relative to each origin. '
                      'The same pixels and targets can contribute to multiple trials.')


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
            raise SystemExit('Different displacement tests')
        print(JOB, result['geometrySHA256'], g.identity(result))
