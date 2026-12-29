"""LN04 diagnostic only. Never reseat the discovery or alter the catalogue."""
import json

import cv2 as cv
import numpy as np

from tools.pyramid_north import FOLDER, H, W, LOOKS, digest, read_json
from tools.pyramid_layers import verify
from tools.pyramids import prepare, square_pixels

# 192 x 112 raw samples per crop. Origin is in the equirectangular LN04 tile.
ORIGINS = {'L': (150, 513), 'R1': (613, 9), 'R2': (822, 279)}


def find_hit(label):
    report = read_json(FOLDER/'run.json')
    if label == 'L':
        hit, = report['hits']
    else:
        fields = read_json(FOLDER.parents[1]/'paired/lada-north-run.json')['records']
        scene, = [s for s in fields if s['id'] == 'LN04']
        hit = dict(scene=scene['id'], **scene['Right']['hits'][int(label[1])-1])
    field, = [s for s in report['scenes'] if s['id'] == 'LN04']
    x0, y0 = ORIGINS[label]
    if not (abs((hit['x']+.5)*W/1536 - x0-96) <= 1 and abs(hit['y']+.5 - y0-56) <= 1):
        raise ValueError('Check target order and raw crop')
    if hit['scene'] != field['id'] or field['shape'] != [H, 1536]:
        raise ValueError('Different target')
    return field, hit


def extract(field, looks, label):
    x0, y0 = ORIGINS[label]
    rows = {}
    for look, raw, expected in zip(LOOKS, looks, field['sha256']):
        if digest(raw) != expected or raw.shape != (H, W):
            raise ValueError('Unverified source')
        rows[look] = raw[y0:y0+112, x0:x0+192].copy()
    return rows


def diagnose(raws, label):
    x0, y0 = ORIGINS[label]
    cv.setNumThreads(1)
    field, hit = find_hit(label)
    col, row, _, _ = field['window']
    data = dict(scene='LN04', target=label, raw_window=[col+x0, row+y0, 192, 112], views={})
    for look in LOOKS:
        values = raws[look]
        if values.shape != (112, 192) or values.dtype != np.uint8:
            raise ValueError('Wrong raw sample format')
        # Preserve the exact pixel phase for OpenCV area resampling.
        raw = np.zeros((H, W), np.uint8)
        raw[y0:y0+112, x0:x0+192] = values
        grid = square_pixels(raw, field['shape'][1])
        mask = field['masks'][field['looks'].index(look)]
        for x in mask['cols']:
            grid[:, x-4:x+4] = np.nan
        for y in mask['rows']:
            grid[y-4:y+4] = np.nan
        image, invalid = prepare(grid)

        def evaluate(dx=0, dy=0, ds=0, da=0):
            return verify(image, invalid, hit['x']+dx, hit['y']+dy, hit['side_px']+ds, hit['deg']+da)

        tests = dict(north=evaluate(dy=-1), east=evaluate(dx=1), south=evaluate(dy=1),
                     west=evaluate(dx=-1), smaller=evaluate(ds=-1), bigger=evaluate(ds=1),
                     minus_deg=evaluate(da=-1), plus_deg=evaluate(da=1))
        positions = [[evaluate(dx=i, dy=j) for i in range(-2, 3)] for j in range(-2, 3)]
        scores = [[None if v is None else v['score'] for v in row] for row in positions]
        data['views'][look] = dict(sha256=digest(values), zeros=int((values == 0).sum()),
                                   saturated=int((values == 255).sum()), locked=evaluate(),
                                   variants=tests, scores=scores)
    return data


def archived(label):
    series = read_json(FOLDER/f'ln04-{label}-dn.json')
    return {k: np.array(series[k], dtype=np.uint8) for k in LOOKS}


if __name__ == '__main__':
    print(json.dumps([diagnose(archived(k), k) for k in ORIGINS], indent=2, allow_nan=False))
