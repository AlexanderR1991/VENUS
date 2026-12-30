"""Check the frozen sight marks at their original 65 × 65 support in StereoLook.

The eight fixed controls and the optional prediction from surrounding terrain
are reported separately. Neither can replace a missing fixed comparison.
"""
import argparse
import runpy

import cv2 as cv
import numpy as np

from tools import crater_context, survey, survey_grid as g, survey_review as review
from tools import survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_worker import publish_local

JOB = 'B079-008'
prior = runpy.run_path(str(g.SURVEY/'B078-240-offsets.py'))
registration = prior['registration']


def run(job=JOB, *, stereo_suffix='stereo'):
    cv.setNumThreads(1)
    rows = survey.batches(survey.products()[0])[job]
    method = review.method()
    numeric = g.read(review.path_for(job, method))
    review.validate(numeric, job, rows, method)
    spec = visual_review.method()
    visual = g.read(visual_review.path(job, spec))
    visual_review.validate(visual, rows, numeric, spec)
    proof = g.read(g.SURVEY/f'{job}-{stereo_suffix}.json')
    tiles = g.windows(job)
    if (proof['job'] != job or proof['review'] != numeric['payload_sha256']
            or proof['window'] != survey_stereo.stereo_extent(tiles)):
        raise ValueError('Different stereo source')
    raw = survey_stereo.stereolook(job, proof['window'], False)
    if g.digest(raw.tobytes()) != proof['sha256']:
        raise ValueError('Different stereo strip')
    catalogue = crater_context.catalogue()
    results, images = {}, {}
    strips = survey_stereo.stereo_tiles(raw, tiles)
    for row, record, sight, strip, tile in zip(rows, numeric['records'], visual['records'],
                                              strips, proof['records'], strict=True):
        if tile['id'] != row['id'] or g.digest(strip.tobytes()) != tile['sha256']:
            raise ValueError('Different stereo window')
        alt = square_pixels(strip, row['shape'][1])
        for look, view in sight['views'].items():
            if 'followUp' not in view:
                continue
            code = view['sha256'][:8]
            own = visual_sheets.grid(record, look)
            x, y, lat, lon = visual_review.coordinates(row, view['observation'])
            u, v = registration['region'](x, y, own.shape[1])
            evidence = registration['diagnostic'](own, alt, x, y)
            if evidence['fixed']['controls'] != view['check']['controls']:
                raise ValueError('Original controls differ')
            if evidence['valid']:
                name = f'media/radar/{job}-{code}.svg'
                crops = [z[v:v+300, u:u+300] for z in (own, alt)]
                plate = visual_sheets.plate(visual_sheets.overview(np.hstack(crops), 1))
                images[name] = plate.replace('Sichtprüfung / Gegenblick', look+' / Stereo')
                evidence['image'] = name
            results[code] = dict(window=row['id'], look=look, origin=[u, v], lat=lat, lon=lon,
                                 craters=crater_context.nearby(lat, lon, catalogue, extent=16),
                                 stereo65=prior['centre_coverage'](alt, x, y), **evidence)
    return dict(job=job, stereo=proof['sha256'], visual=visual['digest'],
                plan=g.digest((g.SURVEY/f'{job}-plan.md').read_bytes()),
                addedAreaKm2=0, records=results), images


def main(job=JOB, *, stereo_suffix='stereo'):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    write = parser.parse_args().write
    results, images = run(job, stereo_suffix=stereo_suffix)
    output = g.SURVEY/f'{job}-offsets.json'
    if write:
        publish_local(results, output)
    elif results != g.read(output):
        raise SystemExit('Offset evidence differs')
    for file, svg in images.items():
        path = g.ROOT/'site'/file
        if write:
            with path.open('x', encoding='utf-8') as stream:
                stream.write(svg)
        elif path.read_text(encoding='utf-8') != svg:
            raise SystemExit('Different preview '+file)
    print(job, g.identity(results), len(results['records']), 'marks,', len(images), 'stereo previews')


if __name__ == '__main__':
    main()
