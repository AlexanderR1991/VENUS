"""Transfer the pre-registered V233-138 A2 pair to one globally proposed strip."""
import argparse
import runpy

import cv2 as cv

from tools import pyramid_strip, survey, survey_controls as sc, survey_grid as g, survey_review as review
from tools.survey_directions import N
from tools.survey_worker import publish_local

JOB = 'B187-296'
SOURCE = 'research/review/runs/B233-136-3361b4008074b2fa.json'
PRIMARY = 'V233-138-A2-75'
ANGLES = (75, 72, 78)


def references():
    proof = 'research/survey/B233-136-transfer.json'
    transfer = g.read(g.ROOT/proof)
    data = g.read(g.ROOT/SOURCE)
    if (data['job'] != 'B233-136' or data['method'] != review.method()
            or transfer['job'] != data['job']
            or not g.identity(data['records']) == data['payload_sha256'] == transfer['payload_sha256']):
        raise ValueError('Different source for the V233-138 pair')
    source, = (r for r in data['records'] if r['id'] == 'V233-138')
    hit, = (h for h in source['views']['Left']['directions']['hits'] if h['field'] == 'A2')
    trials, = (p['trials'] for p in transfer['local']
               if (p['id'], p['look'], p['field']) == ('V233-138', 'Left', 'A2'))
    tests = {}
    for trial, angle in zip(trials, ANGLES, strict=True):
        test = dict(angles=[144, angle], km=[5.925, 4.950])
        if (trial['delta'] != angle-75 or trial['joint'] != (8 if angle == 72 else 9)
                or not trial['full'] or not trial['alternate'] or not all(trial[k] == v for k,v in test.items())):
            raise ValueError('Different source pair or rotation control')
        tests[f'V233-138-A2-{angle}'] = test
    if hit['joint'] != 9 or not all(hit[k] == v for k,v in tests[PRIMARY].items()):
        raise ValueError('Different registered direction pair')
    tests.update(sc.patterns())
    provenance = dict(control=proof, window='V233-138', field='A2', look='Left',
                      source=SOURCE, payload_sha256=data['payload_sha256'],
                      transfer=lesson['control'], digest=g.identity(transfer), legacy=sc.REFERENCE)
    return tests, provenance


def counts(values):
    return dict(validViews=len(values), full=sum(v['full'] for v in values),
                alternate=sum(v['alternate'] for v in values), strictViews=sum(map(sc.repeat, values)),
                joint0to9=[sum(v['joint'] == n for v in values) for n in range(10)])


def masks(rows):
    """Bits 1, 2, 4 denote strict passes at 75, 72 and 78 degrees respectively."""
    result = {}
    for side in g.LOOKS:
        hist = [0]*8
        for row in rows:
            view = row['views'][side]
            if view is not None:
                mask = sum(1 << i for i, a in enumerate(ANGLES) if sc.repeat(view[f'V233-138-A2-{a}']))
                hist[mask] += 1
        result[side] = hist
    return dict(order=list(ANGLES), byLook=result)


def calculate():
    cv.setNumThreads(1)
    tests, origins = references()
    selection = g.read(g.SURVEY/f'{JOB}-selection.json')
    if selection['job'] != JOB or selection['method'] != 'planet-priority-v1' or selection['epoch'] != g.identity(g.version()):
        raise ValueError('Wrong selection')
    tiles = list(sc.tiles(JOB))
    pyramid_strip.check_layout(tiles, variable_width=True)
    local_pairs = runpy.run_path(str(g.SURVEY/'B078-240-check.py'))['local_pairs']
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    layout, rows = [], []
    for tile, source in zip(tiles, data['records'], strict=True):
        width = sc.field_width(tile)
        fields = list(sc.fields(tile, tests))
        if source['id'] != tile['id'] or len(fields) != (width//N)*(source['shape'][0]//N):
            raise ValueError('Different field layout')
        for side in g.LOOKS:
            view = source['views'][side]
            valid = sum(f['views'][side] is not None for f in fields)
            if (valid != (view['directions']['valid'] if view else 0)
                    or (view and len(fields) != view['directions']['fields'])):
                raise ValueError(f"Different field coverage in {tile['id']} {side}")
        layout.append(dict(id=tile['id'], width=width, fields=len(fields), remainder=width % N))
        rows.extend(fields)
    summary = {}
    for name in tests:
        by_look = {k: counts([f['views'][k][name] for f in rows if f['views'][k] is not None])
                   for k in g.LOOKS}
        summary[name] = dict(sc.summarise(rows, name), byLook=by_look,
                             full=sum(v['full'] for v in by_look.values()),
                             alternate=sum(v['alternate'] for v in by_look.values()))
    return dict(job=JOB, source=path.relative_to(g.ROOT).as_posix(), payload_sha256=data['payload_sha256'],
                plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()), references=origins,
                selection=g.identity(selection), local=list(local_pairs(data['records'])),
                masks=masks(rows), seams=pyramid_strip.run(tiles,sc.CACHE,variable_width=True),
                primary=PRIMARY, templates=tests, layout=layout, summary=summary, records=rows, addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create a new receipt. Default checks the saved one.')
    args = parser.parse_args()
    result = calculate()
    path = g.SURVEY/f'{JOB}-transfer.json'
    if args.write:
        publish_local(result, path)
    elif result != g.read(path):
        raise SystemExit('Different fixed direction tests')
    print(JOB, g.identity(result))
