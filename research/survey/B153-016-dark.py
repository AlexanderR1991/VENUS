"""Lesson 113. Does the fixed dark-component extraction isolate the marked notch?"""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import survey_grid as g, survey_review as review, visual_sheets as vs
from tools.survey_worker import publish_local


JOB = 'B153-016'
WINDOW = 'V153-019'
CODE = '956591e9'
MARKS = ((710, 739), (713, 740))
TARGET = Path(__file__).with_suffix('.json')
PLAN = g.SURVEY / (JOB+'-plan.md')
METHOD = g.SURVEY / 'B052-016-dark.py'
prior = runpy.run_path(str(METHOD))
# The first mark is centred in this pair. The northern crop was against a window edge.
SEED = (150, 150)
prior['levels'].__globals__['SEED'] = SEED


def component(smooth, threshold):
    """Describe even edge contacts rejected by the original extraction, without fitting them."""
    _, labels, stats, _ = cv.connectedComponentsWithStats(
        (smooth < threshold).astype('uint8'), connectivity=8)
    key = labels[SEED[1], SEED[0]]
    if not key:
        return None
    mask = labels == key
    x, y, w, h, count = map(int, stats[key])
    clipped = min(x, y, 300-x-w, 300-y-h) == 0
    if not clipped:
        original, _, _ = prior['region'](smooth, threshold, SEED)
        if not np.array_equal(mask, original):
            raise ValueError('Different component')
    u, v = SEED
    yy, xx = np.ogrid[:300, :300]
    beyond = (xx-u)**2 + (yy-v)**2 >= 95**2
    return dict(pixels=count, xywh=[x, y, w, h], clipped=clipped,
                centroidXY=[round(k, 4) for k in prior['centre'](mask)],
                inFirstField=int(mask[v-32:v+33, u-32:u+33].sum()),
                beyondRing=int(mask[beyond].sum()))


def probe(image, origin):
    x, y = origin
    crop = image[y:y+300, x:x+300]
    report = dict(validCrop=int(np.isfinite(crop).sum()), trials=[])
    if report['validCrop'] != 90000:
        return dict(**report, status='incomplete')
    # Also retain the two diagnostic values when the original routine stops early.
    yy, xx = np.ogrid[:300, :300]
    d2 = (xx-SEED[0])**2 + (yy-SEED[1])**2
    core = float(np.median(crop[d2 < 35**2]))
    ring = float(np.median(crop[(75**2 <= d2) & (d2 < 95**2)]))
    report.update(coreDN=core, ringDN=ring)
    try:
        levels = prior['levels'](crop)
    except ValueError as exc:
        if str(exc) != 'No central darkening' or core < ring:
            raise
        return dict(**report, status='noCentralDarkening')
    if levels != (core, ring):
        raise ValueError('Different reference levels')
    for sigma in prior['SIGMAS']:
        smooth = cv.GaussianBlur(image, (0, 0), sigma, borderType=cv.BORDER_REFLECT_101)
        view = smooth[y:y+300, x:x+300]
        if not np.isfinite(view).all():
            raise ValueError('Missing smoothed pixels')
        for f in prior['FRACTIONS']:
            threshold = core*(1-f) + ring*f
            report['trials'].append(dict(sigmaPx=sigma, fraction=f, thresholdDN=round(threshold, 6),
                                         component=component(view, threshold)))
    return dict(**report, status='sampled')


def run():
    cv.setNumThreads(1)
    source = review.path_for(JOB, review.method())
    evidence = g.read(source)
    entry, = [r for r in evidence['records'] if r['id'] == WINDOW]
    if g.identity(evidence['records']) != evidence['payload_sha256'] or not entry['sha256']['Left'].startswith(CODE):
        raise ValueError('Wrong source')
    h, w = entry['shape']
    points = [[round(a*(w-1)/1000), round(b*(h-1)/1000)] for a, b in MARKS]
    origin = [p-s for p, s in zip(points[0], SEED)]
    views = {k: probe(vs.grid(entry, k), origin) for k in ('Left', 'Right')}
    return dict(job=JOB, window=WINDOW, code=CODE, look='Left', addedAreaKm2=0,
                source=source.relative_to(g.ROOT).as_posix(), digest=evidence['payload_sha256'],
                sha256=entry['sha256'], plan=g.digest(PLAN.read_bytes()), method=g.digest(METHOD.read_bytes()),
                marks=list(map(list, MARKS)), pixels=points, cropOriginXY=origin, seedXY=list(SEED),
                views=views, modelsCompared=False,
                limits=['Both marks refer to the same Left image. Only the first sets the seed in both looks.',
                        'Use metric FMAP grey levels before display contrast. Medians use radii <35 and '
                        '[75,95) around the seed. Stop per look if the core is at least as bright as the ring.',
                        'Count the eight-connected component below each original threshold. '
                        'Centroid and xywh use zero-based crop indices. Clipped components touch a crop edge.',
                        'InFirstField counts pixels in the original 65 by 65 field. BeyondRing counts pixels '
                        'at radii >=95. Both are descriptions, not new selection thresholds.',
                        'All nine Left components join the broad dark band. Four reach an edge. '
                        'The notch has no separate outline to fit. The Right core is brighter than its ring. '
                        'No search for a shifted counterpart. No change of grade.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise SystemExit('Notch check differs')
    print(JOB, WINDOW, g.identity(result))
