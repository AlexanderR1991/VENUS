"""Post-sighting test across a latitude boundary. Requires both FMAPs of
V259-163, V259-164 and V260-161. Measure on native grids, align for display only.
"""
import base64
import io
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy import ndimage

from tools import crater_context as cc, survey_review, visual_sheets as vs
from tools.edge_trial import bounds
from tools.survey_grid import LOOKS, identity, read
from tools.visual_features import comparisons


def load(job):
    batch = read(survey_review.path_for(job, survey_review.method()))
    assert batch['job'] == job and identity(batch['records']) == batch['payload_sha256']
    return batch['records']


def gaps(mask, start):
    labels, _ = ndimage.label(mask)
    large = []
    for i, (ys, xs) in enumerate(ndimage.find_objects(labels), 1):
        if ys.stop - ys.start >= 10:
            large.append(dict(x=[xs.start, xs.stop-1], y=[ys.start+start, ys.stop-1+start],
                              missing=int((labels[ys, xs] == i).sum())))
    return dict(shape=list(mask.shape), missing=int(mask.sum()), large=large)


def rim(grid, x, y, rx, ry):
    # A bright rim should exceed both its inner and its outer surroundings.
    dy, dx = np.mgrid[-80:81, -80:81]
    local = grid[y-80:y+81, x-80:x+81]
    assert np.isfinite(local).all()
    r = np.hypot(dx/rx, dy/ry)
    sector = (np.arctan2(dy/ry, dx/rx)*6/np.pi % 12).astype(int)
    deltas = []
    for i in range(12):
        inside, edge, outside = [np.mean(local[(sector == i) & (r >= a) & (r < b)],
                                        dtype=np.float64)
                                 for a, b in ((.4, .8), (.8, 1.2), (1.2, 1.6))]
        deltas.append(round(float(edge-max(inside, outside)), 3))
    return deltas


def arc(record, grids):
    mark = read(Path(__file__).with_name('B259-160-readings.json'))['records']
    row, = [v for v in mark if v['code'] == 'f261204c']
    assert record['id'] == row['window'] and record['sha256']['Left'].startswith(row['code'])
    a, b = [grids[side] for side in LOOKS]
    checks = []
    for x, y in row['marks']:
        box = bounds(record['window'])
        lat = box['north']+(y+.5)/a.shape[0]*(box['south']-box['north'])
        lon = box['west']+(x+.5)/a.shape[1]*(box['east']-box['west'])
        distance, num, radius = min((cc.km(lat, lon, cy, cx), n, rad)
                                    for n, cy, cx, rad, quality in cc.catalogue())
        checks.append(dict(x=x, y=y, lat=round(lat, 6), east=round(lon, 6),
                           check=comparisons(a, b, x, y), overlaps30=cc.nearby(lat, lon, cc.catalogue(), extent=30),
                           nearest=dict(lpi=num, km=round(distance, 2), radiusKm=radius)))
    # Second mark near centre. No fit to the opposite look. Sizes chosen after seeing the pair.
    x, y = row['marks'][1]
    shapes = []
    for rx, ry in ((30, 20), (36, 25), (42, 30)):
        left, right = [rim(g, x, y, rx, ry) for g in (a, b)]
        joint = [i for i in range(12) if min(left[i], right[i]) > 0]
        shapes.append(dict(radiiPx=[rx, ry], left=left, right=right, positiveBoth=joint))
    return dict(marks=checks, release3=cc.SHA256, centre=[x, y], sectors=shapes)


def survey():
    cv.setNumThreads(1)
    records = [*load('B259-160')[3:5], load('B260-160')[1]]
    assert [r['id'] for r in records] == ['V259-163', 'V259-164', 'V260-161']
    grids, rows = [], []
    for r, start in zip(records, (0, 0, 768), strict=True):
        assert r['shape'] == [768, 1536]
        corrected, masks = {}, {}
        for side in LOOKS:
            raw = vs.load_strip(vs.location(r['id'], side), dict(window=r['window'], sha256=r['sha256'][side]))
            corrected[side] = vs.grid(r, side)
            masks[side] = dict(fmap=gaps(raw == 0, start),
                               square=gaps(~np.isfinite(corrected[side]), start))
        grids.append(corrected)
        rows.append(dict(window=r['id'], sha256=r['sha256'], start=start, **masks))
    intervals = {}
    for key in ('fmap', 'square'):
        spans = [v['y'] for r in rows for v in r['Right'][key]['large']]
        assert spans[0][0] == 0
        intervals[key] = dict(fullStartSteps=np.diff([p[0] for p in spans[1:]]).tolist(),
                              endSteps=np.diff([p[1] for p in spans]).tolist())
    doc = dict(job='B259-160', addedAreaKm2=0, minimumRows=10, connectivity=4, inclusive=True,
               masks=rows, intervals=intervals, arc=arc(records[0], grids[0]))
    return doc, records, grids


def graphic(doc, records, grids):
    a, b, c = [bounds(r['window']) for r in records]
    assert a['east'] == b['west'] and a['south'] == b['south'] == c['north']
    assert a['west'] < c['west'] < c['east'] < b['east']

    def column(lon):
        return 768*(lon-c['west'])/(c['east']-c['west'])-52

    def native(lon, box):
        return box['west'] + (lon+.5)*(box['east']-box['west'])/1536

    centres = native(np.arange(1536), c)
    pos = np.floor(3072*(centres-a['west'])/(b['east']-a['west'])).astype(int)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="996" viewBox="0 0 1040 996">',
           '<title>V259-163 und V259-164 über V260-161 · Vier Lücken im Rechtsblick</title>',
           '<rect width="100%" height="100%" fill="#111922"/>',
           '<g font-family="DejaVu Sans,sans-serif" fill="#ecf1f5">',
           '<text x="32" y="46" font-size="29" font-weight="bold">Wo das Radarbild aussetzt</text>',
           '<text x="32" y="76" font-size="17">Magellan FMAP · Norden oben · Beide Ansichten zeigen denselben Längenbereich.</text>']
    x, y = doc['arc']['centre']
    for side, origin, title in zip(LOOKS, (32, 532), ('Linksblick', 'Rechtsblick'), strict=True):
        combo = np.vstack([np.hstack([g[side] for g in grids[:2]])[:, pos], grids[2][side]])
        im = vs.overview(combo, 2).crop((52, 0, 528, 768))
        buf = io.BytesIO()
        im.save(buf, format='JPEG', quality=89, optimize=True)
        data = base64.b64encode(buf.getvalue()).decode()
        svg.extend([f'<text x="{origin}" y="115" font-weight="bold" font-size="19">{title}</text>',
                    f'<g transform="translate({origin} 128)">',
                    f'<image width="476" height="768" href="data:image/jpeg;base64,{data}"/>',
                    '<path d="M0 384H476" stroke="#ebf4ff" stroke-width="1.5" stroke-dasharray="6 7"/>',
                    f'<circle cx="{column(native(x,a)):.2f}" cy="{(y+.5)/2}" r="34" fill="none" stroke="#80eeff" stroke-width="2"/>'])
        for mask, box in zip(doc['masks'], (a, b, c), strict=True):
            for gap in mask[side]['square']['large']:
                u = column(native(gap['x'][1], box))+9
                y0, y1 = gap['y']
                svg.append(f'<path d="M{u:.2f} {y0/2} V{(y1+1)/2}" stroke="#ffbf52" stroke-width="4"/>')
        for v, label in [(345, 'V259-163 / 164'), (395, 'V260-161')]:
            svg.extend([f'<rect x="0" y="{v}" width="152" height="28" fill="#101722" opacity=".91"/>',
                        f'<text x="10" y="{v+20}" font-size="16">{label}</text>'])
        svg.extend(['<rect x="12" y="620" width="86" height="136" fill="#101722" opacity=".86"/>',
                    '<path d="M24 638H34 M29 638V738 M24 738H34" fill="none" stroke="white" stroke-width="2"/>',
                    '<text x="40" y="695" font-size="15">15 km</text></g>'])
    svg.extend(['<circle cx="42" cy="930" r="9" stroke="#80eeff" fill="none" stroke-width="2"/>',
                '<text x="62" y="936" font-size="17">Umfeld des dunklen Ovals</text>',
                '<path d="M542 919V941" stroke="#ffbf52" stroke-width="4"/>',
                '<text x="558" y="936" font-size="17">Markierung rechts neben einer Datenlücke</text>',
                '<text x="32" y="972" font-size="16" fill="#b9c9d6">Die gestrichelte Linie trennt die Suchstreifen. Die Helligkeit zeigt die Radarantwort, keine Höhe.</text>',
                '</g></svg>'])
    return '\n'.join(svg)


if __name__ == '__main__':
    data, tiles, images = survey()
    print(graphic(data, tiles, images) if '--svg' in sys.argv else json.dumps(data, indent=2, allow_nan=False))
