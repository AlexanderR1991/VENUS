"""Exploratory centre sensitivity after the two frozen 12-sector comparisons.

Use the same support, decision and displaced controls at every trial centre.
Preserve all directions. Never replace the two original points by selected maxima.
"""
import argparse
import base64
import io
import runpy

import cv2 as cv
from PIL import Image

from tools import crater_context, survey_grid as g, visual_sheets
from tools.scan_footprints import extent
from tools.survey_review import method, path_for
from tools.survey_worker import publish_local

JOB = 'B079-000'
compare = runpy.run_path(str(g.SURVEY/f'{JOB}-offsets.py'))['compare']


def sensitivity(img, x, y, plan):
    rows = []
    for step in (1, 2, 3):
        for dy in (-step, 0, step):
            for dx in (-step, 0, step):
                if dx == dy == 0:
                    continue
                q = compare(img, x+dx, y+dy, plan)
                usable = [c['minimum'] for c in q['controls'] if c is not None]
                rows.append(dict(dx=dx, dy=dy, step=step, outcome=q['outcome'],
                                 counts=[r['count'] for r in q['centre']['rotations']] if q['centre'] else None,
                                 bestControl=max(usable) if len(usable) == 8 else None))
    return rows


def detail(img, x, y, window):
    # A lossless display crop, no interpolation or smoothing of the measurements.
    crop = img[y-40:y+41, x-40:x+41]
    if crop.shape != (81, 81):
        raise ValueError('Clipped preview')
    buf = io.BytesIO()
    visual_sheets.overview(crop, 1).resize((486, 486), Image.Resampling.NEAREST).save(buf, format='PNG')
    data = base64.b64encode(buf.getvalue()).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="486" height="486" viewBox="0 0 486 486">'
            f'<title>Magellan · {window} · Linksblick · 81 × 81 px</title>'
            f'<image width="486" height="486" href="data:image/png;base64,{data}"/></svg>\n')


def run():
    cv.setNumThreads(1)
    source = g.SURVEY/f'{JOB}-offsets.json'
    fixed = g.read(source)
    plan = g.read(g.SURVEY/f'{JOB}-arcs.json')
    numeric = g.read(path_for(JOB, method()))
    transform = g.read(g.ROOT/'atlas/sources.json')['Left']['transform']
    if (fixed['plan'] != g.identity(plan) or numeric['payload_sha256'] != g.identity(numeric['records'])
            or not fixed['job'] == plan['job'] == numeric['job'] == JOB):
        raise ValueError('Different source data')
    catalogue = crater_context.catalogue()
    results, images = {}, {}
    for code, mark in plan['marks'].items():
        r = fixed['records'][code]
        row, = (v for v in numeric['records'] if v['id'] == r['window'])
        if r['look'] != 'Left' or row['sha256']['Left'][:8] != code:
            raise ValueError('Different visual source')
        img = visual_sheets.grid(row, 'Left')
        x, y = [a+b for a, b in zip(r['origin'], mark['centre'], strict=True)]
        if compare(img, x, y, plan) != r['ring']['left']:
            raise ValueError('Different fixed ring')
        geo = extent(row['window'], transform)
        lat = geo['north']+(geo['south']-geo['north'])*(y+.5)/img.shape[0]
        lon = geo['west']+(geo['east']-geo['west'])*(x+.5)/img.shape[1]
        name = f'media/radar/{JOB}-ring-{code}.svg'
        images[name] = detail(img, x, y, r['window'])
        results[code] = dict(window=r['window'], x=x, y=y, lat=round(lat, 6), lon=round(lon, 6),
                             craters=crater_context.nearby(lat, lon, catalogue, extent=16),
                             image=name, shifts=sensitivity(img, x, y, plan))
    return dict(job=JOB, mode='exploratory', fixed=g.digest(source.read_bytes()),
                numeric=numeric['payload_sha256'], addedAreaKm2=0, records=results), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, images = run()
    output = g.SURVEY/f'{JOB}-context.json'
    if write:
        publish_local(results, output)
    elif results != g.read(output):
        raise SystemExit('Centre controls differ')
    for file, svg in images.items():
        path = g.ROOT/'site'/file
        if write:
            with path.open('x') as stream:
                stream.write(svg)
        elif path.read_text() != svg:
            raise SystemExit('Different preview '+file)
    print(JOB, g.identity(results), len(images), 'sensitivity checks')
