"""Lesson 096. Keep the parent neighbourhood and exact unrounded locations of every tie."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from tools import pyramid_refine as ref, survey, survey_grid as g, survey_review as review
from tools.visual_sheets import grid
from tools.pyramid_layers import verify
from tools.survey_worker import publish_local

JOB = 'B180-048'
TARGET = Path(__file__).with_suffix('.json')


def describe(rows):
    sides = sorted({p[2] for p in rows})
    return dict(count=len(rows), centres=len({p[:2] for p in rows}), sidesPx=sides,
                spanPx=max(sides)-min(sides) if sides else None, poses=[list(p) for p in rows])


def details(trials, origins, control):
    """Match original seed and unrounded result before checking the other look."""
    peak = max(p[4] for p in trials)
    out = []
    for i, (p, seed) in enumerate(zip(trials, origins, strict=True)):
        if p[4] != peak:
            continue
        result = verify(*control, *p[:4]) if control is not None else None
        out.append(dict(index=i, seed=seed, pose=list(p), opposite=result))
    return out


def check(record, look):
    z = np.asarray(grid(record, look), dtype='f')
    shapes = record['views'][look]['shapes']
    seeds, trials, winners, origins = [], [], [], []

    def collect(poses, values):
        for i in np.flatnonzero((values[:,0] >= ref.SEED_MIN) & (values[:,0] < ref.LIMIT)):
            x, y, d, t = poses[i][:4]
            seeds.append(dict(x=x, y=y, side_px=d, score=float(values[i,0]), pose=(x, y, d, t)))

    baseline, counts = ref.pyramid_scan(z, observe=collect)
    data, mask = ref.prepare(z)
    for seed in ref.suppress([s for s in seeds if ref.distinct(s, baseline)], ref.MAX_SIDE):
        poses = list(ref.nearby(*seed['pose'], mask))
        if poses:
            scores = ref.measure(data, poses)[:, 0]
            origins.extend([list(map(float,seed['pose']))+[seed['score']]] * len(poses))
            winners.append(len(trials)+int(np.argmax(scores)))
            trials.extend(tuple(map(float, p))+(float(v),)
                          for p, v in zip(poses, scores, strict=True))
    if (counts['tested'], len(baseline), len(trials)) != (
            shapes['standardTests'], shapes['standardHits'], shapes['localPoses']):
        raise ValueError('Different search coverage')
    saved = shapes['refineBest']
    result = dict(window=record['id'], look=look, tested=len(trials), registered=saved)
    if not trials:
        if saved is not None:
            raise ValueError('Unexpected stored maximum')
        return dict(result, exact=None, rounded=None, selectedIsExact=None, ties=[])
    peak = max(p[4] for p in trials)
    exact = [p for p in trials if p[4] == peak]
    rounded = [p for p in trials if round(p[4], 5) == round(peak, 5)]
    selected = trials[max(winners, key=lambda i: round(trials[i][4], 5))]
    x, y, d, t, s = selected
    pose = dict(x=round(x, 3), y=round(y, 3), side_px=round(d, 3),
                deg=round(t, 3) % 90, via='refine', score=round(s, 5))
    if saved is None or not pose.items() <= saved.items():
        raise ValueError('Different registered refinement')
    other = 'Right' if look == 'Left' else 'Left'
    control = ref.prepare(grid(record,other)) if record['views'][other] is not None else None
    return dict(result, exact=describe(exact), rounded=describe(rounded),
                ties=details(trials, origins, control),
                fixedOpposite=verify(*control, *selected[:4]) if control is not None else None,
                selected=list(selected), selectedIsExact=s == peak)


def evaluate():
    cv.setNumThreads(1)
    method = review.method()
    source = g.read(review.path_for(JOB, method))
    review.validate(source, JOB, survey.batches(survey.products()[0])[JOB], method)
    rows = [check(r, k) for r in source['records'] for k in g.LOOKS if r['views'][k] is not None]
    eligible = [r for r in rows if r['registered'] is not None]
    top = max(eligible, key=lambda a:a['registered']['score'], default=None)
    strongest = {k:top[k] for k in ('window','look','selected','fixedOpposite')} if top else None
    return dict(job=JOB, strongest=strongest, lesson='096-tie-232', source=source['payload_sha256'],
                addedAreaKm2=0, columns=['x', 'y', 'side_px', 'degUnfolded', 'rawScore'],
                records=rows, limits='All local poses per look. Exact float equality versus '
                'rounding to 5 decimals. Tied poses may share pixels.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed tie comparison')
    print(JOB, g.identity(result))
