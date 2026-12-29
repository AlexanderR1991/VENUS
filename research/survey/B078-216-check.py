"""B078-216 only. Test fixed direction pairs on other fields and StereoLook."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io

import cv2 as cv
import numpy as np
import tifffile

from tools import pyramid_strip, survey_directions as dr, survey_grid as grid
from tools.edge_trial import load_strip
from tools.pyramid_layers import verify
from tools.pyramid_survey import CACHE
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import prepare, square_pixels
from tools.ranges import subset

JOB = 'B078-216'
BASE = grid.SURVEY/'runs/B078-216-8ebeed49bc341d49.json'
REVIEW = grid.ROOT/'research/review/runs/B078-216-3361b4008074b2fa.json'
OUTPUT = grid.SURVEY/'B078-216-transfer.json'
# Same projection and x origin as FMAP Left. The StereoLook y origin is
# 732300 m farther south. See tools.pyramid_t13 for the original alignment.
WINDOW = [440856, 59904-9764, 8*2041, 768]


def stereo(download, expected):
    x, y, w, h = WINDOW
    path = CACHE/'B078-216-stereo.raw'
    if download and not path.exists():
        header, tag = subset(URL, 0, 8388608, ETAG)
        with tifffile.TiffFile(io.BytesIO(header)) as f:
            p = f.pages[0]
            tags = p.geotiff_tags
            if (tag != ETAG or p.rowsperstrip != 1 or p.dtype != np.uint8
                    or p.compression != 1 or p.shape != (173307, 506928)
                    or tuple(tags['ModelPixelScale'][:2]) != (75, 75)
                    or tuple(tags['ModelTiepoint'][3:5]) != (-19009775.9367, 8138891.6025)):
                raise ValueError('Different stereo raster')
            starts = p.dataoffsets[y:y+h]

        def row(start):
            data, version = subset(URL, start+x, w, ETAG)
            if version != ETAG or len(data) != w:
                raise ValueError('Changed stereo row')
            return data

        with ThreadPoolExecutor(max_workers=5) as pool:
            data = b''.join(pool.map(row, starts))
        if expected and grid.digest(data) != expected:
            raise ValueError('Unexpected stereo download')
        CACHE.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
    raw = path.read_bytes()
    if expected and grid.digest(raw) != expected:
        raise ValueError('Stereo checksum mismatch')
    return np.frombuffer(raw, np.uint8).reshape(h, w), grid.digest(raw)


def field_table(raw):
    a = dr._resize(raw, 1536)
    return {f'{letter}{i+1}': a[j*384:(j+1)*384, i*384:(i+1)*384]
            for j, letter in enumerate('AB') for i in range(4)}


def calculate(download, expected):
    cv.setNumThreads(1)
    base, review = grid.read(BASE), grid.read(REVIEW)
    grid.validate(base, grid.version())
    if grid.identity(review['records']) != review['payload_sha256']:
        raise ValueError('Review mismatch')
    tiles = [r['tile'] for r in base['records']]
    shifts = grid.read(grid.SURVEY/'B078-216-controls.json')
    if (shifts['payload_sha256'] != base['payload_sha256']
            or any(r['standard'][k]['counts']['paired']['best'] is not None
                   for r in base['records'] for k in grid.LOOKS)
            or shifts['records'] != [dict(id=t['id'], centre=None, offsets=[]) for t in tiles]
            or pyramid_strip.run(tiles, CACHE) != shifts['seams']):
        raise ValueError('Changed pair coverage or seam measurements')
    strip, sha = stereo(download, expected)
    left, coverage, hits = {}, [], []
    for i, (tile, record) in enumerate(zip(tiles, review['records'], strict=True)):
        key = tile['id']
        x, y, w, h = tile['window']
        if (record['id'] != key or record['sha256']['Left'] != tile['Left']
                or [x, y-9764, w, h] != [WINDOW[0]+2041*i, WINDOW[1], 2041, 768]):
            raise ValueError('Window alignment mismatch')
        raw = load_strip(CACHE/(key+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
        view = strip[:, 2041*i:2041*(i+1)]
        coverage.append(dict(window=key, valid_raw=int(np.count_nonzero(view)),
                             sha256=grid.digest(view.tobytes())))
        left.update({key+'-'+k: a for k, a in field_table(raw).items()})
        fields = field_table(view)
        for hit in record['views']['Left']['directions']['hits']:
            f = fields[hit['field']]
            hits.append(dict(source=key+'-'+hit['field'], angles=hit['angles'], km=hit['km'],
                             stereoValid=int(np.count_nonzero(f)),
                             stereo=dr.fixed(f, hit) if dr._valid(f) else None))
    for hit in hits:
        checks = {k: dr.fixed(a, hit) if dr._valid(a) else None for k, a in left.items()}
        if checks[hit['source']]['joint'] != 9:
            raise ValueError('Original field not reproduced')
        hit['left'] = checks
    # Secondary diagnostic only. Use the same published, rounded pose in both mosaics.
    row = max(base['records'], key=lambda r: r['standard']['Left']['counts']['pyramid']['best']['score'])
    pose = row['standard']['Left']['counts']['pyramid']['best']
    tile = row['tile']
    x = tile['window'][0]-WINDOW[0]
    raw = load_strip(CACHE/(tile['id']+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
    def at(a):
        return verify(*prepare(square_pixels(a, 1536)), pose['x'], pose['y'], pose['side_px'], pose['deg'])
    peak = dict(window=tile['id'], pose=pose, left=at(raw), stereo=at(strip[:, x:x+2041]))
    if peak['left']['score'] != pose['score']:
        raise ValueError('Published pose changes the left score')
    return dict(job=JOB, source=REVIEW.relative_to(grid.ROOT).as_posix(),
                payload_sha256=review['payload_sha256'], url=URL, etag=ETAG, window=WINDOW,
                sha256=sha, coverage=coverage, single=peak, directions=hits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true', help='Fetch missing StereoLook strip')
    receipt = grid.read(OUTPUT)
    if calculate(parser.parse_args().download, receipt['sha256']) != receipt:
        raise SystemExit('Transfer test differs')
    print(JOB, 'coverage, seams, StereoLook and all fixed comparisons match')
