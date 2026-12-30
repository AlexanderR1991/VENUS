"""Lesson 109. Select the same number of examples at most, in each of three arms."""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from tools import lattice_predict as lattice, predict as p, survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B052-016'
TARGET = Path(__file__).with_suffix('.json')
ARMS = {'forecast': 0, 'minus': -1, 'plus': 1}


def proposals(masks):
    """Emit the same admissible first rows in bank order, before scoring row three."""
    width = masks[0].shape[1] + 2*lattice._PAD
    exact, close, valid = (np.pad(mask, lattice._PAD).ravel() for mask in masks)
    peaks = np.flatnonzero(exact)
    for (dx, dy), directions in lattice.BANK.items():
        step = dx + width*dy
        sx, sy = (dx+1)//2, (dy+1)//2
        shift = sx + width*sy
        anchors = peaks[exact[peaks-step] & exact[peaks+step]]
        if not anchors.size:
            continue
        for ux, uy in directions:
            row = ux + width*uy
            before = anchors - row
            # An exact pair of rows has two anchors and counts only once.
            starts = np.concatenate((anchors, before[lattice._count(exact, before, step) != 3]))
            offsets = (0, row, 2*row, 2*row-shift, 2*row+shift)
            area = starts[:, None] + offsets
            supported = lattice._count(close, area, step)
            keep = ((supported[:, :2].sum(axis=1) >= 5) &
                    (lattice._count(valid, area, step) == 3).all(axis=1))
            if keep.any():
                aligned = lattice._count(exact, area[keep], step)
                xys = [(int(k % width)-lattice._PAD-dx, int(k // width)-lattice._PAD-dy)
                       for k in starts[keep]]
                yield xys, [dx, dy], [ux, uy], [sx, sy], supported[keep].tolist(), aligned.tolist()


def select(masks):
    out = dict(eligibleCentres=int(masks[2].sum()), predictions=0)
    for arm in ARMS:
        out[arm] = dict(eight=0, complete=0, examples=[])
    shortlist = {k: [] for k in ARMS}
    for xys, step, row, shift, hits, exact in proposals(masks):
        out['predictions'] += len(xys)
        for column, arm in enumerate(ARMS, 2):
            candidates = []
            for origin, h, e in zip(xys, hits, exact, strict=True):
                counts = [h[0], h[1], h[column]]
                total = sum(counts)
                if total < 8:
                    continue
                out[arm]['complete' if total == 9 else 'eight'] += 1
                item = dict(start=list(origin), step=step, row=row, shift=shift, rows=counts,
                            matches=total, exact=e[0]+e[1]+e[column], controls=h[3:])
                candidates.append(item)
            # Same stable two-stage ranking as the registered forecast.
            shortlist[arm].extend(sorted(candidates, key=rank)[:3])
    for arm in ARMS:
        centres = []
        for example in sorted(shortlist[arm], key=rank):
            centre = np.add(example['start'], example['step']) + example['row']
            if any(np.max(abs(centre-c)) <= 2 for c in centres):
                continue
            centres.append(centre)
            out[arm]['examples'].append(example)
            if len(centres) == 3:
                break
    return out


def rank(item):
    return -item['matches'], -item['exact']


def recheck(example, sign, opposite, polarity):
    """Only row three is displaced. No recentering or peak search in the other look."""
    if opposite is None:
        return None
    xy = np.array([[example['start'] + i*np.array(example['step']) + j*np.array(example['row'])
                    for i in range(3)] for j in range(3)])
    xy[2] += sign*np.array(example['shift'])
    x, y = xy.reshape(9, 2).T
    _, same, valid = opposite[polarity]
    other = opposite['dark' if polarity == 'bright' else 'bright'][1]
    if (x.min() < 0 or y.min() < 0 or x.max() >= valid.shape[1] or y.max() >= valid.shape[0]
            or not valid[y, x].all()):
        return None
    return dict(same=int(same[y, x].sum()), inverted=int(other[y, x].sum()))


def measure(masks, other, polarity):
    panel = select(masks)
    for arm, sign in ARMS.items():
        group = panel[arm]
        group['opposite'] = [recheck(item, sign, other, polarity) for item in group['examples']]
    return panel


def verify(panel, registered, opposite):
    baseline = dict(panel['forecast'])
    reverse = baseline.pop('opposite')
    baseline.update(eligibleCentres=panel['eligibleCentres'], predictions=panel['predictions'],
                    controls=[panel[k]['eight']+panel[k]['complete'] for k in ('minus', 'plus')])
    if baseline != registered or reverse != opposite:
        raise ValueError('Forecast, controls or opposite look differ from the sealed run')


def summary(views, polarity):
    out = dict(predictions=sum(v[polarity]['predictions'] for v in views))
    for arm in ARMS:
        panels = [v[polarity][arm] for v in views]
        reverse = [r for group in panels for r in group['opposite']]
        out[arm] = dict(eight=sum(x['eight'] for x in panels),
                        complete=sum(x['complete'] for x in panels), examples=len(reverse),
                        missing=reverse.count(None),
                        sameEight=sum(r is not None and r['same'] >= 8 for r in reverse),
                        invertedEight=sum(r is not None and r['inverted'] >= 8 for r in reverse))
    return out


def masks_for(z):
    z = lattice._grid(z)
    return dict(bright=lattice._masks(z), dark=lattice._masks(255.-z))


def evaluate():
    cv.setNumThreads(1)
    spec = p.method()
    source = g.read(p.path(JOB, spec))
    batch = g.read(p.review.path_for(JOB, p.review.method()))
    if (source['method'] != spec or source['job'] != JOB or batch['job'] != JOB
            or source['digest'] != g.identity(source['views'])
            or source['source'] != batch['payload_sha256'] or source['source'] != g.identity(batch['records'])):
        raise ValueError('Different source')
    views = []
    for record in batch['records']:
        images = {k: masks_for(p.grid(record, k)) for k in g.LOOKS if record['views'][k] is not None}
        for i, look in enumerate(g.LOOKS):
            if look not in images:
                continue
            reference = source['views'][len(views)]
            if (reference['id'] != record['id'] or reference['look'] != look
                    or reference['sha256'] != record['sha256'][look]
                    or reference['otherSha256'] != record['sha256'][g.LOOKS[1-i]]):
                raise ValueError('Different look')
            view = dict(id=record['id'], look=look)
            for key in p.POLARITIES:
                panel = measure(images[look][key], images.get(g.LOOKS[1-i]), key)
                verify(panel, reference['lattice'][key], reference['opposite'][key])
                view[key] = panel
            views.append(view)
    if len(views) != len(source['views']):
        raise ValueError('Incomplete views')
    return dict(job=JOB, lesson='109-prediction-280', source=source['source'], forecast=source['digest'],
                addedAreaKm2=0, rowThreeShift=ARMS, summary={k: summary(views, k) for k in p.POLARITIES},
                views=views, key='Positions start + i*step + j*row, i,j=0..2. Add rowThreeShift * shift '
                'only for j=2. Controls count the minus and plus last rows out of three. Eight and '
                'complete count all 8/9 and 9/9 poses. Only up to three examples per arm, polarity '
                'and view are checked in the opposite look. Null means missing coverage. Positions may overlap.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Shifted grid evidence changed')
    print(JOB, result['summary'], g.identity(result))
