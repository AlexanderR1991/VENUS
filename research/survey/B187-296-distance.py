"""Lesson 067, four fixed pairs on complete standard fields in B187-296.

Run with PYTHONPATH=. after the blind passes. The two whole-field filters
and all nine overlapping 320 px crops use the survey's signed lag tests.
"""
import argparse

import numpy as np

from tools import second_look as sl, second_scan, survey, survey_controls as sc
from tools import survey_directions as dr, survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B187-296'
PLAN = g.SURVEY/(JOB+'-relief-plan.md')
OUTPUT = g.SURVEY/(JOB+'-distance.json')
LESSON = 'research/review/lessons/067-distance-137.json'
PRIMARY = '78-78'
CROPS = [(x, y) for y in (0, 32, 64) for x in (0, 32, 64)]
LAGS = ((78, 78), (58, 78), (78, 53), (58, 53))


def references():
    """The earlier offset is a source, never a new search position."""
    lesson = g.read(g.ROOT/LESSON)
    previous = g.read(g.ROOT/lesson['control'])
    source = g.read(g.ROOT/lesson['source'])
    control = previous['offsetControl']
    if (lesson['window'] != 'V233-137' or previous['job'] != 'B233-136'
            or previous['source'] != lesson['source'] or source['method'] != review.method()
            or not g.identity(source['records']) == source['payload_sha256'] == previous['payload_sha256']
            or not control['exploratory'] or control['window'] != lesson['window']
            or (control['selectedIn'], control['x'], control['y']) != ('Left', 192, 0)):
        raise ValueError('Different source for lesson 067')
    templates = {}
    for a, b in LAGS:
        name = f'{a}-{b}'
        spec = dict(angles=[99, 138], km=[round(a*.075, 3), round(b*.075, 3)])
        trial, = (t for t in control['trials'] if spec.items() <= t.items())
        if sc.repeat(trial['views']['Left']) != (name == PRIMARY) or trial['views']['Right'] is not None:
            raise ValueError('Different historical trial')
        templates[name] = dict(**spec, lagPx=[a, b])
    origin = dict(lesson=LESSON, window=lesson['window'], look=control['selectedIn'], x=192, y=0,
                  source=lesson['source'], payload_sha256=source['payload_sha256'],
                  transfer=lesson['control'], digest=g.identity(previous))
    return templates, origin


def measure(field, templates):
    """Batch the calls to dr.fixed's coefficient sampler, preserving crop order."""
    if field is None or field.shape != (dr.N, dr.N) or not dr._valid(field):
        return None
    shifts = np.stack([np.stack([dr.OFFSETS[:, :, angle//3, lag-20]
                                 for angle, lag in zip(t['angles'], t['lagPx'], strict=True)], axis=-1)
                       for t in templates.values()], axis=2)

    def test(z, alternate=False):
        return dr._passes(dr._coeff(z, shifts, alternate).round(4)).all(axis=-1)

    full, alternate = test(field), test(field, True)
    crops = np.stack([test(field[y:y+dr.SUB, x:x+dr.SUB]) for x, y in CROPS])
    return {name: dict(full=bool(full[i]), alternate=bool(alternate[i]),
                       joint=int(crops[:, i].sum()), crops=crops[:, i].tolist())
            for i, name in enumerate(templates)}


def summarise(fields, name):
    looks = {}
    for k in g.LOOKS:
        values = [r['views'][k][name] for r in fields if r['views'][k] is not None]
        looks[k] = dict(validViews=len(values), missingViews=len(fields)-len(values),
                        full=sum(v['full'] for v in values), alternate=sum(v['alternate'] for v in values),
                        bothFilters=sum(v['full'] and v['alternate'] for v in values),
                        strictViews=sum(map(sc.repeat, values)),
                        joint0to9=[sum(v['joint'] == n for v in values) for n in range(10)])
    totals = {k: sum(v[k] for v in looks.values()) for k in ('full', 'alternate', 'bothFilters')}
    return dict(sc.summarise(fields, name), **totals, byLook=looks)


def calculate():
    templates, origin = references()
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    second = g.read(sl.path(JOB, sl.method()))
    sl.validate(second, data, sl.method())
    records, layout, local = [], [], []
    for row, more in zip(data['records'], second['records'], strict=True):
        images = second_scan.grids(row)
        h, w = row['shape']
        width = second_scan.width(w)
        block = []
        for j in range(h//dr.N):
            for i in range(width//dr.N):
                x, y = i*dr.N, j*dr.N
                views, cells = {}, {}
                for k in g.LOOKS:
                    z = images[k][y:y+dr.N, x:x+dr.N] if k in images else None
                    cells[k] = int(np.count_nonzero(z)) if z is not None else 0
                    views[k] = measure(z, templates)
                block.append(dict(id=row['id'], field=chr(65+j)+str(i+1), validPixels=cells, views=views))
        views = {}
        for k, view in row['views'].items():
            valid = sum(r['views'][k] is not None for r in block)
            if (valid != (view['directions']['valid'] if view else 0)
                    or (view and len(block) != view['directions']['fields'])):
                raise ValueError(f"Different field coverage in {row['id']} {k}")
            if not view:
                views[k] = None
                continue
            detail = more['views'][k]
            counts = {kind: sum(h['kind'] == kind for h in detail['items'])
                      for kind in ('baseline', 'recovered', 'offset', 'unusual')}
            views[k] = dict(standardValid=valid, offsetValid=detail['valid']-valid, **counts)
            for hit in detail['items']:
                if hit['kind'] != 'unusual':
                    local.append(dict(id=row['id'], look=k, **{a: b for a, b in hit.items() if a != 'detail'}))
        layout.append(dict(id=row['id'], width=width, fields=len(block), remainder=width % dr.N, views=views))
        records.extend(block)
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=path.relative_to(g.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], second=second['digest'], reference=origin,
                primary=PRIMARY, templates=templates, cropOriginsXY=[list(p) for p in CROPS],
                cropSize=dr.SUB, layout=layout, records=records,
                summary={name: summarise(records, name) for name in templates}, local=local, addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create a new receipt. Default checks the saved one.')
    args = parser.parse_args()
    result = calculate()
    if args.write:
        publish_local(result, OUTPUT)
    elif result != g.read(OUTPUT):
        raise SystemExit('Different forecast or local results')
    print(JOB, g.identity(result))
