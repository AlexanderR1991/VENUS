"""Reproduce the strongest local refinement and check its unchanged pose.

Offline, from the repository root with PYTHONPATH=. No fitting in the other look.
"""
import argparse
import math
import runpy

import cv2 as cv
import numpy as np

from tools import pyramid_refine as refine, survey_grid as g, survey_review as review
from tools import survey_stereo, visual_sheets
from tools.edge_trial import bounds
from tools.pyramid_atlas import point
from tools.pyramid_layers import verify
from tools.pyramids import prepare, square_pixels
from tools.survey import examine
from tools.survey_worker import publish_local

JOB = 'B079-000'
neighbourhood = runpy.run_path(str(g.SURVEY/'B078-240-refine.py'))['neighbourhood']


def select(records):
    """First maximum in validated raster order, then Left before Right."""
    choices = []
    for i, record in enumerate(records):
        for look in ('Left', 'Right'):
            view = record['views'][look]
            best = view and view['shapes']['refineBest']
            if best is not None:
                choices.append((i, look, best))
    if not choices:
        raise ValueError('No local refinement to check')
    return max(choices, key=lambda row: row[2]['score'])


def control(batch, numeric, i, look):
    job = batch['job']
    other = 'Right' if look == 'Left' else 'Left'
    record = numeric['records'][i]
    if record['views'][other] is not None:
        return other, record['sha256'][other], visual_sheets.grid(record, other)
    proof = g.read(g.SURVEY/f'{job}-stereo.json')
    tiles = [r['tile'] for r in batch['records']]
    if (proof['job'] != job or proof['survey'] != batch['payload_sha256']
            or proof['review'] != numeric['payload_sha256']
            or proof['window'] != survey_stereo.stereo_extent(tiles)):
        raise ValueError('Different stereo source')
    raw = survey_stereo.stereolook(job, proof['window'], False)
    region = list(survey_stereo.stereo_tiles(raw, tiles))[i]
    item = proof['records'][i]
    if (g.digest(raw.tobytes()) != proof['sha256'] or item['id'] != record['id']
            or g.digest(region.tobytes()) != item['sha256']):
        raise ValueError('Different stereo data')
    return 'Stereo', item['sha256'], square_pixels(region, record['shape'][1])


def run(job=JOB, *, tied_window=None, plan=None):
    cv.setNumThreads(1)
    spec, method = g.version(), review.method()
    base = g.receipt(job, spec)
    batch = g.read(base)
    g.validate(batch, spec)
    if batch['job'] != job:
        raise ValueError('Different batch')
    rows = [examine(r['standard'], r['tile'], r['refined'], r['modules'],
                    [base.relative_to(g.ROOT).as_posix()]*3, job) for r in batch['records']]
    source = review.path_for(job, method)
    numeric = g.read(source)
    review.validate(numeric, job, rows, method)
    i, look, reference = select(numeric['records'])
    if tied_window is not None:
        # Keep the original result by default. Only allow another equal maximum.
        i, = (j for j, r in enumerate(numeric['records']) if r['id'] == tied_window)
        _, other_look, other_best = select([numeric['records'][i]])
        if other_best['score'] != reference['score']:
            raise ValueError('Not a tied maximum')
        look, reference = other_look, other_best
    record = numeric['records'][i]
    primary = visual_sheets.grid(record, look)
    baseline, additions, counts = refine.scan(primary)
    best = counts.pop('best')
    shapes = record['views'][look]['shapes']
    proposal = {k: v for k, v in reference.items() if k != 'opposite'}
    if (not best or not proposal.items() <= best.items()
            or len(baseline) != shapes['standardHits']
            or len(baseline)+len(additions) != shapes['refineHits']
            or counts['poses'] != shapes['localPoses'] or counts['proposals'] != shapes['standardTests']):
        raise ValueError('Refinement differs from the registered search')
    detail, pose = neighbourhood(primary, best)
    other, checksum, secondary = control(batch, numeric, i, look)
    data, mask = prepare(secondary)
    if other != 'Stereo':
        rounded = verify(data, mask, *(best[k] for k in ('x', 'y', 'side_px', 'deg')))
        if (rounded and rounded['score']) != reference['opposite']:
            raise ValueError('Different registered opposite score')
    # Preserve the unrounded winning pose even if the stored-angle score differs.
    fixed = verify(data, mask, *pose)
    radius = .93*pose[2]+2
    u, v = (slice(math.floor(q-radius), math.ceil(q+radius)+1) for q in pose[:2])
    support = secondary[v, u]
    if (fixed is not None) != bool(np.isfinite(support).all()):
        raise ValueError('Different validity mask')
    # Crop at the same origin in both images, including at the frame boundary.
    x, y = [max(0, min(n-300, round(q+.5)-150)) for q, n in zip(pose[:2], primary.shape[::-1])]
    crops = [z[y:y+300, x:x+300] for z in (primary, secondary)]
    if any(c.shape != (300, 300) for c in crops):
        raise ValueError('Incomplete preview geometry')
    image = visual_sheets.overview(np.hstack(crops), 1)
    names = dict(Left='Linksblick', Right='Rechtsblick', Stereo='Stereo')
    title = f"{record['id']} · {names[look]} / {names[other]}"
    svg = visual_sheets.plate(image).replace('Sichtprüfung / Gegenblick', title)
    evidence = dict(job=job, id=record['id'], look=look, source=source.relative_to(g.ROOT).as_posix(),
                    plan=g.digest((plan or g.SURVEY/f'{job}-plan.md').read_bytes()),
                    review=numeric['payload_sha256'], survey=batch['payload_sha256'],
                    window=record['window'], shape=record['shape'], addedAreaKm2=0,
                    primarySha256=record['sha256'][look], controlLook=other, controlSha256=checksum,
                    parameters=dict(seed_min=refine.SEED_MIN, limit=refine.LIMIT, offset=refine.OFFSET,
                                    stretch=refine.STRETCH, turn=refine.TURN, min_pass=refine.MIN_PASS,
                                    min_centres=refine.MIN_CENTRES),
                    counts=counts, best=dict(best, **point(best, bounds(record['window']), primary.shape)),
                    **detail, control=fixed, controlSupport=dict(shape=list(support.shape),
                        valid=int(np.isfinite(support).sum())),
                    image=f'media/radar/{job}-refine.svg', origin=[x, y], controlValidInCrop=int(np.isfinite(crops[1]).sum()))
    return evidence, svg


def main(job=JOB):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    result, preview = run(job)
    output, image = g.SURVEY/f'{job}-refine.json', g.ROOT/'site'/result['image']
    if write:
        publish_local(result, output)
        with image.open('x', encoding='utf-8') as stream:
            stream.write(preview)
    elif result != g.read(output) or preview != image.read_text(encoding='utf-8'):
        raise SystemExit('Refinement measurements or preview differ')
    print(job, g.identity(result), result['best'], result['controlLook'], result['control'])


if __name__ == '__main__':
    main()
