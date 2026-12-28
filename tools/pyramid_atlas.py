"""Reproduce the preregistered-window pilot with raw Magellan FMAP bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import time

import cv2 as cv
import numpy as np
from PIL import Image

from tools.pyramids import array_scan, face_score, prepare, square_pixels

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / 'atlas'


def read_tile(tile):
    with Image.open(ATLAS/'tiles'/(tile['stem']+'.png')) as im:
        dn = np.array(im)
    if (dn.dtype != np.uint8 or list(dn.shape[::-1]) != tile['window'][2:]
            or hashlib.sha256(dn.tobytes()).hexdigest() != tile['sha256']):
        raise ValueError('Unverified FMAP tile: '+tile['stem'])
    north, south = tile['north'], tile['south']
    width = round(dn.shape[1]*np.cos(np.radians(.5*(north+south))))
    return square_pixels(dn, width)


def point(row, tile, shape):
    h, w = shape
    x, y = (row['x']+.5)/w, (row['y']+.5)/h
    return dict(lat=round(tile['north']-y*(tile['north']-tile['south']),6),
                lon_e=round((tile['west']+x*(tile['east']-tile['west']))%360,6),
                side_km=round(row['side_px']*.075,4))


def pilot():
    cv.setNumThreads(1)
    sites = json.loads((ATLAS/'registered.json').read_text())
    records, seconds, pixels = [], 0., 0
    for s in sites:
        t = s['tile']
        grid = read_tile(t)
        other = s.get('comparison')
        if other:
            if other['look'] == t['look'] or other['window'] != t['window']:
                raise ValueError('Expected opposite look at fixed location')
            right = prepare(read_tile(other))
            if right[0].shape != grid.shape:
                raise ValueError('Mismatched spacing')
        start = time.perf_counter()
        rows, counts = array_scan(grid, 'radar')
        seconds += time.perf_counter()-start
        pixels += counts['pixels']
        for hit in rows:
            hit.update(point(hit, t, grid.shape))
            score = None
            if other:
                score = face_score(*right, hit['x'], hit['y'], hit['side_px'], hit['deg'])
            hit['opposite_score'] = score
            hit['height_checked'] = False
        rec = dict(id=s['id'], name=s['name'], primary=t['stem'], sha256=t['sha256'],
                   window=t['window'], opposite=other and other['stem'],
                   opposite_sha256=other and other['sha256'], counts=counts, hits=rows)
        records.append(rec)
        print('FMAP', s['id'], json.dumps(counts), 'opposite', bool(other))
    print('BENCHMARK', pixels, 'px', round(seconds,4),'s',
          round(pixels/seconds/1e6,2),'MPix/s (scan only, excludes I/O and resampling)')
    return dict(mode='radar-2d', spacing_m=75, min_side_px=20, max_side_px=160,
                tile_px=1024, sites=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = pilot()
    print('PILOT', sum(len(s['hits']) for s in result['sites']), '2D candidates')
    if args.out:
        args.out.write_text(json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False)+'\n',
                            encoding='utf8')
