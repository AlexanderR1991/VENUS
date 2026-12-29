"""B078-216 only. Test fixed direction pairs on other fields and StereoLook."""
import argparse

import cv2 as cv
import numpy as np

from tools import pyramid_strip, survey_directions as dr, survey_grid as grid
from tools.edge_trial import load_strip
from tools.pyramid_north_stereo import check
from tools.pyramid_survey import CACHE
from tools.pyramid_t13 import ETAG, URL
from tools.pyramids import square_pixels
from tools.survey_alpha import read_crop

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
        a = read_crop(URL, ETAG, WINDOW, 173307, 8138891.6025)
        if grid.digest(a.tobytes()) != expected:
            raise ValueError('Unexpected stereo download')
        CACHE.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(a.tobytes())
    raw = path.read_bytes()
    if grid.digest(raw) != expected:
        raise ValueError('Stereo checksum mismatch')
    return np.frombuffer(raw, np.uint8).reshape(h, w), grid.digest(raw)


def field_table(raw):
    a = dr._resize(raw, 1536)
    return {f'{letter}{i+1}': a[j*384:(j+1)*384, i*384:(i+1)*384]
            for j, letter in enumerate('AB') for i in range(4)}


def calculate(download=False):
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
    strip, sha = stereo(download, 'ba5ced6cc1317dc33f6eccadb49d100cb7819d4a06d8f9e72cf1f22663967323')
    left, pairs, hits = {}, [], []
    for i, (tile, record) in enumerate(zip(tiles, review['records'], strict=True)):
        key = tile['id']
        x, y, w, h = tile['window']
        if (record['id'] != key or record['sha256']['Left'] != tile['Left']
                or [x, y-9764, w, h] != [WINDOW[0]+2041*i, WINDOW[1], 2041, 768]):
            raise ValueError('Window alignment mismatch')
        raw = load_strip(CACHE/(key+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
        view = strip[:, 2041*i:2041*(i+1)]
        left.update({key+'-'+k: a for k, a in field_table(raw).items()})
        fields = field_table(view)
        pose = base['records'][i]['standard']['Left']['counts']['pyramid']['best']
        valid = square_pixels(view, 1536)
        control = check(square_pixels(raw, 1536), pose, 0)
        if control['central'] != pose['score']:
            raise ValueError('Published pose changes the left score')
        pair = dict(id=key, valid=int(np.isfinite(valid).sum()), sha256=grid.digest(view.tobytes()),
                    pose=pose, left=control, stereo=check(valid, pose, 0), directions=[])
        pairs.append(pair)
        for hit in record['views']['Left']['directions']['hits']:
            f = fields[hit['field']]
            result = dr.fixed(f, hit) if dr._valid(f) else None
            pair['directions'].append(dict(field=hit['field'], angles=hit['angles'],
                                           km=hit['km'], stereo=result))
            hits.append(dict(source=key+'-'+hit['field'], angles=hit['angles'], km=hit['km'],
                             stereoValid=int(np.count_nonzero(f)), stereo=result))
    for hit in hits:
        checks = {k: dr.fixed(a, hit) if dr._valid(a) else None for k, a in left.items()}
        if checks[hit['source']]['joint'] != 9:
            raise ValueError('Original field not reproduced')
        hit['left'] = checks
    # After seeing the two failures, exchange only one variable at a time.
    by_key = {h['source']: h for h in hits}
    swaps = []
    for key, other in [('V078-222-B1', 'V078-222-B3'), ('V078-222-B3', 'V078-222-B1')]:
        for angles, km in [(key, key), (other, key), (key, other), (other, other)]:
            pattern = dict(angles=by_key[angles]['angles'], km=by_key[km]['km'])
            swaps.append(dict(target=key, anglesFrom=angles, distancesFrom=km,
                              **pattern, **dr.fixed(left[key], pattern)))
    transfer = dict(job=JOB, source=REVIEW.relative_to(grid.ROOT).as_posix(),
                    payload_sha256=review['payload_sha256'], directions=hits, swaps=swaps)
    evidence = dict(job=JOB, method='fixed-left-stereo-v1', url=URL, etag=ETAG, window=WINDOW,
                    sha256=sha, survey=base['payload_sha256'], review=review['payload_sha256'],
                    addedAreaKm2=0, records=pairs)
    return {OUTPUT: transfer, grid.SURVEY/'B078-216-stereo.json': evidence}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true', help='Fetch missing StereoLook strip')
    for path, data in calculate(parser.parse_args().download).items():
        if data != grid.read(path):
            raise SystemExit('Changed diagnostic in '+path.name)
    print(JOB, 'coverage, seams, StereoLook and all fixed comparisons match')
