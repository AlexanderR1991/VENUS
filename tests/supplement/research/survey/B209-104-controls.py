"""B209-104. Exploratory sensitivity to local texture, without changing survey scores."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from scipy.ndimage import median_filter

from tools import second_look as sl, second_scan as scan, survey_directions as dirs
from tools import survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B209-104'
TARGET = Path(__file__).with_suffix('.json')


def test(field, item):
    baseline = dirs.fixed(field, item)
    if baseline != {'joint':9, 'full':True, 'alternate':True}:
        raise ValueError('Different input')
    d = item['detail']
    size = d['size']
    smoothed = median_filter(field, size=5, mode='reflect')
    def one(dx, dy):
        x, y = d['x'] + dx, d['y'] + dy
        if min(x,y)<0 or max(x,y)+size>384:
            return None
        box = np.s_[y:y+size,x:x+size]
        z = field[box]
        if not z.all() or z.shape != (48,48):
            raise ValueError('Invalid data in selected block')
        changed = field.copy()
        changed[box] = smoothed[box]
        jumps = (np.abs(np.diff(z,axis=0)).mean()+np.abs(np.diff(z,axis=1)).mean())/2
        return dict(offset=[dx,dy], origin=[item['x']+x,item['y']+y], pixels=z.size,
                    min=int(z.min()), max=int(z.max()), meanJump=round(float(jumps),5),
                    filtered=dirs.fixed(changed, item))
    results = [one(dx,dy) for dy in (-size,0,size) for dx in (-size,0,size) if dx or dy]
    return dict(field=[item['x'],item['y']], angles=item['angles'], km=item['km'],
                baseline=baseline, centre=one(0,0), controls=results)


def evaluate():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    details = g.read(sl.path(JOB, sl.method()))
    sl.validate(details, numeric, sl.method())
    rows = []
    for row, record in zip(numeric['records'], details['records'], strict=True):
        grids = scan.grids(row)
        for side, view in record['views'].items():
            for item in view['items']:
                if item['kind'] == 'unusual':
                    continue
                field = scan.part(grids[side],item['x'],item['y'])
                rows.append(dict(window=row['id'], look=side, **test(field,item)))
    return dict(job=JOB, exploratory=True, source=details['digest'], addedAreaKm2=0,
                method='Replace one 48x48 square on a copy by a 5x5 median of the field. '
                       'Keep angles, distances and filters fixed. Controls shift by 48 px. '
                       'meanJump is the average absolute adjacent DN difference over both axes.',
                limits='Different positions influence different subsets. Median filtering also '
                       'attenuates terrain. Selected patches and neighbouring controls are dependent.',
                rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    result=evaluate()
    if args.write and not TARGET.exists():
        publish_local(result,TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed filter test')
    print(JOB,g.identity(result))
