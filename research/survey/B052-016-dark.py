"""Post-reading check of a dark region. Compare fixed-area silhouettes on calibrated pixels."""
import argparse
import math
from pathlib import Path

import cv2 as cv
import numpy as np

from tools import survey_grid as g, survey_review as review, visual_sheets as vs
from tools.scan_footprints import extent
from tools.survey_worker import publish_local


JOB = 'B052-016'
WINDOW = 'V052-020'
CODE = 'fddc5ca2'
TARGET = Path(__file__).with_suffix('.json')
MARK = (922, 518)
SEED = (175, 150)
PEERS = ((990, 494), (1035, 642))
PITCH = .075
SIGMAS = (2, 4, 6)
FRACTIONS = (.35, .50, .65)


def memberships(distances, count):
    """Retain exactly count pixels. Resolve boundary ties in row-major order."""
    d = distances.ravel()
    cut = np.partition(d, count-1)[count-1]
    if min(distances[0].min(), distances[-1].min(), distances[:, 0].min(), distances[:, -1].min()) <= cut:
        raise ValueError('Template reaches boundary')
    selected = d < cut
    left = count-int(selected.sum())
    selected[np.flatnonzero(d == cut)[:left]] = True
    return selected.reshape(distances.shape)


def centre(mask):
    y, x = np.nonzero(mask)
    return float(x.mean()), float(y.mean())


def silhouettes(mask):
    """Fit only angle. Set position, area and optional aspect from the same component."""
    size = int(mask.sum())
    x0, y0 = centre(mask)
    moments = cv.moments(mask.astype('uint8'), binaryImage=True)
    lo, hi = np.linalg.eigvalsh([[moments['mu20'], moments['mu11']],
                                 [moments['mu11'], moments['mu02']]])
    if lo <= 0:
        raise ValueError('Degenerate shape')
    ratio = math.sqrt(hi/lo)
    # A reduced calculation region is allowed only if no silhouette reaches its edge.
    margin = math.ceil(math.sqrt(size*ratio))+2
    xlo, ylo = max(0, int(x0)-margin), max(0, int(y0)-margin)
    local = mask[ylo:int(y0)+margin+1, xlo:int(x0)+margin+1]
    y, x = np.ogrid[ylo:ylo+local.shape[0], xlo:xlo+local.shape[1]]
    dx, dy = x-x0, y-y0
    best = {}

    def record(name, angle, distances):
        inside = memberships(distances, size)
        missed = size-int(np.count_nonzero(inside & local))
        if name not in best or missed < best[name]['missed']:
            best[name] = dict(angleDeg=angle, missed=missed,
                              errorFraction=round(missed/size, 6),
                              iou=round((size-missed)/(size+missed), 6))

    record('circle', None, dx*dx+dy*dy)
    for angle in range(180):
        t = math.radians(angle)
        c, s = math.cos(t), math.sin(t)
        u = (dx*c + dy*s)**2
        v = (dy*c - dx*s)**2
        scaled = u/(ratio*ratio)
        record('ellipse', angle, scaled+v)
        record('rectangle', angle, np.maximum(scaled, v))
        record('roundedRectangle', angle, scaled*scaled+v*v)
        if angle < 90:
            record('square', angle, np.maximum(u, v))
            record('roundedSquare', angle, u*u+v*v)
    major = 2*PITCH*math.sqrt(size*ratio/math.pi)
    return dict(models=best, equivalentCircleDiameterKm=round(major/math.sqrt(ratio), 4),
                equivalentSquareSideKm=round(PITCH*math.sqrt(size), 4),
                equivalentEllipseAxesKm=[round(major, 4), round(major/ratio, 4)])


def levels(crop):
    if crop.shape != (300, 300) or not np.isfinite(crop).all():
        raise ValueError('Need a complete 300 by 300 left crop')
    y, x = np.ogrid[:300, :300]
    d2 = (x-SEED[0])**2 + (y-SEED[1])**2
    core = float(np.median(crop[d2 < 35**2]))
    ring = float(np.median(crop[(75**2 <= d2) & (d2 < 95**2)]))
    if core >= ring:
        raise ValueError('No central darkening')
    return core, ring


def region(smooth, threshold, seed=SEED):
    """Extract the eight-connected region at the fixed seed. Do not fill holes."""
    n, labels, stats, _ = cv.connectedComponentsWithStats(
        (smooth < threshold).astype('uint8'), connectivity=8)
    key = labels[seed[1], seed[0]]
    if not key:
        return None, None, []

    def describe(i):
        x, y, w, h, count = map(int, stats[i])
        return dict(xywh=[x, y, w, h], pixels=count,
                    clipped=min(x, y, labels.shape[1]-x-w, labels.shape[0]-y-h) == 0)

    target = describe(key)
    if target['clipped'] or not np.isfinite(smooth[cv.dilate((labels == key).astype('uint8'),
                                                            np.ones((3, 3), 'uint8')) > 0]).all():
        raise ValueError('Clipped component')
    others = [describe(i) for i in range(1, n) if i != key and stats[i, cv.CC_STAT_AREA] >= 100]
    return labels == key, target, sorted(others, key=lambda a: -a['pixels'])


def position(mask, origin, shape, box):
    x, y = centre(mask)
    h, w = shape
    lat = box['north']-(origin[1]+y+.5)/h*(box['north']-box['south'])
    lon = box['west']+(origin[0]+x+.5)/w*(box['east']-box['west'])
    return dict(centreXY=[round(x+.5, 4), round(y+.5, 4)],
                latDeg=round(lat, 6), lonEastDeg=round(lon % 360, 6))


def outline(mask):
    curves, _ = cv.findContours(mask.astype('uint8'), cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)
    contour, = curves
    xy = cv.approxPolyDP(contour, 1.5, True).reshape(-1, 2)+.5
    return dict(points=' '.join(f'{x},{y}' for x, y in xy), sigmaPx=4,
                fraction=.5, tolerancePx=1.5, viewBox=[0, 0, 600, 300])


def run():
    cv.setNumThreads(1)
    source = review.path_for(JOB, review.method())
    evidence = g.read(source)
    entry, = [r for r in evidence['records'] if r['id'] == WINDOW]
    if g.identity(evidence['records']) != evidence['payload_sha256'] or not entry['sha256']['Left'].startswith(CODE):
        raise ValueError('Wrong source')
    image = vs.grid(entry, 'Left')
    reverse = vs.grid(entry, 'Right')
    h, w = entry['shape']
    x, y = [max(0, min(l-300, round(k*(l-1)/1000)-150)) for k, l in zip(MARK, (w, h))]
    crop = image[y:y+300, x:x+300]
    core, ring = levels(crop)
    bounds = extent(entry['window'], g.read(g.ROOT/'atlas/sources.json')['Left']['transform'])
    trials = []
    for sigma in SIGMAS:
        # Work on the whole window for the other two spots. Never replace NaN with a dark value.
        smooth = cv.GaussianBlur(image, (0, 0), sigma, borderType=cv.BORDER_REFLECT_101)
        for f in FRACTIONS:
            threshold = core*(1-f)+ring*f
            mask, target, others = region(smooth[y:y+300, x:x+300], threshold)
            if mask is None:
                raise ValueError('Seed outside dark component')
            central = (sigma, f) == (4, .5)
            if central:
                overlay = outline(mask)
            peers = []
            for point in PEERS:
                component, peer, _ = region(smooth, threshold, point)
                if component is not None and central:
                    peer.update(**position(component, (0, 0), entry['shape'], bounds),
                                **silhouettes(component))
                peers.append(dict(seedXY=list(point), component=peer))
            trials.append(dict(sigmaPx=sigma, fraction=f, thresholdDN=round(threshold, 6),
                               **target, areaKm2=round(target['pixels']*PITCH**2, 6),
                               **position(mask, (x, y), entry['shape'], bounds),
                               **silhouettes(mask), neighbours=others, peers=peers))
    return dict(job=JOB, window=WINDOW, code=CODE, look='Left', exploratory=True, addedAreaKm2=0,
                source=source.relative_to(g.ROOT).as_posix(), digest=evidence['payload_sha256'],
                sha256=entry['sha256'], cropOriginXY=[x, y], pitchM=75, mark=list(MARK),
                missingLeftYX=np.argwhere(~np.isfinite(image)).tolist(), validCrop=int(crop.size),
                validRight=int(np.isfinite(reverse).sum()), seedXY=list(SEED),
                coreDN=round(core, 6), ringDN=round(ring, 6), trials=trials, overlay=overlay,
                limits=['Chosen after seeing this image. Same pixels for every test. No new area or grade.',
                        'Use metric FMAP DN before display contrast. The local seed is a fixed pixel '
                        'index. Medians use radii <35 and [75,95) around it before smoothing.',
                        'Threshold = core + fraction * (ring - core). '
                        'Keep the eight-connected component below threshold without filling bright inclusions.',
                        'Same centroid, same number of pixels per model. Ellipse and rectangles use the '
                        'same ratio from second moments. Rounded models use fourth powers on both axes. '
                        'Try every integer angle in [0,90) for squares and [0,180) for elongated models, '
                        'clockwise from image right. First minimum wins. The circle has no angle.',
                        'Error is missed pixels divided by region size. Model-only pixels equal missed pixels. '
                        'IoU is intersection over union. Dimensions are equivalent-area lengths, not relief.',
                        'Neighbour components contain at least 100 pixels. Clipped means touching the crop edge. '
                        'Peer seeds are two other spots selected visually in the full window. Same thresholds. '
                        'An above-threshold seed has no measured component. Compare shapes at the middle '
                        'setting only. The seed and box coordinates of peers use the whole left grid. '
                        'xywh starts at the top-left pixel index. Centre and overlay use image-edge coordinates. '
                        'The simplified exterior contour is for display only.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    if parser.parse_args().write:
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise SystemExit('Dark-region check differs')
    print(JOB, WINDOW, g.identity(result))
