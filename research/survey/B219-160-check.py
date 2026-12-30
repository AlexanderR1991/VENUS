"""Transfer lesson 050 and two legacy controls to the standard grid only.

Run offline with PYTHONPATH=. after the numeric and blind passes.
No new pair selection, neighbouring strip, or added surface area.
"""
import argparse

from tools import survey, survey_controls as sc, survey_grid as g, survey_review as review
from tools.survey_directions import N
from tools.survey_worker import publish_local

JOB = 'B219-160'
LESSON = 'research/review/lessons/050-pair-021.json'
PRIMARY = 'V079-021-A4-72'


def references():
    lesson = g.read(g.ROOT/LESSON)
    transfer = g.read(g.ROOT/lesson['control'])
    data = g.read(g.ROOT/lesson['source'])
    if (lesson['window'] != 'V079-021' or data['job'] != 'B079-016' or data['method'] != review.method()
            or transfer['job'] != data['job'] or transfer['source'] != lesson['source']
            or not g.identity(data['records']) == data['payload_sha256'] == transfer['payload_sha256']):
        raise ValueError('Different source for lesson 050')
    source, = (r for r in data['records'] if r['id'] == lesson['window'])
    hit, = (h for h in source['views']['Left']['directions']['hits'] if h['field'] == 'A4')
    trials, = (p['trials'] for p in transfer['pairs']
               if (p['id'], p['look'], p['field']) == ('V079-021', 'Left', 'A4'))
    tests = {}
    for trial, angle, joint in zip(trials, (72, 69, 75), (9, 5, 6), strict=True):
        test = dict(angles=[117, angle], km=[4.575, 5.625])
        if (trial['delta'] != angle-72 or trial['joint'] != joint or not test.items() <= trial.items()
                or not trial['full'] or not trial['alternate']):
            raise ValueError('Different source pair or rotation control')
        tests[f'V079-021-A4-{angle}'] = test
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


def calculate():
    tests, origins = references()
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    layout, rows = [], []
    for tile, source in zip(sc.tiles(JOB), data['records'], strict=True):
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
