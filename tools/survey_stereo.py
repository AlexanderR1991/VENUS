"""Additional stereo coverage and fixed diagnostics for one left-only survey batch."""
import argparse
import json

import cv2 as cv
import numpy as np

from tools import survey_directions as direction
from tools import survey_review as review
from tools.edge_trial import load_strip
from tools.planet_context import template_poses
from tools.pyramid_layers import metrics, pyramid_scan
from tools.pyramid_north_stereo import check
from tools.pyramid_strip import check_layout
from tools.pyramid_survey import CACHE
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import square_pixels
from tools.survey import batches, products
from tools.survey_alpha import read_crop
from tools.survey_grid import ROOT, SURVEY, WIDTH, digest, read, receipt, validate, version
from tools.survey_worker import publish_local


def stereo_extent(tiles):
    check_layout(tiles, variable_width=True)
    x, y, _, h = tiles[0]['window']
    w = sum(t['window'][2] for t in tiles)
    source = read(ROOT/'atlas/sources.json')['Left']['transform']
    if source[:6] != [75, 0, -19009775.9367, 0, -75, 8871191.6025]:
        raise ValueError('Check FMAP registration')
    shift = (source[5]-8138891.6025)/75
    if abs(shift-9764) > 1e-8 or y < 9764 or y-9764+h > 173307 or x+w > WIDTH:
        raise ValueError('Outside the stereo product')
    return [x, y-9764, w, h]


def stereo_tiles(raw, tiles):
    """Keep the original column boundaries before correcting each tile separately."""
    origin, _, width, height = stereo_extent(tiles)
    if raw.shape != (height, width) or raw.dtype != np.uint8:
        raise ValueError('Unexpected stereo strip')
    for tile in tiles:
        x, _, w, _ = tile['window']
        yield raw[:, x-origin:x-origin+w]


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


def fixed_directions(raw, hits, width=1536):
    # Match the historical 1536 ± 1 pixel rule in survey_directions.scan.
    width = 1536 if abs(width-1536) <= 1 else width
    grid = direction._resize(raw, width)
    n = direction.N
    results = []
    for hit in hits:
        name = hit['field']
        x, y = (int(name[1:])-1)*n, (ord(name[0])-65)*n
        if x < 0 or y < 0 or x+n > width or y+n > len(grid):
            raise ValueError('Direction field outside the corrected grid')
        z = grid[y:y+n, x:x+n]
        results.append(dict(field=name, angles=hit['angles'], km=hit['km'],
                            stereo=direction.fixed(z, hit) if direction._valid(z) else None))
    return results


def recover_pose(left, best):
    """Recover a unique original proposal from the verified left look only.

    pyramid_scan computes all five metrics before rounding the pose for storage.
    Match its serialization exactly. Never tune an angle against either score.
    """
    matches = []

    def observe(poses, values):
        for (x, y, d, angle, via), row in zip(poses, values, strict=True):
            saved = dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                         deg=round(angle, 3) % 90, via=via, **metrics(row))
            if saved.items() <= best.items():
                matches.append(dict(x=x, y=y, side_px=d, deg=angle, via=via))

    kept, counts = pyramid_scan(left, observe=observe)
    registered = kept if best.get('kind') == 'pyramid' else [counts['best']]
    if len(matches) != 1 or not any(p and p.items() <= best.items() for p in registered):
        raise ValueError('Recorded pose has no unique matching left maximum')
    return matches[0]


def fixed_pair(left, stereo, best):
    """Preserve the published pose. Record evaluatedPose only on exact recovery."""
    pose = best
    result = check(left, pose, 0)
    if result['central'] != best['score']:
        pose = recover_pose(left, best)
        result = check(left, pose, 0)
        if result['central'] != best['score']:
            raise ValueError('Recorded pose no longer reproduces')
    pair = dict(pose=best, left=result, stereo=check(stereo, pose, 0))
    if pose is not best:
        pair['evaluatedPose'] = pose
    return pair


def compare_tile(raw, stereo, row, best, hits):
    """Apply the registered metric grid to both looks, including any partial field."""
    if raw.shape != stereo.shape or list(raw.shape[::-1]) != row['window'][2:]:
        raise ValueError('Mismatched stereo tile')
    width = row['shape'][1]
    grid = square_pixels(stereo, width)
    return dict(id=row['id'], valid=int(np.isfinite(grid).sum()), sha256=digest(stereo.tobytes()),
                **fixed_pair(square_pixels(raw, width), grid, best),
                directions=fixed_directions(stereo, hits, width))


def run(job, download=False):
    cv.setNumThreads(1)
    spec = version()
    base = read(receipt(job, spec))
    validate(base, spec)
    rows = batches(products()[0])[job]
    method = review.method()
    follow = read(review.path_for(job, method))
    review.validate(follow, job, rows, method)
    if any(r['shape'][0] != 768 or r['views']['Right']['state'] != 'no_data'
           for r in rows):
        raise ValueError('Expected left-only views in a full-height survey band')
    tiles = [r['tile'] for r in base['records']]
    extent = stereo_extent(tiles)
    a = stereolook(job, extent, download)
    records = []
    for row, source, measured, stereo in zip(rows, base['records'], follow['records'],
                                             stereo_tiles(a, tiles), strict=True):
        t = source['tile']
        key = t['id']
        if row['id'] != key or row['window'] != t['window'] or row['shape'] != source['standard']['shape']:
            raise ValueError('Mismatched registered geometry')
        raw = load_strip(CACHE/(key+'-Left.png'), dict(window=t['window'], sha256=t['Left']))
        view = measured['views']['Left']
        # Use the same identifiers and poses as the atlas, including retained hits.
        # counts.pyramid.best is only the strongest subthreshold proposal.
        for marker, _, pose in template_poses(key, {'Left': source['standard']['Left']}):
            result = compare_tile(raw, stereo, row, pose, view['directions']['hits'])
            records.append(dict(result, id=marker))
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
