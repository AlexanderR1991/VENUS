"""Generate seven matched FMAP controls and injections for the local blind test."""
import argparse
from base64 import b64decode, b64encode
from io import BytesIO
import json

import cv2 as cv
import numpy as np
from PIL import Image

from tools.pyramid_atlas import ATLAS, ROOT, read_tile
from tools.pyramid_layers import LIMIT, pyramid_scan
from tools.pyramid_sidelook import combined_scan

OUTPUT = ROOT / 'site/media/radar/blind.json'
SIZE = 144
SEED = 417029
# Vary contrast independently of the detector outcome, in registered site order.
CONTRASTS = (32, 24, 16, 48, 20, 36, 16)


def inject(original, pose, adjacent=False):
    """A single square with alternating or adjacent bright faces."""
    y, x = np.indices(original.shape)
    x, y = x - pose['x'], y - pose['y']
    angle = np.deg2rad(pose['deg'])
    u = x*np.cos(angle) + y*np.sin(angle)
    v = y*np.cos(angle) - x*np.sin(angle)
    levels = [1., .73, -.66] if adjacent else [1., -.66, .73]
    faces = np.select([u > abs(v), v >= abs(u), -u > abs(v)], levels, default=-1.)
    inside = np.maximum(abs(u), abs(v)) <= pose['side_px']/2
    return np.clip(np.rint(original + pose['dn']*inside*faces), 1, 255).astype('uint8')


def view(pixels):
    # The detector receives exactly the grey levels shown in the PNG.
    hits, _ = pyramid_scan(pixels.astype('f'))
    strict, _ = combined_scan(pixels.astype('f'))
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, format='PNG')
    return dict(png=b64encode(stream.getvalue()).decode('ascii'), detected=bool(hits), strict=bool(strict))


def build():
    cv.setNumThreads(1)
    rng = np.random.default_rng(SEED)
    sources = json.loads((ATLAS/'registered.json').read_text(encoding='utf8'))
    cases = []
    for site, dn in zip(sources, CONTRASTS, strict=True):
        tile = site['tile']
        grid = read_tile(tile)  # checks the original per-tile hash and resamples
        h, w = grid.shape
        left = int(rng.integers(0, w - SIZE + 1))
        top = int(rng.integers(0, h - SIZE + 1))
        crop = grid[top:top+SIZE, left:left+SIZE]
        if not np.isfinite(crop).all():
            raise ValueError(f"Missing pixels in {tile['stem']}")
        base = np.rint(crop).astype('uint8')
        side = 2*int(rng.integers(16, 27))
        margin = side + 3
        x, y = rng.integers(margin, SIZE-margin, size=2)
        pose = dict(x=int(x), y=int(y), side_px=side, deg=int(rng.integers(0, 90)), dn=dn)
        cases.append(dict(id=site['id'], name=site['name'], tile=tile['stem'],
                          left=left, top=top, pose=pose, base=view(base),
                          added=view(inject(base, pose)), adjacent=view(inject(base, pose, True))))
    return dict(version=2, size=SIZE, spacing_m=75, threshold=LIMIT, cases=cases)


def pixels(view_data):
    with Image.open(BytesIO(b64decode(view_data['png'], validate=True))) as im:
        if im.mode != 'L' or im.size != (SIZE, SIZE):
            raise ValueError('Expected a greyscale crop')
        return np.array(im)


def checked_payload(data):
    """Compare pixels, not differences between PNG compressor versions."""
    for case in data['cases']:
        for key in ('base', 'added', 'adjacent'):
            image = case[key]
            image['png'] = pixels(image).tobytes()
    return data


def check():
    stored = json.loads(OUTPUT.read_text(encoding='utf8'))
    if checked_payload(stored) != checked_payload(build()):
        raise ValueError('Blind test out of date. Run python -m tools.blind_trial --write')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    if parser.parse_args().write:
        payload = json.dumps(build(), separators=(',', ':'), ensure_ascii=False) + '\n'
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(payload, encoding='utf8')
    else:
        check()
    print('Blind test OK', OUTPUT.stat().st_size, 'bytes')
