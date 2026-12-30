"""Paired one-pixel controls for two lag predictions. Run offline with PYTHONPATH=."""
import argparse
from itertools import product
import runpy

from tools import survey, survey_controls as sc, survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B079-016'
BASE = tuple(product((74, 75), (54, 77)))
STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
local_pairs = runpy.run_path(str(g.SURVEY/'B078-240-check.py'))['local_pairs']


def key(x, y):
    return f'{x}-{y}'


def templates():
    pairs = {(x+u, y+v) for x, y in BASE for u, v in STEPS} | set(BASE)
    return {key(x, y): dict(angles=[75, 39], km=[round(a*.075, 3) for a in (x, y)])
            for x, y in sorted(pairs)}


def references(tests):
    verified = {}
    for batch, window, field, pair in [('B079-000', 'V079-007', 'A1', '75-54'),
                                       ('B079-008', 'V079-015', 'A3', '74-77')]:
        path = review.path_for(batch, review.method())
        data = g.read(path)
        if (data['job'] != batch or data['method'] != review.method()
                or g.identity(data['records']) != data['payload_sha256']):
            raise ValueError('Different source batch')
        record, = (r for r in data['records'] if r['id'] == window)
        hit, = (r for r in record['views']['Left']['directions']['hits'] if r['field'] == field)
        if hit['joint'] != 9 or not tests[pair].items() <= hit.items():
            raise ValueError('Different source angle or distance')
        verified[pair] = dict(window=window, field=field, look='Left',
                              source=path.relative_to(g.ROOT).as_posix(), digest=data['payload_sha256'])
    return verified


def calculate():
    tests = templates()
    origins = references(tests)
    path = review.path_for(JOB, review.method())
    data = g.read(path)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    rows = []
    for tile, source in zip(sc.tiles(JOB), data['records'], strict=True):
        fields = list(sc.fields(tile, tests))
        if source['id'] != tile['id'] or len(fields) != 8:
            raise ValueError('Different field layout')
        for side, view in source['views'].items():
            valid = sum(f['views'][side] is not None for f in fields)
            if valid != (view['directions']['valid'] if view else 0):
                raise ValueError('Different coverage')
        rows.extend(fields)
    usable = [v for field in rows for v in field['views'].values() if v is not None]
    counts = {k: dict(sc.summarise(rows, k),
                      **{mode: sum(v[k][mode] for v in usable) for mode in ('full', 'alternate')})
              for k in tests}
    changes = {}
    for x, y in BASE:
        root = key(x, y)
        changes[root] = {}
        for u, v in STEPS:
            other = key(x+u, y+v)
            changes[root][other] = {k: sum(t[root][k] != t[other][k] for t in usable)
                                    for k in ('joint', 'full', 'alternate')}
    pairs = list(local_pairs(data['records']))
    return dict(job=JOB, source=path.relative_to(g.ROOT).as_posix(), payload_sha256=data['payload_sha256'],
                plan=g.digest((g.SURVEY/f'{JOB}-plan.md').read_bytes()), references=origins,
                templates=tests, summary=counts, changedFields=changes, records=rows,
                pairs=pairs, stable=sum(p['stable'] for p in pairs), addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    result = calculate()
    path = g.SURVEY/f'{JOB}-transfer.json'
    if write:
        publish_local(result, path)
    elif g.read(path) != result:
        raise SystemExit('Different lag controls')
    print(JOB, g.identity(result))
