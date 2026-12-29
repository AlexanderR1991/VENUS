"""Fixed follow-up of the B3-external candidate in two Magellan FMAP mosaics.

Run python -m tools.survey_alpha --download --check to repeat the range reads.
The 48 rows include every sample needed for the recorded pose and +/-2 px
registration diagnostics. No search in either additional look.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path

import cv2 as cv
import numpy as np
import tifffile

from tools.edge_trial import load_strip, read_json
from tools.pyramid_layers import LIMIT
from tools.pyramid_north_stereo import check
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import square_pixels
from tools.ranges import subset
from tools.replay_single import REPORT as REPLAY, ROOT

REPORT = ROOT/'research/survey/alpha.json'
ID = 'PIA00147-B3-external'
WINDOW = [258246, 153933, 1700, 384]
OFFSET, HEIGHT, WIDTH = 89, 48, 1535


def read_crop(url, etag, window, rows, origin_y):
    x, y, w, h = window
    header, version = subset(url, 0, 8388608, etag)
    with tifffile.TiffFile(io.BytesIO(header)) as f:
        p = f.pages[0]
        tags = p.geotiff_tags
        if (version != etag or p.rowsperstrip != 1 or p.dtype != np.uint8
                or p.compression != 1 or p.shape != (rows, 506928)
                or tuple(tags['ModelPixelScale'][:2]) != (75, 75)
                or tuple(tags['ModelTiepoint'][:5]) != (0, 0, 0, -19009775.9367, origin_y)
                or p.databytecounts[y:y+h] != (506928,)*h):
            raise ValueError('Different raster geometry or object version')
        starts = p.dataoffsets[y:y+h]

    def read_row(start):
        row, tag = subset(url, start+x, w, etag)
        if tag != etag or len(row) != w:
            raise ValueError('Unexpected FMAP row')
        return row

    with ThreadPoolExecutor(max_workers=2) as pool:
        return np.frombuffer(b''.join(pool.map(read_row, starts)), np.uint8).reshape(h, w)


def followup():
    cv.setNumThreads(1)
    entry, = [r for r in read_json(REPLAY)['records'] if r['id'] == ID]
    hit, = entry['refined']['reports']
    if (entry['window'] != WINDOW or entry['shape'] != [384, WIDTH]
            or [hit[k] for k in ('x', 'y', 'side_px', 'deg')] != [719.3, 112.5, 20., 71.989]):
        raise ValueError('Review changed location before downloading')
    raw = load_strip(ROOT/'research'/(ID+'.png'), entry)
    left = check(square_pixels(raw, WIDTH), hit, 0)
    crop_left = check(square_pixels(raw[OFFSET:OFFSET+HEIGHT], WIDTH), hit, OFFSET)
    if left != crop_left or crop_left["tested"] != 25:
        raise ValueError("Check crop support and registration")
    if left['central'] != hit['score']:
        raise ValueError('Recorded pose no longer reproduces')
    sources = read_json(ROOT/'atlas/sources.json')
    if sources['Left']['transform'] != sources['Right']['transform']:
        raise ValueError('FMAP origin mismatch')
    info = dict(Left=left)
    x, y, w, _ = WINDOW
    for name, url, tag, rows, origin_y in (
            ('Right', sources['Right']['url'], sources['Right']['etag'], 230948, 8871191.6025),
            ('Stereo', URL, ETAG, 173307, 8138891.6025)):
        shift = (8871191.6025-origin_y)/75
        if abs(shift-round(shift)) > 1e-8:
            raise ValueError('Fractional row shift')
        window = [x, y+OFFSET-round(shift), w, HEIGHT]
        crop = read_crop(url, tag, window, rows, origin_y)
        # Keep the width of the full historical window, even on a shorter crop.
        grid = square_pixels(crop, WIDTH)
        info[name] = dict(url=url, etag=tag, window=window, shape=list(grid.shape),
                          sha256=hashlib.sha256(crop.tobytes()).hexdigest(),
                          valid_raw=int(np.count_nonzero(crop)),
                          valid_pixels=int(np.isfinite(grid).sum()), **check(grid, hit, OFFSET))
    return dict(method='fixed-alpha-1', source=REPLAY.relative_to(ROOT).as_posix(), id=ID,
                window=WINDOW, sha256=entry['sha256'], limit=LIMIT, hit=hit,
                mode='central only, +/-2 px diagnostic; null means missing', looks=info)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true', required=True,
                        help='Read two GeoTIFF headers and 48 short rows per look')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path)
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error('Choose an unused path')
    result = followup()
    if args.check:
        if result != read_json(REPORT):
            raise SystemExit('Alpha follow-up differs from report')
    else:
        with args.out.open('x', encoding='utf8') as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    print(json.dumps(result['looks']))
