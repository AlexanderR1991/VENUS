"""Exploratory paired background match for the two V233-137 dark maxima.

Run with PYTHONPATH=. after blind review. The relative positions of the
two centres and their radius stay fixed across looks and comparisons.
"""
import argparse

import numpy as np

from tools import survey_contours as c, survey_grid as g, survey_review as review
from tools.edge_trial import bounds, load_strip
from tools.pyramid_survey import metric
from tools.survey_measure import location
from tools.survey_worker import publish_local

JOB, WINDOW = 'B233-136', 'V233-137'
OUTPUT = g.SURVEY/(JOB+'-dark.json')
FACTOR = 4
# A translated pair of 27 x 27 samples has a 30 x 30 bounding box.
SIDE = 2*c.BORDER + 1 + c.STEP
FRAME = np.ones((SIDE, SIDE), dtype=bool)
FRAME[2:-2, 2:-2] = False  # outside both radii of 11 blocks in the score


def grid(row, look):
    meta = dict(window=row['window'], sha256=row['sha256'][look], **bounds(row['window']))
    z = metric(load_strip(location(WINDOW, look), meta), meta)
    if list(z.shape) != row['shape'] or np.isfinite(z).sum() != row['views'][look]['valid']:
        raise ValueError('Different metric grid')
    return c._reduce(c._check(z), FACTOR)


def separate(a, b):
    return max(abs(u-v) for u, v in zip(a, b, strict=True)) >= SIDE


def calculate():
    path = review.path_for(JOB, review.method())
    source = g.read(path)
    if (source['job'] != JOB or source['method'] != review.method()
            or g.identity(source['records']) != source['payload_sha256']):
        raise ValueError('Different source')
    row, = (r for r in source['records'] if r['id'] == WINDOW)
    best = {k: row['views'][k]['contours']['dark']['best'] for k in g.LOOKS}
    expected = [(1337.5, 233.5), (1349.5, 221.5)]
    if [(b['x'], b['y']) for b in best.values()] != expected or any(
            b['radius_px'] != c.RADIUS*FACTOR for b in best.values()):
        raise ValueError('Different maxima')
    # Upper left of the common box, zero-based 4-pixel block indices.
    origin = (321, 42)
    images = {k: grid(row, k) for k in g.LOOKS}
    valid = np.logical_and.reduce([v for _, v in images.values()])
    h, w = valid.shape

    def roughness(pos):
        x, y = pos
        return {k: round(float(np.std(a[y:y+SIDE, x:x+SIDE][FRAME], dtype=np.float64)), 6)
                for k, (a, _) in images.items()}

    # All four corners have complete 27 x 27 support. This covers the full box.
    def complete(pos):
        x, y = (v+c.BORDER for v in pos)
        return all(valid[y+j, x+i] for i in (0, c.STEP) for j in (0, c.STEP))

    if not complete(origin):
        raise ValueError('Incomplete target')
    target = roughness(origin)

    def distance(pos):
        values = roughness(pos)
        return round(sum((values[k]-target[k])**2 for k in g.LOOKS), 12)

    candidates = [(x, y) for y in range(0, h-SIDE+1, c.STEP)
                  for x in range(0, w-SIDE+1, c.STEP)
                  if separate((x, y), origin) and complete((x, y))]
    # Stable ties retain raster order. No score enters the matching.
    picks = [origin]
    for pos in sorted(candidates, key=distance):
        if all(separate(pos, p) for p in picks):
            picks.append(pos)
            if len(picks) == 9:
                break
    if len(picks) != 9:
        raise ValueError('Insufficient non-overlapping controls')

    def measure(pos):
        x, y = pos
        centres = np.array([[x+c.BORDER, y+c.BORDER+c.STEP], [x+c.BORDER+c.STEP, y+c.BORDER]])
        points = ((centres+.5)*FACTOR-.5).tolist()
        scores = {}
        for k, (a, _) in images.items():
            family, values, _ = next(c._responses(a, *centres.T))
            if family != 'dark':
                raise ValueError('Different contour order')
            scores[k] = [c._score(value) for value in values]
        return dict(originPx=[x*FACTOR, y*FACTOR], centresPx=points, frameStdDN=roughness(pos),
                    distanceSquared=distance(pos), scores=scores)

    actual, *controls = map(measure, picks)
    if actual['centresPx'] != [list(p) for p in expected]:
        raise ValueError('Centre mismatch')
    comparisons = {}
    for i, side in enumerate(g.LOOKS):
        opposite = g.LOOKS[1-i]
        if (actual['scores'][side][i] != best[side]['score'] or
                actual['scores'][opposite][i] != best[side]['opposite']):
            raise ValueError('Replay mismatch')
        back = [r['scores'][opposite][i] for r in controls]
        comparisons[side] = dict(opposite=opposite, atFixedCentre=best[side]['opposite'],
                                 controlMax=max(back), atLeast=sum(v >= best[side]['opposite'] for v in back))
    return dict(job=JOB, window=WINDOW, source=path.relative_to(g.ROOT).as_posix(),
                payload_sha256=source['payload_sha256'], lesson='004-lada-dark', method=c.METHOD,
                exploratory=True, addedAreaKm2=0, factor=FACTOR, radiusPx=FACTOR*c.RADIUS,
                boxSidePx=FACTOR*SIDE, frameBlocks=int(FRAME.sum()), eligibleTranslations=len(candidates),
                centreOrder=list(g.LOOKS), target=actual, controls=controls, reverse=comparisons,
                note='Nach Sichtung gewählt. Der Außenrahmen aus zwei Blockreihen um beide Maxima '
                     'bleibt außerhalb beider Helligkeitsproben. Seine DN-Streuung je Blick dient als '
                     'Näherung für die Bildtextur. Die acht nächsten vollständigen Vergleichsflächen '
                     'nach quadratischem Abstand dieser beiden Werte sind untereinander und vom '
                     'Ziel getrennt. Die beiden Zentren innerhalb jeder Fläche überlappen sich. '
                     'Die Maxima wurden im selben Fenster ausgesucht. Keine unabhängige Bestätigung.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    if args.write:
        publish_local(result, OUTPUT)
    elif result != g.read(OUTPUT):
        raise SystemExit('Different matched controls')
    print(JOB, WINDOW, g.identity(result), result['reverse'])
