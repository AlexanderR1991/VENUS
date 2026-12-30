"""Replay B079-000 rim means and change only the statistic at fixed positions.

Use PYTHONPATH=. after caching the two batches. No network or centre search.
"""
import argparse
import runpy

import cv2 as cv
import numpy as np

from tools import survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB, PREVIOUS = 'B079-008', 'B079-000'
PLAN = g.SURVEY/f'{JOB}-plan.md'
MARKS = g.SURVEY/f'{JOB}-marks.json'
RULE = g.SURVEY/f'{PREVIOUS}-arcs.json'
BASELINE = g.SURVEY/f'{PREVIOUS}-offsets.json'
OUTPUT = g.SURVEY/f'{JOB}-rims.json'
detail = runpy.run_path(str(g.SURVEY/f'{PREVIOUS}-context.py'))['detail']


def sample(img, x, y, rule, statistic):
    """Use exactly the masks, angle boundaries and full support of B079-000."""
    radii = rule['radiiPx']
    inner, edge = radii['outerInclusive']
    lo, hi = radii['rimInclusive']
    # Keep the actual radial cut-off when the bounding square needs rounding.
    extent = int(np.ceil(edge))
    if min(x, y, img.shape[0]-1-y, img.shape[1]-1-x) < extent:
        return None
    patch = img[y-extent:y+extent+1, x-extent:x+extent+1].astype(float)
    if not np.isfinite(patch).all():
        return None
    dy, dx = np.mgrid[-extent:extent+1, -extent:extent+1]
    d2 = dx*dx + dy*dy
    core = statistic(patch[d2 <= radii['coreMax']**2])
    rim = (lo**2 <= d2) & (d2 <= hi**2)
    outer = (inner**2 <= d2) & (d2 <= edge**2)
    n = rule['sectors']
    phase = np.arctan2(dy, dx)*n/(2*np.pi)
    rotations = []
    for turn in rule['turns']:
        bins = np.floor(np.round(phase-turn, 12)).astype(int) % n
        sectors = []
        for i in range(n):
            band, ref = patch[rim & (bins == i)], patch[outer & (bins == i)]
            if not len(band) or not len(ref):
                raise ValueError('Empty sector')
            a, b = statistic(band), statistic(ref)
            sectors.append(dict(rim=round(float(a), 5), outer=round(float(b), 5),
                                above=bool(a > max(core, b))))
        rotations.append(dict(turn=turn, count=sum(s['above'] for s in sectors), sectors=sectors))
    return dict(x=x, y=y, core=round(float(core), 5), rotations=rotations,
                minimum=min(r['count'] for r in rotations))


def compare(img, x, y, rule, statistic):
    centre = sample(img, x, y, rule, statistic)
    step = rule['stepPx']
    offsets = (-step, 0, step)
    controls = [sample(img, x+i, y+j, rule, statistic)
                for j in offsets for i in offsets if i or j]
    outcome = 'missing'
    if centre is not None and None not in controls:
        score = centre['minimum']
        passed = score >= rule['required'] and score > max(c['minimum'] for c in controls)
        outcome = 'pass' if passed else 'fail'
    return dict(centre=centre, controls=controls, outcome=outcome)


def inputs(job):
    spec = review.method()
    data = g.read(review.path_for(job, spec))
    if (data['method'] != spec or data['job'] != job or
            data['payload_sha256'] != g.identity(data['records'])):
        raise ValueError('Mismatched numeric input '+job)
    return data


def measure(data, code, mark, rule, previews=None):
    look, window = mark['look'], mark['window']
    row, = (r for r in data['records'] if r['id'] == window)
    if (not row['views'].get(look) or row['sha256'][look][:8] != code or
            mark['kind'] not in ('previous', 'open', 'flank', 'candidate')):
        raise ValueError('Mismatched mark '+code)
    x, y = mark['centre']
    h, w = row['shape']
    if type(x) is not int or type(y) is not int or not (0 <= x < w and 0 <= y < h):
        raise ValueError('Invalid centre '+code)
    img = visual_sheets.grid(row, look)
    entry = dict(job=data['job'], window=window, look=look, kind=mark['kind'],
                 sha256=row['sha256'][look], centre=[x, y],
                 mean=compare(img, x, y, rule, np.mean),
                 median=compare(img, x, y, rule, np.median))
    if previews is not None:
        path = f'media/radar/{JOB}-ring-{code}.svg'
        svg = detail(img, x, y, window)
        previews[path] = svg if look == 'Left' else svg.replace('Linksblick', 'Rechtsblick')
        entry['image'] = path
    return entry


def previous(data, rule):
    baseline = g.read(BASELINE)
    if (rule['job'] != PREVIOUS or baseline['job'] != PREVIOUS or
            baseline['plan'] != g.identity(rule)):
        raise ValueError('Mismatched prior probe')
    records = {}
    for code, old in rule['marks'].items():
        evidence = baseline['records'][code]
        xy = [a+b for a, b in zip(evidence['origin'], old['centre'], strict=True)]
        mark = dict(window=evidence['window'], look=evidence['look'], kind='previous', centre=xy)
        entry = measure(data, code, mark, rule)
        # Exact comparison includes all centre and control sectors, both rotations.
        if entry['look'] != 'Left' or entry['mean'] != evidence['ring']['left']:
            raise ValueError('Prior mean replay differs '+code)
        records[code] = entry
    return records


def run():
    cv.setNumThreads(1)
    rule, marks = g.read(RULE), g.read(MARKS)
    old, new = inputs(PREVIOUS), inputs(JOB)
    records = previous(old, rule)
    if marks['job'] != JOB or not isinstance(marks['marks'], dict):
        raise ValueError('Wrong mark list')
    previews = {}
    for code, mark in marks['marks'].items():
        if code in records or mark['kind'] == 'previous':
            raise ValueError('Invalid control '+code)
        records[code] = measure(new, code, mark, rule, previews)
    return dict(job=JOB, mode='exploratory', addedAreaKm2=0,
                plan=g.digest(PLAN.read_bytes()), marks=g.identity(marks), rule=g.identity(rule),
                baseline=g.digest(BASELINE.read_bytes()), meanReplayExact=True,
                numeric={d['job']: d['payload_sha256'] for d in (old, new)}, records=records), previews


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, previews = run()
    if write:
        publish_local(results, OUTPUT)
    elif results != g.read(OUTPUT):
        raise SystemExit('Rim evidence differs')
    for file, svg in previews.items():
        path = g.ROOT/'site'/file
        if write:
            with path.open('x') as stream:
                stream.write(svg)
        elif path.read_text() != svg:
            raise SystemExit('Different preview '+file)
    print(JOB, g.identity(results), len(results['records']), 'fixed positions')
