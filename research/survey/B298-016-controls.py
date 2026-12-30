"""Lesson 119. Count every complete grid, then check one source-selected pose per peak set."""
import argparse
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np

from tools import predict as p, survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B298-016'
TARGET = Path(__file__).with_suffix('.json')
PLAN = g.SURVEY / (JOB+'-plan.md')
BASE = g.SURVEY / 'B153-016-controls.py'
overlap = runpy.run_path(str(BASE))
previous = overlap['previous']
ARMS = overlap['ARMS']


def fixed(targets, other, polarity):
    """Same nine target pixels and both contrasts. Preserve missing support as null."""
    if other is None:
        return None
    x, y = np.asarray(targets).T
    same, close, valid = other[polarity]
    inverse, nearby, _ = other['dark' if polarity == 'bright' else 'bright']
    if (len(x) != 9 or x.min() < 0 or y.min() < 0 or x.max() >= valid.shape[1]
            or y.max() >= valid.shape[0] or not valid[y, x].all()):
        return None
    return dict(same=int(close[y, x].sum()), inverted=int(nearby[y, x].sum()),
                exactSame=int(same[y, x].sum()), exactInverted=int(inverse[y, x].sum()))


def groups(cases, other, polarity):
    """One view, one arm, one polarity. Group before any spatial display suppression."""
    bins = {}
    for case in cases:
        if case['score'] != 9:
            continue
        key = tuple(sorted(case['peaks']))
        member = dict(targets=[list(t) for t in sorted(case['targets'])],
                      exact=len(case['targets'] & case['peaks']))
        bins.setdefault(key, []).append(member)
    rows = []
    for peaks, members in bins.items():
        # Use the same source-only sort as the display. Stable ties retain bank order.
        members.sort(key=lambda member: -member['exact'])
        rows.append(dict(peaks=[list(pt) for pt in peaks], poses=members,
                         opposite=fixed(members[0]['targets'], other, polarity)))
    return rows


def totals(entries):
    counts = [entry['opposite'] for entry in entries]
    return dict(poses=sum(len(r['poses']) for r in entries), groups=len(counts),
                missing=counts.count(None),
                sameEight=sum(r is not None and r['same'] >= 8 for r in counts),
                invertedEight=sum(r is not None and r['inverted'] >= 8 for r in counts))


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
        images = {k: previous['masks_for'](p.grid(record, k))
                  for k in g.LOOKS if record['views'][k] is not None}
        for i, look in enumerate(g.LOOKS):
            if look not in images:
                continue
            reference = source['views'][len(views)]
            if (reference['id'] != record['id'] or reference['look'] != look
                    or reference['sha256'] != record['sha256'][look]
                    or reference['otherSha256'] != record['sha256'][g.LOOKS[1-i]]):
                raise ValueError('Different look')
            other = images.get(g.LOOKS[1-i])
            view = dict(id=record['id'], look=look, overlap={}, groups={})
            for key in p.POLARITIES:
                masks = images[look][key]
                panel = previous['measure'](masks, other, key)
                previous['verify'](panel, reference['lattice'][key], reference['opposite'][key])
                cases = overlap['positions'](masks)
                view[key] = panel
                view['overlap'][key] = {level: overlap['overlaps'](cases, n)
                                        for level, n in overlap['LEVELS'].items()}
                view['groups'][key] = {}
                for arm in ARMS:
                    entries = groups(cases[arm], other, key)
                    if (len(cases[arm]) != panel[arm]['eight']+panel[arm]['complete']
                            or totals(entries)['poses'] != panel[arm]['complete']):
                        raise ValueError('Different pose counts')
                    view['groups'][key][arm] = entries
            views.append(view)
    if not views or len(views) != len(source['views']):
        raise ValueError('Incomplete views')
    counts = {key: {arm: totals([e for v in views for e in v['groups'][key][arm]])
                    for arm in ARMS} for key in p.POLARITIES}
    hashes = {path.name: g.digest(path.read_bytes().replace(b'\r\n', b'\n'))
              for path in (PLAN, overlap['BASE'], BASE, Path(__file__))}
    return dict(job=JOB, lesson='119-peaks-023', source=source['source'], forecast=source['digest'],
                inputs=hashes, addedAreaKm2=0, rowThreeShift=ARMS,
                summary={k: previous['summary'](views, k) for k in p.POLARITIES},
                overlap=overlap['sums']([v['overlap'] for v in views]), grouped=counts, views=views,
                key='B153-016 display examples and overlaps unchanged. Each complete pose belongs to one '
                    'group within its image, polarity and arm, keyed by all possible ±1 supporting peaks. '
                    'Coordinates are x,y in the metric grid. Test only the first pose of each group, '
                    'most exact points then original bank order, at the same nine targets in the other '
                    'look. Null means missing coverage. No second choice. Groups can share pixels.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Changed grouped grid evidence')
    print(JOB, g.identity(result), result['grouped'])
