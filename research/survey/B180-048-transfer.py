"""Lesson 097. Keep each doubly supported template fixed at eight neighbours.

Use PYTHONPATH=. after the blind passes. --layout lists centres and offsets
before the measurements. --write saves the first result. No flag checks it.
"""
import argparse
import json
from pathlib import Path
import runpy

import numpy as np

from tools import second_scan as scan, survey_controls as sc, survey_directions as dr, survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B180-048'
TARGET = g.SURVEY/(JOB+'-transfer.json')
CROSS = runpy.run_path(str(Path(__file__).with_name(JOB+'-cross.py')))
OFFSETS = [[x, y] for y in (-24, 0, 24) for x in (-24, 0, 24) if x or y]
STATES = ('complete', 'edge', 'gap', 'flat', 'noLook')


def layout(rows):
    fields = CROSS['layout'](rows)['fields']
    selected = [f for f in fields if f['opposite'] is not None and sc.repeat(f['opposite'])]
    return dict(local=len(fields), missing=sum(f['opposite'] is None for f in fields),
                failed=sum(f['opposite'] is not None and not sc.repeat(f['opposite']) for f in fields),
                centres=selected, positions=len({(f['window'], *f['field']) for f in selected}),
                offsets=OFFSETS)


def step(field):
    """Strongest median signed change from four columns to the next four."""
    acc = np.pad(np.cumsum(field, axis=1, dtype=float), ((0, 0), (1, 0)))
    changes = (acc[:, 8:]-2*acc[:, 4:-4]+acc[:, :-8])/4
    medians = np.median(changes, axis=0)
    i = int(np.abs(medians).argmax())
    delta = float(medians[i])
    return dict(boundary=i+4 if delta else None, deltaDN=delta,
                sameSign=int(np.sum(changes[:, i]*delta > 0)))


def sample(grid, x, y, spec):
    if grid is None:
        return dict(state='noLook', result=None)
    if x < 0 or y < 0 or x+dr.N > grid.shape[1] or y+dr.N > grid.shape[0]:
        return dict(state='edge', result=None)
    field = grid[y:y+dr.N, x:x+dr.N]
    valid = int(np.count_nonzero(field))
    if valid != dr.N**2:
        return dict(state='gap', valid=valid, result=None)
    if not dr._valid(field):
        return dict(state='flat', valid=valid, result=None)
    return dict(state='complete', valid=valid, result=dr.fixed(field, spec),
                steps=dict(x=step(field), y=step(field.T)))


def position(grids, spec, offset):
    x, y = [a+b for a, b in zip(spec['field'], offset, strict=True)]
    looks = {k: sample(grids.get(k), x, y, spec) for k in g.LOOKS}
    both = None
    if all(t['state'] == 'complete' for t in looks.values()):
        both = all(sc.repeat(t['result']) for t in looks.values())
    return dict(offset=offset, field=[x, y], looks=looks, both=both)


def evaluate(rows, geometry):
    results = []
    for row in rows:
        centres = [f for f in geometry['centres'] if f['window'] == row['id']]
        if not centres:
            continue
        grids = scan.grids(row)
        for spec in centres:
            origin = position(grids, spec, [0, 0])
            opposite = 'Right' if spec['look'] == 'Left' else 'Left'
            if not origin['both'] or origin['looks'][opposite]['result'] != spec['opposite']:
                raise ValueError('Different starting test')
            results.append(dict(origin=origin, neighbours=[position(grids, spec, d) for d in OFFSETS]))
    if len(results) != len(geometry['centres']):
        raise ValueError('Missing source window')
    return results


def summary(results):
    rows = [r for result in results for r in result['neighbours']]
    states = {k: {s: sum(r['looks'][k]['state'] == s for r in rows) for s in STATES} for k in g.LOOKS}
    return dict(total=len(rows), evaluated=sum(r['both'] is not None for r in rows),
                both=sum(r['both'] is True for r in rows), failed=sum(r['both'] is False for r in rows),
                missing=sum(r['both'] is None for r in rows), byLook=states)


def calculate(layout_only=False):
    numeric, details = CROSS['sources']()
    geometry = layout(details['records'])
    doc = dict(job=JOB, lesson='097-crop-232', source=numeric['payload_sha256'],
               second=details['digest'], plan=g.digest(CROSS['PLAN'].read_bytes()),
               geometry=geometry, geometrySHA256=g.identity(geometry))
    if layout_only:
        return doc
    results = evaluate(numeric['records'], geometry)
    return dict(**doc, results=results, summary=summary(results), addedAreaKm2=0,
                basis='One row per selected template, in centre order. Two templates at one location '
                      'can describe the same terrain. Both looks move together within the window. '
                      'Summary excludes origins. A missing comparison is null.',
                brightness='For valid fields the maximum absolute median jump compares successive '
                           'four-pixel means on either side of every possible axis-aligned cut. '
                           'Boundary is the first column or row after the cut in local coordinates. '
                           'Signed DN change towards right or down. sameSign counts agreeing profiles '
                           'out of 384. This diagnostic can also respond to terrain.')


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
            raise SystemExit('Different neighbouring positions')
        print(JOB, result['geometrySHA256'], g.identity(result))
