"""Exploratory paired contrast at every first-look alert. No peak or shift fitting."""
import argparse
from itertools import product

import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B233-136'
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


def run():
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB,review.method()))
    review.validate(numeric,JOB,rows,review.method())
    sight = g.read(vr.path(JOB,vr.method()))
    vr.validate(sight,rows,numeric,vr.method())
    marks, comparisons = {}, []
    for row, rec, read in zip(rows,numeric['records'],sight['records'],strict=True):
        grids = {k:visual_sheets.grid(rec,k) for k in g.LOOKS if rec['views'][k]}
        for k,v in read['views'].items():
            if 'followUp' in v:
                x,y,_,_ = vr.coordinates(row,v['observation'])
                marks[v['sha256'][:8]] = dict(window=row['id'],look=k,**sample(grids,x,y))
        # Disjoint 65-pixel squares on one grid per window. Missing data stay missing.
        h,w = rec['shape']
        for y in range(32,h-32,65):
            for x in range(32,w-32,65):
                score = pair(grids,x,y)['weaker'] if len(grids)==2 else None
                comparisons.append(dict(window=row['id'],x=x,y=y,weaker=score))
    valid = [q for q in comparisons if q['weaker'] is not None]
    for v in marks.values():
        # Do not let comparison windows share any of the marked 65 by 65 support.
        eligible = [q for q in valid if q['window']!=v['window'] or abs(q['x']-v['x'])>=65 or abs(q['y']-v['y'])>=65]
        v['available'] = len(eligible)
        v['atLeast'] = None if v['weaker'] is None else [
            sum(q['weaker'][i]>=value for q in eligible) for i,value in enumerate(v['weaker'])]
    return dict(job=JOB,exploratory=True,addedAreaKm2=0,review=numeric['payload_sha256'],
                visual=sight['digest'],radii=list(RADII),ring=[24,32],primaryRadius=12,
                signs='Median core minus median annulus, DN. Weaker is the smaller difference across both looks.',
                arcs='Eight 45 degree arcs clockwise from east, first centred on east.',
                records=marks,grid=dict(total=len(comparisons),valid=len(valid),cells=comparisons))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    result = run()
    path = g.SURVEY/f'{JOB}-cross.json'
    if parser.parse_args().write:
        publish_local(result,path)
    elif result != g.read(path):
        raise SystemExit('Contrast control changed')
    print(JOB,g.identity(result))
