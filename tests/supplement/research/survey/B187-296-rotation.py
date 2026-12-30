"""Retest the single loose sidelook maximum with its original, unfolded pose."""
import argparse
from itertools import product

import cv2 as cv

from tools import pyramid_sidelook as side, survey, survey_grid as g, survey_review as review, visual_sheets
from tools.pyramids import complete, prepare
from tools.survey_worker import publish_local

JOB = 'B187-296'


def recover(data, mask, best):
    candidates = [p for p in side.proposals(data) if complete(mask,p[0],p[1],.93*p[2]+2)]
    matches = []
    for i in range(0,len(candidates),128):
        for x,y,d,a in side.refine(data,candidates[i:i+128]):
            if (round(x,3),round(y,3),round(d,3),round(a+135,3)%180) == (
                    best['x'],best['y'],best['side_px'],best['split_deg']):
                matches.append((x,y,d,a))
    pose, = set(matches)
    return pose


def check(pair, pose):
    data,mask = pair
    x,y,d,_ = pose
    if not complete(mask,x,y,.93*d+2):
        return None
    v = side.measure(data,[pose])[0]
    return dict(score=round(float(v[0]),5),seams=round(float(v[-1]),5),
                loose=bool(v[0]>=side.LIMIT),strict=bool(v[0]>=side.LIMIT and v[-1]>=side.FOUR_FACE_MIN))


def run():
    cv.setNumThreads(1)
    rows = survey.batches(survey.products()[0])[JOB]
    src = g.read(review.path_for(JOB,review.method()))
    review.validate(src,JOB,rows,review.method())
    (rec,look,s), = ((r,k,v['shapes']['sidelook']) for r in src['records'] for k,v in r['views'].items()
                  if v and v['shapes']['sidelook']['loose'])
    if s['loose']!=1 or s['hits']:
        raise ValueError('Different loose case')
    other, = (k for k in g.LOOKS if k!=look)
    best = s['best']
    grids = {k:prepare(visual_sheets.grid(rec,k)) for k in (look,other)}
    x,y,d,a = recover(*grids[look],best)
    trials = []
    for dx,dy,angle in product((-2,0,2),(-2,0,2),(-3,0,3)):
        pose = (x+dx,y+dy,d,a+angle)
        trials.append(dict(dx=dx,dy=dy,turn=angle,looks={k:check(v,pose) for k,v in grids.items()}))
    fixed, = (r['looks'] for r in trials if r['dx']==r['dy']==r['turn']==0)
    if ([fixed[look]['score'],fixed[look]['seams'],fixed[other]['score'],fixed[other]['seams']] !=
            [best['score'],best['side_seams'],best['opposite'],best['oppositeSeams']]):
        raise ValueError('Different centre result')
    proof = dict(job=JOB,window=rec['id'],look=look,review=src['payload_sha256'],exploratory=True,
                 addedAreaKm2=0,pose=[x,y,d,a],origin=[round(x)-150,round(y)-150],
                 limit=side.LIMIT,minimumSeams=side.FOUR_FACE_MIN,trials=trials,
                 image=f'media/radar/{JOB}-side.svg')
    return proof,visual_sheets.plate(visual_sheets.pair(rec,look,round(x),round(y)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    write = parser.parse_args().write
    result,svg = run()
    path = g.SURVEY/f'{JOB}-rotation.json'
    image = g.ROOT/'site'/result['image']
    if write and not path.exists():
        publish_local(result,path)
    elif result != g.read(path):
        raise SystemExit('Different pose tests')
    if write and not image.exists():
        with image.open('x',encoding='utf-8',newline='\n') as stream:
            stream.write(svg)
    elif image.read_text(encoding='utf-8') != svg:
        raise SystemExit('Different side preview')
    print(JOB,g.identity(result))
