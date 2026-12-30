"""Exploratory bright-patch contrast at two frozen marks of the second reading.

Replay using PYTHONPATH=. python research/survey/B233-136-track.py with both
registered V233-138 FMAP strips in the cache. No fitting or image alignment.
"""
import argparse
import base64
import io
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB, WINDOW = 'B233-136', 'V233-138'
IMAGE = f'media/radar/{JOB}-track.svg'
X, Y, N = 136, 394, 257
RADII = (8, 16, 24)
INNER, OUTER = 32, 48
OFFSETS = [(x, y) for y, x in product((-72, 0, 72), repeat=2) if x or y]
DY, DX = np.mgrid[-OUTER:OUTER+1, -OUTER:OUTER+1]
R2 = DX*DX + DY*DY
RING = (R2 >= INNER**2) & (R2 < OUTER**2)


def sources():
    rows = survey.batches(survey.products()[0])[JOB]
    source = review.path_for(JOB, review.method())
    report = g.read(source)
    review.validate(report, JOB, rows, review.method())
    path = g.SURVEY/f'{JOB}-second.json'
    reading = g.read(path)
    vr.validate(reading, rows, report, vr.method(), verify_images=False)
    row, = (r for r in rows if r['id'] == WINDOW)
    record, = (r for r in report['records'] if r['id'] == WINDOW)
    original, = (r for r in reading['records'] if r['id'] == WINDOW)
    marks, crops = {}, {}
    for side in g.LOOKS:
        note = original['views'][side]['observation']
        x, y, _, _ = vr.coordinates(row, note)
        if note['status'] != 'alarm':
            raise ValueError('Missing blind mark')
        marks[side] = [x, y]
        grid = visual_sheets.grid(record, side)
        if list(grid.shape) != record['shape'] or np.isfinite(grid).sum() != row['views'][side]['valid']:
            raise ValueError('Changed registration or mask')
        crop = grid[Y:Y+N, X:X+N].astype(np.float64)
        if crop.shape != (N, N) or not np.isfinite(crop).all():
            raise ValueError('Incomplete support')
        crops[side] = crop
    if marks != {'Left': [264, 527], 'Right': [264, 517]} or record['shape'] != [768, 1536]:
        raise ValueError('Different marks or grid')
    return crops, marks, dict(source=source.relative_to(g.ROOT).as_posix(), window=WINDOW,
                              rawWindow=record['window'], rawSHA256=record['sha256'],
                              shape=record['shape'], reading=path.relative_to(g.ROOT).as_posix(),
                              readingDigest=reading['digest'])


def sample(crop, x, y):
    """All radii at this centre use exactly the same background samples."""
    i, j = x-X, y-Y
    if min(i, j, N-1-i, N-1-j) < OUTER:
        raise ValueError('Neighbour extends outside the common crop')
    patch = crop[j+DY, i+DX]
    ring = patch[RING]
    results = []
    for radius in RADII:
        core = patch[R2 <= radius**2]
        results.append(dict(radiusPx=radius, cells=int(core.size),
                            meanDn=round(float(core.mean()-ring.mean()), 5),
                            medianDn=round(float(np.median(core)-np.median(ring)), 5)))
    return dict(x=x, y=y, ringMeanDn=round(float(ring.mean()), 5),
                ringMedianDn=round(float(np.median(ring)), 5), contrasts=results)


def compare(crop, x, y):
    fixed = sample(crop, x, y)
    controls = [sample(crop, x+dx, y+dy) for dx, dy in OFFSETS]
    for i, test in enumerate(fixed['contrasts']):
        for field in ('meanDn', 'medianDn'):
            highest = max(c['contrasts'][i][field] for c in controls)
            test[field+'MaxControl'] = highest
            test[field+'ExceedsAll'] = test[field] > highest
    return dict(fixed=fixed, controls=controls)


def plate(crops):
    """Fixed common display curve, unmarked cells, scale bar outside each image."""
    result = ['<svg xmlns="http://www.w3.org/2000/svg" width="1044" height="600" viewBox="0 0 1044 600">',
              '<title>Magellan FMAP · V233-138 · gleiches Radarfenster in beiden Blickrichtungen</title>',
              '<rect width="1044" height="600" fill="#101e29"/>',
              '<g fill="#eaf4f5" font-family="sans-serif" font-size="21">']
    for side, left, label in [('Left', 0, 'Linksblick / Left'), ('Right', 530, 'Rechtsblick / Right')]:
        grey = np.rint(np.clip(8+3*(crops[side]-64), 8, 248)).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(grey).resize((514, 514), Image.Resampling.NEAREST).save(buf, format='PNG')
        png = base64.b64encode(buf.getvalue()).decode()
        result.extend([f'<g transform="translate({left} 0)">',
                       f'<text x="12" y="28">{label}</text>',
                       '<text x="502" y="28" text-anchor="end" fill="#b9ceda">V233-138</text>',
                       f'<image x="0" y="40" width="514" height="514" href="data:image/png;base64,{png}"/>',
                       '<path d="M16 570v12m0 -6h80m0 -6v12" fill="none" stroke="#fff" stroke-width="3"/>',
                       '<text x="108" y="583">3 km</text>',
                       '<text x="502" y="583" text-anchor="end" fill="#b9ceda">257 × 257 · N ↑</text></g>'])
    return ('\n'.join(result)+'\n</g></svg>\n').encode()


def calculate():
    crops, marks, meta = sources()
    svg = plate(crops)
    tests = {origin: {side: compare(crop, x, y) for side, crop in crops.items()}
             for origin, (x, y) in marks.items()}
    return dict(job=JOB, **meta, exploratory=True, addedAreaKm2=0, kmPerPixel=.075,
                marks=marks, cropXYWH=[X, Y, N, N], valid={k: int(a.size) for k, a in crops.items()},
                ringPx=[INNER, OUTER], ringCells=int(RING.sum()), radiiPx=list(RADII),
                controlOffsetsXY=[list(p) for p in OFFSETS],
                method='Beide Marken der anonymen Zweitlesung unverändert in beiden Blicken. '
                       'Tests nach Herkunft der Marke, dann nach gemessenem Blick. Pixelmitten im '
                       'metrischen Raster ab null. Mittelwert und Median im Kern bis einschließlich '
                       'Radius minus jeweils derselbe Kennwert im Ring 32 ≤ r < 48 Pixel, in DN. '
                       'Jede Nachbarprobe nutzt ihren eigenen Ring. Keine Verschiebung zur Anpassung.',
                limits='Radien und Nachbarabstände nach der Sichtung gewählt. Überlappende Felder '
                       'aus zwei Aufnahmen. Kontrast belegt weder Dreiecksform noch Ursache oder Höhe. '
                       'Die acht Nachbarn sind ein lokaler Vergleich, kein Signifikanztest.',
                preview=dict(file=IMAGE, sha256=g.digest(svg), scale=2, origins=[[0, 40], [530, 40]],
                             display='Beide Bilder linear von 64–144 DN auf Grauwerte 8–248, '
                                     'außerhalb begrenzt. Messungen vor der Grauspreizung.',
                             clipped={k: int(((a < 64) | (a > 144)).sum()) for k, a in crops.items()}),
                tests=tests), svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result, image = calculate()
    path = Path(__file__).with_suffix('.json')
    target = g.ROOT/'site'/IMAGE
    if args.write:
        publish_local(result, path)
        with target.open('xb') as f:
            f.write(image)
    elif result != g.read(path) or image != target.read_bytes():
        raise SystemExit('Different contrast or image')
    print(g.identity(result))
