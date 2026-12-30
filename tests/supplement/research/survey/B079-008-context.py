"""Fixed mean/median controls for two batches and a separate, exploratory distance test."""
import argparse
import runpy

import cv2 as cv
import numpy as np

from tools import survey_controls as sc, survey_grid as g, visual_sheets
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB, OLD = 'B079-008', 'B079-000'
probe = runpy.run_path(str(g.SURVEY/(OLD+'-offsets.py')))
detail = runpy.run_path(str(g.SURVEY/(OLD+'-context.py')))['detail']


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


def run():
    cv.setNumThreads(1)
    fixed, images = probe['run'](JOB)
    readings, sources = {}, {}
    for job, data in [(OLD, g.read(g.SURVEY/(OLD+'-offsets.json'))), (JOB, fixed)]:
        plan = g.read(g.SURVEY/(job+'-arcs.json'))
        numeric = g.read(path_for(job, method()))
        if (plan['job'] != job or data['plan'] != g.identity(plan)
                or numeric['payload_sha256'] != g.identity(numeric['records'])):
            raise ValueError('Different source or sector plan')
        sources[job] = dict(numeric=numeric['payload_sha256'], offsets=g.identity(data))
        for code, mark in plan['marks'].items():
            record = data['records'][code]
            row, = (r for r in numeric['records'] if r['id'] == record['window'])
            if record['look'] != 'Left' or row['sha256']['Left'][:8] != code:
                raise ValueError('Different left look')
            img = visual_sheets.grid(row, 'Left')
            x, y = [a+b for a, b in zip(record['origin'], mark['centre'], strict=True)]
            if probe['compare'](img, x, y, plan) != record['ring']['left']:
                raise ValueError('The mean comparison changed')
            med = probe['compare'](img, x, y, plan, statistic=np.median)
            name = f'media/radar/{job}-ring-{code}.svg'
            image = detail(img, x, y, record['window'])
            if job == OLD:
                if image != (g.ROOT/'site'/name).read_text(encoding='utf-8'):
                    raise ValueError('Different historical crop')
            else:
                images[name] = image
            readings[code] = dict(window=record['window'], x=x, y=y, median=med, image=name)
    result = dict(job=JOB, sources=sources, addedAreaKm2=0, records=readings,
                  distances=distances())
    return fixed, result, images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    offsets, context, images = run()
    for title, data in [('offsets', offsets), ('context', context)]:
        path = g.SURVEY/f'{JOB}-{title}.json'
        if write:
            publish_local(data, path)
        elif data != g.read(path):
            raise SystemExit('Evidence differs '+title)
    for name, svg in images.items():
        path = g.ROOT/'site'/name
        if write:
            with path.open('x', encoding='utf-8') as stream:
                stream.write(svg)
        elif svg != path.read_text(encoding='utf-8'):
            raise SystemExit('Different detail '+name)
    print(JOB, g.identity(context), len(images), 'previews')
