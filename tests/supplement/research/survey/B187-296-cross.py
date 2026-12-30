"""Fixed ring controls for B187-296 and the exploratory B233-136 third reading."""
import argparse
import tempfile
from pathlib import Path

from PIL import Image
from itertools import product

import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B187-296'
REFERENCE = 'B233-136'
LIMIT = 18
RADII = (8,12,16)
Y, X = np.mgrid[-32:33,-32:33]
R2 = X*X + Y*Y
RING = (R2 >= 24**2) & (R2 <= 32**2)
SECTORS = np.floor(((np.arctan2(Y,X)+np.pi/8) % (2*np.pi)) / (np.pi/4)).astype(int)
ARCS = [RING & (SECTORS == i) for i in range(8)]
DISKS = [R2 <= r*r for r in RADII]


def contrast(z,x,y):
    if z is None or x<32 or y<32 or x+32>=z.shape[1] or y+32>=z.shape[0]:
        return None
    t = z[y-32:y+33,x-32:x+33]
    if not np.isfinite(t).all():
        return None
    outer = float(np.median(t[RING]))
    centre = [float(np.median(t[m])) for m in DISKS]
    arcs = [float(np.median(t[m])) for m in ARCS]
    return dict(inner=centre, ring=outer, arcs=arcs, dn=[round(v-outer,5) for v in centre],
                minSectorDn=[round(v-max(arcs),5) for v in centre])


def pair(grids,x,y):
    result = {k:contrast(grids.get(k),x,y) for k in g.LOOKS}
    if all(result.values()):
        weaker = [min(v['dn'][i] for v in result.values()) for i in range(len(RADII))]
    else:
        weaker = None
    return dict(x=x,y=y,looks=result,weaker=weaker)


def sample(grids,x,y):
    p = pair(grids,x,y)
    controls = []
    for dx,dy in product((-96,0,96), repeat=2):
        if dx or dy:
            t = pair(grids,x+dx,y+dy)
            controls.append(dict(x=t['x'],y=t['y'],weaker=t['weaker']))
    return dict(**p,controls=controls)


def reread(rows, numeric):
    """Recompute all diagnostics using the supplemental observations without adding markers."""
    doc = g.read(g.SURVEY/f'{REFERENCE}-third.json')
    vr.validate(doc, rows, numeric, vr.method(), verify_images=False)
    notes = {v['sha256'][:8]: v['observation'] for r in doc['records'] for v in r['views'].values()}
    with tempfile.TemporaryDirectory() as work:
        computed = vr.measure(rows, numeric, notes, Path(work))
        for rec, saved in zip(computed, doc['records'], strict=True):
            for side, v in rec['views'].items():
                if v['observation']['status'] == 'alarm':
                    with Image.open(Path(work)/(v['sha256'][:8]+'.png')) as im:
                        checksum = g.digest(visual_sheets.plate(im).encode())
                    v.update(imageSHA256=checksum, followUp=saved['views'][side]['followUp'])
        # The ring test uses the fixed coordinates and the original grids.
        # Also compare all image hashes, masks and on-site controls. Report
        # tiny changes in the descriptor distances separately from the signal.
        for rec,saved in zip(computed,doc['records'],strict=True):
            for side,v in rec['views'].items():
                for kind in ('maxwell','unusual'):
                    a = v['texture'][kind]
                    b = saved['views'][side]['texture'][kind]
                    if a is not None and b is not None and a['distance'] != b['distance']:
                        diff = abs(a['distance']-b['distance'])
                        if diff>0.000010001:
                            raise ValueError(f"Different texture distance {rec['id']} {side} {kind}: {diff}")
                        print('Texture rounding',rec['id'],side,kind,a['distance'],b['distance'])
                        # Compare the rest exactly without mutating either record.
        def without_distances(record):
            def fields(v):
                t = v['texture']
                meta = {k:({f:x for f,x in val.items() if f!='distance'} if isinstance(val,dict)
                           else val) for k,val in t.items()}
                return dict(v,texture=meta)
            return dict(record,views={k:fields(v) for k,v in record['views'].items()})
        if list(map(without_distances,computed)) != list(map(without_distances,doc['records'])):
            raise ValueError('Different supplemental marks, controls, images or coverage')
    return doc


def passes(v, i):
    return v is not None and v['dn'][i] >= LIMIT and v['minSectorDn'][i] > 0


def count(cells):
    return dict(valid=len(cells),above=[sum(c['dn'][i]>=LIMIT for c in cells) for i in range(3)],
                strict=[sum(passes(v,i) for v in cells) for i in range(3)])


def winner(cells):
    # Stable input order is window, row, column and then Left before Right.
    both = [(q['weaker'][1],q,'Left') for q in cells if q['weaker'] is not None]
    single = [(v['dn'][1],q,k) for q in cells for k,v in q['looks'].items() if v is not None]
    if not single:
        return None
    score,q,look = max(both or single,key=lambda a:a[0])
    return dict(window=q['window'],x=q['x'],y=q['y'],first=look,score=score,paired=bool(both))


def evaluate(job):
    rows = survey.batches(survey.products()[0])[job]
    numeric = g.read(review.path_for(job,review.method()))
    review.validate(numeric,job,rows,review.method())
    if job == REFERENCE:
        sight = reread(rows,numeric)
    else:
        sight = g.read(vr.path(job,vr.method()))
        vr.validate(sight,rows,numeric,vr.method())
    marks, cells = {}, []
    for row, rec, read in zip(rows,numeric['records'],sight['records'],strict=True):
        grids = {k:visual_sheets.grid(rec,k) for k in g.LOOKS if rec['views'][k]}
        for k,v in read['views'].items():
            if 'followUp' in v:
                x,y,_,_ = vr.coordinates(row,v['observation'])
                marks[v['sha256'][:8]] = dict(window=row['id'],look=k,**sample(grids,x,y))
        h,w = rec['shape']
        for y in range(32,h-32,65):
            for x in range(32,w-32,65):
                q = pair(grids,x,y)
                for k,v in q['looks'].items():
                    if v is not None:
                        q['looks'][k] = dict(dn=v['dn'],minSectorDn=v['minSectorDn'])
                cells.append(dict(window=row['id'],**q))
    valid = [q for q in cells if q['weaker'] is not None]
    for v in marks.values():
        eligible = [q for q in valid if q['window']!=v['window'] or abs(q['x']-v['x'])>=65 or abs(q['y']-v['y'])>=65]
        v['available'] = len(eligible)
        v['atLeast'] = None if v['weaker'] is None else [
            sum(q['weaker'][i]>=value for q in eligible) for i,value in enumerate(v['weaker'])]
    by_look = {k:count([q['looks'][k] for q in cells if q['looks'][k] is not None]) for k in g.LOOKS}
    joint = [dict(dn=q['weaker'],minSectorDn=[min(v['minSectorDn'][i] for v in q['looks'].values())
                                               for i in range(3)]) for q in valid]
    best = winner(cells)
    svg = None
    if best and job == JOB:
        rec, = (r for r in numeric['records'] if r['id']==best['window'])
        h,w = rec['shape']
        x,y = best['x'],best['y']
        best['origin'] = [max(0,min(w-300,x-150)),max(0,min(h-300,y-150))]
        best['image'] = f'media/radar/{job}-core.svg'
        svg = visual_sheets.plate(visual_sheets.pair(rec,best['first'],x,y))
    # Keep every position and both directions, including gaps. Use compact rows on disk.
    packed = [[q['window'],q['x'],q['y']]+[
        None if v is None else [v['dn'],v['minSectorDn']] for v in (q['looks'][k] for k in g.LOOKS)] for q in cells]
    return dict(job=job,exploratory=job==REFERENCE,review=numeric['payload_sha256'],visual=sight['digest'],
                records=marks,grid=dict(total=len(cells),both=count(joint),byLook=by_look,best=best,cells=packed)),svg


def run():
    target,svg = evaluate(JOB)
    control,_ = evaluate(REFERENCE)
    return dict(job=JOB,addedAreaKm2=0,plan=g.digest((g.SURVEY/(JOB+'-plan.md')).read_bytes()),
                radii=list(RADII),ring=[24,32],primaryRadius=12,thresholdDn=LIMIT,step=65,
                layout='window, x, y, Left, Right. Each look is null or [dn, minSectorDn] in radius order.',
                metric='Median disk minus median annulus, then minus brightest sector instead. Eight sectors clockwise from east.',
                rule='above includes equality. strict also requires positive minSectorDn. both requires both looks.',
                target=target,control=control),svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    write = parser.parse_args().write
    result,svg = run()
    path = g.SURVEY/f'{JOB}-cross.json'
    if write and not path.exists():
        publish_local(result,path)
    elif result != g.read(path):
        raise SystemExit('Contrast control changed')
    if svg:
        image = g.ROOT/'site'/result['target']['grid']['best']['image']
        if write and not image.exists():
            with image.open('x',encoding='utf-8',newline='\n') as stream:
                stream.write(svg)
        elif image.read_text(encoding='utf-8') != svg:
            raise SystemExit('Comparison changed')
    print(JOB,g.identity(result))
