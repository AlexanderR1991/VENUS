"""Fixed direction tests for B233-136. Run offline with PYTHONPATH=. after focus.

Keep the three predictions from lesson 059 and the control from 050 separate
from the locally selected pairs and the overlapping second-look grid.
"""
import argparse
import runpy

from tools import second_look as sl, survey, survey_controls as sc
from tools import survey_grid as g, survey_review as review
from tools.second_scan import grids, part
from tools.survey_directions import N, fixed
from tools.survey_worker import publish_local

JOB = 'B233-136'
PLAN = g.SURVEY/(JOB+'-plan.md')
OUTPUT = g.SURVEY/(JOB+'-transfer.json')
PRIMARY = '99-135'
CONTROL = '117-72'
local_pairs = runpy.run_path(str(g.SURVEY/'B078-240-check.py'))['local_pairs']


def references():
    """Tie the exact four trials to two previously measured left A4 fields."""
    tests, origins = {}, {}
    for key, job, window, first, angles, lags, group in (
        ('059-angles-026', 'B079-024', 'V079-026', 99, (135, 132, 138), (58, 53), 'local'),
        ('050-pair-021', 'B079-016', 'V079-021', 117, (72,), (61, 75), 'pairs'),
    ):
        lesson = g.read(review.DIR/'lessons'/(key+'.json'))
        source, check = (g.read(g.ROOT/lesson[k]) for k in ('source', 'control'))
        digest = g.identity(source['records'])
        if (lesson['id'] != key or lesson['window'] != window or source['method'] != review.method()
                or not source['job'] == check['job'] == job or digest != source['payload_sha256']
                or digest != check.get('payload_sha256', check['source'])):
            raise ValueError('Different source for '+key)
        row, = (r for r in source['records'] if r['id'] == window)
        hit, = (h for h in row['views']['Left']['directions']['hits'] if h['field'] == 'A4')
        trials, = (h['trials'] for h in check[group]
                   if (h['id'], h['look'], h['field']) == (window, 'Left', 'A4'))
        for angle in angles:
            spec = dict(angles=[first, angle], km=[round(step*.075, 3) for step in lags])
            trial, = (t for t in trials if t['delta'] == angle-angles[0])
            if (not spec.items() <= trial.items() or not sc.repeat(trial)
                    or (not trial['delta'] and (not spec.items() <= hit.items() or hit['joint'] != 9))):
                raise ValueError('Different reference pair for '+key)
            tests[f'{first}-{angle}'] = spec
        origins[key] = dict(window=window, look='Left', field='A4', lagPx=list(lags),
                            source=lesson['source'], payload_sha256=digest,
                            transfer=lesson['control'], digest=g.identity(check))
    return tests, origins


def summarise(fields, name):
    """Count both whole-field filters separately, even on a failed crop test."""
    by_look = {}
    for side in g.LOOKS:
        values = [f['views'][side][name] for f in fields if f['views'][side] is not None]
        by_look[side] = dict(validViews=len(values), missingViews=len(fields)-len(values),
                             full=sum(v['full'] for v in values),
                             alternate=sum(v['alternate'] for v in values),
                             bothFilters=sum(v['full'] and v['alternate'] for v in values),
                             strictViews=sum(map(sc.repeat, values)),
                             joint0to9=[sum(v['joint'] == n for v in values) for n in range(10)])
    counts = {k: sum(v[k] for v in by_look.values()) for k in ('full', 'alternate', 'bothFilters')}
    return dict(sc.summarise(fields, name), **counts, byLook=by_look)


def offset_control(data, second, templates):
    """Post hoc, compare distances at identical angles on the same pixels."""
    window, x, y = 'V233-137', 192, 0
    source, = (r for r in data['records'] if r['id'] == window)
    record, = (r for r in second['records'] if r['id'] == window)
    pair, = (h for h in record['views']['Left']['items']
             if (h['kind'], h['x'], h['y']) == ('offset', x, y))
    planned = templates['99-138']
    if (pair['angles'][::-1] != planned['angles'] or pair['km'] != [5.85, 5.85]
            or pair['joint'] != 9):
        raise ValueError('Different locally selected offset pair')
    images = grids(source)
    plots = {k: part(images.get(k), x, y) for k in g.LOOKS}
    a, b = planned['km']
    u, v = pair['km'][::-1]
    trials = []
    for km in ([a, b], [u, b], [a, v], [u, v]):
        spec = dict(angles=planned['angles'], km=km)
        views = {k: fixed(field, spec) if field is not None else None for k, field in plots.items()}
        trials.append(dict(**spec, views=views))
    return dict(exploratory=True, window=window, selectedIn='Left', x=x, y=y, size=N,
                note='Nach Sichtung der Treffer gewählt. Im versetzten Feld stimmen beide Winkel '
                     'mit der Variante 99°/138° überein, in umgekehrter Reihenfolge. '
                     'Beide Abstände einzeln und gemeinsam gegen die örtlich gewählten Werte '
                     'tauschen. Diese Probe zählt weder zur Vorhersage noch zur Fläche.',
                trials=trials)


def calculate():
    tests, origins = references()
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    second = g.read(sl.path(JOB, sl.method()))
    sl.validate(second, data, sl.method())
    layout, fields = [], []
    for tile, source, detail in zip(sc.tiles(JOB), data['records'], second['records'], strict=True):
        width = sc.field_width(tile)
        block = list(sc.fields(tile, tests))
        if source['id'] != tile['id'] or len(block) != (width//N)*(source['shape'][0]//N):
            raise ValueError('Different standard grid')
        views = {}
        for side, view in source['views'].items():
            valid = sum(f['views'][side] is not None for f in block)
            if (valid != (view['directions']['valid'] if view else 0)
                    or (view and len(block) != view['directions']['fields'])):
                raise ValueError(f"Different field coverage in {tile['id']} {side}")
            if view is None:
                views[side] = None
                continue
            more = detail['views'][side]
            counts = {kind: sum(h['kind'] == kind for h in more['items'])
                      for kind in ('baseline', 'recovered', 'offset', 'unusual')}
            views[side] = dict(standardValid=valid, offsetValid=more['valid']-valid, **counts)
        layout.append(dict(id=tile['id'], width=width, fields=len(block), remainder=width % N, views=views))
        fields.extend(block)
    result = dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=path.relative_to(g.ROOT).as_posix(),
                  payload_sha256=data['payload_sha256'], second=second['digest'], references=origins,
                  primary=PRIMARY, control=CONTROL, templates=tests, layout=layout,
                  summary={name: summarise(fields, name) for name in tests}, records=fields,
                  local=list(local_pairs(data['records'])), addedAreaKm2=0)
    return dict(result, beforeOffsetControl=g.identity(result),
                offsetControl=offset_control(data, second, tests))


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
