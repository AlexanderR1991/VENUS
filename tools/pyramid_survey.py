"""Reproduce the two-tier radar survey. Network reads require --download."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image
import requests

from tools.crossings import windows
from tools.edge_trial import bounds, load_strip, read_json
from tools.pyramid_atlas import ATLAS, ROOT, point, read_tile
from tools.pyramid_grid import grid_score, LIMIT as GRID_LIMIT
from tools.pyramid_layers import search, verify, LIMIT
from tools.pyramids import prepare, square_pixels

FOLDER = ROOT/'research/layers'
CACHE = ROOT/'cache/layers'
SOURCES = read_json(FOLDER/'sources.json')


def photo(meta, download):
    path = CACHE/(meta['id']+'.jpg')
    if not path.exists() and download:
        with requests.get(meta['source'], timeout=(10, 60)) as response:
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != meta['sha256']:
                raise ValueError('NASA download differs from manifest')
            path.write_bytes(response.content)
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta['sha256']:
        raise ValueError('Unexpected JPEG checksum')
    with Image.open(path) as im:
        if im.mode != 'L' or list(im.size) != meta['size']:
            raise ValueError('Unexpected JPEG format or size')
        # In a rendered JPEG, black can be a valid displayed intensity.
        return np.asarray(im, dtype='f')


def fetch_band(look, tiles=None):
    """Fetch contiguous row ranges once per look and verify each raw tile."""
    from tools.motif_data import block, digest, header
    if tiles is None:
        tiles = SOURCES['lada']
    x, y, w, h = tiles[0]['window']
    if all((CACHE/f"{tile['id']}-{look}.png").exists() for tile in tiles):
        return
    band = block(look, header(look), x, y, w*len(tiles))
    for i, tile in enumerate(tiles):
        raw = band[:, i*w:(i+1)*w]
        if tile['window'] != [x+i*w, y, w, h] or digest(raw) != tile[look]:
            raise ValueError('Unexpected FMAP raster')
        path = CACHE/f"{tile['id']}-{look}.png"
        if not path.exists():
            Image.fromarray(raw).save(path)


def scenes(group, download=False):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
    if group == 'atlas':
        for key, path, tile, right in windows():
            if right and (right['window'] != tile['window'] or right['look'] != 'Right'):
                raise ValueError('Expected opposite look at fixed position')
            yield (key, tile, load_strip(path, tile), right, read_tile(right) if right else None)
    elif group == 'lada':
        if download:
            for look in ('Left', 'Right'):
                fetch_band(look)
        for t in SOURCES['lada']:
            key = t['id']
            meta = dict(window=t['window'], **bounds(t['window']))
            left = dict(meta, sha256=t['Left'])
            right = dict(meta, stem=key+'-Right', sha256=t['Right'])
            yield key, left, load_strip(CACHE/(key+'-Left.png'), left), right, read_cached(right)
    elif group == 'nasa':
        for t in SOURCES['nasa']:
            yield t['id'], t, photo(t, download), None, None
    else:
        raise ValueError('Unknown input group')


def metric(raw, tile):
    mid = .5*(tile['north']+tile['south'])
    return square_pixels(raw, round(raw.shape[1]*np.cos(np.radians(mid))))


def read_cached(tile):
    return metric(load_strip(CACHE/(tile['stem']+'.png'), tile), tile)


def check(row, kind, tile, shape, other):
    if 'window' in tile:
        row.update(point(row, tile, shape))
    row['opposite_score'] = None
    if other is None:
        return
    if other.shape != shape:
        raise ValueError('Opposite look at different scale')
    if kind == 'pyramid':
        score = verify(*prepare(other), row['x'], row['y'], row['side_px'], row['deg'])
        row['opposite_score'] = None if score is None else score['score']
    else:
        row['opposite_score'] = grid_score(other, row)


def survey(groups, download=False):
    cv.setNumThreads(1)
    records, accepted = [], []
    for group in groups:
        for key, tile, raw, right, other in scenes(group, download):
            grid = metric(raw, tile) if 'window' in tile else raw
            hits, counts = search(grid)
            for hit in hits:
                check(hit, hit['kind'], tile, grid.shape, other)
                accepted.append(dict(scene=key, **hit))
            for kind in ('pyramid', 'grid'):
                best = counts[kind]['best']
                if best:
                    check(best, kind, tile, grid.shape, other)
            records.append(dict(id=key, group=group, shape=list(grid.shape), sha256=tile['sha256'],
                                window=tile.get('window'), opposite_sha256=right and right['sha256'],
                                counts=counts))
            print(key, len(hits), 'accepted', counts['pyramid']['tested'], 'pyramid poses',
                  counts['grid']['proposals'], 'grid proposals', flush=True)
    accepted.sort(key=lambda hit: (hit['tier'], -hit['score'], hit['scene']))
    return dict(mode='radar-2d', thresholds=dict(pyramid=LIMIT, grid=GRID_LIMIT),
                hits=accepted, scenes=records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--group', choices=['atlas', 'lada', 'nasa', 'all'], default='atlas')
    parser.add_argument('--download', action='store_true', help='Fetch missing inputs into cache/layers')
    parser.add_argument('--out', required=True, type=Path)
    opt = parser.parse_args()
    groups = ['atlas', 'lada', 'nasa'] if opt.group == 'all' else [opt.group]
    result = survey(groups, opt.download)
    with opt.out.open('x', encoding='utf8') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
