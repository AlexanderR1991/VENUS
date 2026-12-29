"""Post-selection StereoLook check of the N20-03 single-view candidate."""
import argparse
import hashlib
import json

import numpy as np

from tools.edge_trial import read_json
from tools.pyramid_layers import LIMIT, verify
from tools.pyramid_pairs import CACHE
from tools.pyramid_t13 import ETAG, URL
from tools.pyramid_transects import FOLDER, compare_result
from tools.survey_alpha import read_crop
from tools.pyramids import prepare, square_pixels

REPORT = FOLDER / 'four-strips/N20-03-stereo.json'


def stereo_bytes(window):
    """Read the fixed, bounds-checked StereoLook crop with the project's USGS reader."""
    x, y, w, h = window
    if not (0 <= x < x+w <= 506928 and 0 <= y < y+h <= 173307):
        raise ValueError('Invalid stereo window')
    return read_crop(URL, ETAG, window, 173307, 8138891.6025).tobytes()


def check_stereo(download=False):
    tile = next(t for t in read_json(FOLDER / 'north20.json') if t['id'] == 'N20-03')
    row = next(r for r in read_json(FOLDER / 'north20-run.json')['records'] if r['id'] == tile['id'])
    hit, = row['Left']['hits']
    if hit['kind'] != 'pyramid' or row['shape'] != [768, 1536]:
        raise ValueError('Review candidate selection')
    x0, y0, width, _ = tile['window']
    # Retain the full raw width so that resampling is identical across all three looks.
    # StereoLook starts 9764 rows south of Left / Right at the same projected resolution.
    start = int(hit['y'])-80
    window = [x0, y0-9764+start, width, 160]
    path = CACHE / 'N20-03-stereo.raw'
    if download and not path.exists():
        data = stereo_bytes(window)
        CACHE.mkdir(parents=True, exist_ok=True)
        if REPORT.exists() and hashlib.sha256(data).hexdigest() != read_json(REPORT)['sha256']:
            raise ValueError('Changed stereo window')
        path.write_bytes(data)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if REPORT.exists() and digest != read_json(REPORT)['sha256']:
        raise ValueError('Wrong stereo checksum')
    grid = square_pixels(np.frombuffer(raw, np.uint8).reshape(160, width), row['shape'][1])
    prepared = prepare(grid)
    checks = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            values = verify(*prepared, hit['x']+dx, hit['y']-start+dy, hit['side_px'], hit['deg'])
            checks.append(dict(dx=dx, dy=dy, score=None if values is None else values['score']))
            if not dx and not dy:
                centre = values
    scores = [p['score'] for p in checks if p['score'] is not None]
    return dict(id=tile['id'], window=window, sha256=digest, hit=hit,
                valid=int(np.isfinite(grid).sum()), central=centre,
                tested=len(scores), passed=sum(s >= LIMIT for s in scores), shifts=checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    args = parser.parse_args()
    result = check_stereo(args.download)
    compare_result(result, read_json(REPORT), REPORT.name)
    print(json.dumps(result, indent=2, allow_nan=False))
