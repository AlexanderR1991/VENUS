"""Large-landform screen on the native Magellan GTDR with a pin to the atlas hash."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time

import cv2 as cv
import numpy as np
import rasterio
import requests

from tools.pyramid_atlas import ATLAS
from tools.pyramids import array_scan

NAME = 'Venus_Magellan_Topography_Global_4641m_v02.tif'
META = json.loads((ATLAS/'sources.json').read_text())[NAME]
STEP = 2*math.pi/8192
# 22 degrees covers any corner of a 30 x 30 degree sector, plus a
# separate halo for the largest model, its surroundings and interpolation.
HALF = 640


def raster(path, download):
    if not path.exists() and download:
        path.parent.mkdir(parents=True,exist_ok=True)
        part = path.with_suffix('.partial')
        with requests.get(META['url'],stream=True,timeout=(15,90)) as response:
            response.raise_for_status()
            with part.open('wb') as f:
                for chunk in response.iter_content(2**19):
                    if f.tell()+len(chunk) > META['bytes']:
                        raise ValueError('Unexpected GTDR response size')
                    f.write(chunk)
        if hashlib.sha256(part.read_bytes()).hexdigest() != META['sha256']:
            raise ValueError('Unverified GTDR response')
        part.replace(path)
    if path.stat().st_size != META['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=META['sha256']:
        raise ValueError('GTDR size or checksum changed')
    with rasterio.open(path) as src:
        return src.read(1,masked=True).astype('f').filled(np.nan)


def inverse(east, north, latitude):
    """Inverse azimuthal equidistant on the 6051 km sphere, coordinates in radians."""
    lat0 = math.radians(latitude)
    d = np.hypot(east,north)
    s = np.sinc(d/np.pi)
    c = np.cos(d)
    lat = np.arcsin(np.clip(c*math.sin(lat0)+north*s*math.cos(lat0),-1,1))
    dl = np.arctan2(east*s, math.cos(lat0)*c-north*math.sin(lat0)*s)
    return np.degrees(lat), np.degrees(dl)


def screen(z):
    totals, results = Counter(), []
    j,i = np.ogrid[-HALF:HALF,-HALF:HALF]
    for lat0 in range(-75,76,30):
        lat, dl = inverse(i*STEP, -j*STEP, lat0)
        sy = ((90-lat)*4096/180-.5).astype('f')
        pole = (sy<0) | (sy>4095)
        for lon0 in range(-165,166,30):
            sx = ((180+lon0+dl)*8192/360-.5).astype('f')
            # Wrap longitude only. NaN propagates through bilinear interpolation.
            window = cv.remap(z,sx,sy,cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
            window[pole] = np.nan
            hits, counts = array_scan(window,'dem',max_side=80)
            totals.update(counts)
            for p in hits:
                phi, delta = inverse((p['x']-HALF)*STEP,(HALF-p['y'])*STEP,lat0)
                if lat0-15 <= phi < lat0+15 and -15 <= delta < 15:
                    p.update(lat=round(float(phi),5),lon_e=round(float(lon0+delta)%360,5),
                             sector=[lat0,lon0],side_km=round(p['side_px']*META['pixel']/1000,3))
                    results.append(p)
        print('BELT',lat0,'degrees, cumulative retained',len(results),flush=True)
    # A shift of a pixel can assign the same maximum to adjacent sectors.
    kept = []
    for p in sorted(results,key=lambda p:-p['score']):
        def distance(q):
            a,b = math.radians(p['lat']),math.radians(q['lat'])
            dl = math.radians(p['lon_e']-q['lon_e'])
            h = math.sin((a-b)/2)**2 + math.cos(a)*math.cos(b)*math.sin(dl/2)**2
            return 12102*math.asin(math.sqrt(min(1,h)))
        if all(distance(q)>=.36*max(p['side_km'],q['side_km']) for q in kept):
            kept.append(p)
    return dict(source=NAME,sha256=META['sha256'],source_pixels=z.size,
                source_valid=int(np.isfinite(z).sum()),spacing_m=META['pixel'],
                sectors=72,overlapping_windows=dict(totals),owned=len(results),hits=kept)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true',help='Fetch the pinned 67 MB GTDR once')
    parser.add_argument('--file',type=Path,default=Path('cache')/NAME)
    parser.add_argument('--out',type=Path,default=Path('gtdr-search.json'))
    args = parser.parse_args()
    cv.setNumThreads(1)
    data = raster(args.file,args.download)
    start = time.perf_counter()
    report = screen(data)
    print('REPORT',json.dumps({k:v for k,v in report.items() if k!='hits'}),
          len(report['hits']),'hits in',round(time.perf_counter()-start,3),'seconds')
    for p in report['hits'][:12]:
        print('HIT',p)
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
