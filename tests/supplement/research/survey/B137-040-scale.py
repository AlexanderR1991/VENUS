"""Audit stable neighbourhoods after blind review. Never add a hit to the frozen search."""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np

from tools import pyramid_refine as ref, survey_grid as g, survey_review as review, visual_sheets
from tools.survey_worker import publish_local

JOB = 'B137-040'
DEST = Path(__file__).with_suffix('.json')


def evaluate():
    cv.setNumThreads(1)
    numeric = g.read(review.path_for(JOB, review.method()))
    refinement = g.read(g.SURVEY / f'{JOB}-refine.json')
    if numeric['payload_sha256'] != refinement['source']:
        raise ValueError('Different source')
    checks = []
    for row in refinement['records']:
        record = next(r for r in numeric['records'] if r['id'] == row['window'])
        z = np.asarray(visual_sheets.grid(record, row['look']), dtype='f')
        _, additions, stats = ref.scan(z)
        if stats['poses'] != row['tested'] or additions:
            raise ValueError('Changed local search')
        checks.append(dict(window=row['window'], look=row['look'], **stats))
    top = refinement['strongest']
    test = next(r for r in refinement['records'] if (r['window'], r['look']) == (top['window'], top['look']))
    match = next(r for r in test['ties'] if r['pose'] == top['selected'])
    tile = next(r for r in numeric['records'] if r['id'] == top['window'])
    data, mask = ref.prepare(np.asarray(visual_sheets.grid(tile, top['look']), dtype='f'))
    poses = list(ref.nearby(*match['seed'][:4], mask))
    scores = ref.measure(data, poses)[:, 0]
    trials = [list(p)+[float(v)] for p, v in zip(poses, scores, strict=True)]
    if max(trials, key=lambda a: a[4]) != match['pose']:
        raise ValueError('Different local maximum')
    return dict(job=JOB, source=numeric['payload_sha256'], checks=checks, addedAreaKm2=0,
                threshold=ref.LIMIT, required=[ref.MIN_PASS, ref.MIN_CENTRES],
                strongest=top, seed=match['seed'], trials=trials, columns=refinement['columns'],
                limit='Selected after inspection. Stability of the same pixels is not an independent look.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = evaluate()
    if args.write and not DEST.exists():
        publish_local(result, DEST)
    if g.read(DEST) != result:
        raise ValueError('Changed neighbourhood test')
    print(JOB, g.identity(result))
