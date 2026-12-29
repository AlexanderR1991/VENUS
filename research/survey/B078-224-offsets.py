"""Exploratory StereoLook registration outside marked chips of B078-224."""
import cv2 as cv
import numpy as np

from tools import survey, survey_grid as grid, survey_stereo, visual_review, visual_sheets
from tools.pyramids import square_pixels
from tools.survey_review import method, path_for
from tools.visual_features import comparisons

JOB = 'B078-224'
OUTPUT = grid.SURVEY/(JOB+'-offsets.json')


def region(x, y, width=1536):
    return max(0, min(width-300, x-150)), max(0, min(768-300, y-150))


def band(a):
    return cv.GaussianBlur(a, (11, 11), 1.8) - cv.GaussianBlur(a, (37, 37), 6)


def outside(left, stereo, x, y):
    """Exclude the entire displayed region even from the widest Gaussian support."""
    u, v = region(x, y, left.shape[1])
    a, b = band(left), band(stereo)
    blocks = []
    for j in range(128, 641, 128):
        for i in range(160, left.shape[1]-159, 128):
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
    u, v = region(x, y, a.shape[1])
    return dict(x=x, y=y, valid=int(np.isfinite(b[v:v+300, u:u+300]).sum()),
                fixed=fixed, blocks=blocks, prediction=forecast)


def landmarks(a, x, y):
    """Fixed 7x7 mean samples, in image coordinates, relative to each recorded centre."""
    points = {'upper': (0, -13), 'lower': (0, 13), 'rim': (-8, 0), 'notch': (4, 0)}
    values = {}
    for key, (dx, dy) in points.items():
        u, v = x+dx, y+dy
        crop = a[v-3:v+4, u-3:u+4]
        if crop.shape != (7, 7) or not np.isfinite(crop).all():
            return None
        values[key] = round(float(crop.mean()), 4)
    contrasts = {k: round(values[k]-values['notch'], 4) for k in ('upper', 'lower', 'rim')}
    return dict(mean=values, contrast=contrasts, minimum=min(contrasts.values()))


def crescent(left, alt, result):
    x, y, p = result['x'], result['y'], result['prediction']
    if not p:
        raise ValueError('Missing prediction at the crescent')
    leave_one_out = []
    for i in range(len(result['blocks'])):
        sample = result['blocks'][:i] + result['blocks'][i+1:]
        leave_one_out.append([round(float(np.median([r[k] for r in sample]))) for k in ('dx','dy')])
    return dict(leaveOneOut=leave_one_out, left=landmarks(left, x, y), fixed=landmarks(alt, x, y),
                predicted=landmarks(alt, x+p['dx'], y+p['dy']),
                controls=[landmarks(alt, x+c['dx'], y+c['dy']) for c in p['controls']])


def calculate():
    cv.setNumThreads(1)
    proof = grid.read(grid.SURVEY/(JOB+'-stereo.json'))
    raw = survey_stereo.stereolook(JOB, proof['window'], False)
    if grid.digest(raw.tobytes()) != proof['sha256']:
        raise ValueError('Different StereoLook strip')
    numeric = grid.read(path_for(JOB, method()))
    if proof['review'] != numeric['payload_sha256'] or proof['review'] != grid.identity(numeric['records']):
        raise ValueError('Different numeric record')
    rows = survey.batches(survey.products()[0])[JOB]
    spec = visual_review.method()
    paths = {'registered': visual_review.path(JOB, spec), 'parallel': grid.SURVEY/(JOB+'-second.json')}
    reviews = {}
    for label, path in paths.items():
        visual = grid.read(path)
        visual_review.validate(visual, rows, numeric, spec, verify_images=False)
        results = {}
        for i, (row, record, view) in enumerate(zip(rows, numeric['records'], visual['records'], strict=True)):
            item = view['views']['Left']
            note = item['observation']
            if note['status'] != 'alarm':
                continue
            if record['shape'] != [768, 1536]:
                raise ValueError('Unexpected grid')
            left = visual_sheets.grid(record, 'Left')
            alt = square_pixels(raw[:, 2041*i:2041*(i+1)], 1536)
            x, y, lat, lon = visual_review.coordinates(row, note)
            pair = visual_sheets.pair(record, 'Left', x, y)
            if grid.digest(visual_sheets.plate(pair).encode()) != item['imageSHA256']:
                raise ValueError('Different detail image')
            code = record['sha256']['Left'][:8]
            result = diagnostic(left, alt, x, y)
            if record['id'] == 'V078-228':
                result['landmarks'] = crescent(left, alt, result)
            results[code] = dict(window=record['id'], lat=lat, lon=lon, **result)
        reviews[label] = dict(source=path.relative_to(grid.ROOT).as_posix(), digest=visual['digest'],
                              records=results)
    return dict(job=JOB, mode='exploratory-excluded-chip', stereo=proof['sha256'],
                review=proof['review'], addedAreaKm2=0, reviews=reviews)


if __name__ == '__main__':
    if calculate() != grid.read(OUTPUT):
        raise SystemExit('Stereo controls differ')
    print(JOB, 'StereoLook controls reproduced')
