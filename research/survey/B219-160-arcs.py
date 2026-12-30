"""Exploratory spacing of ten manually marked bright western flanks in V219-161.

Replay using PYTHONPATH=. python research/survey/B219-160-arcs.py with the
registered Left FMAP cache. The SVG is a display product only.
"""
import argparse
import base64
import io
from itertools import combinations
import math
from pathlib import Path

import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_review, visual_sheets
from tools.survey_worker import publish_local

JOB, WINDOW, SIDE = 'B219-160', 'V219-161', 'Left'
KM = .075
X, Y, W, H = 384, 192, 960, 576
# Post-reading choices on the full square-pixel grid. No peak snapping.
POINTS = dict(A=(807, 385), B=(796, 478), C=(810, 560),
              D=(437, 665), E=(562, 573), F=(573, 534), G=(702, 601),
              H=(771, 294), I=(1016, 413), J=(1234, 560))


def source():
    rows = survey.batches(survey.products()[0])[JOB]
    path = review.path_for(JOB, review.method())
    report = g.read(path)
    review.validate(report, JOB, rows, review.method())
    row, = (r for r in rows if r['id'] == WINDOW)
    record, = (r for r in report['records'] if r['id'] == WINDOW)
    second = g.SURVEY/f'{JOB}-second.json'
    reading = g.read(second)
    visual_review.validate(reading, rows, report, visual_review.method(), verify_images=False)
    item, = (r for r in reading['records'] if r['id'] == WINDOW)
    note = item['views'][SIDE]['observation']
    x, y, _, _ = visual_review.coordinates(row, note)
    if note['status'] != 'alarm' or (x, y) != (815, 479):
        raise ValueError('Different blind mark')
    grid = visual_sheets.grid(record, SIDE)
    if grid.shape != (768, 1536) or not np.isfinite(grid).all() or row['views']['Right']['valid'] != 0:
        raise ValueError('Different registration or coverage')
    return grid, dict(source=path.relative_to(g.ROOT).as_posix(), rawSHA256=record['sha256'][SIDE],
                      rawWindow=record['window'], shape=record['shape'], kmPerPx=KM, opposite=None,
                      reading=second.relative_to(g.ROOT).as_posix(), digest=reading['digest'],
                      originalMark=[x, y])


def preview(grid):
    buf = io.BytesIO()
    visual_sheets.overview(grid[Y:Y+H, X:X+W], 1).save(buf, format='JPEG', quality=89, optimize=True)
    encoded = base64.b64encode(buf.getvalue()).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<title>Magellan FMAP · {WINDOW} · Linksblick · 72 × 43,2 km</title>'
            f'<image width="{W}" height="{H}" href="data:image/jpeg;base64,{encoded}"/></svg>\n').encode()


def measure(keys):
    # Longest pair as endpoints, alphabetic order for display.
    i, k = max(combinations(keys, 2), key=lambda p: math.dist(POINTS[p[0]], POINTS[p[1]]))
    j, = set(keys) - {i, k}
    a, b, c = (POINTS[t] for t in (i, j, k))
    ab, bc, ac = math.dist(a, b), math.dist(b, c), math.dist(a, c)
    midpoint = math.dist(b, ((a[0]+c[0])/2, (a[1]+c[1])/2))
    offset = abs((c[0]-a[0])*(b[1]-a[1]) - (c[1]-a[1])*(b[0]-a[0]))/ac
    return i+j+k, dict(firstKm=KM*ab, secondKm=KM*bc, differenceKm=KM*(ab-bc),
                       crossTrackKm=KM*offset, midpointKm=KM*midpoint,
                       midpointPct=200*midpoint/(ab+bc))


def signature(row):
    return [*sorted((row['firstKm'], row['secondKm'])), row['crossTrackKm']]


def sensitivity(keys, n):
    """All (2n+1)^6 integer configurations. Keep the nominal middle point fixed in role."""
    shifts = np.ogrid[tuple(slice(-n, n+1) for _ in range(6))]
    points = [v for k in keys for v in POINTS[k]]
    ax, ay, bx, by, cx, cy = [v+t for v, t in zip(points, shifts, strict=True)]
    ab, bc = np.hypot(ax-bx, ay-by), np.hypot(bx-cx, by-cy)
    ac = np.hypot(cx-ax, cy-ay)

    def span(t):
        return [round(float(t.min()), 6), round(float(t.max()), 6)]

    return dict(firstKm=span(KM*ab), secondKm=span(KM*bc), differenceKm=span(KM*(ab-bc)),
                equalStepsPossible=bool(np.any(ab == bc)),
                crossTrackKm=span(KM*np.abs((cx-ax)*(by-ay) - (cy-ay)*(bx-ax))/ac),
                midpointPct=span(100*np.hypot(2*bx-ax-cx, 2*by-ay-cy)/(ab+bc)),
                endpointsStillLongest=bool(np.all(ac > ab) and np.all(ac > bc)))


def calculate():
    grid, meta = source()
    svg = preview(grid)
    anchors = {}
    for k, (x, y) in POINTS.items():
        if not (X <= x < X+W and Y <= y < Y+H):
            raise ValueError('Point outside preview')
        anchors[k] = dict(x=x, y=y, svgXY=[x-X+.5, y-Y+.5])
    pairs = {a+b: round(KM*math.dist(POINTS[a], POINTS[b]), 6) for a, b in combinations(POINTS, 2)}
    triples = dict(measure(keys) for keys in combinations(POINTS, 3))
    ref = triples['ABC']
    for row in triples.values():
        row['signatureDistanceKm'] = math.dist(signature(row), signature(ref))

    def compare(labels):
        regular = sorted(labels, key=lambda t: triples[t]['midpointPct'])
        similar = sorted(labels, key=lambda t: triples[t]['signatureDistanceKm'])
        return dict(count=len(labels), smallerMidpointPct=[t for t in regular
                    if triples[t]['midpointPct'] < ref['midpointPct']],
                    lowestMidpointPct=regular[0], closestSignature=similar[0])

    others = compare([t for t in triples if t != 'ABC'])
    neighbours = compare([t for t in triples if set(t).isdisjoint('ABC')])
    examples = ['ABC', others['lowestMidpointPct'], neighbours['lowestMidpointPct'],
                others['closestSignature'], neighbours['closestSignature']]
    tests = [dict(shiftPx=n, configurationsPerTriple=(2*n+1)**6,
                  ranges={t: sensitivity(t, n) for t in examples}) for n in (3, 5)]
    info = dict(job=JOB, window=WINDOW, look=SIDE, exploratory=True, addedAreaKm2=0, **meta,
                preview=dict(file=f'media/radar/{JOB}-arcs.svg', cropXYWH=[X, Y, W, H],
                             sha256=g.digest(svg)), anchors=anchors, focus='ABC',
                selection='Nach der Sichtung. A bis C markieren die Reihe. D bis J sind eine '
                          'manuelle Auswahl ähnlich gebogener heller Westflanken neben dunkleren '
                          'Partien. H ist kleiner und schwächer. E und F berühren sich fast. '
                          'Markiert ist jeweils die Mitte des hellen Bandes an der westlichen '
                          'Wölbung mit annähernd senkrechter Tangente. Raster ab null, x nach '
                          'rechts, y nach unten. Die ursprüngliche Sichtmarke bleibt getrennt.',
                method='Alle Dreiergruppen. Das längste Paar bildet die Enden, alphabetisch '
                       'geordnet. Differenz = erster minus zweiter Schritt. Querabstand zur '
                       'Geraden der Enden. Abstand zum Mittelpunkt der Enden auch in Prozent '
                       'der mittleren Schrittlänge. Null bedeutet eine gerade, gleichabständige '
                       'Reihe. Ähnlichkeit zu ABC über den euklidischen Abstand der drei Größen '
                       'kürzerer Schritt, längerer Schritt und Querabstand in km.',
                uncertainty='Je Punkt und Achse alle ganzzahligen Verschiebungen bis ±3 und ±5 '
                            'Pixel als Größenordnungen der sichtbaren Bandbreite. Rollen und '
                            'Reihenfolge bleiben fest, auch wenn ein anderes Paar länger wird. '
                            'Einzelne Extremwerte müssen nicht gemeinsam erreichbar sein.',
                limits='Keine vollständige Zählung, keine Signifikanz oder statistischen '
                       'Fehlergrenzen. Gruppen teilen sich Punkte. Die hellen Kanten sind keine '
                       'Objektzentren. Lokale Rasterabstände sind Näherungen. Der Rechtsblick fehlt.',
                pairsKm=pairs, triples={k: {f: round(v, 6) for f, v in row.items()}
                                        for k, row in triples.items()},
                allOtherTriples=others, withoutABC=neighbours, sensitivity=tests)
    return info, svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result, image = calculate()
    path = Path(__file__).with_suffix('.json')
    target = g.ROOT/'site'/result['preview']['file']
    if args.write:
        publish_local(result, path)
        with target.open('xb') as f:
            f.write(image)
    elif result != g.read(path) or image != target.read_bytes():
        raise SystemExit('Different comparison or preview')
    print(g.identity(result), result['allOtherTriples'], result['withoutABC'])
