"""Exploratory StereoLook registration outside marked chips of B078-232."""
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import crater_context, survey, survey_grid as grid, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for

JOB = 'B078-232'
OUTPUT = grid.SURVEY/(JOB+'-context.json')


registration = runpy.run_path(str(Path(__file__).with_name('B078-224-offsets.py')))


def calculate():
    cv.setNumThreads(1)
    proof = grid.read(grid.SURVEY/(JOB+'-stereo.json'))
    strip = survey_stereo.stereolook(JOB, proof['window'], False)
    if grid.digest(strip.tobytes()) != proof['sha256']:
        raise ValueError('Different stereo source')
    numeric = grid.read(path_for(JOB, method()))
    if proof['review'] != numeric['payload_sha256'] or proof['review'] != grid.identity(numeric['records']):
        raise ValueError('Different numeric record')
    rows = survey.batches(survey.products()[0])[JOB]
    spec = visual_review.method()
    visual = grid.read(grid.SURVEY/(JOB+'-second.json'))
    visual_review.validate(visual, rows, numeric, spec, verify_images=False)
    catalogue = crater_context.catalogue()
    results, images = {}, {}
    for row, rec, v, raw in zip(rows, numeric['records'], visual['records'],
                                np.hsplit(strip, 8), strict=True):
        note = v['views']['Left']['observation']
        if note['status'] != 'alarm':
            continue
        if rec['shape'] != [768, 1536]:
            raise ValueError('Unexpected grid')
        x, y, lat, lon = visual_review.coordinates(row, note)
        left = visual_sheets.grid(rec, 'Left')
        alt = square_pixels(raw, 1536)
        pair = visual_sheets.pair(rec, 'Left', x, y)
        if grid.digest(visual_sheets.plate(pair).encode()) != v['views']['Left']['imageSHA256']:
            raise ValueError('Different second reading detail')
        value = registration['diagnostic'](left, alt, x, y)
        if rec['id'] == 'V078-235':
            rounded = grid.read(grid.SURVEY/(JOB+'-rounding.json'))
            measured, = [r for r in proof['records'] if r['id'] == rec['id']]
            if (not rounded['exactPose'].items() <= measured['evaluatedPose'].items()
                    or rounded['roundedLeft'] != survey_stereo.check(left, measured['pose'], 0)
                    or rounded['roundedStereo'] != survey_stereo.check(alt, measured['pose'], 0)):
                raise ValueError('Rounded-pose comparison differs')
        code = rec['sha256']['Left'][:8]
        image = None
        if value['fixed']['opposite'] is not None:
            u, w = registration['region'](x, y)
            pair.paste(visual_sheets.overview(alt[w:w+300, u:u+300], 1), (300, 0))
            image = 'site/media/radar/'+JOB+'-second-'+rec['id'][-3:]+'.svg'
            images[image] = visual_sheets.plate(pair).replace('Sichtprüfung / Gegenblick', 'Linksblick / StereoLook')
        results[code] = dict(window=rec['id'], lat=lat, lon=lon, image=image,
                             lpi=crater_context.nearby(lat, lon, catalogue, extent=16), **value)
    return dict(job=JOB, exploratory=True, addedAreaKm2=0, review=proof['review'],
                stereo=proof['sha256'], visual=visual['digest'], records=results), images


if __name__ == '__main__':
    data, images = calculate()
    if data != grid.read(OUTPUT) or any((grid.ROOT/p).read_text('utf8') != s for p,s in images.items()):
        raise SystemExit('Stereo or crater context differs')
    print(JOB, 'detail checks reproduced')
