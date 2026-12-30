"""Transfer the pre-registered V079-026 A4 pair to one globally proposed strip."""
import argparse
import runpy

import cv2 as cv
import numpy as np

from tools import pyramid_strip, survey, survey_controls as sc, survey_grid as g, survey_review as review
from tools.survey_directions import N
from tools.survey_worker import publish_local

JOB = 'B233-136'
LESSON = 'research/review/lessons/059-angles-026.json'
PRIMARY = 'V079-026-A4-135'
ANGLES = (135, 132, 138)


def references():
    lesson = g.read(g.ROOT/LESSON)
    transfer = g.read(g.ROOT/lesson['control'])
    data = g.read(g.ROOT/lesson['source'])
    if (lesson['window'] != 'V079-026' or data['job'] != 'B079-024' or data['method'] != review.method()
            or transfer['job'] != data['job']
            or not g.identity(data['records']) == data['payload_sha256'] == transfer['source']):
        raise ValueError('Different source for lesson 059')
    source, = (r for r in data['records'] if r['id'] == lesson['window'])
    hit, = (h for h in source['views']['Left']['directions']['hits'] if h['field'] == 'A4')
    trials, = (p['trials'] for p in transfer['local']
               if (p['id'], p['look'], p['field']) == ('V079-026', 'Left', 'A4'))
    tests = {}
    for trial, angle in zip(trials, ANGLES, strict=True):
        test = dict(angles=[99, angle], km=[4.350, 3.975])
        if (trial['delta'] != angle-135 or not sc.repeat(trial) or not test.items() <= trial.items()):
            raise ValueError('Different source pair or rotation control')
        tests[f'V079-026-A4-{angle}'] = test
    if hit['joint'] != 9 or not tests[PRIMARY].items() <= hit.items():
        raise ValueError('Different registered direction pair')
    tests.update(sc.patterns())
    provenance = dict(lesson=LESSON, window=lesson['window'], field='A4', look='Left',
                      source=lesson['source'], payload_sha256=data['payload_sha256'],
                      transfer=lesson['control'], digest=g.identity(transfer), legacy=sc.REFERENCE)
    return tests, provenance


def counts(values):
    return dict(validViews=len(values), full=sum(v['full'] for v in values),
                alternate=sum(v['alternate'] for v in values), strictViews=sum(map(sc.repeat, values)),
                joint0to9=[sum(v['joint'] == n for v in values) for n in range(10)])


def masks(rows):
    """Bits 1, 2, 4 denote strict passes at 135, 132 and 138 degrees respectively."""
    result = {}
    for side in g.LOOKS:
        hist = [0]*8
        for row in rows:
            view = row['views'][side]
            if view is not None:
                mask = sum(1 << i for i, a in enumerate(ANGLES) if sc.repeat(view[f'V079-026-A4-{a}']))
                hist[mask] += 1
        result[side] = hist
    return dict(order=list(ANGLES), byLook=result)


def unfiltered(field, points):
    cross = cv.getStructuringElement(cv.MORPH_CROSS, (3, 3))
    row = []
    for threshold in np.percentile(field, [25, 50, 75]):
        dark = (field < threshold).astype('uint8')
        rim = dark - cv.erode(dark, cross)
        _, labels = cv.connectedComponents(rim, connectivity=8)
        ids = [set(np.unique(labels[y-24:y+24, x-24:x+24])) for x, y in points]
        row.append(len((ids[0] & ids[1]) - {0}))
    return row


def cut(width, angle):
    """A half-open gap measured perpendicular to its centre line, through pixel (192,192)."""
    y, x = np.indices((384, 384)) - 192
    a = np.deg2rad(angle)
    distance = np.round(y*np.cos(a) - x*np.sin(a), 10)
    gap = (distance >= -width/2) & (distance < width/2)
    return np.where((x >= 0) & ~gap, 150, 80).astype('uint8')


def gaps():
    from tools.focus_overlap import shared_rims
    points = [[192,96],[192,288]]
    cases = []
    for angle in (0,30,60):
        for width in (0,2,4,8,16,32):
            z = cut(width, angle)
            cases.append(dict(deg=angle, gapPx=width,
                              shared=[unfiltered(z,points)] + shared_rims(z,points)))
    return dict(input='384 x 384, west 80 DN, east 150 DN, gap 80 DN, positive angles slope down to right',
                focus=points, medianPx=[1,3,7,15], percentile=[25,50,75], cases=cases)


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
                masks=masks(rows), synthetic=gaps(), seams=pyramid_strip.run(tiles,sc.CACHE,variable_width=True),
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
