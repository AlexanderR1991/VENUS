"""Lesson 068. Signed contrasts at frozen bright marks in B187-296.

Run PYTHONPATH=. python research/survey/B187-296-track.py with the registered
FMAP strips and the second and third readings available. No alignment or local maximisation.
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

JOB = 'B187-296'
LESSON = 'research/review/lessons/068-spot-138.json'
PLAN = g.SURVEY/f'{JOB}-relief-plan.md'
N = 257
RADII = (8, 16, 24)
INNER, OUTER = 32, 48
OFFSETS = [[x, y] for y, x in product((-72, 0, 72), repeat=2) if x or y]
DY, DX = np.mgrid[-OUTER:OUTER+1, -OUTER:OUTER+1]
R2 = DX*DX + DY*DY
RING = (R2 >= INNER**2) & (R2 < OUTER**2)
# name of reading, fixed grid coordinates, role. Crossings are supplementary.
CASES = {
    'V187-297': ('Right', '791b908e', [('second', 655, 318, 'point'), ('third', 657, 321, 'group')]),
    'V187-301': ('Left', '9f364d0c', [('second', 1110, 183, 'spot'), ('third', 1113, 188, 'cross')]),
    'V187-302': ('Right', '0377643f', [('third', 1230, 164, 'point')]),
    'V187-299': ('Left', 'b04c650e', [('third', 1048, 242, 'knot')]),
}


def reference():
    lesson = g.read(g.ROOT/LESSON)
    previous = g.read(g.ROOT/lesson['control'])
    if (lesson['window'] != 'V233-138' or previous['window'] != lesson['window']
            or previous['radiiPx'] != list(RADII) or previous['ringPx'] != [INNER, OUTER]
            or previous['controlOffsetsXY'] != OFFSETS or previous['ringCells'] != RING.sum()
            or previous['kmPerPixel'] != .075):
        raise ValueError('Different source for lesson 068')
    return dict(lesson=LESSON, window=lesson['window'], control=lesson['control'], digest=g.identity(previous))


def sample(crop, i, j):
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
    return dict(ringMeanDn=round(float(ring.mean()), 5),
                ringMedianDn=round(float(np.median(ring)), 5), contrasts=results)


def compare(crop, i, j):
    fixed = sample(crop, i, j)
    controls = [sample(crop, i+dx, j+dy) for dx, dy in OFFSETS]
    for index, test in enumerate(fixed['contrasts']):
        for field in ('meanDn', 'medianDn'):
            highest = max(c['contrasts'][index][field] for c in controls)
            test[field+'MaxControl'] = highest
            test[field+'ExceedsAll'] = test[field] > highest
    return dict(fixed=fixed, controls=controls)


def plate(key, crops):
    """Same display curve in all four panels. No markings on the radar cells."""
    result = ['<svg xmlns="http://www.w3.org/2000/svg" width="1044" height="600" viewBox="0 0 1044 600">',
              f'<title>Magellan FMAP · {key} · gleiches Radarfenster in beiden Blickrichtungen</title>',
              '<rect width="1044" height="600" fill="#101e29"/>',
              '<g fill="#eaf4f5" font-family="sans-serif" font-size="21">']
    for side, left, label in [('Left', 0, 'Linksblick / Left'), ('Right', 530, 'Rechtsblick / Right')]:
        grey = np.rint(np.clip(8+240*(crops[side]-80)/112, 8, 248)).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(grey).resize((514, 514), Image.Resampling.NEAREST).save(buf, format='PNG')
        png = base64.b64encode(buf.getvalue()).decode()
        result.extend([f'<g transform="translate({left} 0)">',
                       f'<text x="12" y="28">{label}</text>',
                       f'<text x="502" y="28" text-anchor="end" fill="#b9ceda">{key}</text>',
                       f'<image x="0" y="40" width="514" height="514" href="data:image/png;base64,{png}"/>',
                       '<path d="M16 570v12m0 -6h80m0 -6v12" fill="none" stroke="#fff" stroke-width="3"/>',
                       '<text x="108" y="583">3 km</text>',
                       '<text x="502" y="583" text-anchor="end" fill="#b9ceda">257 × 257 · N ↑</text></g>'])
    return ('\n'.join(result)+'\n</g></svg>\n').encode()


def calculate():
    rows = survey.batches(survey.products()[0])[JOB]
    source = review.path_for(JOB, review.method())
    report = g.read(source)
    review.validate(report, JOB, rows, review.method())
    paths = {name: g.SURVEY/f'{JOB}-{name}.json' for name in ('second', 'third')}
    readings = {name: g.read(path) for name, path in paths.items()}
    for doc in readings.values():
        vr.validate(doc, rows, report, vr.method(), verify_images=False)
    images, records = {}, []
    for key, (look, code, marks) in CASES.items():
        row, = (r for r in rows if r['id'] == key)
        record, = (r for r in report['records'] if r['id'] == key)
        u, v = marks[0][1]-N//2, marks[0][2]-N//2
        crops = {}
        for side in g.LOOKS:
            grid = visual_sheets.grid(record, side)
            if list(grid.shape) != record['shape'] or np.isfinite(grid).sum() != row['views'][side]['valid']:
                raise ValueError('Changed registration or mask')
            crop = grid[v:v+N, u:u+N].astype(np.float64)
            if crop.shape != (N, N) or not np.isfinite(crop).all():
                raise ValueError('Incomplete support')
            crops[side] = crop
        tests = {}
        for name, x, y, role in marks:
            original, = (r for r in readings[name]['records'] if r['id'] == key)
            view = original['views'][look]
            note = view['observation']
            if (view['sha256'][:8] != code or vr.coordinates(row, note)[:2] != (x, y)
                    or note['status'] != ('normal' if role == 'knot' else 'alarm')):
                raise ValueError(f'Changed mark in {key}, {name}')
            tests[name] = dict(x=x, y=y, role=role, supplementary=role in ('knot', 'cross'),
                               views={s: compare(crop, x-u, y-v) for s, crop in crops.items()})
        preview = None
        if 'second' in tests:
            file = f'media/radar/{JOB}-track-{key[-3:]}.svg'
            images[file] = plate(key, crops)
            preview = dict(file=file, sha256=g.digest(images[file]), scale=2, origins=[[0, 40], [530, 40]],
                           display='Für beide Orte linear von 80–192 DN auf Grauwerte 8–248, '
                                   'außerhalb begrenzt. Messung vor der Grauspreizung.',
                           clipped={k: int(((a < 80) | (a > 192)).sum()) for k, a in crops.items()})
        records.append(dict(window=key, look=look, code=code, rawWindow=record['window'],
                            rawSHA256=record['sha256'], shape=record['shape'], cropXYWH=[u, v, N, N],
                            valid={k: int(np.isfinite(a).sum()) for k, a in crops.items()},
                            tests=tests, preview=preview))
    return dict(job=JOB, plan=g.digest(PLAN.read_bytes()), planFile=PLAN.relative_to(g.ROOT).as_posix(),
                source=source.relative_to(g.ROOT).as_posix(),
                payload_sha256=report['payload_sha256'], reference=reference(),
                readings={k: dict(file=p.relative_to(g.ROOT).as_posix(), digest=readings[k]['digest'])
                          for k, p in paths.items()}, addedAreaKm2=0, kmPerPixel=.075, records=records,
                ringPx=[INNER, OUTER], ringCells=int(RING.sum()), radiiPx=list(RADII),
                controlOffsetsXY=OFFSETS,
                selection='Helle Punkte, Punktgruppe oder kompakter Fleck in den eingefrorenen '
                          'Bildnotizen. Gesondert ausgewiesen sind das helle Kreuz der dritten '
                          'Lesung in V187-301 und ein als normal notierter heller Knoten in V187-299. '
                          'Sonstige Linien, Gabeln und Streifen zählen nicht als Einzelpunkte.',
                method='Jede feste Marke der zweiten und dritten Lesung am gleichen Ort in beiden Blicken. '
                       'Metrische Pixelmitten ab null. Mittelwert und Median bis einschließlich '
                       'Kernradius minus denselben Kennwert im Ring 32 ≤ r < 48 Pixel, in DN. '
                       'Nachbarn in der Reihenfolge der acht Versätze mit jeweils eigenem Ring. '
                       'Keine Anpassung an den Gegenblick. Alle ausgeschnittenen Felder vollständig.',
                limits='Radien, Ring und Nachbarn vor dem Abruf festgelegt. Auswahl nach den '
                       'Bildnotizen. Mehrere Tests in teils überlappenden Feldern derselben '
                       'Aufnahmen. Die Kontraste prüfen weder Umriss noch Herkunft oder Höhe. '
                       'Die acht Nachbarn erlauben keine Aussage zur statistischen Signifikanz.'), images


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result, plates = calculate()
    path = Path(__file__).with_suffix('.json')
    if args.write:
        publish_local(result, path)
        for file, svg in plates.items():
            with (g.ROOT/'site'/file).open('xb') as f:
                f.write(svg)
    elif result != g.read(path) or any(image != (g.ROOT/'site'/f).read_bytes() for f, image in plates.items()):
        raise SystemExit('Different contrast or image')
    print(JOB, g.identity(result))
