"""Fixed radial neighbours for 75°/39° and repeated 48 px crops. No score tuning."""
import argparse
from itertools import combinations, product
import runpy

import cv2 as cv

from tools import second_look as sl, survey, survey_controls as sc
from tools import survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B079-016'
PLAN = g.SURVEY/(JOB+'-third-plan.md')
local_pairs = runpy.run_path(str(g.SURVEY/'B078-240-check.py'))['local_pairs']


def references():
    """Check that the two source locations really had these frozen shifts."""
    sources = {}
    for job, window, field, km in [('B079-000','V079-007','A1',[5.625,4.05]),
                                    ('B079-008','V079-015','A3',[5.55,5.775])]:
        path = review.path_for(job, review.method())
        doc = g.read(path)
        row, = (r for r in doc['records'] if r['id'] == window)
        hit, = (v for v in row['views']['Left']['directions']['hits'] if v['field'] == field)
        if (doc['payload_sha256'] != g.identity(doc['records']) or hit['angles'] != [75,39]
                or hit['km'] != km or hit['joint'] != 9):
            raise ValueError('Different source '+window)
        sources[window] = dict(field=field, source=path.relative_to(g.ROOT).as_posix(),
                               payload=doc['payload_sha256'], km=km)
    return sources


def design():
    templates, groups = {}, {}
    for a,b in product((74,75),(54,77)):
        keys = []
        for u,v in ((a,b),(a-1,b),(a+1,b),(a,b-1),(a,b+1)):
            key = f'{u}-{v}'
            templates[key] = dict(angles=[75,39], km=[round(u*.075,3), round(v*.075,3)])
            keys.append(key)
        groups[keys[0]] = keys[1:]
    return templates, groups


def contrasts(fields, groups):
    effects = {}
    for original, neighbours in groups.items():
        changes = {}
        for key in neighbours:
            delta, both, lost, gained, neither, missing = [0]*19, 0, 0, 0, 0, 0
            for field in fields:
                for view in field['views'].values():
                    if view is None:
                        missing += 1
                        continue
                    a, b = view[original], view[key]
                    delta[b['joint']-a['joint']+9] += 1
                    if sc.repeat(a):
                        if sc.repeat(b):
                            both += 1
                        else:
                            lost += 1
                    elif sc.repeat(b):
                        gained += 1
                    else:
                        neither += 1
            changes[key] = dict(deltaMinus9to9=delta, both=both, lost=lost, gained=gained,
                                neither=neither, missing=missing)
        effects[original] = changes
    return effects


def coverage(items):
    """Compare half-open 48x48 rectangles within one look only."""
    centres = {}
    for item in items:
        d = item['detail']
        if d['size'] != 48:
            raise ValueError('Different patch size')
        key = (item['x']+d['x']+24, item['y']+d['y']+24)
        centres.setdefault(key, []).append([item['kind'],item['x'],item['y']])
    common = []
    for (x,y),(u,v) in combinations(sorted(centres),2):
        pixels = max(0,48-abs(x-u))*max(0,48-abs(y-v))
        if pixels:
            common.append(dict(a=[x,y], b=[u,v], pixels=pixels))
    cells = {(x+i,y+j) for x,y in centres for i in range(-24,24) for j in range(-24,24)}
    return dict(boards=len(items), unique=len(centres), unionPixels=len(cells), overlaps=common,
                patches=[dict(focus=list(k), fields=v) for k,v in sorted(centres.items())])


def run():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    other = g.read(sl.path(JOB, sl.method()))
    sl.validate(other, numeric, sl.method())
    templates, groups = design()
    records, positions = [], []
    for tile, data, detail in zip(sc.tiles(JOB), numeric['records'], other['records'], strict=True):
        fields = list(sc.fields(tile, templates))
        if data['id'] != tile['id'] or data['id'] != detail['id']:
            raise ValueError('Different window order')
        for side, view in data['views'].items():
            valid = sum(r['views'][side] is not None for r in fields)
            if valid != (view['directions']['valid'] if view else 0):
                raise ValueError('Different eligible fields')
            if view:
                positions.append(dict(window=tile['id'], look=side,
                                      **coverage(detail['views'][side]['items'])))
        records.extend(fields)
    pairs = list(local_pairs(numeric['records']))
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), source=numeric['payload_sha256'],
                second=other['digest'], addedAreaKm2=0, references=references(),
                templates=templates, neighbours=groups,
                summary={key:sc.summarise(records,key) for key in templates},
                contrasts=contrasts(records, groups), fields=records,
                local=pairs, positions=positions)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results = run()
    path = g.SURVEY/(JOB+'-neighbours.json')
    if write:
        publish_local(results, path)
    elif results != g.read(path):
        raise SystemExit('Changed templates or locations')
    print(JOB, g.identity(results), len(results['fields']), 'fields')
