"""Spatial replication 02. Use the fixed shifts without fitting them to new pixels."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import io
import json
import math

import cv2 as cv
import numpy as np
from PIL import Image
import tifffile

from tools.correlate import coeff, passed
from tools.pyramid_atlas import point
from tools.pyramids import array_scan, square_pixels
from tools.ranges import subset

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research' / 'east-west'
D = 6051000*math.pi/180
TARGETS = {'PIA00149-A3': ((81, 4.95), (168, 4.8)),
           'PIA00147-B3': ((51, 5.625), (114, 4.5))}
META = json.loads((ROOT/'atlas/sources.json').read_text())['Left']


def plan():
    sites = json.loads((ROOT/'atlas/registered.json').read_text())
    for target, shifts in TARGETS.items():
        anchor = next(s for s in sites if s['id'] == target[:8])
        x, y, w, h = anchor['tile']['window']
        cos = math.cos(math.radians(anchor['lat']))
        width = 4*round(384/cos)
        gap = math.ceil(64/cos)
        assert h == 768 and width % 4 == 0
        for direction, start in [('W', x-gap-width), ('E', x+w+gap)]:
            yield dict(target=target, direction=direction, site=anchor['name'],
                       file=target+'-'+direction+'.png', window=[start,y,width,h],
                       shifts=shifts, gap_columns=gap)


def digest(dn):
    return hashlib.sha256(dn.tobytes()).hexdigest()


def acquire():
    url, tag = META['url'], META['etag']
    data, actual = subset(url, 0, 8*1024**2, tag)
    if actual != tag:
        raise ValueError('FMAP version changed')
    with tifffile.TiffFile(io.BytesIO(data)) as tif:
        p = tif.pages[0]
        if (p.shape != (230948,506928) or p.rowsperstrip != 1 or p.compression != 1
                or p.dtype != np.uint8 or min(p.databytecounts) != 506928):
            raise ValueError('Unexpected FMAP layout')
        offsets = p.dataoffsets
    OUT.mkdir(exist_ok=True, parents=True)
    windows = list(plan())
    # One request per row for both flanks, discard the already analysed middle.
    for index in (0, 2):
        west, east = windows[index:index+2]
        x, y, width, h = west['window']
        span = east['window'][0]+width-x
        assert 0 < x < x+span < 506928 and 0 < y < y+h < len(offsets)

        def read(j):
            buf, etag = subset(url, offsets[j]+x, span, tag)
            if etag != tag or len(buf) != span:
                raise ValueError('Truncated row')
            return buf
        with ThreadPoolExecutor(5) as pool:
            raw = b''.join(pool.map(read, range(y,y+h)))
        band = np.frombuffer(raw, np.uint8).reshape((h,span))
        # Confirm both offset and orientation against the previous original bytes.
        gap = west['gap_columns']
        sources = json.loads((ROOT/'atlas/registered.json').read_text())
        old = next(s for s in sources if s['id'] == west['target'][:8])['tile']
        assert digest(band[:,width+gap:-width-gap]) == old['sha256']
        for view, dn in ((west, band[:,:width]),(east, band[:,-width:])):
            Image.fromarray(dn).save(OUT/view['file'])
            print('GRID',view['file'],digest(dn),flush=True)


def analyse(item):
    x, y, w, h = item['window']
    with Image.open(OUT/item['file']) as image:
        dn = np.array(image)
    assert dn.dtype == np.uint8 and dn.shape == (h,w)
    a, _, left, _, e, top = META['transform'][:6]
    assert (a, e) == (75, -75)
    item.update(sha256=digest(dn),west=(left+75*x)/D,east=(left+75*(x+w))/D,
                north=(top-75*y)/D,south=(top-75*(y+h))/D)
    panels = []
    for j in range(2):
        for i in range(4):
            chunk = dn[384*j:384*(j+1),i*w//4:(i+1)*w//4]
            panel = dict(field='AB'[j]+str(i+1),missing=int(np.count_nonzero(chunk==0)),
                         lat=round((top-(y+384*(j+.5))*75)/D,6),
                         lon_e=round(((left+(x+(i+.5)*w/4)*75)/D)%360,6))
            panels.append(panel)
            if panel['missing']:
                panel['state']='missing'
                continue
            z = np.array(Image.fromarray(chunk).resize((384,384),Image.Resampling.BOX),float)
            flags = {}
            for mode in ('standard','alternate'):
                cs = [coeff(z,angle,km,mode) for angle,km in item['shifts']]
                ok = [passed(r) for r in cs]
                flags[mode] = all(ok)
                panel[mode] = dict(correlations=np.round(cs,8).tolist(),ok=ok,both=all(ok))
            panel['state'] = ('both-filters' if all(flags.values()) else
                              'standard-only' if flags['standard'] else
                              'alternate-only' if flags['alternate'] else 'neither')
    # Separate screen for square outlines with four faces, using the fixed existing scanner.
    grid = square_pixels(dn,1536)
    hits, counts = array_scan(grid,'radar')
    for hit in hits:
        hit.update(point(hit,item,grid.shape))
    item.update(panels=panels,shape_counts=counts,shape_hits=hits)
    print('RESULT',item['file'],[p['state'] for p in panels],counts,flush=True)
    return item


def report():
    cv.setNumThreads(1)
    data = [analyse(item) for item in plan()]
    valid=[p for item in data for p in item['panels'] if not p['missing']]
    return dict(source=META['url'],etag=META['etag'],nominal_field_km=28.8,
                tested=len(valid),excluded=32-len(valid),
                primary=sum(p['standard']['both'] for p in valid),
                alternate=sum(p['alternate']['both'] for p in valid),
                robust=sum(p['state']=='both-filters' for p in valid),
                radar_candidates=sum(len(t['shape_hits']) for t in data),strips=data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true')
    args=parser.parse_args()
    if args.download: acquire()
    record=json.dumps(report(),ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    path=OUT/'results.json'
    if args.download: path.write_text(record)
    elif json.loads(record)!=json.loads(path.read_text()):
        raise ValueError('Stored and recomputed radar results differ')
