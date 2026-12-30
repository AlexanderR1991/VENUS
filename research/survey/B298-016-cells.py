"""Locate and plot both closed faces on the native metric grid, without refitting."""
import argparse
import base64
import io
from pathlib import Path
import runpy

import numpy as np
from scipy import ndimage as ndi

from tools import network_trial as net, survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B298-016'
SIZE = 96
MEDIA = Path('site/media/radar')
interiors = runpy.run_path(str(g.SURVEY / (JOB+'-scale.py')))['interiors']


def plate():
    proof = g.read(g.SURVEY / (JOB+'-network.json'))
    rows = g.read(review.path_for(JOB, review.method()))['records']
    if proof['method'] != g.digest(net.MODULE.read_bytes()):
        raise ValueError('Detector changed')
    paths, images, measurements = [], [], []
    for row, view in zip(rows, proof['views'], strict=True):
        if not view['bright']['cells']:
            continue
        if row['id'] != view['id'] or row['sha256']['Left'] != view['source']:
            raise ValueError('Source changed')
        grid = visual_sheets.grid(row, 'Left')
        trace = net.trace(grid)['bright']
        valid = ndi.minimum_filter(np.isfinite(grid), size=13, mode='constant')
        labels, _, cells = interiors(valid, trace)
        cell, = cells
        y, x = np.where(labels == cell)
        cx, cy = round(float(x.mean())), round(float(y.mean()))
        x0, y0 = cx-SIZE//2, cy-SIZE//2
        roi = np.s_[y0:y0+SIZE, x0:x0+SIZE]
        if grid[roi].shape != (SIZE, SIZE):
            raise ValueError('Truncated field')
        # Compare neighbouring samples in nine adjacent squares. Valid pairs only.
        contrasts = []
        for dy in (-32, 0, 32):
            for dx in (-32, 0, 32):
                tile = grid[cy+dy-16:cy+dy+16, cx+dx-16:cx+dx+16]
                edges = np.concatenate([np.diff(tile, axis=a).ravel() for a in (0, 1)])
                edges = np.abs(edges[np.isfinite(edges)])
                contrasts.append(dict(dx=dx, dy=dy, pairs=len(edges),
                                      medianAbsDN=round(float(np.median(edges)), 5) if edges.size else None))
        measurements.append(dict(window=row['id'], look='Left', source=view['source'],
                                 originXY=[x0, y0], centreXY=[cx, cy], interiorPx=len(x),
                                 boundsXYXY=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
                                 neighbourDifferences=contrasts))
        offset = len(images)*(SIZE+2)
        buf = io.BytesIO()
        visual_sheets.overview(grid, 1).crop((x0, y0, x0+SIZE, y0+SIZE)).save(buf, 'PNG')
        pixels = base64.b64encode(buf.getvalue()).decode()
        images.append(f'<image x="{offset}" width="{SIZE}" height="{SIZE}" href="data:image/png;base64,{pixels}"/>')
        line = np.zeros_like(valid)
        line.flat[trace['pixels']] = True
        paths.extend(f'M{offset+u} {v}h1v1h-1z' for v, u in zip(*np.where(line[roi])))
    if len(images) != 2:
        raise ValueError('Expected two fields')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="776" height="384" viewBox="0 0 {2*SIZE+2} {SIZE}">'
           '<title>Magellan FMAP · V298-017 + V298-021 · 7.2 km × 7.2 km</title>'
           '<style>image{image-rendering:pixelated}#lines{display:none}#lines:target{display:inline}</style>'
           + ''.join(images) + '<path id="lines" fill="#33ffe3" shape-rendering="crispEdges" d="'
           + ''.join(paths) + '"/></svg>\n').encode()
    return dict(job=JOB, network=g.identity(proof), addedAreaKm2=0, exploratory=True,
                pitchM=75, widthPx=SIZE, comparisonSizePx=32, views=measurements,
                limits=['All differences use horizontal and vertical neighbours within each square.',
                        'Display stretch by full view. Detector and contrasts use original values.',
                        'Distinctive texture cannot establish the origin of a closed face.']), svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    record, svg = plate()
    path = g.SURVEY / (JOB+'-cells.json')
    target = MEDIA / (JOB+'-cells.svg')
    if write and not path.exists():
        publish_local(record, path)
    if write and not target.exists():
        target.write_bytes(svg)
    if g.read(path) != record or target.read_bytes() != svg:
        raise ValueError('Plate changed')
    for row in record['views']:
        print(row['window'], row['interiorPx'], row['centreXY'],
              [c['medianAbsDN'] for c in row['neighbourDifferences']])
