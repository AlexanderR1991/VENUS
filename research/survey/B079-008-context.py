"""Exploratory comparison of the two first marks and a fixed WSW bearing.

No fitting, no mask interpolation. All DN means use the full-resolution square grids.
"""
import argparse
import base64
import io
import math

import cv2 as cv
import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B079-008'
IMAGE = f'media/radar/{JOB}-context.svg'
STEP, HALF, FIRST = 96, 32, 192


def sample(grid, x0, y0, slope, start):
    """Westward column offsets [start, start+96). No clipping or negative indexing."""
    offsets = np.arange(start, start+STEP)
    x = x0-offsets
    if x.min() < 0:
        return dict(missing='columns')
    y = np.rint(y0+slope*offsets).astype(int)
    if y.min()-STEP-HALF < 0 or y.max()+STEP+HALF >= grid.shape[0]:
        return dict(missing='rows')
    band = y + np.arange(-HALF, HALF+1)[:, None]
    pixels = grid[band[None, :, :] + np.array([-STEP, 0, STEP])[:, None, None], x]
    if not np.isfinite(pixels).all():
        return dict(missing='mask')
    north, middle, south = map(float, pixels.mean(axis=(1, 2), dtype=np.float64))
    contrast = min(north, south)-middle
    return dict(north=round(north, 5), middle=round(middle, 5), south=round(south, 5),
                contrast=round(contrast, 5), darker=contrast > 0)


def summary(blocks):
    values = [b['contrast'] for b in blocks if 'contrast' in b]
    return dict(valid=len(values), missing=len(blocks)-len(values),
                darker=sum(b.get('darker', False) for b in blocks),
                minContrast=min(values, default=None), maxContrast=max(values, default=None))


def profile(grid, origin, target, slope):
    x, y = origin
    distance = x-target[0]
    seam = x-(grid.shape[1]/2-.5)
    blocks = []
    for start in range(FIRST, x+1, STEP):
        end = start+STEP-1
        zone = 'west' if start > distance else 'east' if end < distance else 'straddling'
        blocks.append(dict(first=start, last=end, zone=zone, **sample(grid, x, y, slope, start)))
    last = max((b['last'] for b in blocks if 'contrast' in b), default=None)
    return dict(bearingDeg=round(270-math.degrees(math.atan(slope)), 6),
                seamY=round(y+seam*slope, 6), targetColumnY=round(y+distance*slope, 6),
                lastPoint=[x-last, round(y+last*slope, 6)] if last is not None else None,
                summary=summary(blocks), west=summary([b for b in blocks if b['zone'] == 'west']),
                blocks=blocks)


def preview(grid):
    # The joint percentile stretch and JPEG compression affect only the overview.
    buffer = io.BytesIO()
    visual_sheets.overview(grid, 2).save(buffer, format='JPEG', quality=92, optimize=True)
    data = base64.b64encode(buffer.getvalue()).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1536" height="384" viewBox="0 0 1536 384">'
            '<title>Magellan FMAP · V079-012 / V079-013 · Left · 230,4 × 57,6 km</title>'
            f'<image width="1536" height="384" href="data:image/jpeg;base64,{data}"/></svg>\n')


def calculate():
    cv.setNumThreads(1)
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB, review.method()))
    source = vr.path(JOB, vr.method())
    visual = g.read(source)
    review.validate(numeric, JOB, rows, review.method())
    vr.validate(visual, rows, numeric, vr.method())
    marks, rasters = [], []
    for name in ('V079-012', 'V079-013'):
        row, = (r for r in rows if r['id'] == name)
        rec, = (r for r in numeric['records'] if r['id'] == name)
        sight, = (r for r in visual['records'] if r['id'] == name)
        view = sight['views']['Left']
        x, y, lat, lon = vr.coordinates(row, view['observation'])
        marks.append(dict(id=name, window=row['window'], sha256=view['sha256'],
                          x=x, y=y, lat=lat, lon=lon))
        rasters.append(visual_sheets.grid(rec, 'Left'))
    west, east = marks
    u, v, w, h = west['window']
    if (east['window'] != [u+w, v, w, h] or any(r.shape != (768, 1536) for r in rasters)
            or [(m['x'], m['y']) for m in marks] != [(1233, 411), (872, 78)]):
        raise ValueError('Different marks or layout')
    grid = np.hstack(rasters)
    origin, target = (1536+east['x'], east['y']), (west['x'], west['y'])
    dx, dy = origin[0]-target[0], target[1]-origin[1]
    result = dict(job=JOB, mode='exploratory', source=source.relative_to(g.ROOT).as_posix(),
                  visual=visual['digest'], numeric=visual['surveyDigest'], look='Left', marks=marks,
                  shape=list(grid.shape), seamX=1535.5, origin=list(origin), target=list(target),
                  distanceKm=round(.075*math.hypot(dx, dy), 6), pixelMetres=75,
                  parameters=dict(firstWestOffset=FIRST, blockWidth=STEP, rowOffset=STEP,
                                  halfHeight=HALF, rounding='nearest-even', contrast='min(north,south)-middle'),
                  throughMarks=profile(grid, origin, target, dy/dx),
                  wsw=profile(grid, origin, target, math.tan(math.pi/8)),
                  image=IMAGE, addedAreaKm2=0)
    return result, preview(grid)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, svg = calculate()
    path = g.ROOT/'site'/IMAGE
    output = g.SURVEY/f'{JOB}-context.json'
    if write:
        publish_local(results, output)
        with path.open('x') as stream:
            stream.write(svg)
    elif results != g.read(output) or path.read_text() != svg:
        raise SystemExit('Comparison differs from the saved evidence')
    print(JOB, g.identity(results), results['throughMarks']['summary'], results['wsw']['summary'])
