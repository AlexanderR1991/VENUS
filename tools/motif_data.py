"""Read verified Magellan FMAP values. No modifications to archived files."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import io
import json
import math

import cv2 as cv
import numpy as np
from PIL import Image
import tifffile

from tools.ranges import subset

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT/'atlas/sources.json').read_text())
ATLAS = json.loads((ROOT/'atlas/registered.json').read_text())
# Center latitude, positive east longitude; six adjacent 115.2 by 57.6 km strips per band.
BANDS = {'Ovda': (-1, 81), 'Lakshmi': (30, 333.3), 'Lavinia': (-60.5, 348.8)}
DEG = 6051000*math.pi/180
WIDTH, HEIGHT = 1536, 768


def grid(raw):
    """Mean over longitude to a 75 m grid; keep holes and saturated cells out."""
    assert raw.dtype == np.uint8 and raw.shape[0] == HEIGHT
    def resample(a):
        return cv.resize(a.astype('f'), (WIDTH, HEIGHT), interpolation=cv.INTER_AREA)
    out = resample(raw)
    out[resample((raw == 0) | (raw == 255)) > 0] = np.nan
    return out


def digest(raw):
    return hashlib.sha256(raw.tobytes()).hexdigest()


def read(meta, folder=ROOT/'atlas/tiles'):
    path = folder / (meta['file'] if 'file' in meta else meta['stem']+'.png')
    with Image.open(path) as im:
        raw = np.asarray(im)
    assert digest(raw) == meta['sha256']
    assert list(raw.shape[::-1]) == meta['window'][2:]
    return grid(raw)


def point(win, x, y):
    """Pixel-edge coordinates in the rectangular local grid -> latitude and longitude."""
    col, row, w, h = win
    dx, _, x0, _, dy, y0 = META['Left']['transform'][:6]
    lat = (y0 + dy*(row + y*h/HEIGHT))/DEG
    lon = (x0 + dx*(col + x*w/WIDTH))/DEG % 360
    return [round(lat, 5), round(lon, 5)]


def local():
    # Keep the entire source scene out, including the control boxes.
    for site in ATLAS:
        if site['id']=='PIA00149':
            continue
        t, other = site['tile'], site.get('comparison')
        if other:
            assert other['window']==t['window'] and other['look']=='Right'
        yield site['name'], t['window'], read(t), read(other) if other else None, t['sha256']
    folder = ROOT/'research/east-west'
    for m in json.loads((folder/'results.json').read_text())['strips']:
        yield m['site']+' '+m['direction'], m['window'], read(m,folder), None, m['sha256']


def header(side):
    meta = META[side]
    assert meta['transform']==META['Left']['transform']
    data, tag = subset(meta['url'], 0, 8*1024**2, meta['etag'])
    assert tag == meta['etag']
    with tifffile.TiffFile(io.BytesIO(data)) as tf:
        p = tf.pages[0]
        assert p.shape==(230948,506928) and p.rowsperstrip==1 and p.compression==1
        assert p.dtype==np.uint8 and min(p.databytecounts)==506928
        return p.dataoffsets


def block(side, offsets, x, y, w):
    meta = META[side]
    assert 0 < x < x+w < 506928 and 0 < y < y+HEIGHT < len(offsets)
    def row(j):
        data, etag = subset(meta['url'], offsets[j] + x, w, meta['etag'])
        assert etag==meta['etag'] and len(data)==w
        return data
    with ThreadPoolExecutor(max_workers=5) as pool:
        return np.frombuffer(b''.join(pool.map(row, range(y, y+HEIGHT))), np.uint8).reshape(HEIGHT,w)


def fresh():
    left, right = header('Left'), header('Right')
    dx, _, x0, _, dy, y0 = META['Left']['transform'][:6]
    for name,(lat,lon) in BANDS.items():
        w = round(WIDTH/math.cos(math.radians(lat)))
        x = round((((lon+180)%360-180)*DEG-x0)/dx)-3*w
        y = round((lat*DEG-y0)/dy)-HEIGHT//2
        print('BAND',name,x,y,w,flush=True)
        a = block('Left',left,x,y,6*w)
        b = block('Right',right,x,y,6*w) if name=='Lavinia' else None
        for i in range(6):
            tile=a[:,i*w:(i+1)*w]
            r=grid(b[:,i*w:(i+1)*w]) if b is not None else None
            yield name+' '+str(i+1), [x+i*w,y,w,HEIGHT], grid(tile), r, digest(tile)
