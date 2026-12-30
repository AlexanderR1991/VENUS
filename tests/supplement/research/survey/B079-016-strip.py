"""Exploratory comparison to a published corona and a fixed strip across V079-020."""
import base64
import io
import math
import runpy

import cv2 as cv
import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.edge_trial import load_strip
from tools.survey_measure import location

JOB = 'B079-016'
LAT, LON = 40.5, 212.3
STEP_KM = .075
RADIUS_KM = 75
IMAGE = 'media/radar/B079-016-corona.svg'


def projected(bounds):
    """Continuous raster edges. The first pixel centre is (.5, .5)."""
    return ((LON-bounds['west'])*1536/(bounds['east']-bounds['west']),
            (bounds['north']-LAT)*768/(bounds['north']-bounds['south']))


def orientation(z, centre):
    """Mean squared gradient share along a radius vs across vertical stripes."""
    if not np.isfinite(z).all():
        raise ValueError('Incomplete strip')
    grey = cv.GaussianBlur(z.astype('float64'), (9,9), 2)
    gy, gx = np.gradient(grey)
    xx = np.arange(z.shape[1])+.5-centre[0]
    yy = np.arange(z.shape[0])+.5-centre[1]
    h, w = z.shape
    d = np.hypot(yy[:, None], xx)
    radius = d*STEP_KM
    radial = ((gx*xx+gy*yy[:,None])/np.maximum(d,1.e-9))**2
    energy = gx*gx+gy*gy
    # Keep a five-pixel border clear of the blur and derivative stencil.
    valid = np.zeros_like(energy, dtype=bool)
    valid[5:h-5,5:w-5] = True
    stats = []
    for side, columns in [('west', xx<0), ('east', xx>=0)]:
        for lo,hi in [(30,60),(60,90),(90,110)]:
            use = valid & columns & (radius >= lo) & (radius < hi)
            total = float(energy[use].sum())
            def share(values):
                return round(float(values[use].sum()/total), 6) if total else None
            stats.append(dict(side=side, km=[lo,hi], cells=int(use.sum()),
                              radial=share(radial), horizontal=share(gx*gx)))
    return stats


def strip_control(record, x):
    """Fixed 17-column strips in the unprojected source image, no peak search."""
    raw = load_strip(location(record['id'],'Left'),
                     dict(window=record['window'], sha256=record['sha256']['Left']))
    if raw.shape != (768,2024) or not np.all(raw):
        raise ValueError('Unexpected source coverage')
    out = []
    # A fourth step west would clip the fixed 17-column strip. Keep the controls symmetric.
    for step in range(-3,4):
        column = math.floor((x+.5+96*step)*raw.shape[1]/1536)
        start = column-8
        zone = raw[:, start:column+9].astype(float)
        if zone.shape != (768,17):
            raise ValueError('Unexpected edge')
        blocks = zone.reshape(8,96,17)
        jumps = np.abs(np.diff(blocks,axis=1))
        out.append(dict(step=step, column=column,
                        mean=round(float(jumps.mean()),5),
                        byBlock=jumps.mean(axis=(1,2)).round(5).tolist()))
    return out


def preview(z):
    panel = visual_sheets.overview(z,2)
    if panel.size != (1536,384):
        raise ValueError('Unexpected display scale')
    buf = io.BytesIO()
    panel.save(buf, format='JPEG', quality=89, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1536" height="384" viewBox="0 0 1536 384">'
            '<title>Magellan · V079-021 bis V079-023 · 230,4 × 57,6 km</title>'
            '<image width="1536" height="384" href="data:image/jpeg;base64,'+data+'"/></svg>\n')


def run():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB,review.method()))
    sight = g.read(g.SURVEY/(JOB+'-third.json'))
    rows = survey.batches(survey.products()[0])[JOB]
    review.validate(numeric,JOB,rows,review.method())
    # The atlas previews belong to the first reading. Check the separate archive here.
    vr.validate(sight,rows,numeric,vr.method(),verify_images=False)
    for record in sight['records']:
        for view in record['views'].values():
            if 'imageSHA256' in view:
                path = g.SURVEY/JOB/vr.preview_name(view['sha256'][:8], vr.method())
                if g.digest(path.read_bytes()) != view['imageSHA256']:
                    raise ValueError('Different archived pair '+path.name)
    def mark(i):
        note = sight['records'][i]['views']['Left']['observation']
        if note['status'] != 'alarm':
            raise ValueError('Missing fixed point')
        return vr.coordinates(rows[i],note)
    records = numeric['records']
    if [r['id'] for r in records[4:]] != ['V079-020','V079-021','V079-022','V079-023']:
        raise ValueError('Unexpected layout')
    grids = [visual_sheets.grid(r,'Left') for r in records[5:]]
    if any(im.shape != (768,1536) for im in grids):
        raise ValueError('Unexpected resolution')
    strip = np.hstack(grids)[:,768:-768]
    cx,cy = projected(rows[6]['boundsDeg'])
    centre = (768+cx,cy)
    x,y,lat,lon = mark(6)
    sx,sy = x+.5+768,y+.5
    gap = math.hypot(sx-centre[0],sy-centre[1])*STEP_KM
    dx,dy,*_ = mark(5)
    patch = grids[0][dy-32:dy+33,dx-32:dx+33]
    if patch.shape != (65,65) or not np.isfinite(patch).all():
        raise ValueError('Incomplete dark patch')
    data = dict(job=JOB, exploratory=True, addedAreaKm2=0, review=numeric['payload_sha256'],
                visual=sight['digest'], image=IMAGE, stepKm=STEP_KM, shape=list(strip.shape),
                reference=dict(doi='10.1023/A:1006009531826', page=103, lat=LAT, east=LON,
                               radiusKm=RADIUS_KM, xy=np.round(centre,5).tolist()),
                sight=dict(lat=lat,east=lon,xy=[sx,sy], distanceKm=round(gap,5)),
                seams=[768,2304], orientations=orientation(strip,centre),
                streak020=strip_control(records[4],mark(4)[0]),
                dark021=dict(centre=[dx,dy], count=int(patch.size), mean=round(float(patch.mean()),5),
                             std=round(float(patch.std()),5)))
    refine = runpy.run_path(str(g.SURVEY/'B079-000-refine.py'))
    tied, image = refine['run'](JOB, tied_window='V079-022', plan=g.SURVEY/(JOB+'-third-plan.md'))
    tied['image'] = 'media/radar/B079-016-refine-022.svg'
    data['tiedRefinement'] = tied
    return data, {IMAGE:preview(strip), tied['image']:image}


def verify(canonical, repeat):
    """Only these two recorded angle representations are known. Compare every field."""
    import copy
    other = copy.deepcopy(repeat)
    first = canonical['tiedRefinement']['trials']
    second = other['tiedRefinement']['trials']
    differences = [abs(a['deg']-b['deg']) for a,b in zip(first,second,strict=True)]
    for a,b in zip(first,second,strict=True):
        b['deg'] = a['deg']
    if (canonical != other or len(differences) != 81 or
            any(d != 2**-18 for d in differences)):
        raise ValueError('Unexpected difference between archived runs')


if __name__ == '__main__':
    first = g.read(g.SURVEY/(JOB+'-strip.json'))
    second = g.read(g.SURVEY/JOB/'strip-repeat.json')
    verify(first, second)
    results, images = run()
    if results not in (first, second):
        raise SystemExit('Changed measurements')
    for name, svg in images.items():
        if svg != (g.ROOT/'site'/name).read_text(encoding='utf-8'):
            raise SystemExit('Changed preview '+name)
    print(JOB,g.identity(results))
