"""Exploratory StereoLook registration outside marked chips of B078-232."""
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2 as cv
from PIL import Image
import numpy as np

from tools import crater_context, survey, survey_grid as grid, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for
from tools.visual_features import comparisons

JOB = 'B078-232'
OUTPUT = grid.SURVEY/(JOB+'-context.json')


# Unchanged block, support and correlation rules from B078-224-offsets.py
# at 4b33ffcc0a40f1f66157f9ae12dd582af99b07da. No dependency on that branch.
def region(x, y):
    return max(0, min(1536-300, x-150)), max(0, min(768-300, y-150))


def band(a):
    return cv.GaussianBlur(a, (11, 11), 1.8) - cv.GaussianBlur(a, (37, 37), 6)


def outside(left, stereo, x, y):
    """Exclude the entire displayed region even from the widest Gaussian support."""
    u, v = region(x, y)
    a, b = band(left), band(stereo)
    blocks = []
    for j in range(128, 641, 128):
        for i in range(160, 1377, 128):
            # Half-widths include 64 for the patch, 80/40 for search and 18 for blur.
            if i+162 > u and i-162 < u+300 and j+122 > v and j-122 < v+300:
                continue
            template = a[j-64:j+64, i-64:i+64]
            area = b[j-104:j+104, i-144:i+144]
            if not (np.isfinite(template).all() and np.isfinite(area).all()):
                continue
            if template.std() < .001 or area.std() < .001:
                continue
            corr = cv.matchTemplate(area, template, cv.TM_CCOEFF_NORMED)
            _, score, _, (cx, cy) = cv.minMaxLoc(corr)
            blocks.append(dict(x=i, y=j, dx=cx-80, dy=cy-40, score=round(score, 5)))
    return blocks


def local(a, b, x, y, dx, dy):
    def patch(z, u, v):
        if min(u, v, z.shape[1]-1-u, z.shape[0]-1-v) < 32:
            return None
        chip = z[v-32:v+33, u-32:u+33]
        if not np.isfinite(chip).all() or chip.std() < .001:
            return None
        return cv.GaussianBlur(chip, (9, 9), 1.8)

    p, q = patch(a, x, y), patch(b, x+dx, y+dy)
    if p is None or q is None or min(p.std(), q.std()) < .0001:
        return None
    return round(float(np.corrcoef(p.ravel(), q.ravel())[0, 1]), 5)


def diagnostic(a, b, x, y):
    blocks = outside(a, b, x, y)
    fixed = comparisons(a, b, x, y)
    if local(a, b, x, y, 0, 0) != fixed['opposite']:
        raise ValueError('Different fixed correlation')
    forecast = None
    if len(blocks) >= 6:
        dx, dy = [round(float(np.median([r[k] for r in blocks]))) for k in ('dx', 'dy')]
        count = sum(abs(r['dx']-dx) <= 8 and abs(r['dy']-dy) <= 8 for r in blocks)
        value = local(a, b, x, y, dx, dy)
        controls = [dict(dx=dx+i, dy=dy+j, score=local(a, b, x, y, dx+i, dy+j))
                    for i in (-32, 0, 32) for j in (-32, 0, 32) if i or j]
        forecast = dict(dx=dx, dy=dy, nearby=count, coherent=3*count >= 2*len(blocks),
                        score=value, controls=controls)
    u, v = region(x, y)
    return dict(x=x, y=y, valid=int(np.isfinite(b[v:v+300, u:u+300]).sum()),
                fixed=fixed, blocks=blocks, prediction=forecast)


def second_reading(rows, numeric):
    """Check all second notes against the same source, outside the canonical registry."""
    spec = visual_review.method()
    visual = grid.read(grid.SURVEY/(JOB+'-second.json'))
    visual_review.validate(visual, rows, numeric, spec, verify_images=False)
    views = [r['views']['Left'] for r in visual['records']]
    notes = {v['sha256'][:8]: v['observation'] for v in views}
    with TemporaryDirectory() as tmp:
        measured = visual_review.measure(rows, numeric, notes, Path(tmp))
        for row, view in zip(measured, views, strict=True):
            if 'followUp' in view:
                code = view['sha256'][:8]
                with Image.open(Path(tmp)/(code+'.png')) as pair:
                    checksum = grid.digest(visual_sheets.plate(pair).encode())
                row['views']['Left'].update(followUp=view['followUp'], imageSHA256=checksum)
    if measured != visual['records']:
        raise ValueError('Different second reading or images')
    return visual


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
    visual = second_reading(rows, numeric)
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
        value = diagnostic(left, alt, x, y)
        code = rec['sha256']['Left'][:8]
        image = 'site/media/radar/'+JOB+'-detail-'+rec['id'][-3:]+'.svg'
        pair = visual_sheets.pair(rec, 'Left', x, y)
        if value['fixed']['opposite'] is not None:
            u, w = region(x, y)
            pair.paste(visual_sheets.overview(alt[w:w+300, u:u+300], 1), (300, 0))
            images[image] = visual_sheets.plate(pair).replace('Sichtprüfung / Gegenblick', 'Linksblick / StereoLook')
        else:
            images[image] = visual_sheets.plate(pair)
        results[code] = dict(window=rec['id'], lat=lat, lon=lon, image=image,
                             lpi=crater_context.nearby(lat, lon, catalogue, extent=16), **value)
    return dict(job=JOB, exploratory=True, addedAreaKm2=0, review=proof['review'],
                stereo=proof['sha256'], visual=visual['digest'], records=results), images


if __name__ == '__main__':
    data, images = calculate()
    if data != grid.read(OUTPUT) or any((grid.ROOT/p).read_text('utf8') != s for p,s in images.items()):
        raise SystemExit('Stereo or crater context differs')
    print(JOB, 'detail checks reproduced')
