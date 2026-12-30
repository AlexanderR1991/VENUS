"""Context only. Preserve the correspondence with the three measured windows."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import math
import numpy as np
from tools.pyramids import square_pixels

from tools import survey_grid as g, visual_sheets
from tools.edge_trial import load_strip
from tools.motif_data import DEG, META, header
from tools.pyramid_survey import CACHE
from tools.ranges import subset
from tools.survey_worker import publish_local

JOB = 'B079-016'
X, Y, W, H = 43516, 59712, 4048, 3072
TOP = 60672 - Y
FILE = CACHE/(JOB+'-context.raw')


def context(download):
    spec = g.version()
    batch = g.read(g.receipt(JOB, spec))
    g.validate(batch, spec)
    images = []
    for r in batch['records'][-3:]:
        t = r['tile']
        images.append(load_strip(CACHE/(t['id']+'-Left.png'), dict(window=t['window'], sha256=t['Left'])))
    middle = np.hstack(images)[:,1012:-1012]
    if batch['records'][-3]['tile']['window'] != [X-1012, Y+TOP, 2024, 768]:
        raise ValueError('Different geometry')
    if download:
        offsets = header('Left')
        meta = META['Left']

        def get(j):
            if TOP <= j < TOP+768:
                return middle[j-TOP].tobytes()
            data, tag = subset(meta['url'], offsets[Y+j]+X, W, meta['etag'])
            if tag != meta['etag'] or len(data) != W:
                raise ValueError('Different source mosaic')
            return data

        with ThreadPoolExecutor(5) as pool:
            raw = b''.join(pool.map(get, range(H)))
        if not FILE.exists():
            with FILE.open('xb') as f:
                f.write(raw)
        if FILE.read_bytes() != raw:
            raise ValueError('Different context in cache')
    image = np.frombuffer(FILE.read_bytes(), np.uint8).reshape(H, W)
    if not np.array_equal(image[TOP:TOP+768], middle):
        raise ValueError('Different overlap with measured strip')
    return image


def measure(image):
    src = META['Left']
    dx, _, x0, _, dy, y0 = src['transform'][:6]
    lat0, lon0 = 40.5, 212.3
    phi = math.radians(lat0)
    radius = 6051
    size = 1024

    def position(lat, lon):
        x = ((DEG*(lon-360)-x0)/dx-X)/W
        y = ((DEG*lat-y0)/dy-Y)/H
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError('Mark outside context')
        return [round(size*z, 3) for z in (x, y)]

    def distance(lat, lon):
        a = (math.sin(math.radians(lat-lat0)/2)**2 +
             math.cos(phi)*math.cos(math.radians(lat))*math.sin(math.radians(lon-lon0)/2)**2)
        return round(2*radius*math.asin(math.sqrt(a)), 3)

    records = g.read(g.SURVEY/f'{JOB}-offsets.json')
    marks = {}
    for code in ('7dade4b0', 'b0ee626e'):
        rec = records['records'][code]
        lat, lon = rec['lat'], rec['lon']
        x, y = position(lat, lon)
        i, j = records['readings'][code]['first']
        shift = {'V079-022': 768, 'V079-023': 2304}[rec['window']]
        if abs(3*x-(shift+i+.5)) > .05 or abs(3*y-(TOP+j+.5)) > .05:
            raise ValueError('Mark disagrees with FMAP registration')
        marks[code] = dict(window=rec['window'], lat=lat, lon=lon, xy=[x,y], km=distance(lat,lon))
    info = dict(citation='Basilevsky & Head, p. 103, reporting Pronin (1997)',
                doi='10.1023/A:1006009531826', lat=lat0, lon=lon0, xy=position(lat0,lon0),
                approximateDiameterKm=150,
                referenceRadiiPx=[round(75*size/b, 3) for b in
                                  (W*dx*.001*math.cos(phi), -H*dy*.001)],
                use='Scale guide at the published latitude. No boundary fit or new stereo coverage.')
    data = square_pixels(image, H)
    buf = io.BytesIO()
    visual_sheets.overview(data, 3).save(buf, format='JPEG', quality=87, optimize=True)
    jpg = buf.getvalue()
    return dict(job=JOB, addedAreaKm2=0, look='Left', url=src['url'], etag=src['etag'],
                window=[X,Y,W,H], sha256=g.digest(image.tobytes()), transform=src['transform'],
                overlapSHA256=g.digest(image[TOP:TOP+768].tobytes()), radiusKm=radius,
                offsets=g.identity(records), reference=info, marks=marks,
                preview=dict(file=f'media/radar/{JOB}-context.jpg', size=size,
                             sha256=g.digest(jpg), stripY=[TOP//3,(TOP+768)//3])), jpg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    proof, jpg = measure(context(args.download))
    record = g.SURVEY/f'{JOB}-context.json'
    target = g.ROOT/'site'/proof['preview']['file']
    if args.write:
        publish_local(proof, record)
        with target.open('xb') as f:
            f.write(jpg)
    elif proof != g.read(record) or jpg != target.read_bytes():
        raise ValueError('Different context or rendering')
    print(proof['reference'], proof['marks'], g.identity(proof))
