"""Replay a second unmarked reading and compare both sets of fixed centres.

The half/double radii and crossed distance pairs are exploratory. No centre
selection or threshold tuning. Run after caching B079-000 and B079-008.
"""
import argparse
import runpy
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

from tools import survey, survey_controls as sc, survey_grid as g, visual_review as vr, visual_sheets
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB, OLD = 'B079-008', 'B079-000'
probe = runpy.run_path(str(g.SURVEY/(JOB+'-rims.py')))
OUTPUT = g.SURVEY/(JOB+'-scale.json')


def second_reading(data):
    """Use the same validator and renderer, keeping the atlas index on the first reading."""
    doc = g.read(g.SURVEY/(JOB+'-second.json'))
    rows = survey.batches(survey.products()[0])[JOB]
    vr.validate(doc, rows, data, vr.method(), verify_images=False)
    notes = {v['sha256'][:8]: v['observation'] for r in doc['records'] for v in r['views'].values()}
    marks, images = {}, {}
    with tempfile.TemporaryDirectory() as work:
        records = vr.measure(rows, data, notes, Path(work))
        for row, record, saved in zip(rows, records, doc['records'], strict=True):
            for look, view in record['views'].items():
                code = view['sha256'][:8]
                if notes[code]['status'] != 'alarm':
                    continue
                with Image.open(Path(work)/(code+'.png')) as im:
                    svg = visual_sheets.plate(im)
                view.update(followUp=saved['views'][look]['followUp'], imageSHA256=g.digest(svg.encode()))
                name = f'media/radar/{JOB}-second-{code}.svg'
                images[name] = svg
                x, y, lat, lon = vr.coordinates(row, notes[code])
                marks[code] = dict(window=row['id'], look=look, x=x, y=y, lat=lat, lon=lon, image=name)
    if records != doc['records']:
        raise ValueError('Different second reading')
    return doc['digest'], marks, images


def distances():
    """Only these two locations share the angles identified after the free search."""
    templates = {f'{i}-{j}': dict(angles=[75, 39], km=[a, b])
                 for i, a in enumerate((5.625, 5.55)) for j, b in enumerate((4.05, 5.775))}
    results = []
    for job, window, field, selected in ((OLD, 'V079-007', 'A1', '0-0'),
                                          (JOB, 'V079-015', 'A3', '1-1')):
        doc = g.read(path_for(job, method()))
        r, = (r for r in doc['records'] if r['id'] == window)
        hit, = (h for h in r['views']['Left']['directions']['hits'] if h['field'] == field)
        if any(hit[k] != v for k, v in templates[selected].items()):
            raise ValueError('Different locally selected pair')
        tile, = (t for t in sc.tiles(job) if t['id'] == window)
        sample, = (f for f in sc.fields(tile, templates) if f['field'] == field)
        values = sample['views']['Left']
        if not sc.repeat(values[selected]):
            raise ValueError('Original pair no longer reproduced')
        results.append(dict(window=window, field=field, selected=selected, values=values))
    return dict(exploratory=True, look='Left', templates=templates, records=results)


def angle_plate():
    """Display the two tested fields with one common stretch and the actual BOX grid."""
    from tools import survey_directions as direction
    from tools.edge_trial import load_strip
    from tools.pyramid_survey import CACHE
    fields = []
    for job, window, column in [(OLD, 'V079-007', 0), (JOB, 'V079-015', 2)]:
        tile, = (t for t in sc.tiles(job) if t['id'] == window)
        raw = load_strip(CACHE/(window+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
        arr = direction._resize(raw, sc.field_width(tile))
        field = arr[:384, column*384:(column+1)*384]
        if not direction._valid(field):
            raise ValueError('Incomplete angle reference')
        fields.append(field)
    display = visual_sheets.overview(np.hstack(fields).astype('f'), 1)
    return (visual_sheets.plate(display).replace('600', '768', 1).replace('300', '384', 1)
            .replace('viewBox="0 0 600 300"', 'viewBox="0 0 768 384"')
            .replace('<image width="600" height="300"', '<image width="768" height="384"')
            .replace('Sichtprüfung / Gegenblick · 22,5 km je Bild',
                     'V079-007 A1 / V079-015 A3 · 28,8 km je Bild'))


def scaled(rule, factor):
    if factor not in (.5, 1, 2):
        raise ValueError('Unexpected scale')
    radii = rule['radiiPx']
    bounds = dict(coreMax=factor*radii['coreMax'],
                  rimInclusive=[factor*d for d in radii['rimInclusive']],
                  outerInclusive=[factor*d for d in radii['outerInclusive']])
    return dict(rule, radiiPx=bounds)


def brief(score):
    centre = score['centre']
    return dict(outcome=score['outcome'], core=centre['core'] if centre else None,
                bits=[''.join('1' if s['above'] else '0' for s in r['sectors'])
                      for r in centre['rotations']] if centre else None,
                controls=[c['minimum'] if c else None for c in score['controls']])


def measure(img, xy, rule, reference=None):
    results = []
    for factor in (1, .5, 2):
        bounds = scaled(rule, factor)
        result = dict(factor=factor, radiiPx=bounds['radiiPx'])
        for name, stat in [('mean', np.mean), ('median', np.median)]:
            check = probe['compare'](img, *xy, bounds, stat)
            if factor == 1 and reference and check != reference[name]:
                raise ValueError('Baseline changed')
            result[name] = brief(check)
        results.append(result)
    return results


def run():
    cv.setNumThreads(1)
    data = {job: probe['inputs'](job) for job in (OLD, JOB)}
    digest, marks, images = second_reading(data[JOB])
    rule = g.read(probe['RULE'])
    baseline = g.read(probe['OUTPUT'])
    plan = g.read(g.SURVEY/(JOB+'-arcs.json'))
    if (set(marks) != plan['marks'].keys() | plan['excluded'].keys()
            or any(plan[k] != rule[k] for k in ('radiiPx','sectors','turns','required','stepPx'))):
        raise ValueError('Different centres or rules')
    readings = {'atlas': {}, 'second': {}}

    def add(group, job, code, xy, reference=None):
        row, = (r for r in data[job]['records'] if r['sha256']['Left'][:8] == code)
        img = visual_sheets.grid(row, 'Left')
        readings[group][code] = dict(window=row['id'], centre=xy,
                                     tests=measure(img, xy, rule, reference))

    for code, rec in baseline['records'].items():
        add('atlas', rec['job'], code, rec['centre'], rec)
    for code, entry in plan['marks'].items():
        mark = marks[code]
        if mark['look'] != 'Left':
            raise ValueError('Expected left look')
        # All four original detail crops fit without clamping at the boundary.
        origin = [mark['x']-150, mark['y']-150]
        if not (0 <= origin[0] <= 1536-300 and 0 <= origin[1] <= 768-300):
            raise ValueError('Unexpected crop offset')
        centre = [a+b for a, b in zip(origin, entry['centre'], strict=True)]
        add('second', JOB, code, centre)
    images[f'media/radar/{JOB}-angles.svg'] = angle_plate()
    return dict(job=JOB, exploratory=True, addedAreaKm2=0, baseline=g.identity(baseline),
                plan=g.identity(plan), second=digest, marks=marks, readings=readings,
                distances=distances()), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, images = run()
    if write:
        publish_local(results, OUTPUT)
    elif results != g.read(OUTPUT):
        raise SystemExit('Changed scale or distance controls')
    for name, svg in images.items():
        path = g.ROOT/'site'/name
        if write:
            with path.open('x', encoding='utf-8') as stream:
                stream.write(svg)
        elif svg != path.read_text(encoding='utf-8'):
            raise SystemExit('Different preview '+name)
    print(JOB, g.identity(results), len(images), 'previews')
