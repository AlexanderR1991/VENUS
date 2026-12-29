"""Additional stereo coverage and fixed diagnostics for one left-only survey batch."""
import argparse
import json

import cv2 as cv
import numpy as np

from tools import survey_directions as direction
from tools import survey_review as review
from tools.edge_trial import load_strip
from tools.pyramid_north_stereo import check
from tools.pyramid_strip import check_layout
from tools.pyramid_survey import CACHE
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import square_pixels
from tools.survey import batches, products
from tools.survey_alpha import read_crop
from tools.survey_grid import ROOT, SURVEY, digest, read, receipt, validate, version
from tools.survey_worker import publish_local


def stereo_extent(tiles):
    check_layout(tiles)
    x, y, w, h = tiles[0]['window']
    source = read(ROOT/'atlas/sources.json')['Left']['transform']
    if source[:6] != [75, 0, -19009775.9367, 0, -75, 8871191.6025]:
        raise ValueError('Check FMAP registration')
    shift = (source[5]-8138891.6025)/75
    if abs(shift-9764) > 1e-8 or y < 9764 or y-9764+h > 173307:
        raise ValueError('Outside the stereo product')
    return [x, y-9764, w*len(tiles), h]


def stereolook(job, extent, download):
    path = CACHE/(job+'-stereo.raw')
    if download:
        pixels = read_crop(URL, ETAG, extent, 173307, 8138891.6025)
        if path.exists() and path.read_bytes() != pixels.tobytes():
            raise ValueError('Different stereo download')
        if not path.exists():
            with path.open('xb') as f:
                f.write(pixels.tobytes())
    return np.frombuffer(path.read_bytes(), np.uint8).reshape(extent[3], extent[2])


def fixed_directions(raw, hits):
    grid = direction._resize(raw, 1536)
    results = []
    for hit in hits:
        name = hit['field']
        x, y = (int(name[1])-1)*384, (ord(name[0])-65)*384
        z = grid[y:y+384, x:x+384]
        results.append(dict(field=name, angles=hit['angles'], km=hit['km'],
                            stereo=direction.fixed(z, hit) if direction._valid(z) else None))
    return results


def exact_pose(left, best):
    """Recover a unique original proposal from the left look alone, before rounding."""
    from tools.pyramid_layers import metrics, pyramid_scan

    found = set()

    def observe(poses, scores):
        for (x, y, d, angle, via), values in zip(poses, scores, strict=True):
            if (round(x, 3), round(y, 3), round(d, 3), round(angle, 3) % 90, via) != (
                    best['x'], best['y'], best['side_px'], best['deg'], best['via']):
                continue
            if all(best[k] == v for k, v in metrics(values).items()):
                found.add((x, y, d, angle))

    _, counts = pyramid_scan(left, observe=observe)
    replay = counts['best']
    if (len(found) != 1 or not replay or
            any(best[k] != v for k, v in replay.items())):
        raise ValueError('No unique original proposal for stereo replay')
    x, y, d, angle = found.pop()
    return dict(x=x, y=y, side_px=d, deg=angle)


def fixed_pose(left, other, best):
    """Keep earlier receipts stable and retain both results on a rounding discrepancy."""
    rounded = check(left, best, 0)
    if rounded['central'] == best['score']:
        return dict(left=rounded, stereo=check(other, best, 0))
    pose = exact_pose(left, best)
    verified = check(left, pose, 0)
    if verified['central'] != best['score']:
        raise ValueError('Original pose no longer reproduces')
    return dict(left=verified, stereo=check(other, pose, 0),
                replay=dict(exactPose=pose, roundedLeft=rounded, roundedStereo=check(other, best, 0)))


def run(job, download=False):
    cv.setNumThreads(1)
    spec = version()
    base = read(receipt(job, spec))
    validate(base, spec)
    rows = batches(products()[0])[job]
    method = review.method()
    follow = read(review.path_for(job, method))
    review.validate(follow, job, rows, method)
    if any(r['shape'] != [768, 1536] or r['views']['Right']['state'] != 'no_data'
           for r in rows):
        raise ValueError('Expected left-only views on the standard 1536 by 768 grid')
    tiles = [r['tile'] for r in base['records']]
    extent = stereo_extent(tiles)
    a = stereolook(job, extent, download)
    w = tiles[0]['window'][2]
    records = []
    for i, t in enumerate(tiles):
        key = t['id']
        raw = load_strip(CACHE/(key+'-Left.png'), dict(window=t['window'], sha256=t['Left']))
        view = follow['records'][i]['views']['Left']
        best = base['records'][i]['standard']['Left']['counts']['pyramid']['best']
        stereo = a[:, i*w:(i+1)*w]
        grid = square_pixels(stereo, 1536)
        comparison = fixed_pose(square_pixels(raw, 1536), grid, best)
        records.append(dict(id=key, valid=int(np.isfinite(grid).sum()), sha256=digest(stereo.tobytes()),
                            pose=best, **comparison,
                            directions=fixed_directions(stereo, view['directions']['hits'])))
    return dict(job=job, method='fixed-left-stereo-v1', url=URL, etag=ETAG, window=extent,
                sha256=digest(a.tobytes()), survey=base['payload_sha256'],
                review=follow['payload_sha256'], addedAreaKm2=0, records=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job')
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    evidence = run(args.job, args.download)
    target = SURVEY/(args.job+'-stereo.json')
    if args.write:
        publish_local(evidence, target)
    elif read(target) != evidence:
        raise SystemExit('Stereo diagnostics changed')
    print(json.dumps({row['id']: row['valid'] for row in evidence['records']}))
