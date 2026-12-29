"""Additional, fixed transfer and seam controls for adjacent equal-size FMAP batches.

No network reads. Does not select new directions or add to the surface ledger.
"""
import argparse
import json

import cv2 as cv

from tools import pyramid_strip, survey_directions as direction
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey_grid import LOOKS, ROOT, SURVEY, identity, read, receipt, validate, version
from tools.survey_worker import publish_local

REFERENCE = 'research/review/runs/legacy-3361b4008074b2fa.json'
FROZEN = (('PIA00149', 'Left', 'A3'), ('A27', 'Right', 'B3'))


def patterns():
    source = read(ROOT/REFERENCE)
    if identity(source['records']) != source['payload_sha256']:
        raise ValueError('Reference measurements changed')
    records = {r['id']: r['views'] for r in source['records']}
    result = {}
    for key, look, field in FROZEN:
        hit, = [h for h in records[key][look]['directions']['hits'] if h['field'] == field]
        result[key+'-'+field] = dict(look=look, angles=hit['angles'], km=hit['km'])
    return result


def repeat(v):
    return v['joint'] == 9 and v['full'] and v['alternate']


def summarise(records, name):
    histogram = [0]*10
    total, valid_pairs, strict, both = 0, 0, 0, 0
    for row in records:
        values = [row['views'][k][name] for k in LOOKS if row['views'][k] is not None]
        total += len(values)
        for value in values:
            histogram[value['joint']] += 1
            strict += int(repeat(value))
        if len(values) == 2:
            valid_pairs += 1
            both += int(all(map(repeat, values)))
    return dict(validViews=total, missingViews=2*len(records)-total, joint0to9=histogram,
                strictViews=strict, comparableFields=valid_pairs, strictBoth=both)


def tiles(key):
    spec = version()
    data = read(receipt(key, spec))
    validate(data, spec)
    if data['job'] != key:
        raise ValueError('Wrong batch')
    for record in data['records']:
        if record['standard']['shape'] != [768, 1536]:
            raise ValueError('This control needs a 2 by 4 array of full fields')
        yield record['tile']


def fields(tile, templates):
    grids = {}
    for look in LOOKS:
        raw = load_strip(CACHE/(tile['id']+'-'+look+'.png'),
                         dict(window=tile['window'], sha256=tile[look]))
        grids[look] = direction._resize(raw, 1536)
    n = direction.N
    for j in range(2):
        for i in range(4):
            views = {}
            for look in LOOKS:
                z = grids[look][j*n:(j+1)*n, i*n:(i+1)*n]
                views[look] = ({name: direction.fixed(z, hit) for name, hit in templates.items()}
                               if direction._valid(z) else None)
            yield dict(id=tile['id'], field='AB'[j]+str(i+1), views=views)


def run(job, previous):
    cv.setNumThreads(1)
    target = list(tiles(job))
    strip = [list(tiles(previous))[-1], *target]
    pyramid_strip.check_layout(strip)
    frozen = patterns()
    records = [r for tile in target for r in fields(tile, frozen)]
    return dict(method='fixed-directions-and-seams-v1', job=job, previous=previous,
                epoch=identity(version()), reference=REFERENCE, templates=frozen,
                summary={key: summarise(records, key) for key in frozen},
                records=records, seams=pyramid_strip.run(strip, CACHE))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job')
    parser.add_argument('--previous', required=True)
    parser.add_argument('--write', action='store_true', help='Create a new result. Default checks the saved one.')
    opts = parser.parse_args()
    data = run(opts.job, opts.previous)
    target = SURVEY/(opts.job+'-controls.json')
    if opts.write:
        publish_local(data, target)
    elif read(target) != data:
        raise SystemExit('Fixed controls differ from the saved measurements')
    print(json.dumps(data['summary'], indent=2))
    print('sha256', identity(data))
