"""Exploratory cross-look check after seeing the primary B186-024 comparison."""
from pathlib import Path
import json
import runpy

from tools import point_matrix, survey_review, visual_sheets
from tools.survey_grid import read, identity

base = runpy.run_path(str(Path(__file__).with_name('B186-024-four.py')))
job = base['JOB']
source = read(base['SOURCE'])
batch = read(survey_review.path_for(job, survey_review.method()))
assert source['source'] == identity(batch['records'])
scenes = {r['id']: r for r in batch['records']}


def compare(view):
    scene = scenes[view['window']]
    look = view['look']
    other = {'Right': 'Left', 'Left': 'Right'}[look]
    assert view['sha256'] == scene['sha256'][look]
    masks, inside = point_matrix.maxima(visual_sheets.grid(scene, look))
    alt, good = point_matrix.maxima(visual_sheets.grid(scene, other))
    assert good.shape == inside.shape
    rows = []
    for a in view['anchors']:
        test = base['probe'](a, masks, inside)
        if test is None:
            continue
        x, y = a['start']
        dx, dy = a['step']

        def count(i, offset=0):
            n, stable = 0, 0
            for j in range(4):
                u = x+j*dx-i*dy+offset*base['half'](dx)
                v = y+j*dy+i*dx+offset*base['half'](dy)
                box = (slice(v-1, v+2), slice(u-1, u+2))
                if not good[box].all():
                    return None
                n += int(alt['mean3'][box].any())
                stable += int(all(m[box].any() for m in alt.values()))
            return [n, stable]

        sides = []
        for s in test['sides']:
            i = s['side']
            sides.append(dict(side=i, original=[p[1] for p in [s['parallels'][2], *s['controls']]],
                              fourth=[count(i*3, t) for t in (0, -1, 1)],
                              parallels=[count(i), count(i*2)]))
        seed = count(0)
        valid = seed is not None and all(None not in s['fourth'] + s['parallels'] for s in sides)
        rows.append(dict(start=a['start'], step=a['step'], stable=test['stable'],
                         valid=valid, seed=seed, sides=sides))
    return dict(window=view['window'], look=look, opposite=other, oppositeSHA=scene['sha256'][other], rows=rows)


def total(views, look):
    part = [r for v in views if v['look']==look for r in v['rows']]
    good = [r for r in part if r['valid']]
    sides = [s for r in good for s in r['sides']]
    return dict(anchors=len(part), valid=len(good), slots=len(sides)*4,
                seedFour=sum(r['seed'][0]==4 for r in good),
                seedStable=sum(r['seed'][1]==4 for r in good),
                source=[sum(s['original'][j] for s in sides) for j in range(3)],
                opposite=[sum(s['fourth'][j][0] for s in sides) for j in range(3)],
                oppositeStable=[sum(s['fourth'][j][1] for s in sides) for j in range(3)])


if __name__ == '__main__':
    views = [compare(v) for v in source['views']]
    data = dict(job=job, source=source['source'], exploratory=True, addedAreaKm2=0,
                order=['fixed', 'minusHalf', 'plusHalf'], counts=['nearMean3', 'nearAllThree'],
                summary={k:total(views, k) for k in ('Left', 'Right')}, views=views)
    print(json.dumps(data, separators=(',', ':'), allow_nan=False))
