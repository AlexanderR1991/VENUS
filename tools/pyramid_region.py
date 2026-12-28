"""Bounded FMAP cutout around the Niobe Planitia search area, both radar looks."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
import tifffile

from tools.ranges import subset
from tools.pyramids import array_scan, square_pixels
from tools.pyramid_atlas import ATLAS, point

D = 6051000*math.pi/180
W, H = 4352, 1024
LAT, LON = 7.39, 113.52


def cutout(meta):
    url, etag = meta['url'], meta['etag']
    a, _, left, _, e, top = meta['transform'][:6]
    if (a, e) != (75, -75):
        raise ValueError('Unexpected FMAP grid')
    x0 = round((LON*D-left)/75)-W//2
    y0 = round((top-LAT*D)/75)-H//2
    header, tag = subset(url, 0, 8388608, etag)
    if etag != tag:
        raise ValueError('FMAP has changed')
    with tifffile.TiffFile(io.BytesIO(header)) as tif:
        p = tif.pages[0]
        if (p.shape != (230948,506928) or p.rowsperstrip != 1 or p.compression != 1
                or p.dtype != np.uint8 or min(p.databytecounts) != 506928):
            raise ValueError('Unexpected FMAP layout')
        offsets = p.dataoffsets

    def row(j):
        data, tag = subset(url, offsets[j]+x0, W, etag)
        if tag != etag or len(data) != W:
            raise ValueError('Inconsistent FMAP row')
        return data

    with ThreadPoolExecutor(5) as pool:
        raw = b''.join(pool.map(row, range(y0,y0+H)))
    return np.frombuffer(raw, np.uint8).reshape(H,W), dict(
        west=(left+x0*75)/D, east=(left+(x0+W)*75)/D,
        north=(top-y0*75)/D, south=(top-(y0+H)*75)/D, window=[x0,y0,W,H],
        sha256=hashlib.sha256(raw).hexdigest(), etag=etag)


def holes(dn, other, tile):
    n, labels, stats, centers = cv.connectedComponentsWithStats((dn == 0).astype('uint8'))
    for i in range(1, n):
        x, y, w, h, area = map(int, stats[i])
        if area < 8:
            continue
        overlap = other[y:y+h, x:x+w][labels[y:y+h, x:x+w]==i]
        j, k = centers[i]
        yield dict(lat=round(tile['north']-(k+.5)*75/D,6), lon_e=round(tile['west']+(j+.5)*75/D,6),
                   rect=[x,y,w,h], missing_px=area, other_valid=int(np.count_nonzero(overlap)),
                   touches_edge=(x*y==0 or x+w==W or y+h==H))


def main():
    cv.setNumThreads(1)
    meta = json.loads((ATLAS/'sources.json').read_text())
    cuts = {name: cutout(meta[name]) for name in ('Left','Right')}
    if cuts['Left'][1]['window'] != cuts['Right'][1]['window']:
        raise ValueError('Different windows')
    records = []
    for name, alt in [('Left','Right'),('Right','Left')]:
        dn, tile = cuts[name]
        grid = square_pixels(dn, round(W*math.cos(math.radians(LAT))))
        hits, counts = array_scan(grid,'radar')
        for p in hits:
            p.update(point(p,tile,grid.shape))
        gaps = sorted(holes(dn,cuts[alt][0],tile),key=lambda p:-p['missing_px'])
        item = dict(look=name, **tile, counts=counts, hits=hits, gaps=gaps)
        records.append(item)
        print('ROI', name, tile, counts, len(gaps), 'gaps >= 8 px')
        for p in gaps[:20]:
            print('VOID', name, p)
    Path('niobe.json').write_text(json.dumps(records,indent=2,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
