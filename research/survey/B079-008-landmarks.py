"""Fixed map references at Unitkak and a source-column check in V079-009."""
import argparse
import json
import math

import numpy as np

from tools import crater_context as cr, survey_grid as g, visual_review
from tools.edge_trial import load_strip
from tools.survey_measure import location
from tools.survey_worker import publish_local

JOB = 'B079-008'
OUT = g.SURVEY / (JOB+'-landmarks.json')
USGS = 'https://pubs.usgs.gov/sim/3121/sim3121_pamphlet.pdf'


def reference(row, mark, lat, lon, radius=None):
    """Project into the existing detail. SVG coordinates start on a pixel edge."""
    b, (h, w) = row['boundsDeg'], row['shape']
    x0, y0 = mark['origin']
    sx = w / (b['east']-b['west'])
    sy = h / (b['north']-b['south'])
    obj = dict(lat=lat, lon=lon, km=round(cr.km(mark['lat'], mark['lon'], lat, lon), 5),
               cx=round((lon-b['west'])*sx-x0, 6), cy=round((b['north']-lat)*sy-y0, 6))
    if radius is not None:
        degrees = math.degrees(radius/cr.RADIUS)
        obj.update(radiusKm=radius, rx=round(degrees*sx/math.cos(math.radians(lat)), 6),
                   ry=round(degrees*sy, 6))
    return obj


def column_check(raw, shape, mark):
    """Within a fixed corridor, compare the brightest 5-column means in 12 strips."""
    sy = mark['origin'][1]
    width = raw.shape[1]
    x = round((mark['x']+.5)*width/shape[1]-.5)
    span = round(40*width/shape[1])
    patch = raw[sy:sy+300, x-span-2:x+span+3]
    if patch.shape != (300, 2*span+5) or np.any((patch == 0) | (patch == 255)):
        raise ValueError('Missing source pixels')
    signal = np.lib.stride_tricks.sliding_window_view(patch, 5, axis=1).sum(axis=2)
    per_row = np.argmax(signal, axis=1)+x-span
    strips = signal.reshape(12, 25, -1).sum(axis=1)
    maxima = np.argmax(strips, axis=1)+x-span
    return dict(rawX=x, rawY=sy, halfSpan=span, perRow=per_row.tolist(),
                stripHeight=25, stripPeaks=maxima.tolist(), spread=int(np.ptp(maxima)))


def run():
    data = g.read(g.SURVEY/(JOB+'-offsets.json'))
    notes = g.read(visual_review.path(JOB, visual_review.method()))
    if data['job'] != JOB or data['visual'] != notes['digest']:
        raise ValueError('Visual evidence differs')
    rows = {r['id']: r for r in map(json.loads, (g.SURVEY/'windows.jsonl').read_text().splitlines())
            if r['job'] == JOB}
    ring = data['records']['9d1230cb']
    row = rows['V079-013']
    _, lat, lon, radius, _ = next(v for v in cr.catalogue() if v[0] == 704)
    if ring['window'] != row['id'] or ring['craters'] != cr.nearby(ring['lat'], ring['lon'], cr.catalogue(), extent=16):
        raise ValueError('Catalog mismatch')
    rec = dict(window=row['id'], imageCode='9d1230cb',
               sight=[v-o+.5 for v, o in zip([ring['x'], ring['y']], ring['origin'], strict=True)],
               lpi=dict(number=704, source=cr.SOURCE, **reference(row, ring, lat, lon, radius)),
               usgs=dict(source=USGS, table=2, unit='c', name='Unitkak', areaKm2=442,
                         meaning='polygon centroid', **reference(row, ring, 40.86, 199.46)))
    col = data['records']['c19f2eff']
    row = rows['V079-009']
    sha = row['views']['Left']['sha256']
    if col['window'] != row['id'] or not sha.startswith('c19f2eff'):
        raise ValueError('Wrong strip')
    raw = load_strip(location(row['id'], 'Left'), dict(window=row['window'], sha256=sha))
    return dict(job=JOB, mode='exploratory', addedAreaKm2=0, offsets=g.identity(data), unitkak=rec,
                edge=dict(window=row['id'], sha256=sha, **column_check(raw, row['shape'], col)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write:
        publish_local(result, OUT)
    elif g.read(OUT) != result:
        raise SystemExit('Different map references or column trace')
    print(result['unitkak'], result['edge']['stripPeaks'])
