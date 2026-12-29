"""Replay the rejected V078-242 neighbourhood and one fixed StereoLook pose.

Run offline with PYTHONPATH=. from the repository root. No search in StereoLook.
"""
import argparse
import math

import cv2 as cv
import numpy as np

from tools import pyramid_refine as refine, survey_grid as g, survey_review as review
from tools import survey_stereo, visual_sheets
from tools.edge_trial import bounds
from tools.pyramid_atlas import point
from tools.pyramid_layers import measure, metrics, pyramid_scan, verify
from tools.pyramids import prepare, square_pixels
from tools.survey_worker import publish_local

JOB = 'B078-240'
KEY = 'V078-242'
IMAGE = f'media/radar/{JOB}-refine.svg'


def neighbourhood(left, best):
    """Recover the original proposal before angle rounding, then replay its stencil."""
    seeds = []

    def observe(poses, values):
        for pose, value in zip(poses, values, strict=True):
            if ([round(float(v), 5) for v in pose[:4]] == best['seed']
                    and round(float(value[0]), 5) == best['seed_score']
                    and refine.SEED_MIN <= value[0] < refine.LIMIT):
                seeds.append(dict(pose=pose[:4], via=pose[4], score=float(value[0])))

    pyramid_scan(left, observe=observe)
    seed, = seeds
    data, mask = prepare(left)
    if refine.refine_seed(seed, data, mask) != best:
        raise ValueError('Refinement seed does not reproduce the maximum')
    poses = list(refine.nearby(*seed['pose'], mask))
    values = measure(data, poses)
    winner = int(values[:, 0].argmax())
    trials = [dict(x=x, y=y, side_px=d, deg=t, **metrics(value),
                   passed=bool(value[0] >= refine.LIMIT))
              for (x, y, d, t), value in zip(poses, values, strict=True)]
    passed = [r for r in trials if r['passed']]
    centres = {(r['x'], r['y']) for r in passed}
    if (len(trials), len(passed), len(centres)) != (best['tested'], best['passed'], best['centres']):
        raise ValueError('Different neighbourhood support')
    return dict(seedRoute=seed['via'], bestIndex=winner, trials=trials), poses[winner]


def run():
    cv.setNumThreads(1)
    spec, method = g.version(), review.method()
    batch = g.read(g.receipt(JOB, spec))
    g.validate(batch, spec)
    source = review.path_for(JOB, method)
    numeric = g.read(source)
    proof = g.read(g.SURVEY/f'{JOB}-stereo.json')
    tiles = [r['tile'] for r in batch['records']]
    if (not batch['job'] == proof['job'] == numeric['job'] == JOB or numeric['method'] != method
            or proof['survey'] != batch['payload_sha256']
            or not proof['review'] == numeric['payload_sha256'] == g.identity(numeric['records'])
            or proof['window'] != survey_stereo.stereo_extent(tiles)):
        raise ValueError('Different registered measurements')
    index, = (i for i, t in enumerate(tiles) if t['id'] == KEY)
    tile = tiles[index]
    record = numeric['records'][index]
    if (record['id'] != KEY or record['window'] != tile['window'] or record['sha256']['Left'] != tile['Left']
            or record['shape'] != batch['records'][index]['standard']['shape']):
        raise ValueError('Different source geometry or pixels')
    left = visual_sheets.grid(record, 'Left')
    baseline, additions, counts = refine.scan(left)
    best = counts.pop('best')
    reference = record['views']['Left']['shapes']['refineBest']
    if (baseline or additions or not best or best['stable']
            or not reference.items() <= dict(best, opposite=None).items()
            or not counts.items() <= batch['records'][index]['refined']['counts'].items()):
        raise ValueError('Different left-only diagnostic maximum')
    detail, pose = neighbourhood(left, best)

    raw = survey_stereo.stereolook(JOB, proof['window'], False)
    region = list(survey_stereo.stereo_tiles(raw, tiles))[index]
    other = proof['records'][index]
    if (g.digest(raw.tobytes()) != proof['sha256'] or other['id'] != KEY
            or g.digest(region.tobytes()) != other['sha256']):
        raise ValueError('Different stereo data')
    stereo = square_pixels(region, left.shape[1])
    fixed = verify(*prepare(stereo), *pose)
    # Show how much of the exact support required by verify/complete is present.
    radius = .93*pose[2]+2
    u, v = (slice(math.floor(q-radius), math.ceil(q+radius)+1) for q in pose[:2])
    support = stereo[v, u]
    if (fixed is not None) != bool(np.isfinite(support).all()):
        raise ValueError('Different stereo validity mask')
    x, y = (round(v+.5)-150 for v in pose[:2])
    crops = [z[y:y+300, x:x+300] for z in (left, stereo)]
    if any(c.shape != (300, 300) for c in crops):
        raise ValueError('Incomplete preview geometry')
    image = visual_sheets.overview(np.hstack(crops), 1)
    svg = visual_sheets.plate(image).replace('Sichtprüfung / Gegenblick', KEY+' · Linksblick / Stereo')
    evidence = dict(job=JOB, id=KEY, source=source.relative_to(g.ROOT).as_posix(),
                    review=proof['review'], survey=proof['survey'], window=tile['window'], shape=record['shape'],
                    leftSha256=tile['Left'], stereoSha256=other['sha256'], addedAreaKm2=0,
                    parameters=dict(seed_min=refine.SEED_MIN, limit=refine.LIMIT, offset=refine.OFFSET,
                                    stretch=refine.STRETCH, turn=refine.TURN, min_pass=refine.MIN_PASS,
                                    min_centres=refine.MIN_CENTRES),
                    counts=counts, best=dict(best, **point(best, bounds(tile['window']), left.shape)),
                    **detail, stereo=fixed, stereoSupport=dict(shape=list(support.shape),
                        valid=int(np.isfinite(support).sum())),
                    image=IMAGE, origin=[x, y],
                    stereoValidInCrop=int(np.isfinite(crops[1]).sum()))
    return evidence, svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    output, image = g.SURVEY/f'{JOB}-refine.json', g.ROOT/'site'/IMAGE
    result, preview = run()
    if write:
        publish_local(result, output)
        with image.open('x', encoding='utf-8') as stream:
            stream.write(preview)
    elif result != g.read(output) or preview != image.read_text(encoding='utf-8'):
        raise SystemExit('Refinement measurements or preview differ')
    print(JOB, g.identity(result), result['best'], result['stereo'])
