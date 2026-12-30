"""Lesson 069. Fixed comparisons and local maxima in eight matched boxes.

Use PYTHONPATH=. after the blind passes. All contour positions refer to the
original metric image. Never place a peak again on its opposite look.
"""
import argparse

import numpy as np

from tools import survey_contours as c, survey_grid as g, survey_review as review
from tools.edge_trial import bounds, load_strip
from tools.pyramid_survey import metric
from tools.survey_measure import location
from tools.survey_worker import publish_local

JOB = 'B187-296'
OUTPUT = g.SURVEY/(JOB+'-dark.json')
# Same two-block frame as B233-136. Four same-scale positions lie inside.
SIDE = 2*c.BORDER + 1 + c.STEP
FRAME = np.ones((SIDE, SIDE), dtype=bool)
FRAME[2:-2, 2:-2] = False


def grids(row, look):
    meta = dict(window=row['window'], sha256=row['sha256'][look], **bounds(row['window']))
    z = metric(load_strip(location(row['id'], look), meta), meta)
    if list(z.shape) != row['shape'] or np.isfinite(z).sum() != row['views'][look]['valid']:
        raise ValueError('Different metric grid')
    return {f: c._reduce(c._check(z), f) for f in c.FACTORS}


def target_box(best):
    f = best['radius_px']//c.RADIUS
    x, y = [int((best[k]+.5)/f-.5)-c.BORDER for k in ('x', 'y')]
    return x*f, y*f, SIDE*f


def separate(a, b):
    x, y, w = a
    u, v, s = b
    return x+w <= u or u+s <= x or y+w <= v or v+s <= y


def controls(images, factor, target, exclude):
    valid = np.logical_and.reduce([v[factor][1] for v in images.values()])
    h, w = valid.shape

    def complete(box):
        x, y = (u//factor+c.BORDER for u in box[:2])
        return all(valid[y+j, x+i] for i in (0, c.STEP) for j in (0, c.STEP))

    def texture(box):
        x, y = [u//factor for u in box[:2]]
        return {k: round(float(np.std(v[factor][0][y:y+SIDE, x:x+SIDE][FRAME], dtype=np.float64)), 6)
                for k, v in images.items()}

    if not complete(target):
        raise ValueError('Incomplete target')
    ref = texture(target)
    pool = []
    for y in range(0, h-SIDE+1, c.STEP):
        for x in range(0, w-SIDE+1, c.STEP):
            box = x*factor, y*factor, SIDE*factor
            if complete(box) and all(separate(box, a) for a in exclude):
                std = texture(box)
                dist = round(sum((std[k]-ref[k])**2 for k in g.LOOKS), 12)
                pool.append((box, std, dist))
    # No contour score in the sorting. Ties keep the global raster order.
    selected = [(target, ref, 0.)]
    for item in sorted(pool, key=lambda a: a[2]):
        if all(separate(item[0], a[0]) for a in selected):
            selected.append(item)
            if len(selected) == 9:
                break
    if len(selected) != 9:
        raise ValueError('Insufficient controls')
    return len(pool), selected


def measure(images, factor, item):
    """Only native scan centres with their whole 27-block support in the box."""
    (x, y, w), std, dist = item
    sizes, peaks = {}, {'sameScale': {}, 'allScales': {}}
    fixed = {}
    for f in c.FACTORS:
        # Keep the original lattice even if the box starts between samples.
        if x % f or y % f or w < (2*c.BORDER+1)*f:
            continue
        if x % (f*c.STEP) or y % (f*c.STEP):
            raise ValueError('Different raster phase')
        n = w//f-2*c.BORDER
        j, i = np.mgrid[0:n:c.STEP, 0:n:c.STEP]
        xs, ys = i.ravel()+x//f+c.BORDER, j.ravel()+y//f+c.BORDER
        sizes[str(f*c.RADIUS)] = len(xs)
        responses = {}
        for k, data in images.items():
            a, valid = data[f]
            if not valid[ys, xs].all():
                raise ValueError('Missing support')
            name, values, _ = next(c._responses(a, xs, ys))
            if name != 'dark':
                raise ValueError('Different metric')
            responses[k] = values
        if f == factor:
            fixed = dict(x=(xs[0]+.5)*f-.5, y=(ys[0]+.5)*f-.5, radiusPx=f*c.RADIUS,
                         scores={k: c._score(v[0]) for k, v in responses.items()})
        for k, v in responses.items():
            idx = int(v.argmax())
            winner = dict(x=(xs[idx]+.5)*f-.5, y=(ys[idx]+.5)*f-.5, radiusPx=f*c.RADIUS,
                          scores={s: c._score(a[idx]) for s, a in responses.items()})
            for label, result in peaks.items():
                if label == 'sameScale' and f != factor:
                    continue
                # Same minimum and tie handling as survey_contours.scan.
                if v[idx] > max(1e-4, result.get(k, (0,))[0]):
                    result[k] = float(v[idx]), winner
    return dict(originPx=[x, y], frameStdDN=std, distanceSquared=dist, testedByRadiusPx=sizes,
                fixed=fixed, **{key: {k: values.get(k, (0, None))[1] for k in g.LOOKS}
                                 for key, values in peaks.items()})


def compare(images, key, side, best, exclude):
    other = g.LOOKS[1-g.LOOKS.index(side)]
    factor = best['radius_px']//c.RADIUS
    count, picks = controls(images, factor, target_box(best), exclude)
    actual, *matched = [measure(images, factor, item) for item in picks]
    fixed = actual['fixed']
    if (fixed['scores'] != {side: best['score'], other: best['opposite']}
            or (fixed['x'], fixed['y']) != (best['x'], best['y'])
            or actual['allScales'][side] != fixed):
        raise ValueError('Different dark centre')
    summary = {}
    for method in ('fixed', 'sameScale', 'allScales'):
        centres = [r[method] if method == 'fixed' else r[method][side] for r in matched]
        values = [v['scores'][other] for v in centres if v]
        summary[method] = dict(available=len(values), reverseMax=max(values, default=None),
                               atLeast=sum(v >= best['opposite'] for v in values))
    return dict(window=key, look=side, opposite=other, boxSidePx=SIDE*factor, eligibleTranslations=count,
                target=actual, controls=matched, comparison=summary)


def calculate():
    path = review.path_for(JOB, review.method())
    source = g.read(path)
    if (source['job'] != JOB or source['method'] != review.method()
            or g.identity(source['records']) != source['payload_sha256']):
        raise ValueError('Different source')
    candidates, tests = [], []
    for row in source['records']:
        matches = {}
        for side, view in row['views'].items():
            hit = view['contours']['dark']['best'] if view else None
            back = hit['opposite'] if hit else None
            candidates.append(dict(window=row['id'], look=side, opposite=back))
            if back is not None and back > 0 and hit['score'] > 0:
                matches[side] = hit
        if matches:
            images = {k: grids(row, k) for k in g.LOOKS}
            exclude = [target_box(b) for b in matches.values()]
            for side, best in matches.items():
                tests.append(compare(images, row['id'], side, best, exclude))
    return dict(job=JOB, lesson='069-dark-137', method=c.METHOD, source=path.relative_to(g.ROOT).as_posix(),
                payload_sha256=source['payload_sha256'], plan=g.digest((g.SURVEY/(JOB+'-relief-plan.md')).read_bytes()),
                frameBlocks=int(FRAME.sum()), candidates=candidates, tests=tests, addedAreaKm2=0,
                note='Je positives Zentrum mit positivem Gegenwert eine eigene Probe. Auswahl wie in '
                     'B233-136 anhand der Streuung im äußeren Rahmen beider Bilder. Jeweils acht '
                     'vollständige, getrennte Quadrate außerhalb aller Zielquadrate im Fenster. '
                     'Getrennte Proben können sich überdecken. Nach Sichtung präzisiert wurden die '
                     'Lage des Zielpunkts an der ersten gültigen Rasterposition und die Suche nach '
                     'Maxima bei gleichem Radius und über alle in das Quadrat passenden Radien. '
                     'null bedeutet kein positives Maximum. Für jedes Maximum wird der Gegenwert '
                     'an genau derselben Stelle und Größe gemessen. Die Zahl der Positionen bleibt '
                     'kleiner als bei der Auswahl der Fenstermaxima. Keine unabhängige Bestätigung.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    if args.write:
        publish_local(result, OUTPUT)
    elif result != g.read(OUTPUT):
        raise SystemExit('Different matched controls')
    print(JOB, g.identity(result))
