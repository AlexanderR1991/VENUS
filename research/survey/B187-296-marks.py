"""Separate a black quadrilateral from low backscatter using FMAP validity."""
import argparse

import cv2 as cv
import numpy as np

from tools import survey, survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B187-296'
CODE = 'bf952718'
SEED = (110,440)  # 2x unmarked overview position (55,220) in the image itself


def describe(primary, opposite, seed):
    if primary.shape != opposite.shape:
        raise ValueError('Different geometry')
    missing = (~np.isfinite(primary)).astype('uint8')
    _,labels,stats,_ = cv.connectedComponentsWithStats(missing,connectivity=4)
    x,y = seed
    key = labels[y,x]
    if not key:
        raise ValueError('Seed is measured')
    left,top,w,h,area = map(int,stats[key])
    region = labels==key
    valid = np.isfinite(opposite)[region]
    return dict(seed=list(seed),box=[left,top,w,h],missing=area,
                measuredOpposite=int(valid.sum()),missingOpposite=int((~valid).sum()),
                totalMissing=int(missing.sum()))


def run():
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB,review.method()))
    review.validate(numeric,JOB,rows,review.method())
    rec, = (r for r in numeric['records'] if any(s.startswith(CODE) for s in r['sha256'].values()))
    look, = (k for k,s in rec['sha256'].items() if s.startswith(CODE))
    other, = (k for k in g.LOOKS if k!=look)
    a,b = (visual_sheets.grid(rec,k) for k in (look,other))
    data = describe(a,b,SEED)
    x,y = SEED
    origin = [max(0,min(size-300,v-150)) for size,v in zip(a.shape[::-1],SEED)]
    proof = dict(job=JOB,window=rec['id'],look=look,source=rec['sha256'],addedAreaKm2=0,
                 exploratory=True,connectivity=4,origin=origin,image=f'media/radar/{JOB}-gap.svg',**data)
    return proof,visual_sheets.plate(visual_sheets.pair(rec,look,x,y))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    write = parser.parse_args().write
    result,svg = run()
    path = g.SURVEY/f'{JOB}-marks.json'
    image = g.ROOT/'site'/result['image']
    if write and not path.exists():
        publish_local(result,path)
    elif result != g.read(path):
        raise SystemExit('Different gap')
    if write and not image.exists():
        with image.open('x',encoding='utf-8',newline='\n') as stream:
            stream.write(svg)
    elif image.read_text(encoding='utf-8') != svg:
        raise SystemExit('Different gap preview')
    print(JOB,g.identity(result))
