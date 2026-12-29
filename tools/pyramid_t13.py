"""Recheck the single T13 proposal in three Magellan mosaics, keeping the pose fixed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json

import numpy as np
import tifffile

from tools.pyramid_layers import verify, LIMIT
from tools.pyramid_pairs import FOLDER, CACHE, read_json, bounds, read_cached
from tools.pyramids import prepare, square_pixels
from tools.ranges import subset

URL = 'https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Venus_Magellan_StereoLook_mosaic_global_75m.tif'
ETAG = '"3d85cbd3b9e191fa7cd112dacff65ec9-5237"'
DIGEST = '58ebb64e6d6575b511dca8877b374e47d3f25ccf92fbd3a35767b44d13fe43e0'
# Same 75 m grid. Stereo y origin is 9764 rows south of Left / Right.
STEREO_WINDOW = [377379, 51866, 2005, 156]


def stereo_bytes(window):
    """Fetch a rectangular window from the verified USGS StereoLook grid."""
    x, y, w, h = window
    if not (0 <= x < x+w <= 506928 and 0 <= y < y+h <= 173307):
        raise ValueError('Invalid stereo window')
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

    def read_row(start):
        row, version = subset(URL, start+x, w, ETAG)
        if version != ETAG or len(row) != w:
            raise ValueError('Changed stereo row')
        return row

    with ThreadPoolExecutor(max_workers=5) as pool:
        return b''.join(pool.map(read_row, starts))


def stereo(download=False):
    path = CACHE/'T13-stereo.raw'
    _, _, w, h = STEREO_WINDOW
    if download and not path.exists():
        data = stereo_bytes(STEREO_WINDOW)
        if hashlib.sha256(data).hexdigest() != DIGEST:
            raise ValueError('Stereo download mismatch')
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('Stereo checksum mismatch')
    return square_pixels(np.frombuffer(data, np.uint8).reshape(h, w), 1536)


def followup(download=False):
    tile = next(t for t in read_json(FOLDER/'tellus.json') if t['id'] == 'T13')
    record = next(t for t in read_json(FOLDER/'tellus-run.json')['records'] if t['id'] == 'T13')
    hit, = record['Right']['hits']
    if hit['kind'] != 'pyramid' or tile['window'] != [377379, 61573, 2005, 768]:
        raise ValueError('Review updated T13 location')
    info = {}
    for look in ('Right', 'Left', 'Stereo'):
        if look == 'Stereo':
            a, dy = stereo(download), 57
        else:
            meta = dict(window=tile['window'], **bounds(tile['window']))
            a, dy = read_cached(dict(meta, stem='T13-'+look, sha256=tile[look])), 0
        data = prepare(a)
        x, y, d, t = hit['x'], hit['y']-dy, hit['side_px'], hit['deg']
        central = verify(*data, x, y, d, t)
        shifts = [[verify(*data, x+i, y+j, d, t) for i in range(-2, 3)] for j in range(-2, 3)]
        scores = [[None if v is None else v['score'] for v in row] for row in shifts]
        valid = [s for row in scores for s in row if s is not None]
        info[look] = dict(central=central, scores=scores, tested=len(valid),
                          passed=sum(s >= LIMIT for s in valid))
    return dict(hit=hit, stereo_window=STEREO_WINDOW, stereo_sha256=DIGEST, looks=info)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true', help='Fetch missing stereo rows')
    print(json.dumps(followup(parser.parse_args().download), indent=2, allow_nan=False))
