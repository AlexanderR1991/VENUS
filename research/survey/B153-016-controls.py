"""Lesson 114. Count shared coordinates and possible supporting peaks before display ranking."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
import runpy

import cv2 as cv

from tools import predict as p, survey_grid as g
from tools.survey_worker import publish_local

JOB = 'B153-016'
TARGET = Path(__file__).with_suffix('.json')
BASE = g.SURVEY/'B052-016-controls.py'
previous = runpy.run_path(str(BASE))
ARMS = previous['ARMS']
LEVELS = {'atLeastEight': 8, 'complete': 9}


def coordinates(origin, step, row, shift, sign):
    """The nine requested coordinates include the missing target of an 8/9 pose."""
    return {(origin[0]+i*step[0]+j*row[0]+(sign*shift[0] if j == 2 else 0),
             origin[1]+i*step[1]+j*row[1]+(sign*shift[1] if j == 2 else 0))
            for j in range(3) for i in range(3)}


def support(targets, peaks, matches):
    """Retain every possible assignment inside the one-pixel tolerance."""
    found = 0
    points = set()
    for x, y in targets:
        if not (1 <= x < peaks.shape[1]-1 and 1 <= y < peaks.shape[0]-1):
            raise ValueError('Incomplete peak neighbourhood')
        near = {(u, v) for u in range(x-1, x+2) for v in range(y-1, y+2) if peaks[v, u]}
        found += bool(near)
        points.update(near)
    if len(targets) != 9 or found != matches:
        raise ValueError('Different target or support count')
    return points


def positions(masks):
    """Include all qualifying poses, even near-duplicates hidden by display limits."""
    cases = {arm: [] for arm in ARMS}
    for starts, step, row, shift, hits, _ in previous['proposals'](masks):
        for origin, counts in zip(starts, hits, strict=True):
            for column, (arm, sign) in enumerate(ARMS.items(), 2):
                score = counts[0]+counts[1]+counts[column]
                if score >= 8:
                    targets = coordinates(origin, step, row, shift, sign)
                    cases[arm].append(dict(score=score, targets=targets,
                                           peaks=support(targets, masks[0], score)))
    return cases


def overlaps(cases, minimum):
    """Within one view and polarity. Count a pose once per question, never all pairs."""
    arms = {arm: [r for r in cases[arm] if r['score'] >= minimum] for arm in ARMS}
    result = {arm: dict(poses=len(rows)) for arm, rows in arms.items()}
    for key in ('targets', 'peaks'):
        counts = {arm: Counter(xy for r in rows for xy in r[key]) for arm, rows in arms.items()}
        total = sum(counts.values(), Counter())
        for arm, rows in arms.items():
            own = counts[arm]
            result[arm][key] = dict(
                within=sum(any(own[q] > 1 for q in r[key]) for r in rows),
                across=sum(any(total[q] > own[q] for q in r[key]) for r in rows),
                either=sum(any(total[q] > 1 for q in r[key]) for r in rows))
    return result


def compare(masks, panel, show_pairs=None):
    cases = positions(masks)
    if show_pairs:
        for arm, entries in cases.items():
            complete = [r for r in entries if r['score'] == 9]
            for a, b in combinations(complete, 2):
                counts = {k: (len(a[k]), len(b[k]), len(a[k] & b[k])) for k in ('targets', 'peaks')}
                print(*show_pairs, arm, '(first, second, shared)', counts)
    result = {level: overlaps(cases, limit) for level, limit in LEVELS.items()}
    for arm in ARMS:
        if (result['atLeastEight'][arm]['poses'] != panel[arm]['eight']+panel[arm]['complete']
                or result['complete'][arm]['poses'] != panel[arm]['complete']):
            raise ValueError('Different number of ranked and unranked hits')
    return result


def sums(rows):
    """Sum per-view counts only, never pool unrelated local image coordinates."""
    if isinstance(rows[0], dict):
        return {key: sums([item[key] for item in rows]) for key in rows[0]}
    return sum(rows)


def evaluate(show_pairs=False):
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
            view = dict(id=record['id'], look=look, overlap={})
            for key in p.POLARITIES:
                masks = images[look][key]
                panel = previous['measure'](masks, images.get(g.LOOKS[1-i]), key)
                previous['verify'](panel, reference['lattice'][key], reference['opposite'][key])
                view[key] = panel
                label = (record['id'], look, key) if show_pairs else None
                view['overlap'][key] = compare(masks, panel, label)
            views.append(view)
    if not views or len(views) != len(source['views']):
        raise ValueError('Incomplete views')
    return dict(job=JOB, lesson='114-controls-023', source=source['source'], forecast=source['digest'],
                baseSHA256=g.digest(BASE.read_bytes().replace(b'\r\n', b'\n')), addedAreaKm2=0,
                rowThreeShift=ARMS, summary={k: previous['summary'](views, k) for k in p.POLARITIES},
                overlap=sums([v['overlap'] for v in views]), views=views,
                key='B052-016 control selection and fixed opposite positions. Null means missing coverage. '
                    'Compare all positions scoring at least eight, then all complete positions against '
                    'other complete positions only. Each view and polarity is separate. Targets are all nine '
                    'requested coordinates, peaks include every possible supporting peak within ±1 per axis. '
                    'Count positions sharing one or more points within their arm, across other arms, or either. '
                    'Within and across can overlap. Disjoint point sets do not imply independent images.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--pairs', action='store_true',
                        help='Also print within-arm intersection sizes for all complete pairs')
    args = parser.parse_args()
    result = evaluate(args.pairs)
    if args.write and not TARGET.exists():
        publish_local(result, TARGET)
    if g.read(TARGET) != result:
        raise ValueError('Shifted grid overlap evidence changed')
    print(JOB, g.identity(result))
